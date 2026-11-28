import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\kards_builder_ref")
OUT.mkdir(parents=True, exist_ok=True)
BASE = "https://raw.githubusercontent.com/Babaika328/KARDS-Card-Builder/main/"
for name in ("README.md", "index.html"):
    url = BASE + name
    try:
        with urllib.request.urlopen(url, timeout=90) as resp:
            data = resp.read()
        target = OUT / name
        target.write_bytes(data)
        print("OK", name, len(data))
    except Exception as exc:
        print("FAIL", name, type(exc).__name__, str(exc)[:200])
