import sys
import tracemalloc
from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct
import bilikards.diy_card as dc

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\template_render_test.png")
print("AVAILABLE", ct.available())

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
    "keywords": ["闪击", "守护"],
}

tracemalloc.start()
png = dc.render_card_png(spec, None)
current, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
OUT.write_bytes(png)
print("NO_ART_PNG", len(png), Image.open(OUT).size)
print("MEM_NO_ART_MB", round(current / 1048576, 2), round(peak / 1048576, 2))

art = Image.new("RGB", (800, 600), (90, 120, 160))
tracemalloc.start()
png2 = dc.render_card_png(spec, art)
current2, peak2 = tracemalloc.get_traced_memory()
tracemalloc.stop()
OUT.with_name("template_render_with_art.png").write_bytes(png2)
print("WITH_ART_PNG", len(png2), Image.open(OUT.with_name("template_render_with_art.png")).size)
print("MEM_WITH_ART_MB", round(current2 / 1048576, 2), round(peak2 / 1048576, 2))
