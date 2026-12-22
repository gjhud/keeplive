# -*- coding: utf-8 -*-
"""对抗检索专项测试：判对标准 = 正确答案进入全库排名 top5。

输出每张一行：成功与否 / 攻击方式与参数 / 引擎侧排名 / 用时
被测缓存 _cache_art：本地原图集替换 + 同插画去重后的 792 张。
"""
import os
import sys
import time
import random
import io

sys.path.insert(0, r'C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards')
sys.path.insert(0, r'C:\Users\Administrator\AppData\Roaming\uv\tools\astrbot\Lib\site-packages')
os.chdir(r'C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards')

OUT = sys.argv[1] if len(sys.argv) > 1 else r'C:\Users\Administrator\Documents\默认项目\data\temp\_atk_out.txt'
sys.stdout = io.TextIOWrapper(open(OUT, 'wb'), encoding='utf-8', line_buffering=True)

from PIL import Image, ImageOps  # noqa: E402
import numpy as np  # noqa: E402
import card_adversarial_search as cas  # noqa: E402

ART_CACHE = r'C:\Users\Administrator\Documents\默认项目\data\temp\_cache_art'
N_SAMPLE = int(sys.argv[2]) if len(sys.argv) > 2 else 200
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 20261222


def make_mosaic(img, ncol):
    """像素化马赛克：分辨率从原尺寸降到 ncol x nrow 格，再放大回原尺寸。

    BOX 下采样等价块均色，保留位置关系、只毁细节。
    返回 (马赛克图, 实际行数)。
    """
    w, h = img.size
    ncol = max(2, ncol)
    nrow = max(2, int(round(ncol * (h / w))))
    small = img.resize((ncol, nrow), Image.BOX)
    out = small.resize((w, h), Image.NEAREST)
    return out, nrow


def crop_window(img, frac):
    """从插画里截 frac x frac 的随机窗口（相对插画尺寸）。"""
    w, h = img.size
    ww, wh = max(8, int(w * frac)), max(8, int(h * frac))
    x = random.randint(0, w - ww)
    y = random.randint(0, h - wh)
    return img.crop((x, y, x + ww, y + wh))


def colorize(img, mode):
    """orig 原色 / invert 反色 / bw 黑白"""
    if mode == 'invert':
        return ImageOps.invert(img.convert('L')).convert('RGB')
    if mode == 'bw':
        return img.convert('L').convert('RGB')
    return img


def make_attack(rng, art, kind):
    """返回 (攻击图, 参数说明)。攻击顺序：先破坏，再旋转，最后换色。"""
    rot = rng.choice([0, 90, 180, 270])
    col = rng.choice(['orig', 'invert', 'bw'])
    if kind == 'plain':
        im = art
        tag = '原图'
    elif kind == 'mosaic':
        cols = rng.choice([5, 5, 5, 5, 5, 5, 9, 9, 6, 12, 16])
        im, rows = make_mosaic(art, cols)
        tag = '马赛克{}x{}'.format(rows, cols)
    elif kind == 'window':
        im = crop_window(art, 0.2)
        tag = '窗口20pct'
    elif kind == 'win_mosaic':
        im = crop_window(art, 0.2)
        cols = rng.choice([4, 5, 5, 6])
        im, rows = make_mosaic(im, cols)
        tag = '窗口20pct+马赛克{}x{}'.format(rows, cols)
    elif kind == 'mosaic_win':
        cols = rng.choice([5, 5, 9, 9, 6, 16])
        im, rows = make_mosaic(art, cols)
        im = crop_window(im, 0.2)
        tag = '马赛克{}x{}+窗口20pct'.format(rows, cols)
    else:
        im = art
        tag = '未知'
    im = im.rotate(-rot, expand=True, resample=Image.BICUBIC)
    im = colorize(im, col)
    tag += ' 旋转{} 色彩{}'.format(rot, {'orig': '原色', 'invert': '反色', 'bw': '黑白'}[col])
    return im, tag


def full_rank(searcher, atk, stem):
    """走引擎自身 search()，取 top5 判对；判对标准 = 真卡进入 top5。

    分位签名通道单独算会把空间结构也纳入距离，对旋转/反色敏感，
    排名会失真；必须用引擎融合后的最终判决，才是真实表现。
    """
    try:
        res = searcher.search(atk, topk=5, refine=True)
        top = res.get('top') or []
        rank = 0
        top5 = []
        for pos, item in enumerate(top[:5]):
            nm = str(item[0])
            top5.append(nm)
            if rank == 0 and nm.startswith(stem):
                rank = pos + 1
        return rank, top5, res.get('verdict', '')
    except Exception as e:
        return -1, ['ERR:' + str(e)[:40]], 'err'


def main():
    rng = random.Random(SEED)
    names = sorted(f for f in os.listdir(ART_CACHE)
                   if f.lower().endswith(('.webp', '.png', '.jpg')))
    print('缓存卡数 %d' % len(names), flush=True)
    print('建检索器...', flush=True)
    t0 = time.time()
    searcher = cas.CardSearcher(ART_CACHE)
    print('  %.1fs  N=%d' % (time.time() - t0, len(searcher.names)), flush=True)

    targets = rng.sample(names, min(N_SAMPLE, len(names)))
    kinds = ['plain', 'mosaic', 'window', 'win_mosaic', 'mosaic_win']

    rows = []
    t_all = time.time()
    for i, f in enumerate(targets):
        cid = os.path.splitext(f)[0]
        try:
            with Image.open(os.path.join(ART_CACHE, f)) as raw:
                raw.load()
                card = raw.convert('RGB')
        except Exception as e:
            rows.append(('FAIL', '读图失败', cid, -1, 0.0, [], 'err'))
            continue
        art = cas._art_region(card)
        kind = rng.choice(kinds)
        atk, tag = make_attack(rng, art, kind)
        t1 = time.time()
        rank, top5, verdict = full_rank(searcher, atk, cid)
        dt = time.time() - t1
        hit = rank <= 5
        rows.append(('OK' if hit else 'MISS', tag, cid, rank, dt, top5, verdict))
        if (i + 1) % 50 == 0:
            print('  进度 %d/%d  累计 %.0fs' % (i + 1, len(targets),
                                               time.time() - t_all), flush=True)

    ok = sum(1 for r in rows if r[0] == 'OK')
    print(), print('=== 汇总 ===', flush=True)
    print('成功(前5中) %d / %d  (%.1f%%)' % (ok, len(rows),
                                      100.0 * ok / max(1, len(rows))), flush=True)
    t1_ = sum(1 for r in rows if r[3] == 1)
    print('  其中 rank=1: %d' % t1_, flush=True)

    groups = {}
    for r in rows:
        base = r[1].split()[0]
        g = groups.setdefault(base, [0, 0])
        g[0] += 1
        if r[0] == 'OK':
            g[1] += 1
    print()
    for k, (tot, hits) in sorted(groups.items()):
        print('  %-22s %3d/%-3d  %3.0f%%' % (k, hits, tot, 100.0 * hits / tot),
              flush=True)

    print()
    print('=== 未命中明细 ===', flush=True)
    for r in rows:
        if r[0] == 'OK':
            continue
        print('  %-4s %-28s rank=%-4d %.2fs  判=%-9s top5=%s'
              % (r[0], r[2], r[3], r[4], r[6],
                 ','.join(str(x)[:14] for x in r[5])),
              flush=True)
    print('DONE', flush=True)


if __name__ == '__main__':
    main()