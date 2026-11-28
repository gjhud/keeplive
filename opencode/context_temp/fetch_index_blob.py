import base64
import json
import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\kards_builder_ref")
sha = "2237b1712fb7c5fc4be0a3c42f4bafc38c89a7a1"
url = "https://api.github.com/repos/Babaika328/KARDS-Card-Builder/git/blobs/" + sha
try:
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    raw = base64.b64decode(payload["content"])
    (OUT / "index.html").write_bytes(raw)
    print("OK index.html", len(raw), "encoding", payload.get("encoding"))
except Exception as exc:
    print("FAIL", type(exc).__name__, str(exc)[:200])
