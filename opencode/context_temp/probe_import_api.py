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
payload = b64url(json.dumps({"username": username, "exp": int(time.time()) + 3600}, separators=(",", ":")).encode())
sig = b64url(hmac.new(secret.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
TOKEN = f"{header}.{payload}.{sig}"

paths = [
    "/api/plug/bilikards/manual/vision/providers",
    "/api/v1/plugins/extensions/bilikards/manual/vision/providers",
]
for path in paths:
    req = urllib.request.Request(
        "http://127.0.0.1:6185" + path,
        headers={"Authorization": "Bearer " + TOKEN},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            print("OK", path, resp.status, resp.read().decode("utf-8", "replace")[:500], flush=True)
    except urllib.error.HTTPError as exc:
        print("HTTP", path, exc.code, exc.read().decode("utf-8", "replace")[:300], flush=True)
    except Exception as exc:
        print("FAIL", path, type(exc).__name__, str(exc)[:200], flush=True)
