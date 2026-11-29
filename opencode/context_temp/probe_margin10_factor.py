import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
spec = importlib.util.spec_from_file_location("ct_m10", PATH)
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
margin = 10
width = (ct.CARD_BOX[2] - ct.CARD_BOX[0]) - 2 * margin / ct.OUT_PER_TEMPLATE_X
start_y = 512 - (10 + ct.EXTRA_LIFT_PX) / ct.OUT_PER_TEMPLATE_Y
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_margin10_factor.txt")
lines = ["margin=%d width=%.3f start_y=%.3f" % (margin, width, start_y)]

for factor in (1.0, 1.1, 1.15, 1.2, 1.25, 1.3, 1.35):
    hits = []
    for size in range(11, 31):
        wrapped = ct._wrap_lines(draw, text, size, width, factor)
        first = "".join(ch for ch, _ in wrapped[0]) if wrapped else ""
        if first.endswith("动"):
            fits = len(wrapped) * size * 1.2 <= ct.BODY_BOTTOM - start_y
            hits.append((size, len(wrapped), fits))
    chosen = ct._adaptive_body_size(draw, text, width, start_y,
                                    max_size=30, latin_factor=factor)
    wrapped = ct._wrap_lines(draw, text, chosen, width, factor)
    first = "".join(ch for ch, _ in wrapped[0])
    widest = max(sum(draw.textlength(ch, font=f) for ch, f in line)
                 for line in wrapped)
    edge = ((ct.CARD_BOX[2] - ct.CARD_BOX[0] - widest) / 2) * ct.OUT_PER_TEMPLATE_X
    lines.append(
        "factor=%.2f hits=%s adaptive=%d first=%s widest=%.1f edge=%.2f" % (
            factor, hits, chosen, first, widest, edge)
    )

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
