import asyncio
import hashlib
import sys
import time
import urllib.parse
from pathlib import Path

import aiohttp

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(ROOT / "data" / "plugins"))
from bilikards import dynamic_fetch as df

UID = "2127596945"
UA = df.UA
HDR = {
    "User-Agent": UA,
    "Referer": f"https://space.bilibili.com/{UID}/dynamic",
    "Origin": "https://space.bilibili.com",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-site",
}


def signed(mixin):
    p = {
        "host_mid": UID,
        "timezone_offset": "-480",
        "features": "itemOpusStyle",
        "offset": "",
        "web_location": "333.999",
        "platform": "web",
        "wts": int(time.time()),
    }
    q = {k: "".join(c for c in str(v) if c not in "!'()*") for k, v in p.items()}
    q["w_rid"] = hashlib.md5((urllib.parse.urlencode(sorted(q.items())) + mixin).encode()).hexdigest()
    return q


async def main():
    async with aiohttp.ClientSession(headers={"User-Agent": UA}) as sess:
        async with sess.get(df.HOME, timeout=aiohttp.ClientTimeout(total=15)) as r:
            await r.read()
        spi = {}
        try:
            async with sess.get("https://api.bilibili.com/x/frontend/finger/spi", timeout=aiohttp.ClientTimeout(total=15)) as r:
                spi = (await r.json()).get("data") or {}
        except Exception as exc:
            print("spi fail", exc, flush=True)
        print("spi", {k: str(v)[:20] for k, v in spi.items()}, flush=True)

        cookies = {c.key: c.value for c in sess.cookie_jar}
        print("cookies before", list(cookies), flush=True)
        if spi.get("b_3"):
            cookies["buv2"] = spi["b_3"]
        if spi.get("b_4"):
            cookies["buvid4"] = spi["b_4"]
        cookie_header = "; ".join(f"{k}={v}" for k, v in cookies.items() if v)
        mixin = await df.DynamicClient(uid=UID, cache_ttl=0)._get_mixin_key()
        q = signed(mixin)

        variants = [
            ("spi-cookie", dict(HDR, Cookie=cookie_header)),
            ("spi-cookie-full", dict(HDR, Cookie=cookie_header, **{"sec-ch-ua": '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"', "sec-ch-ua-mobile": "?0", "sec-ch-ua-platform": '"Windows"'})),
        ]
        for name, headers in variants:
            async with sess.get(df.SPACE_FEED, params=q, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as r:
                body = await r.text()
                print("FEED", name, "status", r.status, "body", body[:220].replace("\n", " "), flush=True)

        async with sess.get(f"https://space.bilibili.com/{UID}/dynamic", headers=HDR, timeout=aiohttp.ClientTimeout(total=15)) as r:
            raw = r.headers.getall("Set-Cookie", [])
            await r.read()
        print("space status", r.status, flush=True)
        token = ""
        for line in raw:
            if "X-BILI-SEC-TOKEN" in line:
                token = line.split(";", 1)[0].split("=", 1)[1]
                print("token", token[:80], flush=True)
        if token:
            for name, headers in (
                ("token-cookie", dict(HDR, Cookie=cookie_header + f"; X-BILI-SEC-TOKEN={token}")),
                ("token-header", dict(HDR, Cookie=cookie_header, **{"X-BILI-SEC-TOKEN": token})),
            ):
                async with sess.get(df.SPACE_FEED, params=signed(mixin), headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as r:
                    body = await r.text()
                    print("FEED", name, "status", r.status, "body", body[:220].replace("\n", " "), flush=True)


asyncio.run(main())
