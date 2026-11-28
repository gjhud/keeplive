import json
from pathlib import Path

DATA = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards")
cards = json.loads((DATA / "deck_cards.json").read_text(encoding="utf-8"))["cards"]
for key in list(cards.keys())[:5]:
    print(key, json.dumps(cards[key], ensure_ascii=True)[:500])
print("meta:", json.dumps(json.loads((DATA / "deck_cards.json").read_text(encoding="utf-8")).get("meta", {}), ensure_ascii=True)[:500])
