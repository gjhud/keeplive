import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.diy_card as dc

FONT_DIR = ROOT / "bilikards" / "fonts"
for filename in ("kards_card_font.ttf", "kards_card_number.ttf"):
    f = TTFont(str(FONT_DIR / filename))
    fam = f["name"].getDebugName(1)
    print("FONT_NAME", filename, fam, "size=", (FONT_DIR / filename).stat().st_size)

print("CN_FONTS", dc.CN_FONTS)
print("NUM_FONTS", dc.NUM_FONTS)
for kind in ("cn", "num"):
    font = dc._font(28, kind)
    print("LOADED", kind, getattr(font, "path", None))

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
out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\font_final_test.png")
out.write_bytes(png)
print("RENDER_OK", len(png), Image.open(out).size)
