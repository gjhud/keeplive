import base64
import json
import re
import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_keepalive_remote.txt")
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
commit = fetch(BASE + "/commits/" + sha)
lines.append("COMMIT_MSG " + commit["commit"]["message"].splitlines()[0])
lines.append("COMMIT_FILES " + str(len(commit.get("files", []))))

tree = fetch(BASE + "/git/trees/" + sha + "?recursive=1")
paths = [i["path"] for i in tree["tree"] if i["type"] == "blob"]
lines.append("TREE_BLOBS %d" % len(paths))

required = [
    "MANIFEST.md",
    "RESTORE.md",
    "astrbot/config/cmd_config.json",
    "astrbot/config/bilikards_config.json",
    "astrbot/config/opencode_bridge_config.json",
    "astrbot/config/watch_mode_config.json",
    "astrbot/plugins/bilikards/main.py",
    "astrbot/plugins/opencode_bridge/main.py",
    "astrbot/plugins/watchmode/main.py",
    "astrbot/plugin_data/bilikards/diy_cards.json",
    "astrbot/plugin_data/bilikards/deck_cards.json",
    "astrbot/plugin_data/bilikards/deck_card_cache/101_infantry_regiment.webp",
    "astrbot/plugin_data/bilikards/deck_images/deck_4c326dc5ca86f9f4_cards.jpg",
    "opencode/config/service.json",
    "opencode/context/opencode.db",
    "opencode/context/opencode.db-wal",
    "opencode/install/package.json",
    "opencode/install/opencode.ps1",
]
for rel in required:
    lines.append("REQUIRED %s %s" % (rel, rel in paths))

for prefix, expected in [
    ("astrbot/plugin_data/bilikards/deck_card_cache/", 1646),
    ("astrbot/plugin_data/bilikards/deck_images/", 151),
    ("astrbot/plugin_data/bilikards/deck_card_thumbs/", 4),
]:
    found = sum(1 for p in paths if p.startswith(prefix))
    lines.append("COUNT %s %d expected=%d" % (prefix, found, expected))

forbidden = [
    "astrbot/scripts/github_ssh_key.txt",
    "astrbot/plugins/bilikards/assets",
    "astrbot/plugins/bilikards/fonts",
]
for rel in forbidden:
    exists = any(p == rel or p.startswith(rel + "/") for p in paths)
    lines.append("FORBIDDEN %s %s" % (rel, exists))

PAT = re.compile(
    r"(BEGIN [A-Z ]*PRIVATE KEY|<REDACTED>|"
    r"<REDACTED>|"
    r"<REDACTED>|"
    r"<REDACTED>|pbkdf2_sha256\$|sk-[A-Za-z0-9_-]{20,})"
)
# Spot-check the highest-risk text files from the remote.
checks = [
    "astrbot/config/cmd_config.json",
    "opencode/config/service.json",
    "astrbot/config/bilikards_config.json",
    "astrbot/config/opencode_bridge_config.json",
    "astrbot/config/watch_mode_config.json",
]
for rel in checks:
    obj = fetch(BASE + "/contents/" + rel + "?ref=main")
    text = base64.b64decode(obj["content"]).decode("utf-8", errors="replace")
    lines.append("REMOTE_SECRET %s %s" % (rel, "HIT" if PAT.search(text) else "CLEAN"))
    if rel.endswith("cmd_config.json") or rel.endswith("service.json"):
        lines.append("REMOTE_REDACTED %s %d" % (rel, text.count("<REDACTED>")))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "SHA", sha[:7], "BLOBS", len(paths))
