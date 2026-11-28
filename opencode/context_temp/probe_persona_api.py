import base64
import hashlib
import hmac
import json
import time
from pathlib import Path

import aiohttp
import asyncio

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
cfg = json.loads((ROOT / "data" / "cmd_config.json").read_text("utf-8-sig"))
dash = cfg.get("dashboard", {})


def b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def sign(secret, username):
    header = b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = b64(json.dumps({"username": username, "exp": int(time.time()) + 3600}, separators=(",", ":")).encode())
    sig = b64(hmac.new(secret.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


token = sign(str(dash.get("jwt_secret") or ""), str(dash.get("username") or "astrbot"))
base = "http://127.0.0.1:6185"


async def main():
    headers = {"Authorization": f"Bearer {token}"}
    async with aiohttp.ClientSession(headers=headers) as s:
        for path in (
            "/api/persona/list",
            "/api/personas",
            "/api/persona",
            "/api/persona/get",
            "/api/persona/default",
        ):
            try:
                async with s.get(base + path, timeout=aiohttp.ClientTimeout(total=8)) as r:
                    body = await r.text()
                    print("GET", path, r.status, body[:800].replace("\n", " "))
            except Exception as exc:
                print("GET", path, "EXC", type(exc).__name__, exc)


asyncio.run(main())
