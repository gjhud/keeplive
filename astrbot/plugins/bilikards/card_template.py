"""Template-based KARDS-style card renderer.

Uses the bundled fan-project card templates and fonts so DIY cards look like
real KARDS cards instead of a purely procedural drawing.  Assets are opened
one at a time and released immediately after compositing, keeping memory use
to a few megabytes per render.  No background service or model is involved.

Asset source: KARDS-Card-Builder (Babaika328), an unofficial fan project made
under 1939 Games' Community Content Policy.  Use is personal/non-commercial.
"""

from __future__ import annotations

import io
import math
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

ASSET_DIR = Path(__file__).resolve().parent / "assets" / "kards_builder"
TEMPLATE_DIR = ASSET_DIR / "Templates"
FONT_DIR = ASSET_DIR / "Fonts"
CJK_FONT = Path(__file__).resolve().parent / "fonts" / "kards_card_font.ttf"
SET_DIR = ASSET_DIR / "Sets"

CANVAS = (650, 650)
CARD_BOX = (113, 28, 535, 621)
OUT_SIZE = (500, 702)
ART_BOX = (120, 30, 411, 460)
HEADER_BOX = (195, 39, 332, 66)
# Offsets are expressed in final 500x702 output pixels; convert to template px.
OUT_PER_TEMPLATE_X = OUT_SIZE[0] / (CARD_BOX[2] - CARD_BOX[0])
OUT_PER_TEMPLATE_Y = OUT_SIZE[1] / (CARD_BOX[3] - CARD_BOX[1])
# Order-card body text keeps the original 10 output px side margin.
TEXT_EDGE_MARGIN_PX = 10
# Effect-text width cap in template pixels.  Was 405.12 at a 10px side margin;
# lowered to 400, then 390 on request.  _wrap_lines re-wraps automatically.
BODY_MAX_WIDTH = 390.0

FACTION_FILE = {
    "Germany": "germany", "Britain": "britain", "Japan": "japan",
    "Soviet": "ussr", "USA": "usa", "France": "france",
    "Italy": "italy", "Poland": "poland", "Finland": "finland",
    "Anzac": "anzac", "Neutral": "neutral",
}
UNIT_FILE = {
    "infantry": "infantry", "tank": "tank", "artillery": "artillery",
    "fighter": "fighter", "bomber": "bomber",
}
AIR_TYPES = {"fighter", "bomber"}
# Defensive normalisation: an unrecognised type used to fall through to the
# countermeasure template, which looked like "炮兵 became 反制".
CARD_TYPE_ALIASES = {
    "炮兵": "artillery", "炮": "artillery", "火炮": "artillery",
    "步兵": "infantry", "坦克": "tank", "战斗机": "fighter",
    "轰炸机": "bomber", "指令": "order", "反制": "countermeasure",
}
RARITY_FILE = {
    "Standard": "standard", "Limited": "limited",
    "Special": "special_1", "Elite": "elite_1", "Token": "standard",
}
# Right-bottom set symbols.  Names mirror KardsGen/Material/Set and the
# Chinese labels in its TextData.SetText table.
SET_ALIASES = {
    "base": "Base", "基础": "Base",
    "allegiance": "Allegiance", "忠诚": "Allegiance", "结盟": "Allegiance",
    "theaters": "Theaters", "theater": "Theaters", "战区": "Theaters",
    "breakthrough": "Breakthrough", "突破": "Breakthrough",
    "legions": "Legions", "军团": "Legions",
    "world": "World", "世纪大战": "World", "世界": "World",
    "brothers": "Brothers", "brother": "Brothers", "战友": "Brothers", "兄弟": "Brothers",
    "winter": "Winter", "冬季战争": "Winter", "冬季": "Winter",
    "covert": "Covert", "秘密行动": "Covert", "隐蔽": "Covert",
    "blood": "Blood", "血与铁": "Blood", "鲜血": "Blood",
    "naval": "Naval", "海战": "Naval", "海军": "Naval",
    "homefront": "Homefront", "国土阵线": "Homefront", "本土": "Homefront",
    "oceania": "Oceania", "澳新风暴": "Oceania", "大洋洲": "Oceania",
    "fanmade": "FanMade", "同人创作": "FanMade", "同人": "FanMade",
    "calltoarms": "CallToArms", "call to arms": "CallToArms", "call_to_arms": "CallToArms",
    "战火号召": "CallToArms", "战火": "CallToArms",
}


def _set_icon_path(value):
    """Resolve a `版本` field to a bundled set-symbol PNG, if any."""
    text = str(value or "").strip()
    if not text:
        return None
    name = SET_ALIASES.get(text) or SET_ALIASES.get(text.lower())
    if not name:
        return None
    path = SET_DIR / f"{name}.png"
    return path if path.is_file() else None


def _draw_set_icon(card: Image.Image, value=None) -> None:
    """Draw the small expansion symbol at the card's bottom-right corner."""
    path = _set_icon_path(value)
    if path is None:
        return
    with _open(path) as icon:
        card.alpha_composite(icon, dest=(488 - icon.width, 692 - icon.height))


def _draw_keyword_icon_with_background(draw, x, y, icon_path, size=24):
    """Draw a keyword icon with a light black background."""
    if icon_path is None or not icon_path.is_file():
        return
    
    image = getattr(draw, "_image", None)
    if image is None:
        return
    
    # 创建背景 (浅黑色，半透明)
    bg_size = size + 4
    bg = Image.new("RGBA", (bg_size, bg_size), (20, 20, 20, 180))
    
    # 加载并缩放图标
    with _open(icon_path) as icon:
        icon = icon.resize((size, size), Image.Resampling.LANCZOS)
        # 合成到背景上
        bg.alpha_composite(icon, (2, 2))
    
    # 绘制到画布
    image.alpha_composite(bg, (int(round(x)), int(round(y))))


