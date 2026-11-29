from pathlib import Path

from PIL import Image

SRC = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\temp\media_image_20261129122006641_5988.png"
)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\analyze_image_textzone.txt")
lines = []
with Image.open(SRC) as im:
    rgb = im.convert("RGB")
    w, h = rgb.size
    px = rgb.load()
    lines.append("size=%dx%d" % (w, h))
    lines.append("y avg_luma dark60 dark90 dark120 bright160")
    for y in range(330, 545):
        vals = []
        for x in range(15, w - 15):
            r, g, b = px[x, y]
            vals.append((r * 299 + g * 587 + b * 114) // 1000)
        avg = sum(vals) // len(vals)
        d60 = sum(1 for v in vals if v < 60)
        d90 = sum(1 for v in vals if v < 90)
        d120 = sum(1 for v in vals if v < 120)
        b160 = sum(1 for v in vals if v > 160)
        lines.append("y=%3d avg=%3d d60=%3d d90=%3d d120=%3d b160=%3d" % (
            y, avg, d60, d90, d120, b160))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
