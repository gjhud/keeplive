from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\kards_builder_ref\assets\Templates\Units")
for name in ("tank.png", "infantry.png", "order.png"):
    p = ROOT / name
    if not p.exists():
        continue
    im = Image.open(p).convert("RGBA")
    a = np.array(im)[:, :, 3]
    solid = a == 255
    rows = np.where(solid.sum(axis=1) > 200)[0]
    cols = np.where(solid.sum(axis=0) > 300)[0]
    print(name, "SOLID_ROWS", (int(rows.min()), int(rows.max())), "SOLID_COLS", (int(cols.min()), int(cols.max())))
    print("  row_counts", [(i, int(solid[i].sum())) for i in range(0, 650, 25)])