def _draw_keyword_icons(draw, x_start, y, keywords_str, icon_size=24):
    """Draw keyword icons next to keyword text."""
    if not keywords_str:
        return
    
    # 分割关键词
    keywords = [k.strip() for k in keywords_str.split("，") if k.strip()]
    
    # 计算总宽度
    text_width = 0
    for kw in keywords:
        text_width += draw.textlength(kw, font=_font(BODY_MAX_SIZE)) + 4  # 间距
    
    # 计算起始 x 位置
    start_x = x_start - text_width / 2
    
    # 绘制每个关键词及其图标
    current_x = start_x
    for kw in keywords:
        # 绘制关键词文字
        draw.text((current_x, y), kw, font=_font(BODY_MAX_SIZE), fill=BODY_COLOR, anchor="lm")
        current_x += draw.textlength(kw, font=_font(BODY_MAX_SIZE)) + 4
        
        # 查找对应图标
        icon_file = KEYWORD_ICON_MAP.get(kw)
        if icon_file:
            icon_path = KEYWORDS_DIR / icon_file
            _draw_keyword_icon_with_background(draw, current_x, y - icon_size, icon_path, icon_size)
            current_x += icon_size + 2  # 图标宽度 + 间距


NAME_COLOR = {
    "Finland": (53, 55, 61),
}
DEFAULT_NAME_COLOR = (186, 192, 170)
BODY_COLOR = (82, 85, 89)
COST_COLOR = (181, 185, 165)
STAT_COLOR = (191, 197, 183)
# Optical bold for order names: a 1px same-colour outline composited at ~1/3
# opacity.  Full opacity was too heavy, no outline was too thin.
NAME_SOFT_BOLD_ALPHA = 85
# Extra upward nudge requested after the first 10px lift, in output pixels.
# 7 -> 5 moved everything down 2px; 5 -> -2 moves everything down another 7px.
EXTRA_LIFT_PX = -2


def available() -> bool:
    """Return True when the bundled template assets are present."""
    return (TEMPLATE_DIR / "Units" / "tank.png").is_file()


def _open(path: Path) -> Image.Image:
    with Image.open(path) as image:
        return image.convert("RGBA")


_FONT_CACHE: dict[tuple[int, bool, bool, bool], ImageFont.FreeTypeFont] = {}
_FONT_CACHE_LIMIT = 128


def _font(size: int, cjk: bool = False, bold: bool = False,
          latin_book: bool = True) -> ImageFont.FreeTypeFont:
    """Load a font with a bounded cache.

    Loading the CJK font per glyph would allocate hundreds of megabytes, so
    font objects are reused.  The cache is capped and cleared wholesale to
    keep long-running bot processes predictable.
    """
    key = (size, cjk, bold, latin_book)
    font = _FONT_CACHE.get(key)
    if font is not None:
        return font
    if cjk:
        path = CJK_FONT
    elif bold:
        path = FONT_DIR / "Roboto Black.ttf"
    elif latin_book:
        # Book weight is visibly lighter than Medium for digits and Latin.
        path = FONT_DIR / "Franklin Gothic Book Regular.ttf"
    else:
        path = FONT_DIR / "Franklin Gothic Medium Cond Regular.ttf"
    try:
        font = ImageFont.truetype(str(path), size)
    except OSError:
        font = ImageFont.load_default()
    if len(_FONT_CACHE) >= _FONT_CACHE_LIMIT:
        _FONT_CACHE.clear()
    _FONT_CACHE[key] = font
    return font


def _text_items(text: str, size: int, bold: bool, latin_factor: float = 1.0,
                latin_book: bool = False, latin_width_scale: float = 1.0,
                latin_bold: bool | None = None):
    items = []
    book = latin_book or latin_factor != 1.0 or latin_width_scale != 1.0
    # Latin/digit glyphs get their own bold switch (e.g. card names keep
    # digits in the regular face while staying visually bold overall).
    if latin_bold is None:
        latin_bold = bold
    for ch in str(text):
        cjk = ord(ch) > 0x2E80
        # The bundled Latin fonts have a much smaller cap height than the CJK
        # font at the same numeric size, so legacy keyword text can scale them
        # up.  Order-body text now keeps the SAME size as Chinese and only
        # squeezes glyph width, never height.
        glyph_size = size if cjk or latin_factor == 1.0 else max(
            1, int(round(size * latin_factor))
        )
        items.append((ch, _font(glyph_size, cjk=cjk, bold=bold and latin_bold,
                                latin_book=book or not (bold and latin_bold))))
    return items


def _char_width(draw, ch: str, font, latin_width_scale: float = 1.0) -> float:
    width = draw.textlength(ch, font=font)
    return width * latin_width_scale if ord(ch) <= 0x2E80 else width


def _text_width(draw, items, latin_width_scale: float = 1.0) -> float:
    return sum(_char_width(draw, ch, font, latin_width_scale)
               for ch, font in items)


