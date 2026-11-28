import os
import urllib.request

for key in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "NO_PROXY"):
    print("ENV", key, os.environ.get(key))

urls = [
    "https://api.github.com/repos/Babaika328/KARDS-Card-Builder",
    "https://api.github.com/repos/Babaika328/KARDS-Card-Builder/contents/index.html",
    "https://raw.githubusercontent.com/Babaika328/KARDS-Card-Builder/master/README.md",
    "https://github.com/Babaika328/KARDS-Card-Builder/archive/refs/heads/main.zip",
]
for url in urls:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = resp.read()
        print("OK", url, len(data))
    except Exception as exc:
        print("FAIL", url, type(exc).__name__, str(exc)[:120])
