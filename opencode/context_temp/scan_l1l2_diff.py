import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_scan12", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\scan_l1l2_diff.txt")
lines = []
card_w = ct.CARD_BOX[2] - ct.CARD_BOX[0]
start_y = 512 - (10 + ct.EXTRA_LIFT_PX) / ct.OUT_PER_TEMPLATE_Y

all_rows = []
for factor in [round(1.15 - i * 0.05, 3) for i in range(16)] + [0.4, 0.35]:
    for margin in range(5, 41):
        width = card_w - 2 * margin / ct.OUT_PER_TEMPLATE_X
        size = ct._adaptive_body_size(
            draw, text, width, start_y,
            max_size=ct.ORDER_BODY_MAX_SIZE, latin_factor=factor)
        wrapped = ct._wrap_lines(draw, text, size, width, factor)
        joined = ["".join(ch for ch, _ in item) for item in wrapped]
        if len(joined) < 3 or "2个" not in joined[2]:
            continue
        widths = [sum(draw.textlength(ch, font=f) for ch, f in item)
                  for item in wrapped[:2]]
        diff = widths[0] - widths[1]
        all_rows.append((factor, margin, size, diff, widths, joined))

lines.append("rows_with_2on_L3=%d" % len(all_rows))
if all_rows:
    best = sorted(all_rows, key=lambda r: abs(r[3] - 26.0))[:30]
    lines.append("--- closest to diff=26px (one CJK char) ---")
    for factor, margin, size, diff, widths, joined in best:
        lines.append(
            "factor=%.3f margin=%d size=%d L1=%.2f L2=%.2f diff=%.2f chars=%.2f | %s | %s | %s"
            % (factor, margin, size, widths[0], widths[1], diff,
               diff / size, joined[0], joined[1], joined[2]))
    lines.append("--- diff distribution ---")
    buckets = {}
    for row in all_rows:
        d = row[3]
        key = int(round(d / 10.0) * 10)
        buckets[key] = buckets.get(key, 0) + 1
    for key in sorted(buckets):
        lines.append("diff~%dpx count=%d" % (key, buckets[key]))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "ROWS", len(all_rows))