def _draw_latin_run(draw, x: float, y: float, run, fill,
                    width_scale: float, stroke_width: float = 0) -> float:
    """Draw a run of Latin/digit glyphs squeezed horizontally only.

    Every glyph is rasterised at its original size, then the whole run is
    resized on the X axis before compositing.  Glyph height and baseline are
    therefore identical to the Chinese text beside it.  ``stroke_width``
    adds a same-colour outline; fractional values (e.g. 0.2) are supported
    by alpha-blending the extra 1px ring.
    """
    if not run:
        return x
    stroke = max(0.0, float(stroke_width))
    whole = int(stroke)
    frac = stroke - whole
    if width_scale == 1.0:
        for ch, font in run:
            draw.text((x, y), ch, font=font, fill=fill,
                      stroke_width=whole, stroke_fill=fill)
            x += draw.textlength(ch, font=font)
        return x
    image = getattr(draw, "_image", None)
    if image is None:
        for ch, font in run:
            draw.text((x, y), ch, font=font, fill=fill,
                      stroke_width=whole, stroke_fill=fill)
            x += draw.textlength(ch, font=font) * width_scale
        return x
    widths = [draw.textlength(ch, font=font) for ch, font in run]
    total = sum(widths)
    pad = 2 + whole
    ink_height = max(1, int(math.ceil(max(
        font.getbbox(ch)[3] for ch, font in run))))
    tile = Image.new(
        "RGBA",
        (max(1, int(math.ceil(total))) + 2 * pad, ink_height + 2 * pad),
        (0, 0, 0, 0),
    )
    tile_draw = ImageDraw.Draw(tile)
    px = float(pad)
    for (ch, font), char_width in zip(run, widths):
        tile_draw.text((px, pad), ch, font=font, fill=fill,
                       stroke_width=whole, stroke_fill=fill)
        px += char_width
    if frac > 0:
        ring = Image.new("RGBA", tile.size, (0, 0, 0, 0))
        ring_draw = ImageDraw.Draw(ring)
        px = float(pad)
        for (ch, font), char_width in zip(run, widths):
            ring_draw.text((px, pad), ch, font=font, fill=fill,
                           stroke_width=whole + 1, stroke_fill=fill)
            px += char_width
        base_alpha = tile.getchannel("A")
        extra = ImageChops.subtract(ring.getchannel("A"), base_alpha)
        extra = extra.point(lambda v: int(round(v * frac)))
        ring.putalpha(ImageChops.add(base_alpha, extra))
        tile.close()
        tile = ring
    scaled_width = max(1, int(round(tile.width * width_scale)))
    tile = tile.resize((scaled_width, tile.height), Image.Resampling.LANCZOS)
    image.paste(tile, (int(round(x - pad * width_scale)),
                       int(round(y - pad))), tile)
    tile.close()
    return x + total * width_scale


def _draw_centered(draw, xy, text, size, fill, max_width, bold=False,
                   soft_bold_alpha=0, latin_factor=1.0, latin_book=False,
                   latin_bold=None, stroke_width=0, digit_half=False,
                   digit_stroke=0):
    """Draw mixed Chinese/Latin text centred at ``xy`` (vertical middle).

    ``soft_bold_alpha`` composites a faint same-colour outline on a separate
    layer before drawing the solid glyphs, giving Chinese names a little more
    weight without the heavy look of a full opaque stroke.
    ``latin_bold`` decouples digit/Latin boldness from CJK boldness.
    ``stroke_width`` draws a same-colour outline of that pixel width on CJK
    glyphs only (digits stay clean).
    ``digit_half`` renders each digit squeezed to half the font size wide.
    """
    items = _text_items(text, size, bold, latin_factor, latin_book,
                        latin_bold=latin_bold)
    usable_width = max_width - (2 if (soft_bold_alpha or stroke_width) else 0)

    def _advance(ch, font):
        w = draw.textlength(ch, font=font)
        if digit_half and ch.isdigit():
            w = size * 0.5
        return w

    width = sum(_advance(ch, font) for ch, font in items)
    while width > usable_width and size > 8:
        size -= 1
        items = _text_items(text, size, bold, latin_factor, latin_book,
                            latin_bold=latin_bold)
        width = sum(_advance(ch, font) for ch, font in items)
    cx, cy = xy
    x = cx - width / 2
    # Single pass: stroke and fill are drawn together per glyph, so the
    # advance used by the stroke pass and the fill pass can never drift
    # apart (which used to leave "ghost" outlines behind digits).
    for ch, font in items:
        cjk = ord(ch) > 0x2E80
        sw = stroke_width if cjk else 0
        if soft_bold_alpha and not stroke_width:
            sw = 1 if cjk else 0
        if digit_half and ch.isdigit():
            _draw_digit_half(draw, x, xy[1], ch, font, fill, size,
                             stroke_width=digit_stroke)
            x += size * 0.5
        else:
            draw.text((x, cy), ch, font=font, fill=fill, anchor="lm",
                      stroke_width=sw, stroke_fill=fill)
            x += draw.textlength(ch, font=font)
    if soft_bold_alpha and not stroke_width:
        pass  # handled above per glyph via stroke_width=1 double draw


def _draw_digit_half(draw, x, y, ch, font, fill, size, stroke_width=0):
    """Render one digit squeezed horizontally to ``size * 0.5`` wide.

    The glyph is rasterised at full size onto a transparent tile (with an
    optional same-colour outline), then the tile is resized on the X axis
    only, keeping height and baseline intact.
    """
    image = getattr(draw, "_image", None) or getattr(draw, "im", None)
    if image is None:
        draw.text((x, y), ch, font=font, fill=fill, anchor="lm",
                  stroke_width=stroke_width, stroke_fill=fill)
        return
    advance = draw.textlength(ch, font=font)
    whole = max(0, int(stroke_width))
    pad = 4 + whole
    bbox = font.getbbox(ch)
    ink_h = max(1, bbox[3] - bbox[1])
    tile_w = max(1, int(round(advance)) + 2 * pad)
    tile = Image.new("RGBA", (tile_w, ink_h + 2 * pad), (0, 0, 0, 0))
    tile_draw = ImageDraw.Draw(tile)
    tile_draw.text((pad, pad - bbox[1]), ch, font=font, fill=fill,
                   stroke_width=whole, stroke_fill=fill)
    target_w = max(1, int(round(size * 0.5)))
    tile = tile.resize((target_w, tile.height), Image.Resampling.LANCZOS)
    # Anchor: middle of the digit's full advance maps to (x, y) centre.
    paste_x = x + (size * 0.5 - target_w) / 2
    paste_y = y - tile.height / 2
    image.alpha_composite(tile, (int(round(paste_x)), int(round(paste_y))))
    tile.close()
    tile.close()


