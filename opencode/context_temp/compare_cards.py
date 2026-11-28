import json
import subprocess
from pathlib import Path

CLONE = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\bilikards_upstream")
g = r"C:\Program Files\Git\cmd\git.exe"
old = subprocess.check_output([g, "-C", str(CLONE), "show", "HEAD:deck_cards.json"])
old_data = json.loads(old.decode("utf-8"))
new_data = json.loads((CLONE / "deck_cards.json").read_text(encoding="utf-8"))
old_ids = set(old_data["cards"])
new_ids = set(new_data["cards"])
out = [
    "OLD_COUNT %d NEW_COUNT %d" % (len(old_ids), len(new_ids)),
    "REMOVED_IN_LIVE %s" % sorted(old_ids - new_ids),
    "ADDED_IN_LIVE %s" % sorted(new_ids - old_ids),
]
for key in sorted(old_ids - new_ids):
    out.append("REMOVED_ROW %s %s" % (key, json.dumps(old_data["cards"][key], ensure_ascii=False)[:300]))
Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\compare_cards.txt").write_text(
    "\n".join(out), encoding="utf-8")
print("WROTE", "removed", len(old_ids - new_ids), "added", len(new_ids - old_ids))
