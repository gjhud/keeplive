import base64
import json
import time
import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\kards_builder_ref\assets")
OUT.mkdir(parents=True, exist_ok=True)
API = "https://api.github.com/repos/Babaika328/KARDS-Card-Builder/git/blobs/"

url = "https://api.github.com/repos/Babaika328/KARDS-Card-Builder/git/trees/main?recursive=1"
req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
with urllib.request.urlopen(req, timeout=90) as resp:
    payload = json.loads(resp.read().decode("utf-8"))

assets = [
    item for item in payload["tree"]
    if item.get("type") == "blob"
    and (item["path"].startswith("Templates/") or item["path"].startswith("Fonts/"))
]

ok = 0
for item in assets:
    path = OUT / item["path"]
    if path.exists() and path.stat().st_size == item.get("size"):
        ok += 1
        continue
    path.parent.mkdir(parents=True, exist_ok=True)
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                API + item["sha"], headers={"Accept": "application/vnd.github+json"}
            )
            with urllib.request.urlopen(req, timeout=90) as resp:
                blob = json.loads(resp.read().decode("utf-8"))
            path.write_bytes(base64.b64decode(blob["content"]))
            ok += 1
            break
        except Exception as exc:
            last = exc
            time.sleep(1 + attempt)
    else:
        print("FAIL", item["path"], type(last).__name__, str(last)[:100])

print("DONE", ok, "/", len(assets), "TOTAL_MB", round(
    sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()) / 1048576, 2
))