def _items_ink_width(draw, items, latin_width_scale=1.0,
                     latin_stroke=0, keyword_stroke=0):
    """Real painted width of ``items``, not their font advance.

    Latin glyphs are squeezed into a tile by ``_draw_latin_run``, so summing
    advances overestimates the visible width (e.g. 飞虎队 line 1 is 390.4px
    advance but only 389px of ink).  Rendering the candidate line gives the
    number the eye actually sees, which is what the width cap should enforce.
    """
    image = getattr(draw, "_image", None)
    if image is None:
        return _text_width(draw, items, latin_width_scale)
    advance = _text_width(draw, items, latin_width_scale)
    width = max(1, int(math.ceil(advance)) + 12)
    height = max(12, int(math.ceil(max((font.size for _, font in items),
                                       default=12))) + 12)
    probe = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    pd = ImageDraw.Draw(probe)
    bold_layer = None
    if keyword_stroke:
        bold_layer = Image.new("RGBA", probe.size, (0, 0, 0, 0))
        bold_draw = ImageDraw.Draw(bold_layer)
    flags = (_keyword_bold_flags("".join(ch for ch, _ in items))
             if keyword_stroke else None)
    x, y, run, index = 4.0, 4.0, [], 0
    for ch, font in items:
        char_index = index
        index += 1
        if ord(ch) <= 0x2E80:
            run.append((ch, font))
            continue
        if run:
            x = _draw_latin_run(pd, x, y, run, BODY_COLOR,
                                latin_width_scale, latin_stroke)
            run = []
        bold = bool(flags and char_index < len(flags) and flags[char_index])
        pd.text((x, y), ch, font=font, fill=BODY_COLOR)
        if bold and bold_layer is not None:
            bold_draw.text((x, y), ch, font=font, fill=BODY_COLOR,
                           stroke_width=1, stroke_fill=BODY_COLOR)
        x += _char_width(pd, ch, font, latin_width_scale)
    if run:
        _draw_latin_run(pd, x, y, run, BODY_COLOR,
                        latin_width_scale, latin_stroke)
    if bold_layer is not None:
        alpha = bold_layer.getchannel("A")
        scaled = alpha.point(lambda v: int(round(v * keyword_stroke)))
        alpha.close()
        bold_layer.putalpha(scaled)
        scaled.close()
        probe.alpha_composite(bold_layer)
        bold_layer.close()
    bbox = probe.getchannel("A").getbbox()
    probe.close()
    return float(bbox[2] - bbox[0]) if bbox else 0.0


def _wrap_lines(draw, text, size, max_width, latin_factor=1.0,
                latin_book=False, latin_width_scale=1.0,
                ink_measure=False, latin_stroke=0, keyword_stroke=0):
    items = _text_items(text, size, False, latin_factor, latin_book,
                        latin_width_scale)
    lines, current, width = [], [], 0.0
    for ch, font in items:
        char_width = _char_width(draw, ch, font, latin_width_scale)
        if current and width + char_width > max_width:
            # An advance overshoot does not always mean visible overflow; only
            # render the candidate when the cheap advance check says it might.
            exceeds = True
            if ink_measure:
                candidate = current + [(ch, font)]
                exceeds = _items_ink_width(
                    draw, candidate, latin_width_scale,
                    latin_stroke, keyword_stroke) > max_width
            if exceeds:
                # Drop spaces inserted by _space_digits at the line boundary so
                # a wrap never leaves a dangling space at the end of one line
                # or a stray leading space at the start of the next.
                while current and current[-1][0] == " ":
                    _, prev_font = current.pop()
                    width -= _char_width(draw, " ", prev_font, latin_width_scale)
                if current:
                    lines.append(current)
                current, width = [], 0.0
        if not current and ch == " ":
            continue
        current.append((ch, font))
        width += char_width
    if current:
        lines.append(current)
    return lines


BODY_MIN_SIZE = 11
BODY_MAX_SIZE = 30
# Order-card body cap, restored to 27 on request.
# Unit cards keep the old cap of 30.
ORDER_BODY_MAX_SIZE = 27
# Legacy order-keyword size factor (keywords only).  Body text uses factor 1.0
# so Latin and Chinese have exactly the same font size and ink height.
LATIN_BODY_FACTOR = 0.575
# Body Latin is squeezed on the X axis only, never on height.  The squeeze is
# applied when rasterising runs, so advance and ink use the same factor.
# 0.8 widens Latin further; at body size 27 飞虎队 wraps at "动" / "个。"
# with L1 and L2 almost equal in width.
LATIN_BODY_WIDTH_SCALE = 0.8
# Same-colour outline thickness for order-body Latin and digits.  0.2 is a
# very light touch; fractional values are supported by alpha blending.
LATIN_BODY_STROKE = 0.2
# Latin ink is 6px shorter than CJK at size 27 (top 36..56 vs 31..57).
# Positive lift nudges Latin UP so the ink CENTRES line up at 44.
LATIN_BASELINE_LIFT = 2
BODY_BOTTOM = 613  # template px; leaves a small margin above the card edge
# Official KARDS renders ability keywords in bold inside the effect text.
# Match these Chinese keywords and add this same-colour outline width.
# Fractional strokes are composited as a scaled outline layer, so 0.5 is a
# light emphasis rather than the old heavy 1px ring.
BODY_KEYWORD_BOLD_STROKE = 0.5
BODY_BOLD_KEYWORDS = (
    "山地", "伏击", "闪击", "协力", "隐蔽", "奋战", "守护", "动员",
    "钳击", "收缴", "冲击", "烟幕", "重甲", "情报",
)

