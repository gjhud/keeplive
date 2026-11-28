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
dash = cfg.get("dashboard", {})


def b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


header = b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
payload = b64(json.dumps({"username": str(dash.get("username") or "astrbot"), "exp": int(time.time()) + 3600}, separators=(",", ":")).encode())
sig = b64(hmac.new(str(dash.get("jwt_secret") or "").encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
token = f"{header}.{payload}.{sig}"


def call(url, payload=None, method="GET"):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url, data=data,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")[:160]
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")[:160]
    except Exception as exc:
        return "ERR", str(exc)[:160]


BASES = [
    "http://127.0.0.1:6185/api/plugin/bilikards",
    "http://127.0.0.1:6185/plugins/extensions/bilikards",
    "http://127.0.0.1:6185/api/plug/bilikards",
]

spec = {"name": "探测", "faction": "USA", "card_type": "order", "cost": 1}

for base in BASES:
    print("=== BASE", base)
    for path, method, body in [
        ("/manual/catalog", "GET", None),
        ("/manual/diy/list", "GET", None),
        ("/manual/diy/render", "GET", None),
        ("/manual/diy/render", "POST", {"spec": spec}),
    ]:
        status, text = call(base + path, body, method)
        print(f"  {method} {path} -> {status} {text}")
