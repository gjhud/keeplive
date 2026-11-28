from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode")
before = np.array(Image.open(OUT / "num_before.png").convert("RGB"), dtype=np.int16)
after = np.array(Image.open(OUT / "num_after.png").convert("RGB"), dtype=np.int16)


def centroid_y(image, box, color, tol=28):
    x0, y0, x1, y1 = box
    crop = image[y0:y1, x0:x1]
    dist = np.abs(crop - np.array(color, dtype=np.int16)).max(axis=2)
    ys, xs = np.where(dist <= tol)
    if not len(ys):
        return None, 0
    return float(ys.mean() + y0), len(ys)


regions = [
    ("COST", (15, 25, 65, 95), (181, 185, 165)),
    ("ATTACK", (110, 485, 155, 550), (191, 197, 183)),
    ("DEFENSE", (355, 485, 395, 550), (196, 201, 187)),
]
for label, box, color in regions:
    yb, nb = centroid_y(before, box, color)
    ya, na = centroid_y(after, box, color)
    shift = None if yb is None or ya is None else round(yb - ya, 2)
    print(label, "BEFORE_Y", yb, "AFTER_Y", ya, "UP_SHIFT_PX", shift, "PIXELS", nb, na)