# Keywords to icon file names (PNG) in Keywords directory.
# None means no icon.
KEYWORD_ICON_MAP = {
    # English keywords
    "ambush": "T_set-icons-ambush-256.png",
    "guard": "T_set-icons-guard-256.png",
    "guarded": "T_set-icons-guarded-256.png",
    "smokescreen": "T_set-icons-smokescreen-256.png",
    "heavyArmor": "T_set-icons-heavy-armor-1-256.png",  # 默认用1级，实际可能需要根据数值选择
    "mobilize": "T_set-icons-mobilize-256.png",
    "pincer": "T_set-icons-pincer-256.png",
    "salvage": "T_set-icons-Salvaged_256.png",
    "supress": "Supress.png",
    "fury": "T_set-icons-fury-256.png",
    "shock": "T_set-icons-trigger-256.png",
    "intel": "T_set-icons-passive-effect-256.png",
    "covert": "Covert.png",
    "blitz": None,
    "bond": "T_set-icons-more-256.png",
    
    # Chinese keywords
    "伏击": "T_set-icons-ambush-256.png",
    "守护": "T_set-icons-guard-256.png",
    "被守护": "T_set-icons-guarded-256.png",
    "烟幕": "T_set-icons-smokescreen-256.png",
    "重甲": "T_set-icons-heavy-armor-1-256.png",
    "动员": "T_set-icons-mobilize-256.png",
    "钳击": "T_set-icons-pincer-256.png",
    "收缴": "T_set-icons-Salvaged_256.png",
    "压制": "Supress.png",
    "协力": "T_set-icons-more-256.png",
    "隐蔽": "Covert.png",
    "奋战": "T_set-icons-fury-256.png",
    "冲击": "T_set-icons-trigger-256.png",
    "情报": "T_set-icons-passive-effect-256.png",
    "闪击": None,
    "山地": None,
}

# Keywords directory: assets/kards_builder/Keywords
KEYWORDS_DIR = ASSET_DIR / "Keywords"

# Spaces inserted around digit groups that touch CJK text in the effect text.
# 0 disables it.  Digit groups glued to ASCII letters (e.g. 40 in P-40) stay
# untouched so aircraft names and similar tokens keep their original shape.
BODY_DIGIT_SPACE = 1
# Line pitch as a multiple of the body font size.  Default 1.2 reproduces the
# previous fixed spacing; a DIY card can override it with the `行距` field.
BODY_LINE_SPACING = 1.2
BODY_SPACING_MIN = 0.8
BODY_SPACING_MAX = 2.0


def _body_fontsize(value=None, default=ORDER_BODY_MAX_SIZE) -> int:
    """Clamp a per-card `字号` field into the supported body-size range."""
    if value is None:
        return default
    try:
        size = int(value)
    except (TypeError, ValueError):
        return default
    return max(BODY_MIN_SIZE, min(BODY_MAX_SIZE, size))


def _body_line_spacing(value=None) -> float:
    """Clamp a per-card `行距` field into the supported line-pitch range."""
    if value is None:
        return BODY_LINE_SPACING
    try:
        spacing = float(value)
    except (TypeError, ValueError):
        return BODY_LINE_SPACING
    if not math.isfinite(spacing):
        return BODY_LINE_SPACING
    return max(BODY_SPACING_MIN, min(BODY_SPACING_MAX, spacing))


def _keyword_bold_flags(text, keywords=BODY_BOLD_KEYWORDS):
    """Return one bool per character, True when it belongs to a keyword."""
    flags = [False] * len(text)
    for word in keywords:
        start = 0
        while True:
            idx = text.find(word, start)
            if idx < 0:
                break
            for pos in range(idx, idx + len(word)):
                flags[pos] = True
            start = idx + len(word)
    return flags


def _space_digits(text, count=BODY_DIGIT_SPACE):
    """Insert ``count`` spaces on the CJK side of each ASCII digit group.

    A digit group touching CJK text or punctuation gets spaces on that side;
    a group embedded in an ASCII token (P-40, +2) keeps its original shape.
    """
    if not count:
        return str(text)
    chars = list(str(text))
    out = []
    i = 0
    total = len(chars)
    while i < total:
        if "0" <= chars[i] <= "9":
            j = i + 1
            while j < total and "0" <= chars[j] <= "9":
                j += 1
            if i == 0 or ord(chars[i - 1]) > 0x2E80:
                out.extend([" "] * count)
            out.extend(chars[i:j])
            if j == total or ord(chars[j]) > 0x2E80:
                out.extend([" "] * count)
            i = j
            continue
        out.append(chars[i])
        i += 1
    return "".join(out)


def _adaptive_body_size(draw, text, max_width, start_y, bottom=BODY_BOTTOM,
                        max_size=None, latin_factor=1.0, latin_book=False,
                        latin_width_scale=1.0, latin_stroke=0,
                        keyword_stroke=0, spacing=None, bold_keywords=None):
    """Return the largest body font whose wrapped lines fit above ``bottom``.

    Short descriptions get a bigger font; longer ones are stepped down until
    the whole text fits.  When even the minimum size overflows, the minimum is
    returned and ``_draw_body`` ellipsises the last visible line.
    """
    text = _space_digits(text)
    available = max(1.0, bottom - start_y)
    limit = BODY_MAX_SIZE if max_size is None else max_size
    spacing = _body_line_spacing(spacing)
    for size in range(limit, BODY_MIN_SIZE - 1, -1):
        if len(_wrap_lines(draw, text, size, max_width, latin_factor,
                           latin_book, latin_width_scale, True, latin_stroke,
                           keyword_stroke)) * size * spacing <= available:
            return size
    return BODY_MIN_SIZE


