import asyncio
import base64
import hashlib
import hmac
import json
import time
from pathlib import Path

import aiohttp

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
cfg = json.loads((ROOT / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))
secret = str(cfg["dashboard"]["jwt_secret"])
username = str(cfg["dashboard"].get("username") or "astrbot")


def b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


header = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
payload = b64url(
    json.dumps({"username": username, "exp": int(time.time()) + 3600}, separators=(",", ":")).encode()
)
sig = b64url(hmac.new(secret.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
TOKEN = f"{header}.{payload}.{sig}"

BASE = "http://127.0.0.1:6185"
UMO = "default_1905724871:FriendMessage:9409958429924D11CEF91CC938C59FE5"
IMAGES = ROOT / "data" / "plugin_data" / "bilikards" / "deck_images"


async def main():
    async with aiohttp.ClientSession(headers={"Authorization": "Bearer " + TOKEN}) as session:
        intro = {"umo": UMO, "message": [{"type": "plain", "text": "卡组出图验证成功：39 张卡，下面是卡图墙和信息图。"}]}
        async with session.post(BASE + "/api/v1/im/messages", json=intro, timeout=aiohttp.ClientTimeout(total=30)) as resp:
            print("intro", resp.status, (await resp.text())[:200], flush=True)

        for name in ["deck_88f0b0f81837916f_cards.jpg", "deck_88f0b0f81837916f_info.jpg"]:
            path = IMAGES / name
            form = aiohttp.FormData()
            form.add_field("file", path.read_bytes(), filename=name, content_type="image/jpeg")
            async with session.post(BASE + "/api/v1/files", data=form, timeout=aiohttp.ClientTimeout(total=60)) as resp:
                text = await resp.text()
                print("upload", resp.status, text[:300], flush=True)
                if resp.status != 200:
                    continue
                attach = json.loads(text).get("data") or {}
            attach_id = str(attach.get("attachment_id") or "")
            if not attach_id:
                print("no attachment_id", attach, flush=True)
                continue
            body = {
                "umo": UMO,
                "message": [{"type": "image", "attachment_id": attach_id, "filename": name}],
            }
            async with session.post(BASE + "/api/v1/im/messages", json=body, timeout=aiohttp.ClientTimeout(total=60)) as resp:
                print("send", name, resp.status, (await resp.text())[:300], flush=True)


asyncio.run(main())
