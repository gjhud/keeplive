import asyncio
import hashlib
import sys
import time
import urllib.parse

import aiohttp

sys.path.insert(0, r"C:\Users\Administrator\Documents\默认项目\data\plugins")
from bilikards.dynamic_fetch import MIXIN_KEY_ENC_TAB, HOME, NAV, SPACE_FEED, UA, DynamicClient


async def main():
    c = DynamicClient(timeout=15)
    await c._ensure()
    print("cookies after home:", [f"{k}={v.value[:24]}" for k, v in c.session.cookie_jar._cookies.items() for v in v.values()] if hasattr(c.session.cookie_jar, "_cookies") else "n/a")
    async with c.session.get(NAV, headers={"User-Agent": UA, "Referer": f"https://space.bilibili.com/{c.uid}/"}) as resp:
        nav = await resp.json()
    print("nav code:", nav.get("code"), "nav msg:", nav.get("message"))
    wbi = ((nav.get("data") or {}).get("wbi_img") or {})
    raw = wbi.get("img_url", "").rsplit("/", 1)[-1].split(".")[0] + wbi.get("sub_url", "").rsplit("/", 1)[-1].split(".")[0]
    key = "".join(raw[i] for i in MIXIN_KEY_ENC_TAB)[:32]
    params = {
        "host_mid": c.uid, "timezone_offset": "-480", "features": "itemOpusStyle",
        "offset": "", "web_location": "333.999", "platform": "web", "wts": int(time.time()),
    }
    q = {k: "".join(ch for ch in str(v) if ch not in "!'()*") for k, v in params.items()}
    q["w_rid"] = hashlib.md5((urllib.parse.urlencode(sorted(q.items())) + key).encode()).hexdigest()
    headers = {
        "User-Agent": UA,
        "Referer": f"https://space.bilibili.com/{c.uid}/dynamic",
        "Origin": "https://space.bilibili.com",
        "Accept": "application/json, text/plain, */*",
        "Cookie": "buvid3=" + "".join(str(x) for x in range(10)) + "infoc; b_nut=" + str(int(time.time())),
    }
    async with c.session.get(SPACE_FEED, params=q, headers=headers) as resp:
        print("feed status:", resp.status)
        print("feed body:", (await resp.text())[:300])
    await c.close()


asyncio.run(main())
