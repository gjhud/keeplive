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


def sign(p, mixin):
    q = {k: "".join(c for c in str(v) if c not in "!'()*") for k, v in p.items()}
    q["w_rid"] = hashlib.md5((urllib.parse.urlencode(sorted(q.items())) + mixin).encode()).hexdigest()
    return q


async def main():
    async with aiohttp.ClientSession(headers={"User-Agent": UA}) as sess:
        async with sess.get(df.HOME, timeout=aiohttp.ClientTimeout(total=15)) as r:
            await r.read()
        nav = await (await sess.get(df.NAV, timeout=aiohttp.ClientTimeout(total=15))).json()
        wi = ((nav or {}).get("data") or {}).get("wbi_img") or {}
        img = (wi.get("img_url") or "").rsplit("/", 1)[-1].split(".")[0]
        sub = (wi.get("sub_url") or "").rsplit("/", 1)[-1].split(".")[0]
        mixin = "".join((img + sub)[i] for i in df.MIXIN_KEY_ENC_TAB)[:32]
        print("cookies:", [c.key for c in sess.cookie_jar], flush=True)

        base = {"host_mid": UID, "timezone_offset": "-480", "offset": ""}
        cases = [
            ("unsigned-min", dict(base), False),
            ("unsigned-features", dict(base, features="itemOpusStyle"), False),
            ("signed-features", dict(base, features="itemOpusStyle"), True),
            ("signed-web-location", dict(base, features="itemOpusStyle", web_location="333.999", platform="web"), True),
            ("signed-no-features", dict(base), True),
        ]
        headers = {
            "User-Agent": UA,
            "Referer": f"https://space.bilibili.com/{UID}/dynamic",
            "Origin": "https://space.bilibili.com",
            "Accept": "application/json, text/plain, */*",
        }
        for name, params, use_sign in cases:
            p = dict(params)
            if use_sign:
                p["wts"] = int(time.time())
                p = sign(p, mixin)
            try:
                async with sess.get(df.SPACE_FEED, params=p, headers=headers, timeout=aiohttp.ClientTimeout(total=12)) as r:
                    body = (await r.text())[:180].replace("\n", " ")
                    print(name, r.status, body, flush=True)
            except Exception as exc:
                print(name, "FAIL", type(exc).__name__, str(exc)[:100], flush=True)

asyncio.run(main())
