import sys
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode")
a = np.array(Image.open(OUT / "order_name_before2.png").convert("RGB"), dtype=np.int16)
b = np.array(Image.open(OUT / "order_name_after2.png").convert("RGB"), dtype=np.int16)

for box in ((20, 500, 480, 580), (100, 505, 400, 575), (150, 510, 350, 570), (200, 515, 300, 565)):
    x0, y0, x1, y1 = box
    out = []
    for arr in (a, b):
        crop = arr[y0:y1, x0:x1]
        mask = crop.max(axis=2) < 110
        ys, xs = np.where(mask)
        out.append((round(float(ys.mean() + y0), 3), round(float(xs.mean() + x0), 3), int(mask.sum())))
    print("BOX", box, "BEFORE", out[0], "AFTER", out[1],
          "DY", round(out[1][0] - out[0][0], 3), "DX", round(out[1][1] - out[0][1], 3))
