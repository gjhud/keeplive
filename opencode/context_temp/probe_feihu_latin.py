import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
spec = importlib.util.spec_from_file_location("ct_probe_latin", PATH)
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
FACTOR = 1.4


def wrap(size):
    items = []
    for ch in text:
        cjk = ord(ch) > 0x2E80
        scaled = int(round(size if cjk else size * FACTOR))
        items.append((ch, ct._font(scaled, cjk=cjk, bold=False)))
    lines, current, width = [], [], 0.0
    for ch, font in items:
        char_width = draw.textlength(ch, font=font)
        if current and width + char_width > 360:
            lines.append(current)
            current, width = [], 0.0
        current.append((ch, font))
        width += char_width
    if current:
        lines.append(current)
    return lines


lines = []
for size in range(11, 31):
    wrapped = wrap(size)
    first = "".join(ch for ch, _ in wrapped[0]) if wrapped else ""
    lines.append("size=%2d lines=%d first=%s endswith动=%s" % (
        size, len(wrapped), first, first.endswith("动")))
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_feihu_latin.txt")
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
