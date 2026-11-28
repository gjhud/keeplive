from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\diag_render_ascii.txt")
arr = np.array(Image.open(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\punct_test.png").convert("RGB"), dtype=np.int16)
# Description band, full width
crop = arr[600:700, 10:490]
mask = crop.max(axis=2) < 130
# Downsample 2x in both axes, mark density
h, w = mask.shape
lines = []
for y in range(0, h, 2):
    row = []
    for x in range(0, w, 2):
        block = mask[y:y + 2, x:x + 2]
        ratio = block.mean()
        row.append("#" if ratio > 0.35 else ("+" if ratio > 0.1 else "."))
    lines.append("".join(row))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "LINES", len(lines))
