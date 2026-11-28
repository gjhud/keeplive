import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode")

unit = {
    "name": "闪电部队",
    "faction": "Germany",
    "card_type": "tank",
    "rarity": "Elite",
    "cost": 3,
    "attack": 4,
    "defense": 2,
    "description": "闪击，部署时抽一张牌",
}
order = {
    "name": "光影之刃",
    "faction": "Germany",
    "card_type": "order",
    "rarity": "Elite",
    "cost": 2,
    "description": "抽两张牌",
}
(OUT / "name_unit_after.png").write_bytes(ct.render_template_png(unit, None))
(OUT / "name_order_after.png").write_bytes(ct.render_template_png(order, None))


def count_color(path, box, color, tol=26):
    arr = np.array(Image.open(path).convert("RGB"), dtype=np.int16)
    x0, y0, x1, y1 = box
    crop = arr[y0:y1, x0:x1]
    dist = np.abs(crop - np.array(color, dtype=np.int16)).max(axis=2)
    return int((dist <= tol).sum())


unit_box = (110, 25, 410, 85)
order_box = (20, 505, 480, 585)
for label, before, after, box, color in (
    ("UNIT", "name_unit_before.png", "name_unit_after.png", unit_box, (186, 192, 170)),
    ("ORDER", "name_order_before.png", "name_order_after.png", order_box, (68, 71, 77)),
):
    cb = count_color(OUT / before, box, color)
    ca = count_color(OUT / after, box, color)
    print(label, "BEFORE_PX", cb, "AFTER_PX", ca, "GROWTH", round(ca / max(cb, 1), 2))
print("SIZES", (OUT / "name_unit_after.png").stat().st_size,
      (OUT / "name_order_after.png").stat().st_size)
