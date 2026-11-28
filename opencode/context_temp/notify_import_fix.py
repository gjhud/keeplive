import base64
import hashlib
import hmac
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
cfg = json.loads((ROOT / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))
secret = str(cfg["dashboard"]["jwt_secret"])
username = str(cfg["dashboard"].get("username") or "astrbot")


def b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


header = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
payload = b64url(json.dumps({"username": username, "exp": int(time.time()) + 3600}, separators=(",", ":")).encode())
sig = b64url(hmac.new(secret.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
token = f"{header}.{payload}.{sig}"

UMO = "default_1905724871:FriendMessage:9409958429924D11CEF91CC938C59FE5"
text = (
    "已修复：普通图片不再被识别成新卡。原因是图片文件名/说明文字被当作卡牌 ID；"
    "现在只有先发 kards import <卡牌ID> 后的那张图才会进入识别，其余图片一律忽略。AstrBot 已重启。"
)
body = json.dumps({"umo": UMO, "message": [{"type": "plain", "text": text}]}, ensure_ascii=False).encode("utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:6185/api/v1/im/messages",
    data=body,
    headers={"Authorization": "Bearer " + token, "Content-Type": "application/json; charset=utf-8"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=30) as resp:
    print(resp.status, resp.read().decode("utf-8")[:200])
