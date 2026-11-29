import base64
import json
import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_diy_baseline_remote.txt")
BASE = "https://api.github.com/repos/gjhud/keeplive"
lines = []


def fetch(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "opencode", "Accept": "application/vnd.github+json"}
    )
    return json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8"))


branch = fetch(BASE + "/branches/main")
sha = branch["commit"]["sha"]
lines.append("BRANCH_SHA " + sha)
obj = fetch(BASE + "/contents/astrbot/plugins/bilikards/card_template.py?ref=main")
text = base64.b64decode(obj["content"]).decode("utf-8")
for marker in [
    "TEXT_EDGE_MARGIN_PX = 10",
    "LATIN_BODY_FACTOR = 1.15",
    "LATIN_BASELINE_LIFT = 2",
    "ORDER_BODY_MAX_SIZE = 26",
    "baseline_lift=0.0):",
    "ch_y = y - baseline_lift if ord(ch) <= 0x2E80 else y",
    "baseline_lift=LATIN_BASELINE_LIFT if body_latin_factor != 1.0 else 0.0",
]:
    lines.append("MARKER %s %s" % (marker, marker in text))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "SHA", sha[:7])
