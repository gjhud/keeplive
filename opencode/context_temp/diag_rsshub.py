import asyncio

import aiohttp

UID = "2127596945"
URLS = [
    f"https://rsshub.app/bilibili/user/dynamic/{UID}",
    f"https://rsshub.rssforever.com/bilibili/user/dynamic/{UID}",
    f"https://rsshub.route.pro/bilibili/user/dynamic/{UID}",
]


async def main():
    async with aiohttp.ClientSession() as sess:
        for url in URLS:
            try:
                async with sess.get(url, timeout=aiohttp.ClientTimeout(total=20)) as r:
                    text = (await r.text())[:300].replace("\n", " ")
                    print(url, r.status, text, flush=True)
            except Exception as exc:
                print(url, "FAIL", type(exc).__name__, str(exc)[:120], flush=True)

asyncio.run(main())
