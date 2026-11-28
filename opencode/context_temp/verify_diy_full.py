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
BASE = "http://127.0.0.1:6185/api/plug/bilikards"


def call(path, body=None, method="GET"):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        BASE + path, data=data,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method=method,
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


spec = {"id": "DIY-VERIFY", "name": "验证卡", "name_en": "VERIFY",
        "faction": "Japan", "card_type": "tank", "rarity": "Limited",
        "cost": 5, "attack": 6, "defense": 5,
        "description": "验证用设计，稍后删除。", "keywords": ["闪击"]}

s, d = call("/manual/diy/render", {"spec": spec}, "POST")
print("RENDER", s, d.get("ok"), d.get("size"),
      "IMG_BYTES", len(base64.b64decode(d["image"].split(",", 1)[1])) if d.get("image") else 0)

s, d = call("/manual/diy/save", {"spec": spec}, "POST")
print("SAVE", s, d)

s, d = call("/manual/diy/list")
print("LIST_AFTER_SAVE", s, [c.get("id") for c in d.get("cards", [])])

# 清理验证写入的设计
store = ROOT / "data" / "plugin_data" / "bilikards" / "diy_cards.json"
cards = json.loads(store.read_text("utf-8")) if store.exists() else []
cards = [c for c in cards if c.get("id") != "DIY-VERIFY"]
store.write_text(json.dumps(cards, ensure_ascii=False, indent=2), encoding="utf-8")
s, d = call("/manual/diy/list")
print("LIST_AFTER_CLEAN", s, [c.get("id") for c in d.get("cards", [])])
