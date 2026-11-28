import base64
import json
import urllib.request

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
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=60) as resp:
    status = resp.status
    payload = json.loads(resp.read().decode("utf-8"))
print("STATUS", status, "OK", payload.get("ok"), "SIZE", payload.get("size"))
image = payload.get("image") or ""
if image.startswith("data:image/png;base64,"):
    raw = base64.b64decode(image.split(",", 1)[1])
    print("PNG_BYTES", len(raw))
    print("SIGNATURE", raw[:8].hex())
