import asyncio
import hashlib
import sys
import time
import urllib.parse

import aiohttp

sys.path.insert(0, r"C:\Users\Administrator\Documents\默认项目\data\plugins")
from bilikards.dynamic_fetch import MIXIN_KEY_ENC_TAB, NAV, SPACE_FEED, UA


async def main():
    headers = {"User-Agent": UA, "Referer": "https://www.bilibili.com/"}
    async with aiohttp.ClientSession(headers=headers) as session:
        async with session.get("https://api.bilibili.com/x/frontend/finger/spi") as resp:
            spi = await resp.json()
        print("spi:", spi)
        data = spi.get("data") or {}
        b3, b4 = data.get("b_3"), data.get("b_4")

        async with session.get(NAV, headers={**headers, "Referer": "https://space.bilibili.com/2127596945/"}) as resp:
            nav = await resp.json()
        wbi = ((nav.get("data") or {}).get("wbi_img") or {})
        raw = wbi.get("img_url", "").rsplit("/", 1)[-1].split(".")[0] + wbi.get("sub_url", "").rsplit("/", 1)[-1].split(".")[0]
        key = "".join(raw[i] for i in MIXIN_KEY_ENC_TAB)[:32]
        params = {
            "host_mid": "2127596945", "timezone_offset": "-480", "features": "itemOpusStyle",
            "offset": "", "web_location": "333.999", "platform": "web", "wts": int(time.time()),
        }
        q = {k: "".join(ch for ch in str(v) if ch not in "!'()*") for k, v in params.items()}
        q["w_rid"] = hashlib.md5((urllib.parse.urlencode(sorted(q.items())) + key).encode()).hexdigest()
        feed_headers = {
            **headers,
            "Referer": "https://space.bilibili.com/2127596945/dynamic",
            "Origin": "https://space.bilibili.com",
            "Accept": "application/json, text/plain, */*",
            "Cookie": f"buvid3={b3}; buvid4={b4}; b_nut={int(time.time())}",
        }
        async with session.get(SPACE_FEED, params=q, headers=feed_headers) as resp:
            text = await resp.text()
            print("feed status:", resp.status)
            print("feed body:", text[:300])


asyncio.run(main())
