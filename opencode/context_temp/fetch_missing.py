import time
import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\kards_builder_ref\assets")
missing = [
    "Templates/Units/fighter_2.png",
    "Templates/Units/infantry.png",
    "Templates/Units/infantry_2.png",
    "Templates/Units/tank.png",
    "Templates/Units/tank_2.png",
]
for path in missing:
    target = OUT / path
    if target.exists() and target.stat().st_size > 10000:
        print("HAS", path, target.stat().st_size)
        continue
    urls = [
        "https://cdn.jsdelivr.net/gh/Babaika328/KARDS-Card-Builder@main/" + path,
        "https://raw.githubusercontent.com/Babaika328/KARDS-Card-Builder/master/" + path,
        "https://raw.githubusercontent.com/Babaika328/KARDS-Card-Builder/main/" + path,
    ]
    for url in urls:
        for attempt in range(2):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=90) as resp:
                    data = resp.read()
                if len(data) > 10000:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
                    print("OK", path, len(data), url.split("/")[2])
                    break
            except Exception as exc:
                print("RETRY", path, url.split("/")[2], type(exc).__name__)
                time.sleep(2)
        else:
            continue
        break
    else:
        print("STILL_MISSING", path)
