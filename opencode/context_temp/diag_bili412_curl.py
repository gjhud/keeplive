import asyncio
import hashlib
import sys
import time
import urllib.parse
from pathlib import Path

from curl_cffi import requests as creq

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(ROOT / "data" / "plugins"))
from bilikards import dynamic_fetch as df

UID = "2127596945"
HDR = {
    "User-Agent": df.UA,
    "Referer": f"https://space.bilibili.com/{UID}/dynamic",
    "Origin": "https://space.bilibili.com",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


def mixin_from(nav):
    wi = ((nav or {}).get("data") or {}).get("wbi_img") or {}
    img = (wi.get("img_url") or "").rsplit("/", 1)[-1].split(".")[0]
    sub = (wi.get("sub_url") or "").rsplit("/", 1)[-1].split(".")[0]
    raw = img + sub
    return "".join(raw[i] for i in df.MIXIN_KEY_ENC_TAB)[:32]


def signed(m):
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
    q["w_rid"] = hashlib.md5((urllib.parse.urlencode(sorted(q.items())) + m).encode()).hexdigest()
    return q


for impersonation in ("chrome", "chrome124", "safari"):
    try:
        s = creq.Session(impersonate=impersonation)
        r = s.get(df.HOME, timeout=15)
        nav = s.get(df.NAV, headers={"Referer": f"https://space.bilibili.com/{UID}/"}, timeout=15).json()
        m = mixin_from(nav)
        print("impersonate", impersonation, "home", r.status_code, "mixin", m[:8], flush=True)
        r = s.get(df.SPACE_FEED, params=signed(m), headers=HDR, timeout=15)
        print("  feed", r.status_code, r.text[:240].replace("\n", " "), flush=True)
    except Exception as exc:
        print("impersonate", impersonation, "FAIL", type(exc).__name__, str(exc)[:200], flush=True)
