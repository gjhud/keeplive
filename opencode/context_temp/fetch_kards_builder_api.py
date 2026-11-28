import base64
import json
import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\kards_builder_ref")
OUT.mkdir(parents=True, exist_ok=True)
API = "https://api.github.com/repos/Babaika328/KARDS-Card-Builder/contents/"
for name in ("README.md", "index.html"):
    try:
        req = urllib.request.Request(API + name, headers={"Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=90) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        raw = base64.b64decode(payload["content"])
        (OUT / name).write_bytes(raw)
        print("OK", name, len(raw), "sha", payload.get("sha"))
    except Exception as exc:
        print("FAIL", name, type(exc).__name__, str(exc)[:160])
