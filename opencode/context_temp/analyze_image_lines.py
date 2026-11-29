from pathlib import Path

from PIL import Image

SRC = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\temp\media_image_20261129122006641_5988.png"
)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\analyze_image_lines.txt")
lines = []
BANDS = [(395, 425), (437, 457), (465, 484)]
with Image.open(SRC) as im:
    rgb = im.convert("RGB")
    w, h = rgb.size
    px = rgb.load()
    lines.append("size=%dx%d" % (w, h))
    for i, (y0, y1) in enumerate(BANDS, 1):
        xs = []
        dark_count = 0
        col_counts = []
        for x in range(w):
            c = 0
            for y in range(y0, y1 + 1):
                r, g, b = px[x, y]
                lum = (r * 299 + g * 587 + b * 114) // 1000
                if lum < 100:
                    c += 1
                    xs.append(x)
            col_counts.append(c)
            dark_count += c
        if xs:
            left, right = min(xs), max(xs)
            lines.append("line%d y=%d..%d x=%d..%d text_width=%d left_margin=%d right_margin=%d dark=%d" % (
                i, y0, y1, left, right, right - left + 1, left,
                w - 1 - right, dark_count))
            # Show coarse horizontal density to hint at glyph clusters.
            cells = []
            for x0 in range(0, w, 20):
                cells.append(sum(col_counts[x0:x0 + 20]))
            lines.append("line%d density_20px=%s" % (i, cells))
        else:
            lines.append("line%d no dark pixels" % i)
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
