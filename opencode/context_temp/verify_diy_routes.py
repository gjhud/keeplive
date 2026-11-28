import base64
import hashlib
import hmac
import json
import time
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
BASE = "http://127.0.0.1:6185/api/plugin/bilikards"


def call(path, payload=None, method="GET"):
    data = json.dumps(payload or {}).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read().decode("utf-8", "replace")
            return resp.status, body
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")


spec = {"id": "DIY-ROUTE-TEST", "name": "路由测试", "faction": "USA",
        "card_type": "order", "rarity": "Elite", "cost": 2,
        "description": "抽 2 张牌", "keywords": ["闪击"]}

status, body = call("/manual/diy/render", {"spec": spec}, "POST")
print("RENDER", status, str(body)[:120])

status, body = call("/manual/diy/save", {"spec": spec}, "POST")
print("SAVE", status, body[:200])

status, body = call("/manual/diy/list")
print("LIST", status, body[:300])

page = ROOT / "data" / "plugins" / "bilikards" / "views" / "diy_editor" / "index.html"
print("PAGE_EXISTS", page.exists(), "BYTES", page.stat().st_size if page.exists() else 0)
