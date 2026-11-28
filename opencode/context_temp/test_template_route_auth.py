import base64
import hashlib
import hmac
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
cfg = json.loads((ROOT / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))
secret = cfg["dashboard"]["jwt_secret"]
username = cfg["dashboard"]["username"]


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


header = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
now = int(time.time())
payload = b64(json.dumps({
    "sub": username, "username": username, "iat": now, "exp": now + 3600,
}).encode())
signing = (header + "." + payload).encode()
signature = b64(hmac.new(secret.encode(), signing, hashlib.sha256).digest())
token = header + "." + payload + "." + signature

body = json.dumps({
    "spec": {
        "name": "闪电部队",
        "faction": "Germany",
        "card_type": "tank",
        "rarity": "Elite",
        "cost": 3,
        "attack": 4,
        "defense": 2,
        "description": "闪击，部署时抽一张牌",
        "keywords": ["闪击"],
    }
}).encode("utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:6185/api/plug/bilikards/manual/diy/render",
    data=body,
    headers={"Content-Type": "application/json", "Authorization": "Bearer " + token},
    method="POST",
)
with urllib.request.urlopen(req, timeout=60) as resp:
    status = resp.status
    payload_out = json.loads(resp.read().decode("utf-8"))
print("STATUS", status, "OK", payload_out.get("ok"), "SIZE", payload_out.get("size"))
image = payload_out.get("image") or ""
if image.startswith("data:image/png;base64,"):
    raw = base64.b64decode(image.split(",", 1)[1])
    print("PNG_BYTES", len(raw), "SIGNATURE", raw[:8].hex())
