import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\num_after.png")
spec = {
    "name": "闪电部队",
    "faction": "Germany",
    "card_type": "tank",
    "rarity": "Elite",
    "cost": 3,
    "attack": 4,
    "defense": 2,
    "description": "闪击，部署时抽一张牌",
    "keywords": ["闪击"],
}
OUT.write_bytes(ct.render_template_png(spec, None))
print("AFTER", OUT.stat().st_size)

before = np.array(Image.open(OUT.with_name("num_before.png")).convert("RGB"), dtype=np.int16)
after = np.array(Image.open(OUT).convert("RGB"), dtype=np.int16)
diff = np.abs(after - before).max(axis=2) > 12
ys, xs = np.where(diff)
print("DIFF_PIXELS", len(ys), "Y_RANGE", (int(ys.min()), int(ys.max())))

for label, lo, hi in (("COST", 30, 110), ("STATS", 480, 570)):
    region = diff[lo:hi]
    yy, xx = np.where(region)
    if len(yy):
        print(label, "CHANGED", len(yy), "Y", (int(yy.min() + lo), int(yy.max() + lo)),
              "X", (int(xx.min()), int(xx.max())))
    else:
        print(label, "NO_CHANGE")
