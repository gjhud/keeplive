import base64
import hashlib
import hmac
import json
import time
import urllib.request
from pathlib import Path

root = Path(r"C:\Users\Administrator\Documents\默认项目")
cfg = json.loads((root / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))
secret = cfg["dashboard"]["jwt_secret"]


def b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def jwt() -> str:
    header = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = b64url(
        json.dumps({"username": "astrbot", "exp": int(time.time()) + 3600}).encode()
    )
    signing = f"{header}.{payload}".encode()
    sig = b64url(hmac.new(secret.encode(), signing, hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


umo = "default_1905724871:FriendMessage:9409958429924D11CEF91CC938C59FE5"
text = (
    "新卡导入裁剪已调整：\n"
    "1. 去掉了固定 5% 留白，改为按卡牌最外层边缘裁剪。\n"
    "2. AI 粗定位后会做本地边缘精修，自动吸附到真实卡框。\n"
    "3. 去掉了提示词里会误导模型的固定 15%/85% 示例。\n"
    "已重启生效。DIY 那几张测试卡没有用作样本；请发一张实际卡图再试，仍偏的话把那张图发我，我按图继续调。"
)
body = json.dumps(
    {"umo": umo, "message": [{"type": "plain", "text": text}]}
).encode("utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:6185/api/v1/im/messages",
    data=body,
    headers={
        "Authorization": "Bearer " + jwt(),
        "Content-Type": "application/json",
    },
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        print(resp.status, resp.read().decode("utf-8", "replace")[:500])
except urllib.error.HTTPError as exc:
    print("HTTP", exc.code, exc.read().decode("utf-8", "replace")[:500])
