"""Board / hand image renderers for the QQ `kardsengine` flow.

Battlefield board uses KARDS-style card images from the bilikards card cache
(``data/plugin_data/bilikards/deck_card_cache/<card_id>.webp``); when a card
image is missing it falls back to a dark placeholder with the card name.
Pillow is imported lazily so the engine still works without it.

- ``render_board``: one battlefield board per engine operation -- dark
  KARDS-like board, enemy on top / friendly on bottom, unit card images with
  attack/defense, and the revealed (明牌) hand cards stacked on the right.
  Hand cards are NOT drawn here (they live in the separate hand strip).
- ``render_hand_strip``: a wide strip with every hand card as its card image.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from kards_engine.kards_engine import ENEMY_SUPPORT, FRONT, FRIENDLY_SUPPORT

LINE_NAMES = {FRIENDLY_SUPPORT: "友方支援线", FRONT: "前线", ENEMY_SUPPORT: "敌方支援线"}
TYPE_NAMES = {
    "infantry": "步兵", "tank": "坦克", "artillery": "火炮", "fighter": "战机",
    "bomber": "轰炸机", "order": "指令", "weather": "天气", "special": "特殊", "token": "衍生",
}
FONT_CANDIDATES = (
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
    r"C:\Windows\Fonts\arial.ttf",
)
CARD_CACHE_DIR = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards\deck_card_cache")

# KARDS-like palette - 军绿色背景
BOARD_BG = (70, 85, 60)  # 军绿色
BOARD_PANEL = (50, 65, 45)
BOARD_PANEL_EDGE = (90, 110, 85)
BOARD_LINE = (60, 75, 50)
TEXT_LIGHT = (222, 228, 236)
TEXT_MUTED = (180, 190, 170)
GOLD = (204, 170, 96)
RED = (188, 66, 56)
GREEN = (100, 160, 100)

__all__ = ["render_board", "render_hand_strip", "board_text", "hand_strip_cards"]


# ---------- helpers ----------

_FONT_CACHE: dict = {}  # size -> ImageFont


def _font(size: int):
    from PIL import ImageFont

    size = int(size)
    hit = _FONT_CACHE.get(size)
    if hit is not None:
        return hit
    f = None
    for p in FONT_CANDIDATES:
        try:
            f = ImageFont.truetype(p, size)
            break
        except Exception:
            continue
    if f is None:
        f = ImageFont.load_default()
    _FONT_CACHE[size] = f
    return f


def _wrap(draw, text: str, font, max_width: int) -> list[str]:
    lines: list[str] = []
    for para in str(text).split("\n"):
        cur = ""
        for ch in para:
            trial = cur + ch
            if draw.textlength(trial, font=font) <= max_width:
                cur = trial
                continue
            if cur:
                lines.append(cur)
            cur = ch
        lines.append(cur)
    return lines or [""]


def _text_block(draw, x: int, y: int, text: str, font, max_width: int, fill=TEXT_LIGHT, spacing: float = 1.35) -> int:
    line_h = int(font.size * spacing)
    for line in _wrap(draw, text, font, max_width):
        draw.text((x, y), line, font=font, fill=fill)
        y += line_h
    return y


def _is_revealed(card: Any) -> bool:
    if bool(getattr(card, "revealed", False)):
        return True
    raw = getattr(card, "raw", None)
    if isinstance(raw, dict) and (raw.get("明牌") or raw.get("revealed")):
        return True
    return False


def _unit_note(u: Any) -> str:
    parts = [f"{u.attack}/{u.defense}"]
    if u.defense < u.max_defense:
        parts.append("受伤")
    if u.suppressed:
        parts.append("被压制")
    if u.inhibited:
        parts.append("失能")
    if u.concealed:
        parts.append("隐蔽")
    if u.operation_cost == 0:
        parts.append("行动花费0")
    return " ".join(parts)


def _unit_line(u: Any) -> str:
    name = u.name or u.card_id
    abilities = " ".join(str(a) for a in (u.abilities or []))
    return (
        f" {u.id} {name} [{TYPE_NAMES.get(str(u.type), u.type)}] "
        f"{_unit_note(u)}  行动花费{u.operation_cost}"
        + (f"  词条:{abilities}" if abilities else "")
    )


_CARD_IMG_CACHE: dict = {}  # (card_id, w, h) -> (mtime, PIL Image)


def clear_render_caches():
    """清空全部渲染缓存（卡图/单位叠字/HQ 叠字）。卡图更新或代码热更后调用。"""
    _CARD_IMG_CACHE.clear()
    _UNIT_OVERLAY_CACHE.clear()
    _HQ_OVERLAY_CACHE.clear()


def _card_image(card_id: str, w: int, h: int):
    """Load a bilikards card image scaled to (w, h), or None.

    结果按 (card_id, w, h) 缓存在内存，并记录源文件 mtime：
    卡图文件更新后自动重读，避免旧图残留。
    """
    from PIL import Image

    key = (card_id, int(w), int(h))
    try:
        p = CARD_CACHE_DIR / f"{card_id}.webp"
        if not p.exists():
            return None
        mtime = p.stat().st_mtime
    except Exception:
        return None
    hit = _CARD_IMG_CACHE.get(key)
    if hit is not None and hit[0] == mtime:
        return hit[1]
    try:
        im = Image.open(p).convert("RGB").resize((int(w), int(h)), Image.LANCZOS)
    except Exception:
        return None
    # 缓存上限控制，避免长时间对局内存膨胀
    if len(_CARD_IMG_CACHE) > 600:
        _CARD_IMG_CACHE.clear()
    _CARD_IMG_CACHE[key] = (mtime, im)
    return im


def _paste_card(draw, img, x: int, y: int, card_id: str, name: str, w: int, h: int):
    """Draw a card image (or dark placeholder) at (x, y)."""
    from PIL import Image, ImageDraw

    im = _card_image(card_id, w, h)
    if im is None:
        draw.rounded_rectangle([x, y, x + w, y + h], radius=8, fill=BOARD_PANEL, outline=BOARD_PANEL_EDGE, width=2)
        name_font = _font(max(10, h // 14))
        draw.text((x + 6, y + h // 2 - name_font.size), (name or card_id)[:10], font=name_font, fill=TEXT_MUTED)
        return
    img.paste(im, (x, y))
    draw.rectangle([x, y, x + w, y + h], outline=(0, 0, 0), width=2)


_STAT_COLOR_GREEN = (120, 200, 120)
_STAT_COLOR_RED = (220, 80, 70)
_STAT_COLOR_YELLOW = (255, 200, 0)

# 单位数值叠字坐标（相对 500x702 卡面，适配任意缩放）
_UNIT_STAT_POS = {
    "attack": (130.0, 512.0),   # 攻击数字中心（块 105-155, 485-535）
    "defense": (371.0, 512.0),  # 防御数字中心（块 340-390, 485-535）
    "operation": (66.4, 55.6),  # 行动费用数字左上角
}

# 单位数值叠字缓存：(card_id, w, h, attack, defense, op, colors...) -> PIL Image
_UNIT_OVERLAY_CACHE: dict = {}


def _unit_card_image(u: Any, nation: str):
    """原卡图铺黑底 + 按坐标替换攻防/行动费用数字（着色规则见下），带缓存。

    着色规则：攻击绿 = 大于原数值，其余白（无红）；
    防御受伤（低于原数值）→ 红，大于原数值且未受伤 → 绿，等于原数值且未受伤 → 白；
    可行动/可攻击的单位行动费用 → 黄色；其余原色。
    """
    from PIL import Image, ImageDraw, ImageFont

    attack = int(getattr(u, "attack", 0) or 0)
    defense = int(getattr(u, "defense", 0) or 0)
    max_defense = int(getattr(u, "max_defense", defense) or defense)
    max_attack = int(getattr(u, "max_attack", attack) or attack)
    op = int(getattr(u, "operation_cost", 0) or 0)
    can_act = (not getattr(u, "moved", False)) and (not getattr(u, "attacked", False))
    card_id = getattr(u, "card_id", "") or getattr(u, "id", "")
    key = (card_id, attack, defense, op,
           getattr(u, "suppressed", False), getattr(u, "inhibited", False),
           can_act, nation)
    hit = _UNIT_OVERLAY_CACHE.get(key)
    if hit is not None:
        return hit
    # 1. 原卡图（不铺全卡黑罩，避免卡图变暗）
    base = _card_image(card_id, 500, 702)
    if base is None:
        return None
    canvas = base.convert("RGBA")
    draw = ImageDraw.Draw(canvas)
    # 3. 先用黑块遮住卡图原有数字，再叠新数字
    # 黑块范围 = 中心坐标 ± 字号反推（与 HQ 黑块同色 58,60,59）
    # 用户规则：
    # 攻击：绿 = 大于原数值，其余白（无红）
    # 防御：受伤( < 原数值 )红；> 原数值且未受伤绿；= 原数值且未受伤白
    atk_c = _STAT_COLOR_GREEN if attack > max_attack else (191, 197, 183)
    if defense < max_defense:
        def_c = _STAT_COLOR_RED
    elif defense > max_defense:
        def_c = _STAT_COLOR_GREEN
    else:
        def_c = (196, 201, 187)
    op_c = _STAT_COLOR_YELLOW if can_act else (181, 185, 165)
    num_font = _font(60)
    op_font = _font(26)
    ax, ay = _UNIT_STAT_POS["attack"]
    dx, dy = _UNIT_STAT_POS["defense"]
    ox, oy = _UNIT_STAT_POS["operation"]
    block = (58, 60, 59)
    # 攻击块 (105, 485)-(155, 535)，防御块 (340, 485)-(390, 535)
    draw.rectangle([105, 485, 155, 535], fill=block)
    draw.rectangle([340, 485, 390, 535], fill=block)
    # 行动费用：左上角锚点 la，字号 26 → 手动算块
    if op:
        draw.rectangle([int(ox - 4), int(oy - 8), int(ox + 34), int(oy + 34)], fill=block)
    draw.text((ax, ay), str(attack), font=num_font, fill=atk_c, anchor="mm",
              stroke_width=2, stroke_fill=atk_c)
    draw.text((dx, dy), str(defense), font=num_font, fill=def_c, anchor="mm",
              stroke_width=2, stroke_fill=def_c)
    if op:
        draw.text((ox, oy), str(op), font=op_font, fill=op_c, anchor="la")
    out = canvas.convert("RGB")
    if len(_UNIT_OVERLAY_CACHE) > 300:
        _UNIT_OVERLAY_CACHE.clear()
    _UNIT_OVERLAY_CACHE[key] = out
    return out


# 关键词到图标文件的映射
_KEYWORD_ICON_MAP = {
    "伏击": "T_set-icons-ambush-256.png",
    "ambush": "T_set-icons-ambush-256.png",
    "守护": "T_set-icons-guard-256.png",
    "guard": "T_set-icons-guard-256.png",
    "奋战": "T_set-icons-fury-256.png",
    "fury": "T_set-icons-fury-256.png",
    "重甲": "T_set-icons-heavy-armor-1-256.png",
    "heavy_armor": "T_set-icons-heavy-armor-1-256.png",
    "烟幕": "T_set-icons-smokescreen-256.png",
    "smokescreen": "T_set-icons-smokescreen-256.png",
    "隐蔽": "Covert.png",
    "covert": "Covert.png",
    "压制": "Supress.png",
    "suppressed": "Supress.png",
    "动员": "T_set-icons-mobilize-256.png",
    "mobilize": "T_set-icons-mobilize-256.png",
    "收缴": "T_set-icons-salvage-256.png",
    "salvage": "T_set-icons-salvage-256.png",
    "触发": "T_set-icons-trigger-256.png",
    "trigger": "T_set-icons-trigger-256.png",
    "被动效果": "T_set-icons-passive-effect-256.png",
    "passive_effect": "T_set-icons-passive-effect-256.png",
    "钳形攻势": "T_set-icons-pincer-256.png",
    "pincer": "T_set-icons-pincer-256.png",
    "压制": "T_set-icons-pinned-256.png",
    "pinned": "T_set-icons-pinned-256.png",
    "老兵": "T_state-icons-veteran-256.png",
    "veteran": "T_state-icons-veteran-256.png",
    "冲击": "T_shock_icons_256.png",
    "shock": "T_shock_icons_256.png",
    "被守护": "T_set-icons-guarded-256.png",
    "guarded": "T_set-icons-guarded-256.png",
    "闪击": None,
    "blitz": None,
}

def _draw_unit(draw, img, x: int, y: int, u: Any, w: int, h: int, nation: str = None, current_player: str = None, guarded: bool = False):
    """Draw one battlefield unit as a full template-rendered card image."""
    from PIL import Image as _PILImage

    im = _unit_card_image(u, nation)
    if im is not None:
        img.paste(im.resize((int(w), int(h)), _PILImage.LANCZOS), (x, y))
        draw.rectangle([x, y, x + w, y + h], outline=(0, 0, 0), width=2)
        # 在卡牌右侧绘制关键词图标
        # 图标按卡牌高度比例缩放：最多4个垂直堆叠，总高不超过卡牌高度
        # 从卡牌最右上角开始往下渲染
        abilities = getattr(u, "abilities", []) or []
        display_abilities = abilities[:4]  # 最多显示4个
        # 被守护状态：自身无守护词条但被相邻守护单位保护，追加一个被守护图标
        if guarded and "被守护" not in display_abilities:
            display_abilities = display_abilities + ["被守护"]
        icon_count = len(display_abilities)
        if icon_count == 0:
            pass  # 无图标
        else:
            # 每个图标背景块边长 = 卡牌高度 / 4，垂直堆叠后整体从右上角开始
            icon_h = h / 4.0
            icon_w = icon_h  # 正方形背景块
            total_icon_h = icon_h * icon_count
            icon_x = x + w + 5
            icon_y = y  # 从卡牌顶部开始
            # 冲击图标按回合着色：单位主人回合黄色，非其回合白色
            is_owner_turn = (getattr(u, "owner", None) is not None
                             and getattr(u, "owner", None) == current_player)
            # 绘制每个图标
            for i, ab in enumerate(display_abilities):
                ab_str = str(ab)
                icon_file = _KEYWORD_ICON_MAP.get(ab_str)
                if icon_file:
                    try:
                        icon_path = f"C:\\Users\\Administrator\\Documents\\默认项目\\data\\plugins\\bilikards\\assets\\kards_builder\\Keywords\\{icon_file}"
                        icon_im = _PILImage.open(icon_path).convert("RGBA")
                        # 图标本体缩小为背景块的一半，稍后居中贴入
                        draw_size = (max(1, int(icon_w / 2)), max(1, int(icon_h / 2)))
                        icon_im = icon_im.resize(draw_size, _PILImage.LANCZOS)
                        if ab_str in ("冲击", "shock"):
                            # 冲击图标按回合着色：主人回合黄，否则白
                            tint = (255, 200, 0) if is_owner_turn else (255, 255, 255)
                            solid = _PILImage.new("RGBA", icon_im.size, tint + (255,))
                            solid.putalpha(icon_im.getchannel("A"))
                            icon_im = solid
                        elif ab_str != "被守护":
                            # 其余词条图标统一调灰（保留轮廓，去饱和）
                            gray = icon_im.convert("LA").convert("RGBA")
                            gray.putalpha(icon_im.getchannel("A"))
                            icon_im = gray
                        iy = icon_y + i * icon_h
                        # 图标背景（大小不变）
                        bg_alpha = 120
                        draw.rounded_rectangle([icon_x, iy, icon_x + icon_w, iy + icon_h], radius=4, fill=(40, 40, 40, bg_alpha), outline=(100, 100, 100, 180), width=1)
                        # 图标本体在背景块内居中
                        ox = icon_x + (icon_w - draw_size[0]) / 2.0
                        oy = iy + (icon_h - draw_size[1]) / 2.0
                        img.paste(icon_im, (int(ox), int(oy)), icon_im)
                    except Exception:
                        pass  # 图标加载失败则跳过
        return
    # 模板不可用时退回卡图 + 状态条
    _paste_card(draw, img, x, y, getattr(u, "card_id", None) or getattr(u, "id", ""), getattr(u, "name", ""), w, h)
    num_font = _font(max(12, h // 8))
    small = _font(max(10, h // 11))
    draw.text((x + 4, y + h - int(h * 0.20)), str(getattr(u, "attack", 0)), font=num_font, fill=(255, 255, 255))
    draw.text((x + w - 4 - small.size * 2, y + h - int(h * 0.20)), str(getattr(u, "defense", 0)), font=num_font, fill=(255, 255, 255))
    flags = []
    if getattr(u, "defense", 0) < getattr(u, "max_defense", 0):
        flags.append("伤")
    if getattr(u, "suppressed", False):
        flags.append("压")
    if getattr(u, "inhibited", False):
        flags.append("失")
    if flags:
        draw.rounded_rectangle([x, y, x + w, y + 12], radius=3, fill=RED)
        draw.text((x + 2, y + 1), " ".join(flags), font=small, fill=(255, 255, 255))


_HQ_OVERLAY_CACHE: dict = {}


def _hq_card_image(card_id: str, defense: int, max_defense: int):
    """总部卡图 + 按单位防御坐标叠加 HQ 防御力数字（<20 红 / >20 绿 / =20 灰白），带缓存。"""
    from PIL import Image, ImageDraw
    key = (card_id, int(defense), int(max_defense))
    hit = _HQ_OVERLAY_CACHE.get(key)
    if hit is not None:
        return hit
    base = _card_image(card_id, 500, 702)
    if base is None:
        return None
    canvas = base.convert("RGBA")
    draw = ImageDraw.Draw(canvas)
    # 用户规则：受伤( <20 )红、超上限( >20 )绿、等于 20 灰白
    color = (_STAT_COLOR_GREEN if defense > 20
             else _STAT_COLOR_RED if defense < 20 else (196, 201, 187))
    # HQ 防御数字位置（HQ 卡图专用坐标，用户标定）
    dx, dy = 249.5, 424.0
    # 先用黑块遮住卡图原有的数字，再叠新数字
    draw.rectangle([202, 392, 297, 456], fill=(58, 60, 59))
    digits = len(str(defense))
    big_font = _font(84 if digits <= 2 else 68)
    draw.text((dx, dy), str(defense), font=big_font, fill=color, anchor="mm",
              stroke_width=2, stroke_fill=color)
    out = canvas.convert("RGB")
    if len(_HQ_OVERLAY_CACHE) > 100:
        _HQ_OVERLAY_CACHE.clear()
    _HQ_OVERLAY_CACHE[key] = out
    return out


def _draw_hq(draw, img, x: int, y: int, w: int, h: int, label: str, defense: int, max_defense: int, current: bool, nation: str = None):
    """Draw HQ with optional card image based on nation."""
    num_font = _font(max(16, h // 4))
    small = _font(max(10, h // 7))
    
    # 确定总部图片ID
    card_id = None
    if nation:
        # 国家到总部图片的映射（使用原始长方形图片）
        NATION_HQ_MAP = {
            "Britain": "Alexandria",
            "Soviet": "Moscow",
            "Germany": "Bunker",
            "USA": "Washington",
            "Japan": "IwoJima",
            "France": "Guadalcanal",
        }
        
        # 优先使用映射的总部图片
        mapped_hq = NATION_HQ_MAP.get(nation)
        if mapped_hq:
            # 尝试加载映射的总部图片
            im = _card_image(mapped_hq, w, h)
            if im is not None:
                card_id = mapped_hq
    
    # 尝试加载总部图片
    if card_id:
        im = _card_image(card_id, w, h)
        if im is not None:
            # 叠加总部防御力（HQ 专用坐标），<20 红 / >20 绿 / =20 灰白
            im = _hq_card_image(card_id, defense, max_defense)
            if im is not None:
                from PIL import Image as _PILImage
                img.paste(im.resize((int(w), int(h)), _PILImage.LANCZOS), (x, y))
                draw.rectangle([x, y, x + w, y + h], outline=(0, 0, 0), width=2)
                return
    
    # 无图片或 card_id 未指定，使用占位符
    # 绘制长方形占位符
    draw.rounded_rectangle([x, y, x + w, y + h], radius=10, fill=BOARD_PANEL, outline=GOLD if current else BOARD_PANEL_EDGE, width=3 if current else 2)


# ---------- board text ----------

def board_text(engine: Any) -> list[str]:
    """纯文本棋盘;也用于单元测试渲染内容。"""
    out: list[str] = []
    out.append(f"KARDS 引擎 战场  回合{engine.turn}  当前玩家={engine.current_player}  先手={engine.first_player}")
    unknown = sum(1 for x in getattr(engine, "unapplied", []) if x.get("error") == "unknown_effect_unapplied")
    out.append(f"未生效效果 {len(getattr(engine, 'unapplied', []))} 条 (未知效果未生效 {unknown})")
    for pid, p in engine.players.items():
        flag = "  ← 当前" if pid == engine.current_player else ""
        out.append(f"════ {pid} | {p.nation}{flag} ════")
        out.append(f"  总部 {p.hq_defense}/{p.max_hq_defense}   士气 {p.morale}   指挥点 {p.k}   槽位 {p.slots}")
        out.append(f"  卡组 {len(p.deck)} 张   手牌 {len(p.hand)} 张   弃牌 {len(p.discard)} 张")
        revealed = [c.name or c.id for c in p.hand if _is_revealed(c)]
        out.append(f"  明牌 {len(revealed)} 张" + (f" : {', '.join(revealed)}" if revealed else "（无）"))
        for line_key, line_name in LINE_NAMES.items():
            units = sorted((u for u in engine.units if u.owner == pid and u.line == line_key), key=lambda u: (u.slot, u.id))
            if not units:
                out.append(f"  {line_name}: （空）")
                continue
            out.append(f"  {line_name} ({len(units)}):")
            for u in units:
                out.append("   " + _unit_line(u))
    return out


# ---------- board image ----------

def _board_sequence(engine: Any, viewer: str) -> list[dict]:
    """全场统一编号序列（敌方与己方共用一套编号），与 engine_bridge._board_sequence 同规则。

    顺序：友方后线（友方 HQ 固定编号1 + 单位）→ 前线双方单位 → 敌方后线（含敌方 HQ）。
    同组内按 slot 升序，slot 相同按 uid。编号全程不间断。返回 [{'num','kind','uid','owner','line'}]。
    """
    enemy = next((pid for pid in engine.players if pid != viewer), None)
    seq: list[dict] = []

    def _push(pid: str, line: str | None, group: int, with_hq: bool) -> None:
        items: list[tuple[int, str, str]] = []
        if with_hq:
            items.append((int(getattr(engine.players[pid], "hq_slot", 0) or 0), "", "hq"))
        for u in engine.units:
            if getattr(u, "owner", None) != pid:
                continue
            if line is None or getattr(u, "line", None) == line:
                items.append((int(getattr(u, "slot", 0) or 0), u.id, "unit"))
        items.sort(key=lambda t: (t[0], t[1]))
        for slot, uid, kind in items:
            seq.append({"kind": kind, "uid": uid, "owner": pid, "line": line, "group": group})

    _push(viewer, FRIENDLY_SUPPORT, 0, True)
    for u in sorted((x for x in engine.units if getattr(x, "line", None) == FRONT),
                    key=lambda x: (int(getattr(x, "slot", 0) or 0), x.id)):
        seq.append({"kind": "unit", "uid": u.id, "owner": getattr(u, "owner", ""), "line": FRONT, "group": 1})
    if enemy:
        _push(enemy, FRIENDLY_SUPPORT, 2, True)
    for i, e in enumerate(seq):
        e["num"] = i + 1
    return seq


def render_board(engine: Any, output: str | Path, size: int = 760) -> Path:
    """Render a KARDS-like dark battlefield: enemy on top, friendly on bottom,
    unit card images, and revealed (明牌) hand cards on the right. No hand row."""
    from PIL import Image, ImageDraw

    # 每次出图前清叠字缓存（单位/HQ），保证代码热更或卡图更新后立即生效
    _UNIT_OVERLAY_CACHE.clear()
    _HQ_OVERLAY_CACHE.clear()
    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    # 上下各扩 100px 留白；卡片尺寸仍按 size（内容高度）算
    TOP_PAD = 100
    BOTTOM_PAD = 100
    height = max(520, int(size)) + TOP_PAD + BOTTOM_PAD
    width = int(size * 2.0)
    margin = 20
    img = Image.new("RGB", (width, height), BOARD_BG)
    draw = ImageDraw.Draw(img)

    # board frame
    draw.rectangle([0, 0, width - 1, height - 1], outline=(0, 0, 0), width=3)
    # 垂直中点（将棋盘分为左右两半）
    mid = width // 2
    # 水平分割线（双向锯齿线）：未占领时居中；被占领时移动到紧贴未占领一方
    controller = getattr(engine, "front_controller", None)
    # 双方总部上下移开 50px：敌方上移、友方下移
    HQ_SHIFT = 50
    hq_h_probe = int((height - TOP_PAD - BOTTOM_PAD - 60) / 3 * 0.9 * 1.1)
    enemy_hq_y_probe = margin + TOP_PAD - HQ_SHIFT
    friendly_hq_y_probe = height - margin - BOTTOM_PAD - hq_h_probe + HQ_SHIFT
    # 前线固定垂直居中，不随占领方移动
    mid_y = height // 2
    # 锯齿线：被占领方后线行边缘与前线卡牌之间留白的正中间
    fy_probe = mid_y - hq_h_probe // 2  # 前线行上沿（与下方 front 行 fy 一致）
    if controller == engine.current_player:
        # 友方占领：前线行在敌方半区，留白 = 敌方后线下沿 ~ 前线行上沿
        mid_y = (enemy_hq_y_probe + hq_h_probe + fy_probe) // 2
    elif controller:
        # 敌方占领：前线行在友方半区，留白 = 前线行下沿 ~ 友方后线上沿
        mid_y = (fy_probe + hq_h_probe + friendly_hq_y_probe) // 2
    # 绘制双向锯齿线，长度 945 像素
    tooth_height = 8
    tooth_width = 12
    line_length = 945
    start_x = (width - line_length) // 2
    x = start_x
    while x < start_x + line_length:
        # 上锯齿（指向敌方总部）
        draw.line([(x, mid_y), (x + tooth_width // 2, mid_y - tooth_height), (x + tooth_width, mid_y)], fill=(0, 0, 0), width=3)
        # 下锯齿（指向友方总部）
        draw.line([(x, mid_y), (x + tooth_width // 2, mid_y + tooth_height), (x + tooth_width, mid_y)], fill=(0, 0, 0), width=3)
        x += tooth_width

    # 绘制调试坐标网格（如果启用）
    if getattr(engine, "show_grid", False):
        grid_font = _font(14)  # 放大字体
        grid_color = (255, 255, 255, 100)  # 半透明白色
        for x in range(0, width, 50):
            draw.line([(x, 0), (x, height)], fill=(255, 255, 255, 50), width=1)
            draw.text((x + 5, 5), str(x), font=grid_font, fill=(255, 255, 255, 150))
        for y in range(0, height, 50):
            draw.line([(0, y), (width, y)], fill=(255, 255, 255, 50), width=1)
            draw.text((5, y + 5), str(y), font=grid_font, fill=(255, 255, 255, 150))

    head = _font(max(20, size // 34))
    label = _font(max(13, size // 48))

    # revealed (明牌) column on the far right
    reveal_w = int(size * 0.11 * 0.9)  # 卡图尺寸 0.9 倍（按内容高度算，不含上下扩边）
    reveal_h = int(reveal_w * 562 / 400)
    reveal_x = width - reveal_w - margin
    revealed_cards = [c for c in engine.players[engine.current_player].hand if _is_revealed(c)]
    draw.text((reveal_x, margin + TOP_PAD), f"明牌 {len(revealed_cards)}", font=label, fill=TEXT_MUTED)
    ry = margin + TOP_PAD + label.size + 6
    for c in revealed_cards[:10]:
        _paste_card(draw, img, reveal_x, ry, getattr(c, "card_id", None) or getattr(c, "id", ""), getattr(c, "name", ""), reveal_w, reveal_h)
        ry += reveal_h + 8
        if ry + reveal_h > height - margin - BOTTOM_PAD:
            break

    # board area (left of the reveal column)
    area_w = reveal_x - margin * 2
    unit_w = int(size * 0.135)
    unit_h = int(unit_w * 562 / 400)

    # 计算 HQ 尺寸 - 卡片高度同总部图片高度
    # 目标：敌方 HQ 上边界=20, 友方 HQ 下边界=20
    # 卡片高度 = HQ 高度 = hq_h
    # 卡片和 HQ 之间距离 = 20
    # 总高度 = height
    # 20 + hq_h + 20 + hq_h + 20 + hq_h + 20 = height
    # 3 * hq_h + 60 = height
    # hq_h = (height - 60) / 3
    hq_h = int((height - TOP_PAD - BOTTOM_PAD - 60) / 3 * 0.9 * 1.1)  # 卡图尺寸 0.9 倍 × 1.1
    hq_w = int(hq_h * 500 / 702)  # 保持原始长方形比例
    
    # 确保 HQ 在图像边界内
    if hq_w > width - margin*2:
        hq_w = width - margin*2
        hq_h = int(hq_w * 702 / 500)
    
    # 计算 HQ 垂直位置 - 对称布局
    # 敌方 HQ 距离上边界 margin + TOP_PAD - HQ_SHIFT
    enemy_hq_y = margin + TOP_PAD - HQ_SHIFT
    # 友方 HQ 距离下边界 margin + BOTTOM_PAD + HQ_SHIFT：对称布局
    friendly_hq_y = height - margin - BOTTOM_PAD - hq_h + HQ_SHIFT
    
    def draw_side(pid: str, hq_y: float, label_text: str, hq_label: str, current: bool) -> int:
        p = engine.players[pid]
        # HQ block - 使用预计算的尺寸
        
        # 计算该方区域的宽度，使 HQ 居中（棋盘可绘制区，不含右侧明牌栏）
        area_left = margin
        area_right = reveal_x - margin  # 明牌栏左侧
        
        area_width = area_right - area_left
        area_cx = area_left + area_width // 2
        # HQ 后线序列统一在下方绘制（含编号），此处不再单独画 HQ
        
        # 绘制指挥点计数器（双方各自由）
        # 敌方：上边界对齐敌方 HQ 上边界，下移 133 像素
        # 友方：下边界对齐友方 HQ 下边界，上移 133 像素
        counter_x = 100
        box_width = 100
        box_height = 100
        
        if current:  # 友方
            counter_y = friendly_hq_y + hq_h - box_height - 133  # 下边界对齐友方 HQ 下边界，上移 133
        else:  # 敌方
            counter_y = enemy_hq_y + 133  # 上边界对齐敌方 HQ 上边界，下移 133
        
        # 绘制黑色框（内层）
        box_left = counter_x
        box_top = counter_y
        box_right = counter_x + box_width
        box_bottom = counter_y + box_height
        
        # 边框颜色：默认白色，当前回合玩家橙黄色
        border_color = (255, 255, 255)  # 白色（默认）
        if current:
            border_color = (255, 200, 0)  # 橙黄色（当前回合）
        
        # 先绘制黑色填充
        draw.rectangle([box_left + 1, box_top + 1, box_right - 1, box_bottom - 1], fill=(0, 0, 0), width=2)
        
        # 再绘制边框（在顶层）
        draw.rectangle([box_left, box_top, box_right, box_bottom], outline=border_color, width=2)
        
        # 绘制文字：点数在40×80区域，槽数在20×40区域，上移到块左中位置
        # 字号
        large_font = _font(85)  # 点数字号
        small_font = _font(30)  # 槽数字号
        
        # 计算文本位置
        # 点数：块左中位置，黄色，垂直居中，上移10px，整体左移2px
        point_text = str(p.k)
        point_size = large_font.getbbox(point_text)
        point_x = box_left + 5 + 10 - 2
        point_y = box_top + (100 - point_size[3]) // 2 - 10
        
        # 槽数：点数右侧，左移5px，槽数的下边界和点数的下边界对齐，整体左移2px
        slot_text = f"{p.slots}"
        slot_size = small_font.getbbox(slot_text)
        slot_x = point_x + point_size[2] + 10 - 5 - 2
        slot_y = point_y + point_size[3] - slot_size[3]  # 下边界对齐
        
        # 添加K字母，放在槽数字上方，K的下边界和槽数字的上边界对齐，再上移7px，整体左移2px
        k_text = "K"
        k_font = _font(30)  # K的字号
        k_size = k_font.getbbox(k_text)
        k_x = slot_x - 2
        k_y = slot_y - k_size[3] - 7  # K的下边界和槽数字的上边界对齐，再上移7px
        
        # 绘制文字
        draw.text((point_x, point_y), point_text, font=large_font, fill=(255, 200, 0))
        draw.text((k_x, k_y), k_text, font=k_font, fill=(255, 200, 0))
        draw.text((slot_x, slot_y), slot_text, font=small_font, fill=(255, 255, 255))
        
        # 在K和槽数字之间添加等宽短横线，颜色同点数（橙黄色）
        # 横线位置：K的下方，槽数字的上方，宽度与槽数字相同
        line_y = k_y + k_size[3]  # K的下边界
        line_x = k_x
        line_w = slot_size[2]  # 槽数字宽度
        line_h = 2
        draw.rectangle([line_x, line_y, line_x + line_w, line_y + line_h], fill=(255, 200, 0))
        
        # 添加噪点遮挡效果（黑色噪点）
        import random
        random.seed(hash((point_x, point_y, k_x, k_y, slot_x, slot_y)))  # 固定种子使得每次相同
        
        # 在边框上添加噪点（黑色）
        for _ in range(30):  # 30个噪点
            edge = random.choice([0, 1, box_right - 1, box_left])
            py = random.randint(box_top, box_bottom)
            draw.point((edge, py), fill=(0, 0, 0))
            py = random.choice([box_top, box_bottom])
            px = random.randint(box_left, box_right)
            draw.point((px, py), fill=(0, 0, 0))
        
        # 绘制该方后线序列：HQ + 部署单位，按编号（slot+1）从左到右排布，同一水平行。
        # 单位只能部署在后线；HQ 不可攻击/移动/反击，仅作序列固定元素并显示编号。
        # HQ 编号随单位插入位置动态变化（hq_slot 参与重排）。
        # 该方所有单位（供编号序列按 id 查卡）
        owned = [u for u in engine.units if getattr(u, "owner", None) == pid]
        # 后线（支援线）单位：参与 HQ 编号序列
        back_units = sorted(
            (u for u in owned if getattr(u, "line", None) == FRIENDLY_SUPPORT),
            key=lambda u: (getattr(u, "slot", 0) or 0, getattr(u, "id", "")),
        )
        # 前线单位：单独一行小尺寸渲染，不参与后线编号
        front_units = sorted(
            (u for u in owned if getattr(u, "line", None) == FRONT),
            key=lambda u: (getattr(u, "slot", 0) or 0, getattr(u, "id", "")),
        )
        # 序列元素：("HQ", hq_slot) + 单位；编号取自全场统一序列（敌方己方共用一套）
        seq = [("HQ", int(getattr(p, "hq_slot", 0) or 0))]
        for u in back_units:
            seq.append((u.id, int(getattr(u, "slot", 0) or 0)))
        seq.sort(key=lambda item: (item[1], item[0]))
        board_seq = _board_sequence(engine, engine.current_player)
        def _board_num(uid: str, owner: str, is_hq: bool) -> int:
            for e in board_seq:
                if is_hq and e["kind"] == "hq" and e["owner"] == owner:
                    return e["num"]
                if not is_hq and e["kind"] == "unit" and e["uid"] == uid:
                    return e["num"]
            return 0
        if seq:
            # 同一水平行 y：友方=HQ 所在行（friendly_hq_y），敌方=enemy_hq_y
            row_y = int(friendly_hq_y) if current else int(enemy_hq_y)
            gap = 50
            n = len(seq)
            total_w = n * hq_w + (n - 1) * gap
            start_x = int(area_cx - total_w / 2)
            for i, item in enumerate(seq):
                x = start_x + i * (hq_w + gap)
                num = _board_num(item[0], pid, item[0] == "HQ")  # 全场统一编号
                if item[0] == "HQ":
                    _draw_hq(draw, img, x, row_y, hq_w, hq_h, hq_label, int(p.hq_defense), int(p.max_hq_defense), current, nation=p.nation)
                else:
                    u = next((uu for uu in owned if uu.id == item[0]), None)
                    if u is not None:
                        guarded = engine.is_guarded_target(u)
                        _draw_unit(draw, img, x, row_y, u, hq_w, hq_h, nation=p.nation, current_player=engine.current_player, guarded=guarded)
                # 编号标签：左下角大号黄字 + 黑色圆角底框，清晰醒目
                num_font = _font(max(24, hq_h // 6))
                num_text = str(num)
                num_size = draw.textbbox((0, 0), num_text, font=num_font)
                label_w = num_size[2] - num_size[0] + 12
                label_h = num_size[3] - num_size[1] + 8
                label_y = row_y + hq_h - label_h
                draw.rounded_rectangle(
                    (x, label_y, x + label_w, label_y + label_h),
                    radius=8, fill=(0, 0, 0), outline=(255, 230, 0), width=2,
                )
                draw.text((x + 6, label_y + 4 - 13), num_text, font=num_font, fill=(255, 230, 0))
        # 前线单位行：位于后线序列与中线锯齿线之间，小尺寸渲染。
        # 前线是双方共享的单一阵线：只在其中一侧绘制一次（由外层控制），
        # 位置紧贴未占领前线的一方——敌方压线时贴友方行上沿，友方压线时贴敌方行下沿。
        # 前线单位不参与后线编号，标签直接显示单位 id（如 u1），便于 ke 指令引用。
        if front_units:
            # 占领前线的单位尺寸与后线候选单位一致（hq_w × hq_h）
            front_h = hq_h
            front_w = hq_w
            # 前线行固定在棋盘几何中心（不受锯齿线 mid_y 影响）
            controller = getattr(engine, "front_controller", None)
            fy = height // 2 - front_h // 2
            gap = 50
            n = len(front_units)
            total_w = n * front_w + (n - 1) * gap
            fx = int(area_cx - total_w / 2)
            # 行首标签：前线 + 占领方提示
            ctrl_text = "前线"
            if controller:
                # 标签相对当前玩家（看图者）视角：current == controller 即友方占领
                ctrl_text += f"（{'友方' if controller == friendly else '敌方'}占领）"
            draw.text((area_left + 6, fy + 2), ctrl_text, font=_font(max(12, front_h // 5)), fill=GOLD if controller else TEXT_MUTED)
            # 前线单位编号：全场统一序列（与 engine_bridge._board_sequence 一致）
            def _front_num(unit) -> int:
                for e in board_seq:
                    if e["kind"] == "unit" and e["uid"] == unit.id:
                        return e["num"]
                return 0
            for u in front_units:
                guarded = engine.is_guarded_target(u)
                _draw_unit(draw, img, fx, fy, u, front_w, front_h, nation=engine.players[u.owner].nation, current_player=engine.current_player, guarded=guarded)
                # 编号 + 单位 id 标签放左下角（左上角是行动花费圆点，右下角是防御）
                uid_text = str(_front_num(u))
                uid_font = _font(max(12, front_h // 6))
                uid_size = draw.textbbox((0, 0), uid_text, font=uid_font)
                lw = uid_size[2] - uid_size[0] + 10
                lh = uid_size[3] - uid_size[1] + 6
                lx = fx
                ly = fy + front_h - lh
                draw.rounded_rectangle((lx, ly, lx + lw, ly + lh), radius=6, fill=(0, 0, 0), outline=(120, 200, 255), width=2)
                draw.text((lx + 5, ly + 3), uid_text, font=uid_font, fill=(160, 220, 255))
                fx += front_w + gap
        # 调整 y 坐标，用于单位行
        return hq_y + hq_h + 14
    
    # friendly first (bottom) so enemy can use the top; draw enemy on top
    # We draw enemy side at top, friendly side at bottom.
    players = list(engine.players.items())
    enemy = next((pid for pid, p in players if pid != engine.current_player), None)
    friendly = engine.current_player
    # top: enemy
    enemy_end = draw_side(enemy, enemy_hq_y, "", "", False) if enemy else margin + 60
    # bottom: friendly
    friendly_end = draw_side(friendly, friendly_hq_y, "", "", True)

    img.save(out, compress_level=1)
    return out


# ---------- hand strip ----------

def hand_strip_cards(engine: Any, player_id: str | None = None) -> list[dict[str, Any]]:
    pid = player_id or engine.current_player
    p = engine.players[pid]
    cards: list[dict[str, Any]] = []
    for i, c in enumerate(p.hand):
        revealed = _is_revealed(c)
        cards.append({
            "index": i,
            "card_id": c.id,
            "name": c.name or c.id,
            "type": TYPE_NAMES.get(str(c.type), c.type),
            "nation": c.nation,
            "cost": int(getattr(c, "cost", 0) or 0),
            "attack": int(getattr(c, "attack", 0) or 0),
            "defense": int(getattr(c, "defense", 0) or 0),
            "abilities": [str(a) for a in (c.abilities or [])],
            "is_unit": bool(getattr(c, "is_unit", False)),
            "revealed": revealed,
        })
    return cards


def render_hand_strip(engine: Any, output: str | Path, player_id: str | None = None, height: int = 760) -> Path:
    """Render a wide strip with every hand card as its card image."""
    from PIL import Image, ImageDraw

    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    pid = player_id or engine.current_player
    p = engine.players[pid]
    cards = hand_strip_cards(engine, pid)
    height = max(420, int(height))
    card_h = int(height * 0.70 * 0.9)  # 卡图尺寸 0.9 倍
    card_w = int(card_h * 400 / 562)
    gap = 18
    margin = 26
    width = max(1200, margin * 2 + len(cards) * (card_w + gap))
    img = Image.new("RGB", (width, height), BOARD_BG)
    draw = ImageDraw.Draw(img)
    head = _font(max(20, height // 26))
    small = _font(max(13, height // 48))
    draw.text((margin, 12), f"KARDS ENGINE 手牌 {pid} | {len(cards)} 张 | 卡组 {len(p.deck)} 张 | 总部 {p.hq_defense}" + (f"/{p.max_hq_defense}" if 0 < p.max_hq_defense < 99 else ""),
              font=head, fill=TEXT_LIGHT)
    top = 12 + head.size + 8
    for i, c in enumerate(cards):
        x = margin + i * (card_w + gap)
        # 当前玩家手牌 = 明牌视角，始终显示卡图；缺卡图时 _paste_card 画占位
        _paste_card(draw, img, x, top, c["card_id"], c["name"], card_w, card_h)
        draw.text((x, top + card_h + 6), f"{c['index']}. {c['name']}  {c['cost']}费", font=small, fill=TEXT_LIGHT)
        if c["is_unit"]:
            draw.text((x, top + card_h + small.size + 4), f"攻{c['attack']} 防{c['defense']}", font=small, fill=TEXT_MUTED)
    draw.rectangle([0, 0, width - 1, height - 1], outline=(0, 0, 0), width=3)
    img.save(out, compress_level=1)
    return out

def render_forecast_options(engine: Any, output: str | Path, options: list[Any], title: str, height: int = 560) -> Path:
    """预报选牌图：横排若干张卡图，标题注明步骤。

    options: Card 列表（三方向用 weather 占位卡图 blue_sky/mist/gale；
    三张天气牌用真实 weather_<direction>_<K> 图或占位）。
    """
    from PIL import Image, ImageDraw

    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    height = max(420, int(height))
    card_h = int(height * 0.62)
    card_w = int(card_h * 400 / 562)
    gap = 24
    margin = 30
    n = max(1, len(options))
    width = max(1000, margin * 2 + n * (card_w + gap))
    img = Image.new("RGB", (width, height), BOARD_BG)
    draw = ImageDraw.Draw(img)
    head = _font(max(20, height // 24))
    small = _font(max(14, height // 34))
    draw.text((margin, 12), title, font=head, fill=GOLD)
    top = 12 + head.size + 10
    for i, c in enumerate(options):
        x = margin + i * (card_w + gap)
        cid = str(getattr(c, "id", "") or "")
        name = str(getattr(c, "name", "") or cid)
        # 天气卡图：按方向取 blue_sky/mist/gale.webp
        img_dir = {"blue_sky": "blue_sky", "mist": "mist", "gale": "gale"}
        direction = str(getattr(c, "weather_direction", "") or "")
        im = None
        if direction in img_dir:
            im = _card_image(img_dir[direction], card_w, card_h)
        if im is None:
            im = _card_image(cid, card_w, card_h)
        if im is not None:
            img.paste(im, (x, top))
            draw.rectangle([x, top, x + card_w, top + card_h], outline=(0, 0, 0), width=2)
        else:
            draw.rounded_rectangle([x, top, x + card_w, top + card_h], radius=8, fill=BOARD_PANEL, outline=BOARD_PANEL_EDGE, width=2)
            nf = _font(max(12, card_h // 12))
            draw.text((x + 8, top + card_h // 2 - nf.size), name[:8], font=nf, fill=TEXT_MUTED)
        cost = int(getattr(c, "cost", 0) or 0)
        draw.text((x + 4, top + card_h + 6), f"{i + 1}. {name}  {cost}K", font=small, fill=TEXT_LIGHT)
    draw.rectangle([0, 0, width - 1, height - 1], outline=(0, 0, 0), width=3)
    img.save(out)
    return out
