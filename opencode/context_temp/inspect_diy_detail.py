import json
from pathlib import Path

PD = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards")
data = json.loads((PD / "deck_cards.json").read_text("utf-8"))
cards = data["cards"]
caches = PD / "deck_card_cache"
thumbs = PD / "deck_card_thumbs"

for k, v in cards.items():
    if not k.upper().startswith("DIY"):
        continue
    cid = v[0]
    print("KEY", k, "INTERNAL_ID", cid, "NAME", v[1])
    for d in (caches, thumbs):
        hits = [f.name for f in d.iterdir() if cid.lower() in f.name.lower()]
        print("  CACHE_HITS", d.name, hits)
