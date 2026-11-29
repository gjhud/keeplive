from pathlib import Path

from PIL import Image

SRC = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\temp\media_image_20261129122006641_5988.png"
)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\analyze_image_ascii.txt")
lines = []
with Image.open(SRC) as im:
    rgb = im.convert("RGB")
    w, h = rgb.size
    px = rgb.load()
    chars = " .:-=+*#%@"
    small = rgb.resize((48, 60))
    sp = small.load()
    lines.append("ascii_luma 48x60 (dark -> light: %s)" % chars)
    for y in range(60):
        row = []
        for x in range(48):
            r, g, b = sp[x, y]
            lum = (r * 299 + g * 587 + b * 114) // 1000
            row.append(chars[min(9, lum * 10 // 256)])
        lines.append("".join(row))
    samples = [
        ("top-left", 5, 5), ("top-right", w - 6, 5),
        ("center", w // 2, h // 2), ("bottom-left", 5, h - 6),
        ("bottom-right", w - 6, h - 6),
        ("lower-center", w // 2, int(h * 0.75)),
    ]
    for name, x, y in samples:
        lines.append("sample %s (%d,%d)=%s" % (name, x, y, px[x, y]))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
