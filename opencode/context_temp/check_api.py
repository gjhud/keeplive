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
payload = b64url(
    json.dumps({"username": username, "exp": int(time.time()) + 3600}, separators=(",", ":")).encode()
)
sig = b64url(hmac.new(secret.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
token = f"{header}.{payload}.{sig}"

for path in ["/api/v1/plugins", "/api/v1/platforms", "/api/v1/platform"]:
    try:
        req = urllib.request.Request(
            "http://127.0.0.1:6185" + path,
            headers={"Authorization": "Bearer " + token},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        print("===", path, resp.status)
        print(json.dumps(data, ensure_ascii=False)[:5000])
    except Exception as exc:
        print("===", path, "ERR", exc)
