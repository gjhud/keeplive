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
        json.dumps(
            {"username": "astrbot", "exp": int(time.time()) + 3600}
        ).encode()
    )
    signing = f"{header}.{payload}".encode()
    sig = b64url(hmac.new(secret.encode(), signing, hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


umo = "default_1905724871:FriendMessage:9409958429924D11CEF91CC938C59FE5"
text = (
    "已完成三项更新：\n"
    "1. 默认图片转述模型改为 openai-responses/deepseek-v4.1-flash-1017，已重启生效。\n"
    "2. 所有指令已注册为 LLM 工具：kards_* 21 个、watch_* 5 个、oc_* 5 个，共 31 个。\n"
    "3. kards import 不带参数会生成二位 base62 临时短码；卡图识别后先出草稿，"
    "回复“同意”/kards confirm 才写入正式卡表，kards cancel 放弃，确认前可用 kards setid 改号。\n"
    "WebUI 与日志均正常。"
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
