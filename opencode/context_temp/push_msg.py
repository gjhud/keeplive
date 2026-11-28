import base64
import hashlib
import hmac
import json
import sys
import time
import urllib.request
from pathlib import Path

DATA = Path(r"C:\Users\Administrator\Documents\默认项目") / "data"
UMO = "default_1905724871:FriendMessage:9409958429924D11CEF91CC938C59FE5"
SOURCE = Path(sys.argv[1])
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "【OpenCode】"
MESSAGE = SOURCE.read_text(encoding="utf-8").strip()


def b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def sign(secret: str, username: str) -> str:
    header = b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = b64(
        json.dumps({"username": username, "exp": int(time.time()) + 3600}, separators=(",", ":")).encode()
    )
    sig = b64(hmac.new(secret.encode("utf-8"), f"{header}.{payload}".encode(), hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


cfg = json.loads((DATA / "cmd_config.json").read_text(encoding="utf-8-sig"))
dash = cfg.get("dashboard", {})
token = sign(str(dash.get("jwt_secret") or ""), str(dash.get("username") or "astrbot"))
body = json.dumps(
    {"umo": UMO, "message": [{"type": "plain", "text": PREFIX + MESSAGE}]},
    ensure_ascii=False,
).encode("utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:6185/api/v1/im/messages",
    data=body,
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=20) as resp:
    print("PUSH", resp.status, "chars", len(MESSAGE))
