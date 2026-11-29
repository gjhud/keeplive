import base64
import json
import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_diy_margin_remote.txt")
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
    "TEXT_EDGE_MARGIN_PX = 5",
    "BODY_MAX_WIDTH = (CARD_BOX[2] - CARD_BOX[0]) - 2 * TEXT_EDGE_MARGIN_PX / OUT_PER_TEMPLATE_X",
    "ORDER_BODY_MAX_SIZE = 26",
    "LATIN_BODY_FACTOR = 1.35",
    "body_width = BODY_MAX_WIDTH",
    "body_size = _adaptive_body_size(draw, description, body_width, text_y,",
    "_draw_body(draw, 325, text_y, description, body_size, body_width,",
]:
    lines.append("MARKER %s %s" % (marker, marker in text))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "SHA", sha[:7])
