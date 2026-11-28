import asyncio
from pathlib import Path

import aiohttp

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
UID = "2127596945"

CANDIDATES = [
    ("old-list", "https://api.bilibili.com/x/v2/dynamic/list", {"host_uid": UID, "offset": 0, "offset_dynamic_id": 0}),
    ("old-all", "https://api.bilibili.com/x/space/dyn/all", {"mid": UID}),
    ("app-dyn", "https://app.bilibili.com/x/v2/space/dynamics", {"mid": UID, "page": 1}),
    ("app-biliapi", "https://app.biliapi.com/x/v2/space/dynamics", {"mid": UID, "page": 1}),
    ("web-dyn-space", "https://api.bilibili.com/x/web-interface/dynamic/space", {"mid": UID}),
    ("wbi-dyn-feed", "https://api.bilibili.com/x/space/wbi/dynamic/feed", {"host_mid": UID}),
    ("opus-list", "https://api.bilibili.com/x/polymer/web-dynamic/v1/feed/space", {"host_mid": UID}),
]


async def main():
    async with aiohttp.ClientSession(headers={"User-Agent": UA}) as sess:
        for name, url, params in CANDIDATES:
            try:
                async with sess.get(url, params=params, headers={"Referer": f"https://space.bilibili.com/{UID}/dynamic"}, timeout=aiohttp.ClientTimeout(total=12)) as r:
                    text = (await r.text())[:180].replace("\n", " ")
                    print(name, r.status, text, flush=True)
            except Exception as exc:
                print(name, "FAIL", type(exc).__name__, str(exc)[:100], flush=True)

asyncio.run(main())