def _draw_body(draw, cx, start_y, text, size, max_width, bottom=BODY_BOTTOM,
               latin_factor=1.0, baseline_lift=0.0, latin_book=False,
               latin_width_scale=1.0, latin_stroke=0, keyword_stroke=0,
               spacing=None, bold_keywords=None):
    text = _space_digits(text)
    lines = _wrap_lines(draw, text, size, max_width, latin_factor,
                        latin_book, latin_width_scale, True, latin_stroke,
                        keyword_stroke)
    # _wrap_lines may drop spaces at a line boundary; build keyword flags
    # from the characters actually drawn so indices stay in sync.
    visible = "".join(ch for line in lines for ch, _ in line)
    bold_flags = _keyword_bold_flags(
        visible, bold_keywords or BODY_BOLD_KEYWORDS
    ) if keyword_stroke else []
    image = getattr(draw, "_image", None)
    bold_layer = None
    if keyword_stroke and image is not None:
        bold_layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
        bold_draw = ImageDraw.Draw(bold_layer)
    char_index = 0
    spacing = _body_line_spacing(spacing)
    max_lines = max(1, int((bottom - start_y) / (size * spacing)))
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][:-1] + [("…", _font(size))]
    y = float(start_y)
    for line in lines:
        width = sum(_char_width(draw, ch, font, latin_width_scale)
                    for ch, font in line)
        x = cx - width / 2
        run = []
        for ch, font in line:
            is_bold = char_index < len(bold_flags) and bold_flags[char_index]
            char_index += 1
            # Default anchor (ascender) keeps CJK punctuation at its designed
            # bottom position.  "lt" aligns the ink top instead, which made
            # ，。：、 jump to the top of each line and look like apostrophes.
            if ord(ch) <= 0x2E80:
                run.append((ch, font))
                continue
            if run:
                x = _draw_latin_run(draw, x, y - baseline_lift, run,
                                    BODY_COLOR, latin_width_scale, latin_stroke)
                run = []
            draw.text((x, y), ch, font=font, fill=BODY_COLOR)
            if is_bold and bold_layer is not None:
                # One full outline on a separate layer, then alpha-scaled to
                # the requested fraction.  PIL's stroke_width only takes ints.
                bold_draw.text((x, y), ch, font=font, fill=BODY_COLOR,
                               stroke_width=1, stroke_fill=BODY_COLOR)
            x += _char_width(draw, ch, font, latin_width_scale)
        if run:
            x = _draw_latin_run(draw, x, y - baseline_lift, run,
                                BODY_COLOR, latin_width_scale, latin_stroke)
        y += size * spacing
    if bold_layer is not None:
        alpha = bold_layer.getchannel("A")
        scaled = alpha.point(lambda v: int(round(v * keyword_stroke)))
        alpha.close()
        bold_layer.putalpha(scaled)
        scaled.close()
        image.alpha_composite(bold_layer)
        bold_layer.close()


