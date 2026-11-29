import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_lh", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_latin_half.txt")
lines = []
card_w = ct.CARD_BOX[2] - ct.CARD_BOX[0]
start_y = 512 - (10 + ct.EXTRA_LIFT_PX) / ct.OUT_PER_TEMPLATE_Y

factors = [1.15, 1.0, 0.9, 0.8, 0.7, 0.65, 0.6, 0.575, 0.55, 0.5, 0.45, 0.4]
hits = []
for factor in factors:
    for margin in range(5, 31):
        width = card_w - 2 * margin / ct.OUT_PER_TEMPLATE_X
        size = ct._adaptive_body_size(
            draw, text, width, start_y,
            max_size=ct.ORDER_BODY_MAX_SIZE, latin_factor=factor)
        wrapped = ct._wrap_lines(draw, text, size, width, factor)
        joined = ["".join(ch for ch, _ in item) for item in wrapped]
        ok = (len(joined) >= 3 and joined[0].endswith("动")
              and "2个" in joined[2])
        if ok:
            hits.append((factor, margin, width, size, len(joined), joined))

lines.append("total_hits=%d" % len(hits))
for factor, margin, width, size, n, joined in hits:
    lines.append(
        "factor=%.3f margin=%d width=%.2f size=%d lines=%d L1=%s | L2=%s | L3=%s"
        % (factor, margin, width, size, n, joined[0], joined[1], joined[2]))

lines.append("--- representative non-hit rows ---")
for factor in factors:
    for margin in (10, 17):
        width = card_w - 2 * margin / ct.OUT_PER_TEMPLATE_X
        size = ct._adaptive_body_size(
            draw, text, width, start_y,
            max_size=ct.ORDER_BODY_MAX_SIZE, latin_factor=factor)
        wrapped = ct._wrap_lines(draw, text, size, width, factor)
        joined = ["".join(ch for ch, _ in item) for item in wrapped]
        lines.append(
            "factor=%.3f margin=%d size=%d L1=%s | L2=%s | L3=%s"
            % (factor, margin, size, joined[0],
               joined[1] if len(joined) > 1 else "",
               joined[2] if len(joined) > 2 else ""))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "HITS", len(hits))
