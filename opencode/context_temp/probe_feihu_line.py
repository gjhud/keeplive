import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
spec = importlib.util.spec_from_file_location("ct_probe", PATH)
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
lines = []
for size in range(11, 31):
    wrapped = ct._wrap_lines(draw, text, size, 360)
    first = "".join(ch for ch, _ in wrapped[0]) if wrapped else ""
    lines.append("size=%2d lines=%d first=%s | endswith动=%s" % (
        size, len(wrapped), first, first.endswith("动")))
for start_y in (503.553, 496.639):
    chosen = ct._adaptive_body_size(draw, text, 360, start_y)
    wrapped = ct._wrap_lines(draw, text, chosen, 360)
    first = "".join(ch for ch, _ in wrapped[0]) if wrapped else ""
    lines.append("adaptive start_y=%.3f size=%d lines=%d first=%s" % (
        start_y, chosen, len(wrapped), first))
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_feihu_line.txt")
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
