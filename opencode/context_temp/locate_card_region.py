from pathlib import Path

from PIL import Image

SRC = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\temp\media_image_20261129122006641_5988.png"
)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\locate_card_region.txt")
lines = []
with Image.open(SRC) as im:
    rgb = im.convert("RGB")
    w, h = rgb.size
    px = rgb.load()
    lines.append("size=%dx%d" % (w, h))

    # 20x20 cell grid: average luminance and beige-pixel count.
    cell = 20
    gw, gh = w // cell, h // cell
    luma_rows = []
    beige_rows = []
    for gy in range(gh):
        lrow, brow = [], []
        for gx in range(gw):
            vals, beige = [], 0
            for y in range(gy * cell, (gy + 1) * cell):
                for x in range(gx * cell, (gx + 1) * cell):
                    r, g, b = px[x, y]
                    vals.append((r * 299 + g * 587 + b * 114) // 1000)
                    if 150 <= r <= 220 and 140 <= g <= 200 and 110 <= b <= 170 and r >= g >= b:
                        beige += 1
            avg = sum(vals) // len(vals)
            lrow.append(" .:-=+*#%@"[min(9, avg * 10 // 256)])
            brow.append(min(9, beige * 10 // 200))
        luma_rows.append("".join(lrow))
        beige_rows.append("".join(str(v) for v in brow))
    lines.append("luma grid 20px/cell:")
    lines.extend(luma_rows)
    lines.append("beige grid 20px/cell (0-9):")
    lines.extend(beige_rows)

    # Bounding box of bright/beige pixels.
    bright = [(x, y) for y in range(h) for x in range(w)
              if (lambda r, g, b: (r * 299 + g * 587 + b * 114) // 1000 > 145)(*px[x, y])]
    if bright:
        xs = [p[0] for p in bright]
        ys = [p[1] for p in bright]
        lines.append("bright_bbox x=%d..%d y=%d..%d count=%d" % (
            min(xs), max(xs), min(ys), max(ys), len(bright)))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
