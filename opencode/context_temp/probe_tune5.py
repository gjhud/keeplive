import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
PATH = ROOT / "card_template.py"
spec = importlib.util.spec_from_file_location("ct_tune5", PATH)
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_tune5.txt")
lines = []

size = 26
factor = ct.LATIN_BODY_FACTOR
cur_width = ct.BODY_MAX_WIDTH
wrapped = ct._wrap_lines(draw, text, size, cur_width, factor)
for i, line in enumerate(wrapped, 1):
    s = "".join(ch for ch, _ in line)
    w = sum(draw.textlength(ch, font=f) for ch, f in line)
    lines.append("current line%d=%s w=%.1f" % (i, s, w))

# Scan widths to find where 2个 lands on line 3.
for margin in range(5, 41):
    width = (ct.CARD_BOX[2] - ct.CARD_BOX[0]) - 2 * margin / ct.OUT_PER_TEMPLATE_X
    wrapped = ct._wrap_lines(draw, text, size, width, factor)
    joined = ["".join(ch for ch, _ in line) for line in wrapped]
    third = joined[2] if len(joined) > 2 else ""
    if "2个" in third:
        lines.append("margin=%d width=%.2f lines=%d L3=%s" % (
            margin, width, len(joined), third))
        break

# Compare candidate Latin fonts at the size actually used (26*1.15=30).
latin_size = int(round(size * factor))
for name in [
    "Franklin Gothic Book Regular.ttf",
    "Franklin Gothic Condensed.ttf",
    "Franklin Gothic Medium Cond Regular.ttf",
]:
    path = ct.FONT_DIR / name
    font = ImageFont.truetype(str(path), latin_size)
    box = font.getbbox("P")
    lines.append("font=%s size=%d P_ink_h=%d P_advance=%.2f bbox=%s" % (
        name, latin_size, box[3] - box[1], font.getlength("P"), box))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
