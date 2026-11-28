import json
import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\remote_verify.txt")
base = "https://api.github.com/repos/gjhud/astrbot_plugin_bili_kards"
lines = []


def fetch(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "opencode", "Accept": "application/vnd.github+json"}
    )
    return json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))


branch = fetch(base + "/branches/main")
lines.append("BRANCH main SHA %s" % branch["commit"]["sha"])

commit = fetch(base + "/commits/8f744c1")
lines.append("COMMIT_SHA %s" % commit["sha"])
lines.append("COMMIT_MSG %s" % commit["commit"]["message"].splitlines()[0])
lines.append("COMMIT_FILES %d" % len(commit.get("files", [])))
for item in commit.get("files", [])[:20]:
    lines.append("  %s %s" % (item["status"], item["filename"]))

import base64
meta_obj = fetch(base + "/contents/metadata.yaml?ref=main")
meta = base64.b64decode(meta_obj["content"]).decode("utf-8")
lines.append("REMOTE_VERSION_LINE %s" % [
    line for line in meta.splitlines() if line.startswith("version:")
][0])

tree = fetch(base + "/git/trees/main?recursive=1")
names = [item["path"] for item in tree.get("tree", []) if item["type"] == "blob"]
lines.append("REMOTE_HAS_DIY %s" % ("views/diy_editor/index.html" in names))
lines.append("REMOTE_HAS_CARD_TEMPLATE %s" % ("card_template.py" in names))
lines.append("REMOTE_HAS_CHANGELOG %s" % ("CHANGELOG.md" in names))
lines.append("REMOTE_ASSETS_COUNT %d" % len([n for n in names if n.startswith("assets/")]))
lines.append("REMOTE_FONTS_COUNT %d" % len([n for n in names if n.startswith("fonts/")]))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "SHA", branch["commit"]["sha"][:7])
