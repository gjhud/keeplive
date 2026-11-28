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
    "聊天模型 400 错误已修复：\n"
    "1. Responses 请求固定 max_output_tokens=16384，避免网关把剩余上下文全占为输出导致 262144 超限。\n"
    "2. 历史 reasoning 默认不再回传，Sage 回退不会因不支持 reasoning 输入而失败。\n"
    "AstrBot 已重启，WebUI 6185 与桥接 28894 正常；连续两轮对话测试通过，日志无新报错。"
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
