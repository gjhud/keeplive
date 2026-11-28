import json
from pathlib import Path

PD = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards")
PL = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")

for label, p in (("RUNTIME", PD / "deck_cards.json"), ("PLUGIN", PL / "deck_cards.json")):
    data = json.loads(p.read_text("utf-8"))
    cards = data.get("cards", {})
    diy = {k: v for k, v in cards.items() if k.upper().startswith("DIY")}
    print("===", label, p)
    print("META_COUNT", data.get("meta", {}).get("count"), "ACTUAL", len(cards), "DIY", len(diy))
    for k, v in diy.items():
        print("DIY", k, "|", v[1] if len(v) > 1 else v)

for label, p in (("ALIASES", PD / "card_aliases.json"), ("PENDING", PD / "pending_imports.json")):
    print("===", label, p)
    print(p.read_text("utf-8")[:2000])

for dname in ("deck_card_cache", "deck_card_thumbs", "deck_images"):
    d = PD / dname
    hits = [f.name for f in d.iterdir() if "DIY" in f.name.upper()] if d.exists() else []
    print("IMGDIR", dname, "TOTAL", len(list(d.iterdir())) if d.exists() else 0, "DIY_HITS", len(hits))
    for h in hits[:40]:
        print("IMGFILE", h)
