import base64
import hashlib
import hmac
import json
import time
import urllib.error
import urllib.request

BASE = r"C:\Users\Administrator\Documents\默认项目"
cfg = json.load(open(BASE + r"\data\cmd_config.json", encoding="utf-8-sig"))
dash = cfg["dashboard"]
secret = dash["jwt_secret"]
username = dash["username"]


def b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


header = b64url(
    json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode()
)
payload = b64url(
    json.dumps(
        {"username": username, "exp": int(time.time()) + 3600}, separators=(",", ":")
    ).encode()
)
signing_input = f"{header}.{payload}".encode("ascii")
signature = b64url(hmac.new(secret.encode(), signing_input, hashlib.sha256).digest())
token = f"{header}.{payload}.{signature}"

body = {
    "umo": "default_1905724871:FriendMessage:9409958429924D11CEF91CC938C59FE5",
    "message": [
        {"type": "plain", "text": "结论：手表模式测试。\n解释：这条纯文本应被合并成一张 1:1 白底图片。"}
    ],
}
req = urllib.request.Request(
    "http://127.0.0.1:6185/api/v1/im/messages",
    data=json.dumps(body).encode("utf-8"),
    headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
)
try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        print("SEND", resp.status, resp.read().decode("utf-8", "replace"))
except urllib.error.HTTPError as exc:
    print("SEND HTTP", exc.code, exc.read().decode("utf-8", "replace"))
