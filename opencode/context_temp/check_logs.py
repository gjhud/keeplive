import base64
import hashlib
import hmac
import json
import sqlite3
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

req = urllib.request.Request(
    "http://127.0.0.1:6185/api/v1/logs/history?limit=300",
    headers={"Authorization": "Bearer " + token},
)
with urllib.request.urlopen(req, timeout=20) as resp:
    data = json.loads(resp.read().decode("utf-8"))

items = data.get("data", {}).get("items") or data.get("data") or []
if isinstance(items, dict):
    items = items.get("items", [])
print("log items:", len(items))
for item in items:
    text = json.dumps(item, ensure_ascii=False)
    if any(k.lower() in text.lower() for k in ["opencode", "plugin", "error", "traceback"]):
        print(text[:600])

db = sqlite3.connect(ROOT / "data" / "data_v4.db")
for table in ["platform_sessions", "umo_senders"]:
    cols = [r[1] for r in db.execute(f"PRAGMA table_info({table})")]
    print("===", table, cols)
    for row in db.execute(f"SELECT * FROM {table} LIMIT 10"):
        print({c: str(v)[:200] for c, v in zip(cols, row)})
db.close()
