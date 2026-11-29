import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
spec = importlib.util.spec_from_file_location("ct_factor", PATH)
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)
text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_latin_factor.txt")
lines = []
for factor in (1.0, 1.15, 1.2, 1.25, 1.3, 1.35, 1.4):
    hits = []
    for size in range(11, 31):
        items = []
        for ch in text:
            cjk = ord(ch) > 0x2E80
            scaled = int(round(size if cjk else size * factor))
            items.append((ch, ct._font(scaled, cjk=cjk, bold=False)))
        wrapped, current, width = [], [], 0.0
        for ch, font in items:
            w = draw.textlength(ch, font=font)
            if current and width + w > 360:
                wrapped.append(current)
                current, width = [], 0.0
            current.append((ch, font))
            width += w
        if current:
            wrapped.append(current)
        first = "".join(ch for ch, _ in wrapped[0])
        if first.endswith("动"):
            hits.append(size)
    lines.append("factor=%.2f sizes_ending_动=%s" % (factor, hits))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
