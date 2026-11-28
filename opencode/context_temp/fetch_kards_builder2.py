import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\kards_builder_ref")
OUT.mkdir(parents=True, exist_ok=True)
BASE = "https://raw.githubusercontent.com/Babaika328/KARDS-Card-Builder/master/"
for name in ("README.md", "index.html"):
    try:
        req = urllib.request.Request(BASE + name, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = resp.read()
        (OUT / name).write_bytes(data)
        print("OK", name, len(data))
    except Exception as exc:
        print("FAIL", name, type(exc).__name__, str(exc)[:160])
