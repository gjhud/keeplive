from pathlib import Path

from PIL import Image

SRC = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\temp\media_image_20261129122006641_5988.png"
)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\analyze_image_rows.txt")
lines = []
with Image.open(SRC) as im:
    rgb = im.convert("RGB")
    w, h = rgb.size
    lines.append("size=%dx%d" % (w, h))
    px = rgb.load()

    # Row profile: count dark pixels (likely text) per row.
    dark_rows = []
    for y in range(h):
        n = 0
        for x in range(w):
            r, g, b = px[x, y]
            if r < 95 and g < 95 and b < 95:
                n += 1
        dark_rows.append(n)

    # Find contiguous bands with >= 3 dark pixels.
    bands = []
    start = None
    for y, n in enumerate(dark_rows):
        if n >= 3 and start is None:
            start = y
        elif n < 3 and start is not None:
            bands.append((start, y - 1))
            start = None
    if start is not None:
        bands.append((start, h - 1))
    lines.append("dark_bands=%d" % len(bands))
    for i, (y0, y1) in enumerate(bands):
        xs = []
        for y in range(y0, y1 + 1):
            for x in range(w):
                r, g, b = px[x, y]
                if r < 95 and g < 95 and b < 95:
                    xs.append(x)
        lines.append("band%d y=%d..%d h=%d x=%d..%d width=%d dark=%d" % (
            i, y0, y1, y1 - y0 + 1, min(xs), max(xs), max(xs) - min(xs) + 1, len(xs)))

    # Print compact row profile for the lower half (where body text lives).
    lines.append("row_profile_lower_half:")
    for y in range(h // 2, h, 5):
        lines.append("y=%d dark=%d" % (y, dark_rows[y]))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
