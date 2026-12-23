# -*- coding: utf-8 -*-
"""卡图对抗检索器 v3

纯本地、纯代码，不依赖视觉模型。抗以下攻击及其组合：
反色、裁剪（中心/角落任意）、马赛克（任意块尺寸）、模糊、字符画灰度。

核心原理:
- 多档低网格特征：库卡预先降采样到 4 档网格（6x9 / 8x11 / 12x17 / 16x22）。
  马赛克本质是降采样，把库卡降到同等网格后两边"同样受损"，相似度恢复 0.98+。
- 归一化灰度相关取 abs：反色只翻符号，|corr| 不变。
- 双边 7 变体裁剪对齐：整图 + 中心两档 + 四角 1/4，查询和库都裁，
  任意角度截取时总有一对变体重合。
- 多档取最大：四档网格各算一次，取全局最高分。

性能: 1748 张卡特征构建约 40 秒（一次性），单次检索约 0.1 秒。

用法:
    cs = CardSearcher("deck_card_cache")
    r = cs.search(Image.open("query.jpg"))
    # {"best": (name, sim), "top": [...], "verdict": "hit"|"candidate"|"reject", "grid": (h,w)}
"""
import hashlib
import os
import numpy as np
from PIL import Image, ImageOps

# 四档网格，覆盖从极粗到较细的马赛克
GRIDS = [(6, 9), (8, 11), (12, 17), (16, 22)]
CACHE_VERSION = 7

# ── 分位签名通道（抗重排攻击） ──────────────────────────────────
# 像素重排只动位置不动多重集，因此任何「对像素集合置换不变」的函数
# 在查询图与真卡上的取值完全相同，无需恢复块网格。
# J：全部像素按亮度排序等分 K 份，每份取 RGB 均值（保留通道间相关性）
# M：三通道各自排序后取 K 个分位点（无限细 bins 的经验分布逆函数）
QK = 256


