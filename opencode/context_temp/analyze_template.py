from pathlib import Path

import numpy as np
from PIL import Image

p = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\kards_builder_ref\assets\Templates\Units\tank.png")
im = Image.open(p).convert("RGBA")
a = np.array(im)
alpha = a[:, :, 3]
print("SIZE", im.size, "ALPHA_BBOX", im.getbbox())
ys, xs = np.where(alpha > 8)
print("CONTENT_BBOX", xs.min(), ys.min(), xs.max(), ys.max())

# Row/column coverage of opaque pixels
row_cov = (alpha > 8).sum(axis=1)
col_cov = (alpha > 8).sum(axis=0)
print("ROW_HIGH", [(i, int(row_cov[i])) for i in range(0, 650, 50)])
print("COL_HIGH", [(i, int(col_cov[i])) for i in range(0, 650, 50)])

# ASCII alpha map, downsample 13x13 -> 50x50
small = np.array(im.resize((50, 50), Image.Resampling.BOX))
chars = []
for y in range(50):
    line = ""
    for x in range(50):
        r, g, b, al = small[y, x]
        if al < 20:
            line += " "
        elif r > 200 and g > 200 and b > 200:
            line += "#"
        elif r < 80 and g < 80 and b < 80:
            line += "@"
        else:
            line += "."
    chars.append(line)
print("ASCII")
print("\n".join(chars))
