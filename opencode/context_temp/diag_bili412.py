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


def show(tag, resp, body):
    print(tag, "status", resp.status, "body", body[:300].replace("\n", " "), flush=True)
    print("  set-cookie:", [v[:140] for k, v in resp.headers.items() if k.lower() == "set-cookie"][:3], flush=True)


async def main():
    async with aiohttp.ClientSession(headers={"User-Agent": UA}) as sess:
        for url in (df.HOME, df.NAV, f"https://space.bilibili.com/{UID}/dynamic"):
            try:
                async with sess.get(url, timeout=aiohttp.ClientTimeout(total=15)) as r:
                    body = (await r.text())[:300]
                    show("GET " + url, r, body)
            except Exception as exc:
                print("GET", url, "FAIL", type(exc).__name__, str(exc)[:120], flush=True)
        print("cookies:", list(sess.cookie_jar.filter_cookies("https://www.bilibili.com").keys()), flush=True)

        try:
            mixin = await df.DynamicClient(uid=UID, cache_ttl=0)._get_mixin_key()
            print("mixin:", mixin[:10], flush=True)
        except Exception as exc:
            print("mixin FAIL", type(exc).__name__, str(exc)[:200], flush=True)
            mixin = ""

        if mixin:
            params = {
                "host_mid": UID,
                "timezone_offset": "-480",
                "features": "itemOpusStyle",
                "offset": "",
                "web_location": "333.999",
                "platform": "web",
                "wts": int(time.time()),
            }
            q = {k: "".join(c for c in str(v) if c not in "!'()*") for k, v in params.items()}
            q["w_rid"] = hashlib.md5((urllib.parse.urlencode(sorted(q.items())) + mixin).encode()).hexdigest()
            variants = [
                ("current", {"User-Agent": UA, "Referer": f"https://space.bilibili.com/{UID}/dynamic", "Origin": "https://space.bilibili.com", "Accept": "application/json, text/plain, */*"}),
                ("full", {"User-Agent": UA, "Referer": f"https://space.bilibili.com/{UID}/dynamic", "Origin": "https://space.bilibili.com", "Accept": "application/json, text/plain, */*", "Accept-Language": "zh-CN,zh;q=0.9", "Sec-Fetch-Dest": "empty", "Sec-Fetch-Mode": "cors", "Sec-Fetch-Site": "same-site", "sec-ch-ua": '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"', "sec-ch-ua-mobile": "?0", "sec-ch-ua-platform": '"Windows"'}),
                ("mobile", {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1", "Referer": f"https://m.bilibili.com/space/{UID}/dynamic", "Accept": "application/json, text/plain, */*"}),
            ]
            for name, headers in variants:
                try:
                    async with sess.get(df.SPACE_FEED, params=q, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as r:
                        body = await r.text()
                        show("FEED " + name, r, body)
                except Exception as exc:
                    print("FEED", name, "FAIL", type(exc).__name__, str(exc)[:120], flush=True)

asyncio.run(main())
