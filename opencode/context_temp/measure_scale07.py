import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_s07", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\measure_scale07.txt")
lines = []

for scale in (0.62, 0.65, 0.68, 0.7, 0.72, 0.75):
    wrapped = ct._wrap_lines(draw, text, 27, ct.BODY_MAX_WIDTH, 1.0, True, scale)
    joined = ["".join(ch for ch, _ in item) for item in wrapped]
    widths = [sum(ct._char_width(draw, ch, font, scale) for ch, font in item)
              for item in wrapped]
    diff = widths[0] - widths[1] if len(widths) >= 2 else 0.0
    lines.append(
        "scale=%.2f lines=%d diff=%.2f chars=%.2f | %s | %s | %s"
        % (scale, len(joined), diff, diff / 27.0, joined[0],
           joined[1] if len(joined) > 1 else "",
           joined[2] if len(joined) > 2 else ""))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
