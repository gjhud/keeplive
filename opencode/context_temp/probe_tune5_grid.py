import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_grid", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_tune5_grid.txt")
lines = []
card_w = ct.CARD_BOX[2] - ct.CARD_BOX[0]
factor = ct.LATIN_BODY_FACTOR
start_y = 512 - (10 + ct.EXTRA_LIFT_PX) / ct.OUT_PER_TEMPLATE_Y

hits = []
for size in range(18, 31):
    for margin in range(5, 31, 1):
        width = card_w - 2 * margin / ct.OUT_PER_TEMPLATE_X
        wrapped = ct._wrap_lines(draw, text, size, width, factor)
        joined = ["".join(ch for ch, _ in line) for line in wrapped]
        if (joined and joined[0].endswith("动") and len(joined) > 2
                and "2个" in joined[2]):
            fits = len(joined) * size * 1.2 <= ct.BODY_BOTTOM - start_y
            hits.append((size, margin, width, len(joined), fits, joined))

lines.append("total_hits=%d" % len(hits))
for size, margin, width, n, fits, joined in hits[:40]:
    lines.append("size=%d margin=%d width=%.2f lines=%d fits=%s L1=%s L2=%s L3=%s" % (
        size, margin, width, n, fits, joined[0],
        joined[1] if len(joined) > 1 else "",
        joined[2] if len(joined) > 2 else ""))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "HITS", len(hits))
