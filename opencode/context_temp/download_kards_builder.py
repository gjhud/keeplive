import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\kards_builder_ref")
OUT.mkdir(parents=True, exist_ok=True)
zip_path = OUT / "KARDS-Card-Builder.zip"
url = "https://github.com/Babaika328/KARDS-Card-Builder/archive/refs/heads/main.zip"
if not zip_path.exists() or zip_path.stat().st_size < 1000000:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = resp.read()
    zip_path.write_bytes(data)
    print("DOWNLOADED", len(data))
else:
    print("CACHED", zip_path.stat().st_size)

import zipfile

with zipfile.ZipFile(zip_path) as zf:
    infos = zf.infolist()
    print("ENTRIES", len(infos))
    for info in infos:
        name = info.filename
        if "/Templates/" in name or "/Fonts/" in name:
            print("ASSET", name, info.file_size)