def _quantile_sig(img: Image.Image):
    """像素分位签名，返回 (J, M)，形状各 (QK, 3) float32。

    对块重排、非标准裁剪后重排完全不变（多重集守恒）。
    """
    a = np.asarray(img.convert("RGB"), dtype=np.float32).reshape(-1, 3)
    n = len(a)
    lum = a.mean(axis=1)
    s = a[np.argsort(lum, kind="stable")]
    edges = (np.arange(QK + 1) * n) // QK
    cnt = np.diff(edges).astype(np.float32)
    cnt[cnt == 0] = 1
    csum = np.vstack([np.zeros((1, 3), np.float32), np.cumsum(s, axis=0)])
    J = (csum[edges[1:]] - csum[edges[:-1]]) / cnt[:, None]
    M = np.stack([np.sort(a[:, c]) for c in range(3)], axis=1)
    M = M[(np.arange(QK) * n) // QK]
    return J, M.astype(np.float32)

def _norm(a: np.ndarray) -> np.ndarray:
    a = a.astype(np.float64)
    return (a - a.mean()) / (a.std() + 1e-9)


def _color_feat(img: Image.Image) -> np.ndarray:
    """全局色彩特征：RGB 通道均值向量，去亮度归一化。

    攻击图（反色/截段）会翻转色相关系，查询侧因此同时存正向与反向两份。
    返回形状 (2,3)：[正向RGB偏移, 反色RGB偏移]，均去除亮度分量。
    """
    a = np.asarray(img.convert("RGB").resize((64, 64), Image.BOX), dtype=np.float64)
    mean = a.mean(axis=(0, 1))                          # (3,)
    # 去亮度：减去通道均值，得到纯色偏移
    chroma = mean - mean.mean()
    n = np.linalg.norm(chroma)
    if n < 1e-6:
        chroma = np.zeros(3)
    else:
        chroma = chroma / n
    return np.stack([chroma, -chroma])                  # (2,3) 正反两份


def is_mosaic(img: Image.Image) -> bool:
    """判断是不是马赛克图（大色块拼贴）。

    依据：8x8 小窗灰度标准差，平坦窗占比超过 0.3 即视为马赛克。
    实测：马赛克攻击图 0.69，正常卡图与反色攻击图都在 0.02 以下。

    加一道极值占比门槛（灰度 <20 或 >236 的像素占比）排除线稿：
    FIND_EDGES 输出的线稿是"大片极黑背景 + 细亮线"，直方图极度双峰，
    极值占比 0.69~0.87；正常卡图与真马赛克都在 0.02 以下。
    不加分槛时 compromise 的 edge 图平坦占比 0.35 会误入马赛克通道，
    走 _search_mosaic 的块距离打分，分数口径完全不同源，
    出现 0.3632 却判 hit 的错乱。
    """
    a = np.asarray(img.convert("RGB").resize((175, 175), Image.BOX), dtype=np.float64)
    g = a.mean(axis=2)
    # 极值占比：线稿 0.69+，正常图/真马赛克 ≤0.02
    extreme = float(((g < 20) | (g > 236)).mean())
    if extreme > 0.2:
        return False
    intra = [
        g[i : i + 8, j : j + 8].std()
        for i in range(0, g.shape[0] - 8 + 1, 8)
        for j in range(0, g.shape[1] - 8 + 1, 8)
    ]
    return float((np.asarray(intra) < 1.5).mean()) > 0.3


def _mosaic_blocks(img: Image.Image) -> np.ndarray:
    """提取马赛克图的色块中心色。

    用行列差分找块边界，块内取中位数（抗边缘污染）。
    返回 (N,3) 的 RGB 块颜色数组；边界检测失败时退化为 4x5 网格。
    """
    a = np.asarray(img.convert("RGB")).astype(np.float64)
    g = a.mean(axis=2)
    col_diff = np.abs(np.diff(g, axis=1)).max(axis=0)
    row_diff = np.abs(np.diff(g, axis=0)).max(axis=1)
    col_idx = list(np.where(col_diff > 30)[0] + 1)
    row_idx = list(np.where(row_diff > 30)[0] + 1)
    # 差分过碎（>10块）说明不是规整马赛克，退回 4x5
    if len(col_idx) > 8 or len(row_idx) > 10:
        col_idx, row_idx = [4, 8, 12], [5, 10, 15]
    xs = [0] + col_idx + [a.shape[1]]
    ys = [0] + row_idx + [a.shape[0]]
    blocks = []
    for r in range(len(ys) - 1):
        for c in range(len(xs) - 1):
            block = a[ys[r] : ys[r + 1], xs[c] : xs[c + 1]]
            if block.size == 0:
                continue
            blocks.append(np.median(block.reshape(-1, 3), axis=0))
    if not blocks:
        m = np.asarray(img.convert("RGB").resize((4, 5), Image.BOX)).astype(float)
        blocks = list(m.reshape(-1, 3))
    return np.asarray(blocks)


def _bidir_block_dist(qb: np.ndarray, pool: np.ndarray) -> float:
    """双向块距离：查询块贪心匹配库池 + 库块到查询色集的最近距离。

    正向（贪心一对一）捕捉「查询的每块颜色都在库里」；
    反向（0.3 权重）惩罚「库里大块颜色查询里根本没有」，
    单用正向会被大地色系的同色调卡骗到。
    """
    d1 = np.linalg.norm(qb[:, None, :] - pool[None, :, :], axis=2)
    total, used = 0.0, np.zeros(len(pool), dtype=bool)
    for i in range(len(qb)):
        dd = d1[i].copy()
        dd[used] = 1e9
        j = int(np.argmin(dd))
        used[j] = True
        total += dd[j]
    forward = total / max(1, len(qb))
    d2 = np.linalg.norm(pool[:, None, :] - qb[None, :, :], axis=2).min(axis=1)
    backward = float(d2.mean())
    return forward + 0.3 * backward


def _is_greyscale(img: Image.Image) -> bool:
    """判定是不是黑白图（无彩色信息）。

    用平均饱和度：彩色图通常远高于 0.02，
    灰度图（含灰度反色）稳定在 0.0 附近。
    攻击图被灰化或本来就是灰度印刷时也走这条路，
    这类图色彩调制只会引入噪声，应纯灰度出分。
    """
    a = np.asarray(img.convert("RGB").resize((64, 64), Image.BOX), dtype=np.float64)
    mx = a.max(axis=2)
    mn = a.min(axis=2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0.0)
    return float(sat.mean()) < 0.02


def _art_region(img: Image.Image) -> Image.Image:
    """标准卡面插画区：x∈[2.5%,97.5%], y∈[0,64%]"""
    w, h = img.size
    return img.crop((int(w * 0.025), 0, int(w * 0.975), int(h * 0.64)))


# 库卡插画区宽高比（标准卡 400×562：380 / 359.68）
_ART_ASPECT = (0.95 * 400.0) / (0.64 * 562.0)
# 归一后的目标尺寸，与库侧变体尺寸量级一致
_ART_NORM_SIZE = (380, 360)


def _normalize_shape(img: Image.Image) -> Image.Image:
    """把任意形状的图裁成库卡插画区宽高比。

    攻击图形状完全随机（正方、竖长、横长都有），
    而库卡插画区宽高比固定。比例不一致时逐块相关会错位。
    居中裁到目标比例，不做 padding——纯色边会让低细节卡凑出假分。
    """
    w, h = img.size
    if h <= 0 or w <= 0:
        return img
    ratio = w / float(h)
    if ratio < _ART_ASPECT:
        nh = max(1, int(round(w / _ART_ASPECT)))
        y0 = (h - nh) // 2
        crop = img.crop((0, y0, w, y0 + nh))
    elif ratio > _ART_ASPECT:
        nw = max(1, int(round(h * _ART_ASPECT)))
        x0 = (w - nw) // 2
        crop = img.crop((x0, 0, x0 + nw, h))
    else:
        crop = img
    return crop.resize(_ART_NORM_SIZE, Image.BOX)


def _variants(img: Image.Image) -> list:
    """整图 + 中心两档 + 四角 1/4 + 插画区滑动窗口 + 插画区小窗，共 31 个裁剪变体

    插画区滑动窗口：马赛克常从卡面插画截取，但边界因卡而异，
    用高度 3 档 × y 起点 4 档扫描，宽度固定 0.95W（左右各缩 2.5%）
    （按标准卡面 400×562 标定）
    插画区小窗：amjya 攻击只截插画一小块（100-160px 级）再反色，
    额外铺 2×2 半窗和 3×3 小窗，覆盖任意局部截取。
    """
    w, h = img.size
    out = [img]
    for c in (0.2, 0.35):
        x, y = int(w * c), int(h * c)
        out.append(img.crop((x, y, w - x, h - y)))
    hw, hh = w // 2, h // 2
    out += [
        img.crop((0, 0, hw, hh)),
        img.crop((hw, 0, w, hh)),
        img.crop((0, hh, hw, h)),
        img.crop((hw, hh, w, h)),
    ]
    # 插画区滑动窗口：高度 3 档 × y 起点 4 档（步长 4%）
    ax0, ax1 = int(w * 0.025), int(w * 0.975)
    for hfrac in (0.42, 0.50, 0.58):
        ch = int(h * hfrac)
        for y0 in (0.00, 0.06, 0.12, 0.18):
            y = int(h * y0)
            if y + ch >= h:
                continue
            out.append(img.crop((ax0, y, ax1, y + ch)))
    # 插画区小窗族（针对「截插画一段」攻击）
    # 实测：等比 0.36 / 0.45 两档，每档叠「4×4 等距 + 6×6 等距」两套位置网格。
    # 单用 4×4 咬住图2（0.868），单用 6×6 咬住图1（0.946），合并后两者兼顾。
    # 位置对齐比单纯加密网格更关键，因此两套网格并存而不是一味细化。
    ay0, ay1 = 0, int(h * 0.64)
    aw, ah = ax1 - ax0, ay1 - ay0
    for frac in (0.36, 0.45):
        cw, chh = int(aw * frac), int(ah * frac)
        if cw < 12 or chh < 12:
            continue
        rx, ry = max(0, aw - cw), max(0, ah - chh)
        spots = {(rx * i // 3, ry * j // 3) for i in range(4) for j in range(4)}
        spots |= {(rx * i // 5, ry * j // 5) for i in range(6) for j in range(6)}
        for x0, y0 in sorted(spots):
            out.append(img.crop((ax0 + x0, ay0 + y0, ax0 + x0 + cw, ay0 + y0 + chh)))
    return out


def extract_feats(img: Image.Image, ref_size: tuple | None = None) -> list:
    """库侧特征：返回 [grid0_arr(K,h,w), grid1_arr, ...]，每档 K 个变体

    库侧铺满全部裁剪变体（整图 + 中心 + 四角 + 插画区滑动窗 + 插画区小窗），
    这样任意局部截取的查询图都能在库里找到对应窗口。
    """
    vs = _variants(img)
    out = []
    for g in GRIDS:
        arr = np.stack([
            _norm(np.asarray(v.convert("L").resize(g, Image.BOX), dtype=np.float64))
            for v in vs
        ])
        out.append(arr)
    return out


def extract_query_feats(img: Image.Image) -> list:
    """查询侧特征：只用 8 个基础变体，库侧负责穷举窗口

    查询图通常本身就是「被攻击后的整图」，
    再对它做局部裁剪没有意义（等于二次裁剪），只会放大算量。
    因此查询侧保留整图 + 两档中心 + 四角 + 插画区比例归一共 8 个变体，
    小窗覆盖全部交给库侧的 _variants。
    """
    w, h = img.size
    vs = [img]
    for c in (0.2, 0.35):
        x, y = int(w * c), int(h * c)
        vs.append(img.crop((x, y, w - x, h - y)))
    hw, hh = w // 2, h // 2
    vs += [
        img.crop((0, 0, hw, hh)),
        img.crop((hw, 0, w, hh)),
        img.crop((0, hh, hw, h)),
        img.crop((hw, hh, w, h)),
    ]
    # 不做 art_ratio 归一：旋转攻击的查询图若被二次拉伸成标准卡宽高比，
    # 会把旋转过的画面又拧回去（isu152 案例实测归一后 0° 862 假分虚高、真角 180° 反被压到 835）
    # 因此查询侧只保留原始宽高比的 8 个基础变体，比例交给库侧变体去覆盖

    out = []
    for g in GRIDS:
        arr = np.stack([
            _norm(np.asarray(v.convert("L").resize(g, Image.BOX), dtype=np.float64))
            for v in vs
        ])
        out.append(arr)
    return out


def _variants_for(img: Image.Image, ref_size: tuple) -> list:
    """查询侧变体：与 _variants 一一对应，但插画区按库卡插画区比例重排

    库卡插画区固定为 (0.025W, 0) 到 (0.975W, 0.64H)，宽高比约 1.058。
    查询图按同一宽高比拉伸后再网格化，两边的色块布局才能逐块对应。
    """
    w, h = img.size
    out = [img]
    for c in (0.2, 0.35):
        x, y = int(w * c), int(h * c)
        out.append(img.crop((x, y, w - x, h - y)))
    hw, hh = w // 2, h // 2
    out += [
        img.crop((0, 0, hw, hh)),
        img.crop((hw, 0, w, hh)),
        img.crop((0, hh, hw, h)),
        img.crop((hw, hh, w, h)),
    ]
    # 与库卡插画区同宽高比（0.95W / 0.64H ≈ 1.058）
    rw, rh = int(ref_size[0]), int(ref_size[1])
    art_ratio = (0.95 * 400) / (0.64 * 562)
    art_w = rw
    art_h = max(8, int(art_w / art_ratio))
    art = img.resize((art_w, art_h), Image.BOX)
    out.append(art)
    out.append(art.crop((0, 0, art_w, art_h // 2)).resize((art_w, art_h), Image.BOX))
    out.append(art.crop((0, art_h // 2, art_w, art_h)).resize((art_w, art_h), Image.BOX))
    return out


def _art_fingerprint(img: Image.Image) -> str:
    """插画区内容指纹：判断两张卡是否共用同一幅插画。

    同名副本卡（老兵/新兵、惩戒家族十几张、天气家族三个季风雨等）
    共用一幅插画，特征完全相同，只留一张即可。

    做法：裁插画区 -> 缩到 24x24 -> 灰度 8 级量化 -> md5。
    24x24 已足够区分不同插画，同时抹掉同插画不同分辨率/微裁的差异。
    """
    try:
        art = _art_region(img).convert("L").resize((24, 24), Image.BOX)
        arr = np.asarray(art, dtype=np.float32)
        q = np.clip((arr + 0.5) // 32.0, 0, 7).astype(np.uint8)
        return hashlib.md5(q.tobytes()).hexdigest()
    except Exception:
        return ""


def _load_card_names() -> dict[str, str]:
    """card_id -> 中文卡名；用于把缓存文件名映射回中文卡名查原图集。"""
    try:
        import json

        import data_paths

        p = data_paths.CARDS_FILE
        if not p.is_file():
            return {}
        d = json.loads(p.read_text(encoding="utf-8"))
        fields = (d.get("meta") or {}).get("fields") or []
        cards = d.get("cards") or {}
        vals = cards.values() if isinstance(cards, dict) else cards
        out = {}
        for row in vals:
            if not isinstance(row, list) or not row:
                continue
            rec = dict(zip(fields, row)) if fields else {}
            cid = str(rec.get("card_id") or "").strip()
            if cid:
                out[cid.lower()] = str(rec.get("name_zh") or "")
        return out
    except Exception:
        return {}


_ART_BOX = (int(400 * 0.025), 0, int(400 * 0.975), int(562 * 0.64))


def _fit_to_art_box(art: Image.Image) -> Image.Image:
    """把原插画居中裁成插画区宽高比后缩放到插画区尺寸。"""
    box = _ART_BOX
    aw, ah = box[2] - box[0], box[3] - box[1]
    ratio = aw / ah
    w, h = art.size
    if w / h > ratio:
        nw = int(h * ratio)
        x0 = (w - nw) // 2
        art = art.crop((x0, 0, x0 + nw, h))
    else:
        nh = int(w / ratio)
        y0 = (h - nh) // 2
        art = art.crop((0, y0, w, y0 + nh))
    return art.resize((aw, ah), Image.LANCZOS)


def _apply_local_art(base: Image.Image, art_path) -> Image.Image | None:
    """把本地高清原插画贴回整卡插画区，返回新整卡。

    缓存里的插画区是有损缩略图（t60.webp 仅 26KB），对抗检索的签名
    取自插画区，攻击图（客户端原图马赛克）与它不同源时会失配。
    替换后两边同源。
    """
    try:
        art = Image.open(str(art_path)).convert("RGB")
        out = base.copy()
        out.paste(_fit_to_art_box(art), (_ART_BOX[0], _ART_BOX[1]))
        return out
    except Exception:
        return None


class CardSearcher:
    # 阈值依据实测标定：真实卡牌（含反色/裁剪/马赛克/模糊组合）top1 最低 0.977；
    # 非卡图（无关照片、扫描件）top1 最高 0.840。取 0.93 分离两者。
    HIT = 0.93
    CANDIDATE = 0.80
    # 输入质量门：全局灰度对比度低于此值的图（QQ 压缩后的网点抖动图、
    # 扫描件、纯色块图）不允许输出 verdict="hit"。
    #
    # 依据实测标定：
    #   库内真实卡图（Katyusha、各国 HQ 头像等）全局 std 35~57
    #   QQ 压缩过的密集网点测试图 全局 std 8.6~12.0
    #   两档差 3 倍，取 25 分离。
    #
    # 为什么拦在判决出口而不是拦在分数上：
    #   分数阈值本身没坏。真卡 top1 最低 0.977、非卡图最高 0.840，
    #   HIT=0.93 这条线是标定过的。坏的是低对比度图在这种线附近的
    #   打分不可信——引擎在 64x64 尺度上比的是噪声，噪声相关系数
    #   照样能到 0.75 以上，于是撞出一个高置信错答。
    #   降分治标（会把真卡也压低），降 verdict 治本：
    #   候选照样列给你看，但不冒充"认出来了"。
    MIN_STD_FOR_HIT = 25.0
    # 粗筛后进入密集窗口精修的候选数
    REFINE_TOP = 20
    # 选角平局容差：两朝向头部分数差小于此值视为平局，改看断档裁决。
    # 取值依据：kv85/sharpen 真朝向 k=0 头分 0.9760 vs 错朝向 k=2 头分 0.9701，
    # 差 0.0059，EPS 取 0.01 会被误判平局然后被断档带偏，取 0.003 则正确选 k=0。
    # 断档单独用不可信（119/sharpen 错朝向断档反而更大），只做平局裁决。
    HEAD_EPS = 0.003

    def __init__(self, cache_dir: str, cache_file: str = None):
        self.cache_dir = cache_dir
        self.cache_file = cache_file or os.path.join(
            cache_dir, f"_adv_feats_v{CACHE_VERSION}.npz"
        )
        self.names = []
        self.grids = []  # grids[gi] = (N, 7, h, w) float32
        self.colors = []  # (N, 2, 3) 每卡正反两份色偏移
        self._load_or_build()

    # ---------- 缓存 ----------
    def _load_or_build(self):
        if os.path.exists(self.cache_file):
            try:
                d = np.load(self.cache_file, allow_pickle=False)
                names = [str(n) for n in d["names"]]
                grids = [d[f"g{i}"] for i in range(len(GRIDS))]
                if not grids or grids[0].shape[0] != len(names):
                    raise ValueError("形状不符")
                # 变体数变了说明缓存过期（插画区档位增减），必须重建
                expect = len(_variants(Image.new("RGB", (400, 562), "white")))
                if grids[0].shape[1] != expect:
                    raise ValueError(f"变体数不符 {grids[0].shape[1]} != {expect}")
                # 色彩特征缺失说明是旧缓存，重建
                if "colors" not in d:
                    raise ValueError("缺色彩特征")
                self.names = names
                self.grids = grids
                self.colors = d["colors"]
                return
            except Exception:
                pass
        self.build_cache()

    def build_cache(self):
        names, all_feats, all_colors = [], [], []
        for f in sorted(os.listdir(self.cache_dir)):
            if f.startswith("_") or not f.lower().endswith(
                (".png", ".jpg", ".jpeg", ".webp")
            ):
                continue
            try:
                img = Image.open(os.path.join(self.cache_dir, f))
                all_feats.append(extract_feats(img))
                all_colors.append(_color_feat(img))
                names.append(f)
            except Exception:
                continue

        if not all_feats:
            self.names, self.grids, self.colors = [], [], []
            return

        payload = {"names": np.array(names)}
        grids = []
        for gi in range(len(GRIDS)):
            arr = np.stack([feats[gi] for feats in all_feats]).astype(np.float32)
            payload[f"g{gi}"] = arr
            grids.append(arr)
        colors = np.stack(all_colors).astype(np.float32)      # (N,2,3)
        payload["colors"] = colors
        np.savez_compressed(self.cache_file, **payload)
        # 主缓存重建后旧马赛克池作废
        pool_file = os.path.join(
            self.cache_dir, f"_mosaic_pools_v{CACHE_VERSION}.npz"
        )
        if os.path.exists(pool_file):
            try:
                os.remove(pool_file)
            except Exception:
                pass
        if hasattr(self, "_mosaic_pools"):
            del self._mosaic_pools
        self.names = names
        self.grids = grids
        self.colors = colors

    # ---------- 检索 ----------
    def _score_one_grid(self, qfeats: np.ndarray, lib: np.ndarray) -> np.ndarray:
        """qfeats: (7,h,w), lib: (N,7,h,w) -> (N,) 每卡最大 abs-corr"""
        q = qfeats.reshape(qfeats.shape[0], -1)               # (7, hw)
        L = lib.reshape(lib.shape[0], lib.shape[1], -1)       # (N,7,hw)
        sim = np.einsum("ki,mji->mkj", q, L) / q.shape[1]
        return np.abs(sim).max(axis=(1, 2))

    def _search_legacy(self, qimg: Image.Image, topk: int = 5, refine: bool = True):
        """粗筛全库 → 对候选卡做密集窗口精修。

        马赛克图走独立通道：is_mosaic 判定后直接用双向块距离全库排序，
        因为马赛克的色块是插画区碎块打乱重排，灰度相关和窗口匹配都失效。

        普通图走灰度相关粗筛 + 密集窗口精修 + 色彩调制。
        """
        if not self.names:
            return {"best": ("", 0.0), "top": [], "verdict": "reject", "grid": None}

        if is_mosaic(qimg):
            return self._search_mosaic(qimg, topk)

        # 旋转攻击：查询图被转过任意角度，库卡都是标准朝向。
        # 不做细角度扫描：PIL rotate 加 expand 会垫一圈纯色边，
        # 中间角度会命中低细节卡的纯色块，分数虚高到 0.96，比真角度还高，不可用。
        # 正交四向是最小的可信扫描集。
        #
        # 朝向四项全试（0/90/180/270），不看宽高比。
        # 非正方图 rotate 加 expand 会改变尺寸，但宽高比本身会带出假分，
        # 靠下面的断档选角把它压掉。
        #
        # 选角用粗筛断档（top1/top2），不能用 top1 绝对分：
        # 错朝向下会有卡凑出更高的假分（ISU152 案例 0° 下 mikura 得 0.8623，
        # 压过真卡 180° 的 0.8355），但错朝向的头部是虚高扎堆、断档极小。
        # 关键：refine 必须用选中标胜的那个版本，不能各版本各自 refine 自己的池，
        # 否则真版本的候选可能没进池，永远得不到精修。
        # ── 朝向四向 + 原版/镜像 共 8 版本全试 ──
        #
        # 库侧打分用 np.abs(sim)，极性翻转被 abs 抹平，
        # 所以反色攻击实际不改变粗筛分（实测 8e_marocains 原版 0.7176、
        # 反色版 0.7163，几乎重合），真正生效的只有镜像。
        # 因此查询侧只试原版和左右镜像，反色版不单独算（浪费算力且分数相同）。
        # 反色攻击由色彩通道的正/反色偏移兜底（_color_feat 存两份偏移取 max）。
        #
        # 镜像版必须算：查询图被镜像后逐块位置全反，真卡从 1.0000 掉到 0.7176
        # 排 578 位；镜像版单独算一遍就能拿回 1.0000。
        #
        # 关键：pool 只取标胜版本自己的候选。
        # 不能各版本各自 refine 自己的池，否则真版本的候选可能没进池。
        # 关键：选版本用头部分数最高者，原版/镜像的差距（1.0 vs 0.72）
        # 远大于朝向之间的差距，头分排序天然能分出来。
        # 断档不可信：119/sharpen 错朝向断档 1.0016 反而大于真朝向 1.0002。
        pool_n = max(topk, self.REFINE_TOP) if refine else topk
        scan_rotations = 4

        # 版本号 v = k + 4*var：k 朝向(0-3)，var 变体(0 原版 / 1 左右镜像)。
        cands: dict = {}
        version_top: dict = {}   # v -> 该版本粗筛头部分数
        for k in range(scan_rotations):
            base = qimg if k == 0 else qimg.rotate(-k * 90, expand=True)
            for var in (0, 1):
                cand = base if var == 0 else ImageOps.mirror(base)
                v = k + 4 * var
                qf = extract_query_feats(cand)
                bs = None
                for gi in range(len(GRIDS)):
                    sc = self._score_one_grid(qf[gi], self.grids[gi])
                    bs = sc if bs is None else np.maximum(bs, sc)
                version_top[v] = float(bs.max())
                for ci in np.argsort(-bs)[:pool_n]:
                    ci = int(ci)
                    if ci not in cands or bs[ci] > cands[ci][0]:
                        cands[ci] = (float(bs[ci]), v)

        # 选版本：头部分数最高者胜出，只用于精修时的查询图朝向/镜像
        win = max(version_top, key=lambda v: version_top[v])

        # 候选池：跨全部 8 版本合并，每张卡取它在各版本里的最高粗筛分。
        # 必须跨版本合并，不能只取标胜版本的候选：
        # 粗筛是逐卡 max（同档 K 个变体、多档网格），某张卡可能在非标胜版本下
        # 拿到它的最高分。只取标胜版本会把真卡挤出池子。
        # 实测 junkers/blur15：原版真卡排第 26 位（0.9352），
        # 若池子只含标胜 v3 的候选，真卡永远进不了前 20。
        pool = [
            (i, v) for i, (v, _kk) in sorted(
                cands.items(), key=lambda kv: -kv[1][0])
        ][:pool_n]
        best_grid = None
        if refine and pool:
            # 反解版本号：v = k + 4*var，k 朝向(0-3)，var 镜像位(0 原版 / 1 左右镜像)
            # 必须是 mirror 而不是 invert：库侧打分用 abs(sim)，
            # 反色不改变粗筛分，标胜版本里的镜像位对应的是左右翻转。
            # 旧代码写 ImageOps.invert 是把「反色版」的语义残留带过来的，
            # 会让镜像版精修时拿反色图去比对，分数虚低。
            var_w = 1 if (win >> 2) & 1 else 0
            k_w = win & 3
            qcand = qimg if k_w == 0 else qimg.rotate(-k_w * 90, expand=True)
            if var_w:
                qcand = ImageOps.mirror(qcand)
            qcache = {}
            refined = []
            for idx, coarse in pool:
                fine, fg = self._refine_window(qcand, self.names[idx], qcache)
                refined.append((idx, max(coarse, fine), fg))
            refined.sort(key=lambda x: -x[1])
            pool = [(i, v) for i, v, _ in refined]
            best_grid = refined[0][2] if refined else None

        # 色彩方向分：查询正反色偏移 × 库卡正反色偏移，取最大
        a = np.asarray(
            qimg.convert("RGB").resize((64, 64), Image.BOX), dtype=np.float64
        )
        mx = a.max(axis=2)
        mn = a.min(axis=2)
        sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0.0)
        if float(sat.mean()) < 0.02:
            color_sim = None
        else:
            qc = _color_feat(qimg).astype(np.float64)
            color_sim = np.max(
                qc @ np.asarray(self.colors, dtype=np.float64).transpose(0, 2, 1),
                axis=(1, 2),
            )

        # 融合：灰度为主，色彩做乘法调制（0.8 + 0.2×color_sim ∈ [0.6, 1.0]）
        # 纯黑白图 color_sim=None，跳过调制，纯灰度分
        if color_sim is None:
            fused = np.array([v for i, v in pool])
        else:
            fused = np.array(
                [v * (0.8 + 0.2 * float(color_sim[i])) for i, v in pool]
            )
        order = np.argsort(-fused)
        ranked = [
            (self.names[int(pool[i][0])], float(fused[i])) for i in order[:topk]
        ]
        best_name, best_sim = ranked[0] if ranked else ("", 0.0)
        if best_sim >= self.HIT:
            verdict = "hit"
        elif best_sim >= self.CANDIDATE:
            verdict = "candidate"
        else:
            verdict = "reject"
        return {
            "best": (best_name, best_sim),
            "top": ranked,
            "verdict": verdict,
            "grid": best_grid,
            "rot": win,
        }

    def search(self, qimg: Image.Image, topk: int = 5, refine: bool = True):
        """对外入口：分位签名通道 + 传统通道融合。

        每次查询都算一份分位签名（成本约 0.1 秒，不依赖 is_mosaic 门控），
        与 _search_legacy 并行打分。两通道口径不同源：
          传统通道是相似度（越高越好），分位通道是距离（越低越好），
        因此不跨通道取最大值，而是规定「分位通道判 hit 时优先采用」。

        分位通道对未攻击的干净图同样能命中（像素多重集相同），
        对反色/裁剪/马赛克攻击图距离明显变大，自然落在 candidate，
        此时回落到 _search_legacy 的既有判决，原有行为不受影响。
        """
        if not self.names:
            return {"best": ("", 0.0), "top": [], "verdict": "reject", "grid": None}

        qres = self._search_quantile(qimg, topk)
        if qres["verdict"] == "hit":
            gated = self._gate_hit(dict(qres), qimg)
            if gated["verdict"] == "hit":
                gated["grid"] = None
                gated["channel"] = "quantile"
                return gated
            # 分位通道这个 hit 被输入质量门拦下（0 分假命中）。
            # 继续走传统通道：它有真正的相似度排序，候选能看。
            # 不能直接返回 gated，否则 top 全 0.0%，人拿不到任何信息。

        res = self._search_legacy(qimg, topk, refine)
        # 传统通道已判 hit 时以其为准，分位通道只作旁证附在结果里
        if res.get("verdict") == "hit":
            res["quantile"] = qres.get("quantile")
            res["channel"] = "legacy"
            gated = self._gate_hit(res, qimg)
            if gated["verdict"] == "hit":
                return gated
            # 传统通道也被拦下：降级后附上门控说明，候选照样给
            gated["quantile"] = qres.get("quantile")
            gated["channel"] = "fused"
            return gated
        # 两通道都没判 hit：分数高的传统通道结果作为 candidate 输出
        res["quantile"] = qres.get("quantile")
        res["quantile_top"] = qres["top"]
        res["channel"] = "fused"
        return res

    def _gate_hit(self, res: dict, qimg: Image.Image) -> dict:
        """低对比度输入的 hit 降级为 candidate。

        两条通道（quantile / legacy）都会走到这里，
        统一在对外入口 search 的出口拦，避免漏拦。
        候选列表原样保留，只是不再自称"认出来了"。
        """
        if res.get("verdict") != "hit":
            return res
        a = np.asarray(
            qimg.convert("L").resize((64, 64), Image.BOX), dtype=np.float64
        )
        std = float(a.std())
        res["input_std"] = round(std, 2)
        if std < self.MIN_STD_FOR_HIT:
            res["verdict"] = "candidate"
            res["gated"] = (
                f"输入对比度 std={std:.2f} 低于 {self.MIN_STD_FOR_HIT}，"
                "判定降为 candidate（疑似 QQ 压缩网点图/扫描件，"
                "低分辨率下打分不可信）。建议发原图重试。"
            )
        else:
            res["gated"] = ""
        return res

    def _load_quantile_sigs(self) -> dict:
        """分位签名库缓存。存整卡与插画区两份，键 FJ/FM/AJ/AM，各 (N, QK, 3)。

        查询侧只算整卡签名，与两份各比一次取最小，
        因此攻击者整卡打乱或先裁插画区再打乱都能精确对上，
        查询侧不做任何裁剪。
        """
        if hasattr(self, "_qsigs"):
            return self._qsigs
        path = os.path.join(
            self.cache_dir, f"_quantile_sig_v{CACHE_VERSION}.npz"
        )
        if os.path.exists(path):
            try:
                d = np.load(path, allow_pickle=False)
                self._qsigs = {k: d[k] for k in d.files if k in
                                ("FJ", "FM", "AJ", "AM")}
                return self._qsigs
            except Exception:
                pass
        N = len(self.names)
        FJ = np.zeros((N, QK, 3), np.float32)
        FM = np.zeros_like(FJ)
        AJ = np.zeros_like(FJ)
        AM = np.zeros_like(FJ)
        for i, name in enumerate(self.names):
            try:
                img = Image.open(os.path.join(self.cache_dir, name)).convert("RGB")
                FJ[i], FM[i] = _quantile_sig(img)
                AJ[i], AM[i] = _quantile_sig(_art_region(img))
            except Exception:
                continue
        self._qsigs = {"FJ": FJ, "FM": FM, "AJ": AJ, "AM": AM}
        try:
            np.savez_compressed(path, **self._qsigs)
        except Exception:
            pass
        return self._qsigs

    def _search_quantile(self, qimg: Image.Image, topk: int = 5):
        """分位签名通道：像素多重集距离全库排序。

        距离 = J 与 M 的平均绝对差之和，越小越像。
        判决沿用马赛克通道的相对断档思路：d1 < 0.8*d2 判 hit，否则 candidate。
        不用绝对阈值：JPEG+缩放下真卡距可到 5.2，与干扰卡下限有重叠。
        本通道对未攻击的干净图同样能命中（多重集相同），
        对反色/裁剪/马赛克图距离明显变大，自然不会误判 hit。
        """
        s = self._load_quantile_sigs()
        qJ, qM = _quantile_sig(qimg)
        distJ = np.minimum(np.abs(s["FJ"] - qJ[None]).mean(axis=(1, 2)),
                          np.abs(s["AJ"] - qJ[None]).mean(axis=(1, 2)))
        distM = np.minimum(np.abs(s["FM"] - qM[None]).mean(axis=(1, 2)),
                          np.abs(s["AM"] - qM[None]).mean(axis=(1, 2)))
        dists = distJ + distM
        order = np.argsort(dists)[:topk]
        ranked = [(self.names[i], float(1.0 - dists[i] / 20.0)) for i in order]
        if not ranked:
            return {"best": ("", 0.0), "top": [], "verdict": "reject", "grid": None}
        d1 = float(dists[order[0]])
        d2 = float(dists[order[1]]) if len(order) >= 2 else float("inf")
        verdict = "hit" if d1 < d2 * 0.8 else "candidate"
        return {
            "best": (ranked[0][0], max(0.0, min(1.0, ranked[0][1]))),
            "top": [(n, max(0.0, min(1.0, v))) for n, v in ranked],
            "verdict": verdict,
            "grid": None,
            "quantile": {"d1": d1, "d2": d2, "ratio": (d1 / d2) if d2 else 1.0},
        }

    def _load_mosaic_pools(self) -> dict:
        """马赛克块池缓存（12x12 插画区色块），检索时直接读 npz。

        池文件名跟随 CACHE_VERSION，缓存主体重建时一并重建。
        """
        if hasattr(self, "_mosaic_pools"):
            return self._mosaic_pools
        path = os.path.join(
            self.cache_dir, f"_mosaic_pools_v{CACHE_VERSION}.npz"
        )
        if os.path.exists(path):
            try:
                d = np.load(path, allow_pickle=False)
                self._mosaic_pools = {k: d[k] for k in d.files}
                return self._mosaic_pools
            except Exception:
                pass
        pools = {}
        for name in self.names:
            try:
                img = Image.open(os.path.join(self.cache_dir, name)).convert("RGB")
                pools[name] = np.asarray(
                    _art_region(img).resize((12, 12), Image.BOX),
                    dtype=np.float64,
                ).reshape(-1, 3)
            except Exception:
                continue
        try:
            np.savez_compressed(path, **pools)
        except Exception:
            pass
        self._mosaic_pools = pools
        return pools

    def _search_mosaic(self, qimg: Image.Image, topk: int = 5):
        """马赛克图专用通道：双向块距离全库排序。

        马赛克 = 插画区碎块打乱重排，位置信息作废，
        只剩「颜色多重集」可用。块距离越小越像。
        分数归一：1 - dist/40，截断到 [0,1]；
        实测真卡距离 11-13，无关卡 25+，40 归一后区分度足够。
        """
        qb = _mosaic_blocks(qimg)
        pools = self._load_mosaic_pools()
        dists = []
        for name in self.names:
            pool = pools.get(name)
            if pool is None:
                dists.append((name, 1e9))
                continue
            dists.append((name, _bidir_block_dist(qb, pool)))
        dists.sort(key=lambda x: x[1])
        ranked = []
        for name, dist in dists[:topk]:
            score = max(0.0, min(1.0, 1.0 - dist / 25.0))
            ranked.append((name, score))
        best_name, best_sim = ranked[0] if ranked else ("", 0.0)
        # 马赛克通道的分距天生小（同色调卡扎堆），verdict 看断档不看绝对分：
        # 第一名比第二名断档 8% 以上才算 hit，否则第一名保底 candidate
        if len(ranked) >= 2:
            d1, d2 = dists[0][1], dists[1][1]
            verdict = "hit" if d1 < d2 * 0.92 else "candidate"
        else:
            verdict = "candidate" if best_name else "reject"
        return {
            "best": (best_name, best_sim),
            "top": ranked,
            "verdict": verdict,
            "grid": None,
        }

    def _refine_window(self, qimg: Image.Image, lib_name: str, qcache: dict | None = None):
        """对单张库卡穷举窗口，返回 (最佳 abs-corr, 网格)"""
        path = os.path.join(self.cache_dir, lib_name)
        try:
            lib = Image.open(path).convert("L")
        except Exception:
            return 0.0, None
        W, H = lib.size
        best_v, best_g = 0.0, GRIDS[0]
        # 查询图各网格归一化特征（多次复用，避免每窗重算）
        if qcache is None:
            qcache = {}
        for gg in GRIDS[:3]:
            if gg not in qcache:
                qcache[gg] = _norm(
                    np.asarray(qimg.convert("L").resize(gg, Image.BOX), dtype=np.float64)
                )
        # 插画区（0.025W..0.975W, 0..0.64H）内密集扫窗
        ax0, ax1 = int(W * 0.025), int(W * 0.975)
        ay1 = int(H * 0.64)
        aw = ax1 - ax0
        for nwin in (2, 3, 4):
            cw, chh = aw // nwin, ay1 // nwin
            if cw < 12 or chh < 12:
                continue
            sx = max(6, cw // 5)
            sy = max(6, chh // 5)
            for y0 in range(0, ay1 - chh + 1, sy):
                for x0 in range(ax0, ax1 - cw + 1, sx):
                    crop = lib.crop((x0, y0, x0 + cw, y0 + chh))
                    for gg in GRIDS[:3]:
                        bb = _norm(
                            np.asarray(crop.resize(gg, Image.BOX), dtype=np.float64)
                        )
                        aa = qcache[gg]
                        if aa.shape != bb.shape:
                            continue
                        v = abs(float((aa * bb).mean()))
                        if v > best_v:
                            best_v, best_g = v, gg
        return best_v, best_g

    def search_best_grid(self, qimg: Image.Image, topk: int = 5):
        """返回单网格最优结果（诊断用）"""
        qf = extract_query_feats(qimg)
        best = None
        for gi, g in enumerate(GRIDS):
            s = self._score_one_grid(qf[gi], self.grids[gi])
            order = np.argsort(-s)[:topk]
            ranked = [(self.names[i], float(s[i])) for i in order]
            if best is None or ranked[0][1] > best["top"][0][1]:
                best = {"grid": g, "top": ranked}
        return best


if __name__ == "__main__":
    import time

    d = os.path.join(os.path.dirname(__file__), "deck_card_cache")
    t0 = time.time()
    cs = CardSearcher(d)
    print(f"库 {len(cs.names)} 张, 加载 {time.time()-t0:.0f}s")
    if cs.names:
        src = Image.open(os.path.join(d, cs.names[0]))
        t0 = time.time()
        r = cs.search(src)
        print(f"自检: {r['verdict']} {r['best'][0][:30]} {r['best'][1]:.3f} ({time.time()-t0:.2f}s)")
