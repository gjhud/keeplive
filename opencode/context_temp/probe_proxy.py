import asyncio
import urllib.parse

import aiohttp

FEED = (
    "https://api.bilibili.com/x/polymer/web-dynamic/v1/feed/space"
    "?host_mid=2127596945&timezone_offset=-480&features=itemOpusStyle&offset="
    "&web_location=333.999&platform=web"
)

URLS = [
    ("rsshub", "https://rsshub.app/bilibili/user/dynamic/2127596945"),
    ("rsshub2", "https://rsshub.rssforever.com/bilibili/user/dynamic/2127596945"),
    ("allorigins", "https://api.allorigins.win/raw?url=" + urllib.parse.quote(FEED, safe="")),
    ("codetabs", "https://api.codetabs.com/v1/proxy?quest=" + urllib.parse.quote(FEED, safe="")),
]


async def main():
    async with aiohttp.ClientSession() as session:
        for name, url in URLS:
            try:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=20)) as resp:
                    text = await resp.text()
                    print(f"{name}: status={resp.status} len={len(text)} body={text[:260]!r}")
            except Exception as exc:
                print(f"{name}: error={type(exc).__name__} {exc}")


asyncio.run(main())
