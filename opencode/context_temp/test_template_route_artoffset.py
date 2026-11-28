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
token = header + "." + payload + "." + b64(
    hmac.new(secret.encode(), (header + "." + payload).encode(), hashlib.sha256).digest()
)


from PIL import Image, ImageDraw

art_img = Image.new("RGB", (800, 600), (35, 40, 48))
ImageDraw.Draw(art_img).rectangle((340, 240, 460, 360), fill=(255, 255, 255))
art_bytes = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\route_art.png")
art_img.save(art_bytes)
art_url = "data:image/png;base64," + base64.b64encode(art_bytes.read_bytes()).decode("ascii")


def render(extra):
    body = json.dumps({
        "spec": {
            "name": "位移测试", "faction": "Germany", "card_type": "tank",
            "rarity": "Elite", "cost": 3, "attack": 4, "defense": 2,
            "art": art_url,
            **extra,
        }
    }).encode("utf-8")
    req = urllib.request.Request(
        "http://127.0.0.1:6185/api/plug/bilikards/manual/diy/render",
        data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + token},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        out = json.loads(resp.read().decode("utf-8"))
    raw = base64.b64decode(out["image"].split(",", 1)[1])
    return out, raw


_, plain = render({})
out, shifted = render({"art_x": 1, "art_y": 9, "art_scale": 1.2})
print("STATUS_OK", out.get("ok"), "SIZE", out.get("size"))
print("PNG_BYTES", len(shifted), "DIFFERS", plain != shifted)
