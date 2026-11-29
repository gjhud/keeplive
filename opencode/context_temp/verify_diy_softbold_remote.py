import base64
import json
import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_diy_softbold_remote.txt")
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
    "NAME_SOFT_BOLD_ALPHA = 85",
    "soft_bold_alpha=0",
    "soft_bold_alpha=NAME_SOFT_BOLD_ALPHA",
    "image.alpha_composite(overlay)",
    "BODY_MAX_SIZE = 30",
    "body_lift = 10 / OUT_PER_TEMPLATE_Y",
]:
    lines.append("MARKER %s %s" % (marker, marker in text))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "SHA", sha[:7])
