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


def render(desc):
    body = json.dumps({
        "spec": {
            "name": "描述自适应测试", "faction": "Germany", "card_type": "order",
            "rarity": "Elite", "cost": 2, "description": desc,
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
    return out, base64.b64decode(out["image"].split(",", 1)[1])


_, short = render("抽两张牌")
_, long = render("部署：每有 1 个友方动员单位，获得一次 +2 攻击力。随后从你的牌库中抽一张牌，并将其终身化；如果本回合已经打出过指令牌，则改为抽两张牌并随机销毁一张敌方单位。")
print("SHORT_BYTES", len(short), "LONG_BYTES", len(long), "DIFFERS", short != long)
