import asyncio
import hashlib
import sys
import time
import urllib.parse

sys.path.insert(0, r"C:\Users\Administrator\Documents\默认项目\data\plugins")

import aiohttp

from bilikards.dynamic_fetch import (
    MIXIN_KEY_ENC_TAB,
    NAV,
    SPACE_FEED,
    UA,
    DynamicClient,
)


async def main():
    c = DynamicClient(timeout=15)
    await c._ensure()
    try:
        key = await c._get_mixin_key()
        print("mixin key:", key)
    except Exception as exc:
        print("mixin error:", type(exc).__name__, exc)
        key = ""

    params = {
        "host_mid": c.uid,
        "timezone_offset": "-480",
        "features": "itemOpusStyle",
        "offset": "",
        "web_location": "333.999",
        "platform": "web",
        "wts": int(time.time()),
    }
    query = {
        k: "".join(ch for ch in str(v) if ch not in "!'()*")
        for k, v in params.items()
    }
    encoded = urllib.parse.urlencode(sorted(query.items()))
    query["w_rid"] = hashlib.md5((encoded + key).encode()).hexdigest()
    headers = {
        "User-Agent": UA,
        "Referer": f"https://space.bilibili.com/{c.uid}/dynamic",
        "Origin": "https://space.bilibili.com",
        "Accept": "application/json, text/plain, */*",
    }
    async with c.session.get(SPACE_FEED, params=query, headers=headers, timeout=c.timeout) as resp:
        text = await resp.text()
        print("feed status:", resp.status)
        print("feed body:", text[:800])
    await c.close()


asyncio.run(main())
