import base64
import hashlib
import hmac
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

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
token = f"{header}.{payload}.{sig}"

UMO = "default_1905724871:FriendMessage:9409958429924D11CEF91CC938C59FE5"
paths = [
    ROOT / "data" / "plugin_data" / "bilikards" / "deck_images" / "deck_88f0b0f81837916f_info.jpg",
    ROOT / "data" / "plugin_data" / "bilikards" / "deck_images" / "deck_4c326dc5ca86f9f4_cards.jpg",
    ROOT / "data" / "plugin_data" / "bilikards" / "deck_images" / "deck_88f0b0f81837916f_cards.jpg",
]

for path in paths:
    print("TRY", path.name, path.stat().st_size, flush=True)
    body = json.dumps(
        {
            "umo": UMO,
            "message": [{"type": "image", "path": str(path), "filename": path.name}],
        },
        ensure_ascii=False,
    ).encode("utf-8")
    req = urllib.request.Request(
        "http://127.0.0.1:6185/api/v1/im/messages",
        data=body,
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json; charset=utf-8",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            print("OK", resp.status, resp.read().decode("utf-8")[:300], flush=True)
    except urllib.error.HTTPError as exc:
        print("HTTP", exc.code, exc.read().decode("utf-8", "replace")[:1000], flush=True)
    except Exception as exc:
        print("FAIL", type(exc).__name__, str(exc)[:300], flush=True)
