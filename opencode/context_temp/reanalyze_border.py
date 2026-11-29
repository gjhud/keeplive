from pathlib import Path

from PIL import Image

SRC = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\temp\media_image_20261129122006641_5988.png"
)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\reanalyze_border.txt")
lines = []
with Image.open(SRC) as im:
    rgb = im.convert("RGB")
    w, h = rgb.size
    px = rgb.load()
    lines.append("size=%dx%d" % (w, h))

    col_dark = [sum(1 for y in range(h) if max(px[x, y]) < 45) for x in range(w)]
    row_dark = [sum(1 for x in range(w) if max(px[x, y]) < 45) for y in range(h)]

    full_cols = [x for x, n in enumerate(col_dark) if n >= h * 0.9]
    full_rows = [y for y, n in enumerate(row_dark) if n >= w * 0.9]
    lines.append("cols_dark_ge90pct=%s" % full_cols)
    lines.append("rows_dark_ge90pct=%s" % full_rows)
    lines.append("first12_col_dark=%s" % col_dark[:12])
    lines.append("last12_col_dark=%s" % col_dark[-12:])
    lines.append("first12_row_dark=%s" % row_dark[:12])
    lines.append("last12_row_dark=%s" % row_dark[-12:])

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
