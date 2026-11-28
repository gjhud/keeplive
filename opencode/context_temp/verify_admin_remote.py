import base64
import json
import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_admin_remote.txt")
BASE = "https://api.github.com/repos/gjhud/astrbot_plugin_bili_kards"
lines = []


def fetch(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "opencode", "Accept": "application/vnd.github+json"}
    )
    return json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))


branch = fetch(BASE + "/branches/main")
lines.append("BRANCH_SHA %s" % branch["commit"]["sha"])
commit = fetch(BASE + "/commits/dbb65ac")
lines.append("COMMIT_MSG %s" % commit["commit"]["message"].splitlines()[0])
lines.append("COMMIT_FILES %d" % len(commit.get("files", [])))
for item in commit.get("files", []):
    lines.append("  %s %s" % (item["status"], item["filename"]))

for name in ("main.py", "data_paths.py", "README.md", "help.txt", "CHANGELOG.md"):
    obj = fetch(BASE + "/contents/" + name + "?ref=main")
    text = base64.b64decode(obj["content"]).decode("utf-8")
    if name == "main.py":
        lines.append("MAIN_HAS_GATE %s" % ("def _require_admin(" in text))
        lines.append("MAIN_HAS_REVIEW %s" % ("async def _manual_review_approve" in text))
        lines.append("MAIN_HAS_TOOLS %s" % ('@llm_tool(name="kards_approve")' in text))
    elif name == "data_paths.py":
        lines.append("DATA_HAS_REVIEW_FILE %s" % ("ADMIN_REVIEW_FILE" in text))
    elif name == "README.md":
        lines.append("README_HAS_SECTION %s" % ("管理员权限与审核流程" in text))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "SHA", branch["commit"]["sha"][:7])
