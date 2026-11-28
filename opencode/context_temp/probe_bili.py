import asyncio
import sys

import aiohttp

sys.path.insert(0, r"C:\Users\Administrator\Documents\默认项目\data\plugins")
from bilikards.dynamic_fetch import UA

UID = "2127596945"
MOBILE_UA = (
    "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
)

URLS = [
    ("legacy_history", "https://api.vc.bilibili.com/dynamic_svr/v1/dynamic_svr/space_history", {"host_uid": UID, "offset": 0, "need_top": 0, "platform": "web"}),
    ("polymer_plain", "https://api.bilibili.com/x/polymer/web-dynamic/v1/feed/space", {"host_mid": UID, "timezone_offset": "-480", "offset": "", "features": "itemOpusStyle"}),
    ("space_dynamic_list", "https://api.bilibili.com/x/space/dynamic/list", {"uid": UID}),
    ("opus_feed", "https://api.bilibili.com/x/polymer/web-dynamic/v1/feed/space", {"host_mid": UID, "offset": "", "type": "dynamic"}),
]


async def probe(session, name, url, params, ua):
    try:
        async with session.get(
            url,
            params=params,
            headers={"User-Agent": ua, "Referer": f"https://space.bilibili.com/{UID}/dynamic"},
            timeout=aiohttp.ClientTimeout(total=15),
        ) as resp:
            text = await resp.text()
            print(f"{name}: status={resp.status} body={text[:220]!r}")
    except Exception as exc:
        print(f"{name}: error={type(exc).__name__} {exc}")


async def main():
    async with aiohttp.ClientSession() as session:
        for name, url, params in URLS:
            await probe(session, name + "/desktop", url, params, UA)
        for name, url, params in URLS:
            await probe(session, name + "/mobile", url, params, MOBILE_UA)


asyncio.run(main())
