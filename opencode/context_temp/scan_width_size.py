import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_wsz", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\scan_width_size.txt")
lines = []
card_w = ct.CARD_BOX[2] - ct.CARD_BOX[0]
width = card_w - 2 * 10 / ct.OUT_PER_TEMPLATE_X
FONT_DIR = ct.FONT_DIR

LATIN_PATHS = {
    "BOOK": FONT_DIR / "Franklin Gothic Book Regular.ttf",
    "MEDCOND": FONT_DIR / "Franklin Gothic Medium Cond Regular.ttf",
    "COND": FONT_DIR / "Franklin Gothic Condensed.ttf",
    "ROBOCOND": FONT_DIR / "Roboto-BoldCondensed.ttf",
}

hits = []
for size in range(24, 33):
    for cjk_size_delta in (0,):
        for font_name, font_path in LATIN_PATHS.items():
            for latin_size in range(20, 35):
                for scale in [round(1.0 - i * 0.05, 2) for i in range(13)]:
                    cjk_font = ct.CJK_FONT
                    lat_font = ImageFont.truetype(str(font_path), latin_size)
                    wrapped, cur, w = [], [], 0.0
                    for ch in text:
                        if ord(ch) > 0x2E80:
                            font = cjk_font if isinstance(cjk_font, ImageFont.FreeTypeFont) else ImageFont.truetype(str(cjk_font), size)
                            cw = draw.textlength(ch, font=font)
                        else:
                            cw = draw.textlength(ch, font=lat_font) * scale
                        if cur and w + cw > width:
                            wrapped.append(cur)
                            cur, w = [], 0.0
                        cur.append((ch, cw))
                        w += cw
                    if cur:
                        wrapped.append(cur)
                    joined = ["".join(ch for ch, _ in item) for item in wrapped]
                    if len(joined) != 3 or "2个" not in joined[2]:
                        continue
                    widths = [sum(cw for _, cw in item) for item in wrapped]
                    diff = widths[0] - widths[1]
                    ratio = latin_size / float(size)
                    if 0.85 <= ratio <= 1.2 and 15 <= diff <= 35:
                        hits.append((size, font_name, latin_size, scale, diff,
                                     ratio, joined))

lines.append("hits=%d" % len(hits))
for size, font_name, latin_size, scale, diff, ratio, joined in hits[:60]:
    lines.append(
        "size=%d font=%s latin_size=%d scale=%.2f ratio=%.2f diff=%.2f chars=%.2f | %s | %s | %s"
        % (size, font_name, latin_size, scale, ratio, diff, diff / size,
           joined[0], joined[1], joined[2]))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "HITS", len(hits))
