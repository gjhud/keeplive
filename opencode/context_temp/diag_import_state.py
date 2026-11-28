import json
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.data_paths as dp
import bilikards.web_api as wa

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\import_state_report.txt")
lines = []

cards_path = dp.DATA_DIR / "deck_cards.json"
data = json.loads(cards_path.read_text(encoding="utf-8"))
cards = data.get("cards", {})
lines.append("CARD_TABLE_PATH %s" % cards_path)
lines.append("CARD_COUNT %d" % len(cards))
lines.append("META %s" % json.dumps(data.get("meta", {}), ensure_ascii=False)[:200])
diy_ids = sorted(k for k in cards if str(k).upper().startswith("DIY-"))
lines.append("DIY_TEMP_IDS %d %s" % (len(diy_ids), diy_ids[:20]))

thumbs = sorted(dp.THUMB_DIR.glob("*.jpg")) if dp.THUMB_DIR.exists() else []
lines.append("THUMB_DIR %s" % dp.THUMB_DIR)
lines.append("THUMB_COUNT %d" % len(thumbs))
for t in thumbs[:10]:
    lines.append("  %s %d bytes" % (t.name, t.stat().st_size))

bak = sorted(cards_path.parent.glob("deck_cards.json.bak.*"))
lines.append("CARD_TABLE_BACKUPS %d latest=%s" % (len(bak), bak[-1].name if bak else "NONE"))

for name in ("pending_imports.json", "temp_import_ids.json"):
    p = dp.DATA_DIR / name
    lines.append("%s %s" % (
        name, p.read_text(encoding="utf-8")[:200] if p.exists() else "MISSING"))

lines.append("DEFAULT_VISION_PROVIDER %s" % wa.DEFAULT_VISION_PROVIDER)
lines.append("VISION_MAX_ATTEMPTS %s" % getattr(wa, "VISION_MAX_ATTEMPTS", "?"))
lines.append("PENDING_IMPORT_TTL_SECONDS 60")

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "LINES", len(lines))
