import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
spec = importlib.util.spec_from_file_location("ct_margin", PATH)
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
card_width_template = ct.CARD_BOX[2] - ct.CARD_BOX[0]
max_width = card_width_template - 2 * 5 / ct.OUT_PER_TEMPLATE_X
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_margin_width.txt")
lines = []
lines.append("card_width_template=%.3f max_width=%.3f old_width=360" % (
    card_width_template, max_width))

for size in range(11, 31):
    wrapped = ct._wrap_lines(draw, text, size, max_width, ct.LATIN_BODY_FACTOR)
    first = "".join(ch for ch, _ in wrapped[0]) if wrapped else ""
    widths = []
    for line in wrapped:
        widths.append(sum(draw.textlength(ch, font=font) for ch, font in line))
    widest = max(widths) if widths else 0.0
    margin_out = ((card_width_template - widest) / 2) * ct.OUT_PER_TEMPLATE_X
    lines.append("size=%2d lines=%d first=%s endswith动=%s widest=%.1f min_margin_out=%.2f" % (
        size, len(wrapped), first, first.endswith("动"), widest, margin_out))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
