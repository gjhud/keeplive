import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_ex3", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\scan_exact_line3.txt")
lines = []
card_w = ct.CARD_BOX[2] - ct.CARD_BOX[0]
start_y = 512 - (10 + ct.EXTRA_LIFT_PX) / ct.OUT_PER_TEMPLATE_Y

exact = []
for factor in [round(1.15 - i * 0.05, 3) for i in range(24)] + [0.4, 0.35, 0.3]:
    for margin in range(5, 45):
        width = card_w - 2 * margin / ct.OUT_PER_TEMPLATE_X
        size = ct._adaptive_body_size(
            draw, text, width, start_y,
            max_size=ct.ORDER_BODY_MAX_SIZE, latin_factor=factor)
        wrapped = ct._wrap_lines(draw, text, size, width, factor)
        joined = ["".join(ch for ch, _ in item) for item in wrapped]
        if len(joined) != 3 or joined[2] != "2个。":
            continue
        widths = [sum(draw.textlength(ch, font=f) for ch, f in item)
                  for item in wrapped[:2]]
        exact.append((factor, margin, size, widths[0] - widths[1],
                      widths, joined))

lines.append("exact_2ge_line3_rows=%d" % len(exact))
if exact:
    lines.append("--- sorted by L1-L2 diff descending ---")
    for factor, margin, size, diff, widths, joined in sorted(
            exact, key=lambda r: -r[3])[:30]:
        lines.append(
            "factor=%.3f margin=%d size=%d L1=%.2f L2=%.2f diff=%.2f chars=%.2f | %s | %s | %s"
            % (factor, margin, size, widths[0], widths[1], diff,
               diff / size, joined[0], joined[1], joined[2]))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "ROWS", len(exact))
