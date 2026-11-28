import sys
from pathlib import Path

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
(OUT / "name_unit_before.png").write_bytes(ct.render_template_png(unit, None))
(OUT / "name_order_before.png").write_bytes(ct.render_template_png(order, None))
print("BASELINE_OK", (OUT / "name_unit_before.png").stat().st_size,
      (OUT / "name_order_before.png").stat().st_size)
