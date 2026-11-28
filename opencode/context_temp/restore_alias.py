import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
PD = ROOT / "data" / "plugin_data" / "bilikards"
BACKUP = Path.home() / "Desktop" / "备份" / "diy_cleanup_20261128_185815" / "card_aliases.json"
TARGET = PD / "card_aliases.json"

print("BACKUP_EXISTS", BACKUP.exists())
before = json.loads(BACKUP.read_text("utf-8"))
print("BACKUP_ALIASES", json.dumps(before.get("aliases", {}), ensure_ascii=False))

shutil.copy2(BACKUP, TARGET)
after = json.loads(TARGET.read_text("utf-8"))
print("TARGET_ALIASES", json.dumps(after.get("aliases", {}), ensure_ascii=False))
print("EXACT_MATCH", after == before)
print("DIY_ALIAS_RESTORED", "DIY-xtVsD8" in after.get("aliases", {}))

cards = json.loads((PD / "deck_cards.json").read_text("utf-8"))["cards"]
print("DIY_CARDS_STILL_ZERO", sum(1 for k in cards if str(k).upper().startswith("DIY")) == 0)
print("PENDING_EMPTY", (PD / "pending_imports.json").read_text("utf-8").strip() == "{}")
print("THUMBS", [f.name for f in (PD / "deck_card_thumbs").iterdir()])
