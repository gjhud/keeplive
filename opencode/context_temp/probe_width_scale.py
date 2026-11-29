import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_ws", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_width_scale.txt")
lines = []
card_w = ct.CARD_BOX[2] - ct.CARD_BOX[0]

# Keep the visual height: Latin size = round(26 * 1.15) = 30.
SIZE = 26
FACTOR = 1.15
items = ct._text_items(text, SIZE, False, FACTOR)
latin_sizes = {getattr(font, "size", None) for ch, font in items if ord(ch) <= 0x2E80}
lines.append("latin_font_sizes=%s" % latin_sizes)

for margin in (10,):
    width = card_w - 2 * margin / ct.OUT_PER_TEMPLATE_X
    lines.append("=== margin=%d width=%.2f ===" % (margin, width))
    for scale in [1.0, 0.95, 0.9, 0.85, 0.8, 0.75, 0.7, 0.65, 0.6,
                  0.575, 0.55, 0.5, 0.45, 0.4, 0.35, 0.3]:
        wrapped, cur, w = [], [], 0.0
        for ch, font in items:
            cw = draw.textlength(ch, font=font)
            if ord(ch) <= 0x2E80:
                cw *= scale
            if cur and w + cw > width:
                wrapped.append(cur)
                cur, w = [], 0.0
            cur.append((ch, cw))
            w += cw
        if cur:
            wrapped.append(cur)
        joined = ["".join(ch for ch, _ in item) for item in wrapped]
        widths = [sum(cw for _, cw in item) for item in wrapped]
        diff = widths[0] - widths[1] if len(widths) >= 2 else None
        lines.append(
            "scale=%.3f lines=%d diff=%s chars=%s | L1=%s | L2=%s | L3=%s"
            % (scale, len(joined),
               ("%.2f" % diff) if diff is not None else "?",
               ("%.2f" % (diff / SIZE)) if diff is not None else "?",
               joined[0], joined[1] if len(joined) > 1 else "",
               joined[2] if len(joined) > 2 else ""))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
