import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(ROOT / "data" / "plugins"))
from bilikards import deck_code, deck_image, manual_deck

matches = manual_deck.search_cards("78", limit=0)
print("matches:", matches[:10])
items = []
for import_id in matches:
    info = deck_code.CARDS.get(import_id)
    if not info:
        continue
    items.append({"id": import_id, "card_id": info[0], "name": info[1] or info[2] or import_id, "faction": info[3], "cost": info[6]})
print("items:", items)
path = deck_image.render_search_grid(items, "78", 10, 1, len(matches))
print("path:", path)
print("exists:", path.exists(), "size:", path.stat().st_size)
from PIL import Image
with Image.open(path) as im:
    print("image:", im.size, im.format, im.mode)
