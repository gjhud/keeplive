import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct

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
out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\num_before.png")
out.write_bytes(ct.render_template_png(spec, None))
print("BASELINE", out, out.stat().st_size)
