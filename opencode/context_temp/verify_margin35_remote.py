import base64
import json
import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_margin35_remote.txt")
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
    "TEXT_EDGE_MARGIN_PX = 35",
    "LATIN_BODY_FACTOR = 0.575",
    "LATIN_BASELINE_LIFT = -12",
    "Franklin Gothic Book Regular.ttf",
    "latin_book=latin_factor != 1.0",
    "ch_y = y - baseline_lift if ord(ch) <= 0x2E80 else y",
]:
    lines.append("MARKER %s %s" % (marker, marker in text))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "SHA", sha[:7])
