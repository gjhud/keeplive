import json
from pathlib import Path

p = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards\diy_cards.json")
data = json.loads(p.read_text(encoding="utf-8"))
out = ["COUNT %d" % len(data)]
for item in data:
    out.append("CARD " + json.dumps(item, ensure_ascii=False)[:200])
Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\store_check.txt").write_text("\n".join(out), encoding="utf-8")
print("WROTE store_check.txt")