def _number(value, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _paste_art(canvas: Image.Image, art, offset_x=0.0, offset_y=0.0, zoom=1.0) -> None:
    """Paste card art with offsets and zoom.

    ``offset_x``/``offset_y`` are final 500x702 output pixels: positive x means
    LEFT, positive y means UP; negative values move the opposite way.
    ``zoom`` 1.0 is the default cover fit, >1
    zooms in (centre crop) and <1 zooms out (edges filled with the image's
    average colour).  Offsets are clamped to +/-200 px and zoom to 0.2-5.0.
    """
    if art is None:
        return
    source = art.convert("RGB") if hasattr(art, "convert") else None
    if source is None:
        return
    box_x, box_y, box_w, box_h = ART_BOX
    # User-facing px are output pixels; internal crop works in template pixels.
    offset_x = max(-200.0, min(200.0, _number(offset_x, 0.0))) / OUT_PER_TEMPLATE_X
    offset_y = max(-200.0, min(200.0, _number(offset_y, 0.0))) / OUT_PER_TEMPLATE_Y
    zoom = max(0.2, min(5.0, _number(zoom, 1.0)))

    base_scale = max(box_w / source.width, box_h / source.height)
    scale = base_scale * zoom
    new_w = max(1, round(source.width * scale))
    new_h = max(1, round(source.height * scale))
    resized = source.resize((new_w, new_h), Image.Resampling.LANCZOS)

    # Pad the resized art so offsets and zoom-out never leave holes in frame.
    gap_x = (box_w - new_w) / 2.0
    gap_y = (box_h - new_h) / 2.0
    pad = int(max(abs(offset_x), abs(offset_y))
              + max(0.0, gap_x) + max(0.0, gap_y) + 8)
    average = tuple(int(v) for v in ImageStat.Stat(source).mean)
    padded = Image.new("RGB", (box_w + 2 * pad, box_h + 2 * pad), average)
    padded.paste(resized, (int(round(pad + gap_x)), int(round(pad + gap_y))))
    crop_x = int(round(pad + offset_x))
    crop_y = int(round(pad + offset_y))
    crop = padded.crop((crop_x, crop_y, crop_x + box_w, crop_y + box_h))
    canvas.alpha_composite(crop.convert("RGBA"), dest=(box_x, box_y))

    source.close()
    resized.close()
    padded.close()
    crop.close()


def _template_path(card_type: str, cost: int) -> Path:
    two_digit = len(str(cost)) >= 2
    if card_type in UNIT_FILE:
        base = TEMPLATE_DIR / "Units" / (UNIT_FILE[card_type] + ".png")
        variant = TEMPLATE_DIR / "Units" / (UNIT_FILE[card_type] + "_2.png")
    elif card_type == "order":
        base = TEMPLATE_DIR / "Orders_Countermeasures" / "order.png"
        variant = TEMPLATE_DIR / "Orders_Countermeasures" / "order_2.png"
    else:
        base = TEMPLATE_DIR / "Orders_Countermeasures" / "countermeasure.png"
        variant = TEMPLATE_DIR / "Orders_Countermeasures" / "countermeasure_2.png"
    return variant if two_digit and variant.is_file() else base


# The operation-cost numeral is drawn on a small layer so its height can be
# tuned independently of the rasterised font box: the top ink edge stays put
# while the bottom edge can be lifted by an exact number of output pixels.
OP_PATCH_X = 169
OP_PATCH_Y = 75
OP_PATCH_SCALE_Y = 0.90


def _draw_operation_number(canvas, value, color=None):
    layer = Image.new("RGBA", (40, 50), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((4, 4), str(value), font=_font(25, bold=True),
                               fill=color or COST_COLOR)
    box = layer.getbbox()
    if not box:
        return
    layer = layer.crop(box)
    layer = layer.resize((layer.width,
                          max(1, round(layer.height * OP_PATCH_SCALE_Y))),
                         Image.Resampling.LANCZOS)
    canvas.alpha_composite(layer, dest=(int(OP_PATCH_X), int(OP_PATCH_Y)))


# Effect text display rules: a numeric + / - gets one leading space, and a
# sentence always ends with the full-width full stop.  Stored card data is
# left untouched; both rules are applied at render time only.
_NUMERIC_SIGN_RE = re.compile(r"(?<=[^\sA-Za-z])[ \t]*([+-])")


def _normalize_description(value):
    text = str(value or "").replace("@加@", "+").replace("@减@", "-")
    # ``P-40`` and other hyphenated Latin names must keep their hyphen.
    text = _NUMERIC_SIGN_RE.sub(lambda match: " " + match.group(1), text)
    if text and text[-1] not in "。．.!?！？":
        text += "。"
    return text


def render_template(spec: dict, art=None, stat_colors: dict | None = None) -> Image.Image:
    """Render a card using the bundled KARDS templates; returns 500x702 RGBA.

    stat_colors: 可选 {"attack": (r,g,b), "defense": (r,g,b), "cost": (r,g,b),
    "operation": (r,g,b)}，覆盖对应数值的默认颜色（用于棋盘渲染时的
    增益绿/受伤红等状态着色）。
    """
    raw_type = str(spec.get("card_type") or "infantry").strip()
    card_type = CARD_TYPE_ALIASES.get(raw_type, raw_type.lower())
    if card_type not in UNIT_FILE and card_type not in ("order", "countermeasure"):
        card_type = "infantry"
    faction = str(spec.get("faction") or "Neutral").strip()
    rarity = str(spec.get("rarity") or "Standard").strip()
    try:
        cost = int(spec.get("cost") or 0)
    except (TypeError, ValueError):
        cost = 0
    try:
        attack = int(spec.get("attack") or 0)
    except (TypeError, ValueError):
        attack = 0
    try:
        defense = int(spec.get("defense") or 0)
    except (TypeError, ValueError):
        defense = 0
    name = str(spec.get("name") or spec.get("name_zh") or "未命名")
    # Special rules are applied at render time so stored cards stay untouched.
    description = _normalize_description(spec.get("description"))
    keywords = spec.get("keywords") or []
    if isinstance(keywords, (list, tuple)):
        keywords = "，".join(str(item) for item in keywords)
    else:
        keywords = str(keywords)
    # User-supplied bold text: extra substrings (space/comma separated or a
    # list) merged into the keyword bold table at render time only.
    bold_extra = spec.get("bold_text")
    if bold_extra is None:
        bold_extra = spec.get("加粗")
    if isinstance(bold_extra, (list, tuple)):
        bold_words = [str(w).strip() for w in bold_extra if str(w).strip()]
    elif bold_extra:
        bold_words = [
            w.strip() for w in re.split(r"[，,\s]+", str(bold_extra)) if w.strip()
        ]
    else:
        bold_words = []
    body_bold_keywords = tuple(bold_words) + tuple(BODY_BOLD_KEYWORDS) if bold_words else None
    fontsize_value = spec.get("fontsize")
    if fontsize_value is None:
        fontsize_value = spec.get("字号")
    spacing_value = spec.get("line_spacing")
    if spacing_value is None:
        spacing_value = spec.get("行距")
    body_spacing = _body_line_spacing(spacing_value)

    canvas = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    _paste_art(
        canvas, art,
        offset_x=spec.get("art_x", 0),
        offset_y=spec.get("art_y", 0),
        zoom=spec.get("art_scale", 1),
    )

    with _open(_template_path(card_type, cost)) as base:
        canvas.alpha_composite(base)

    is_unit = card_type in UNIT_FILE
    faction_file = FACTION_FILE.get(faction, "neutral")
    if is_unit:
        air = "air" if card_type in AIR_TYPES else "ground"
        header_name = "neutral.jpg" if faction_file == "neutral" else f"{faction_file}_{air}.jpg"
        header_path = TEMPLATE_DIR / "Units" / "Headers" / header_name
        if header_path.is_file():
            with _open(header_path) as header:
                canvas.alpha_composite(header.resize((HEADER_BOX[2], HEADER_BOX[3])),
                                       dest=(HEADER_BOX[0], HEADER_BOX[1]))
    else:
        nation_path = TEMPLATE_DIR / "Orders_Countermeasures" / "nations" / f"{faction_file}.png"
        if nation_path.is_file():
            with _open(nation_path) as nation:
                nx, ny = (466, 43) if faction_file in ("usa", "ussr") else (469, 50)
                canvas.alpha_composite(nation, dest=(nx, ny))

    rarity_file = RARITY_FILE.get(rarity, "standard")
    rarity_path = TEMPLATE_DIR / "Rarity" / f"{rarity_file}.png"
    if rarity_path.is_file():
        with _open(rarity_path) as icon:
            rx = 311 if rarity == "Special" else 302 if rarity == "Standard" else 306
            canvas.alpha_composite(icon, dest=(rx, 600))

    draw = ImageDraw.Draw(canvas)
    # Nudge all numerals up by 4 template pixels (~5 px in the 500x702 output).
    _draw_centered(draw, (145, 72), str(cost), 62 if cost < 10 else 45,
                   (stat_colors or {}).get("cost") or COST_COLOR, 90, bold=True)
    operation_value = spec.get("operation_cost")
    if operation_value is None:
        operation_value = (spec.get("行动费用") or spec.get("行动花费")
                           or spec.get("行动") or spec.get("op"))
    if is_unit and operation_value not in (None, ""):
        try:
            operation = int(operation_value)
        except (TypeError, ValueError):
            operation = None
        if operation is not None:
            # K glyph on the kredit board spans x=166..180 (centre ~173).
            # Anchor the number so its ink centre sits directly under it.
            _draw_operation_number(canvas, operation, color=(stat_colors or {}).get("operation"))
    if is_unit:
        _sc = stat_colors or {}
        _draw_centered(draw, (222, 464), str(attack), 50 if attack < 10 else 37,
                       _sc.get("attack") or STAT_COLOR, 100, bold=True)
        _draw_centered(draw, (427, 464), str(defense), 50 if defense < 10 else 37,
                       _sc.get("defense") or (196, 201, 187), 100, bold=True)

    body_max_size = _body_fontsize(fontsize_value, BODY_MAX_SIZE)
    # Effect-text rendering is shared with order cards: book-weight Latin,
    # 0.8 X squeeze, 390px width cap and the 2px baseline lift / 0.2 outline
    # are applied by the conditional calls below.  Only the absolute text_y
    # stays unit-specific.
    body_latin_factor = 1.0
    body_latin_book = True
    body_latin_width_scale = LATIN_BODY_WIDTH_SCALE
    body_width = BODY_MAX_WIDTH
    name_color = NAME_COLOR.get(faction, DEFAULT_NAME_COLOR)
    if is_unit:
        # Upstream KARDS-Card-Builder: nameFontSize 47, nameAreaWidth 255,
        # centre (332.5, 73), bold FranklinMed with auto-fit down to 6px.
        _draw_centered(draw, (332, 73), name, 40, name_color, 255, bold=True,
                       latin_bold=False, stroke_width=0.7, digit_half=True,
                       digit_stroke=1)
        # Keyword size is resolved after body auto-fit so it matches the text.
        # Effect-text box lifted 6 output px on request; keyword label stays put.
        text_y = (534 if keywords else 504) - 6 / OUT_PER_TEMPLATE_Y
    else:
        # Upstream: orderNameFontSize 40, maxWidth 410, top baseline at y=466,
        # dark #44474d on the parchment strip.  Our centre-anchor y is half a
        # font height lower to reproduce the top baseline.  The name was raised
        # 10px earlier and another 7px now, converted to template pixels.
        name_y = 486 - (10 + EXTRA_LIFT_PX) / OUT_PER_TEMPLATE_Y
        _draw_centered(draw, (325, name_y), name, 40, (68, 71, 77), 410,
                       bold=True, latin_bold=False, stroke_width=0.7,
                       soft_bold_alpha=NAME_SOFT_BOLD_ALPHA)
        # Upstream textY 512 without keywords / 537 with keywords, keyword
        # label at 507.  All three keep their relative spacing while moving up
        # another 7 output pixels.
        body_lift = (10 + EXTRA_LIFT_PX) / OUT_PER_TEMPLATE_Y
        keyword_y = 507 - EXTRA_LIFT_PX / OUT_PER_TEMPLATE_Y
        body_max_size = _body_fontsize(fontsize_value, ORDER_BODY_MAX_SIZE)
        body_latin_factor = 1.0
        body_latin_book = True
        body_latin_width_scale = LATIN_BODY_WIDTH_SCALE
        body_width = BODY_MAX_WIDTH
        if keywords:
            _draw_centered(draw, (325, keyword_y), keywords, 15, BODY_COLOR,
                           BODY_MAX_WIDTH, bold=False,
                           latin_factor=LATIN_BODY_FACTOR, latin_book=True)
            text_y = 537 - body_lift
        else:
            text_y = 512 - body_lift
    body_size = None
    if description:
        # Auto-fit: short text is enlarged, long text shrink-wrapped so it
        # never spills past the bottom of the card frame.
        body_size = _adaptive_body_size(draw, description, body_width, text_y,
                                        max_size=body_max_size,
                                        latin_factor=body_latin_factor,
                                        latin_book=body_latin_book,
                                        latin_width_scale=body_latin_width_scale,
                                        latin_stroke=(LATIN_BODY_STROKE
                                                      if body_latin_book else 0),
                                        keyword_stroke=BODY_KEYWORD_BOLD_STROKE,
                                        bold_keywords=body_bold_keywords,
                                        spacing=body_spacing)
    if is_unit and keywords:
        # 绘制关键词文字和图标
        _draw_keyword_icons(draw, 325, 510 + 2 / OUT_PER_TEMPLATE_Y, keywords, icon_size=20)
    if description:
        _draw_body(draw, 325, text_y, description, body_size, body_width,
                   latin_factor=body_latin_factor,
                   baseline_lift=LATIN_BASELINE_LIFT if body_latin_book else 0.0,
                   latin_book=body_latin_book,
                   latin_width_scale=body_latin_width_scale,
                   latin_stroke=LATIN_BODY_STROKE if body_latin_book else 0,
                   keyword_stroke=BODY_KEYWORD_BOLD_STROKE,
                   bold_keywords=body_bold_keywords,
                   spacing=body_spacing)

    card = canvas.crop(CARD_BOX).resize(OUT_SIZE, Image.Resampling.LANCZOS)
    set_value = spec.get("set")
    if not set_value:
        set_value = spec.get("版本") or spec.get("套装") or spec.get("系列")
    _draw_set_icon(card, set_value)
    canvas.close()
    return card


def render_template_png(spec: dict, art=None) -> bytes:
    buf = io.BytesIO()
    render_template(spec, art).save(buf, "PNG")
    return buf.getvalue()
