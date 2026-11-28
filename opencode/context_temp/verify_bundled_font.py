import importlib.util
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.diy_card as dc

print("CN_FONTS", dc.CN_FONTS)
print("NUM_FONTS", dc.NUM_FONTS)
for kind in ("cn", "num"):
    font = dc._font(28, kind)
    print("LOADED", kind, "path=", getattr(font, "path", None), "type=", type(font).__name__)

spec = {
    "name": "闪电部队",
    "name_en": "Lightning Forces",
    "faction": "Germany",
    "card_type": "tank",
    "rarity": "Elite",
    "cost": 3,
    "attack": 4,
    "defense": 2,
    "description": "闪击，部署时抽一张牌",
    "keywords": ["闪击"],
}
png = dc.render_card_png(spec, None)
out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\font_render_test.png")
out.write_bytes(png)
from PIL import Image
im = Image.open(out)
print("RENDER_OK", len(png), im.size)
