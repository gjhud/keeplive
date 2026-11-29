import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_lw", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\measure_line_widths.txt")
text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
lines_out = []

for label, factor, margin in [
    ("CURRENT", ct.LATIN_BODY_FACTOR, ct.TEXT_EDGE_MARGIN_PX),
    ("FACTOR_1.15_MARGIN_17", 1.15, 17),
    ("FACTOR_1.15_MARGIN_10", 1.15, 10),
]:
    width = (ct.CARD_BOX[2] - ct.CARD_BOX[0]
             - 2 * margin / ct.OUT_PER_TEMPLATE_X)
    wrapped = ct._wrap_lines(draw, text, 26, width, factor)
    lines_out.append("=== %s factor=%.3f margin=%d width=%.2f ===" % (
        label, factor, margin, width))
    widths = []
    for i, item in enumerate(wrapped, 1):
        chars = "".join(ch for ch, _ in item)
        w = sum(draw.textlength(ch, font=f) for ch, f in item)
        widths.append(w)
        lines_out.append("L%d chars=%d width=%.2f text=%s" % (
            i, len(chars), w, chars))
    if len(widths) >= 2:
        diff = widths[0] - widths[1]
        lines_out.append("L1-L2 diff=%.2f template px = %.2f CJK chars" % (
            diff, diff / 26.0))

OUT.write_text("\n".join(lines_out), encoding="utf-8")
print("WROTE", OUT)
