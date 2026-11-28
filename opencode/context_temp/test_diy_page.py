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

base = "http://127.0.0.1:6185/api/v1/plugins/bilikards/views/diy_editor"
req = urllib.request.Request(base, headers={"Authorization": "Bearer " + token})
meta = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))
content_path = meta["data"]["content_path"]
url = "http://127.0.0.1:6185" + content_path
req2 = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
text = urllib.request.urlopen(req2, timeout=30).read().decode("utf-8")
Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\served_diy_content.txt").write_text(
    text, encoding="utf-8")

print("CONTENT_PATH", content_path[:100])
print("LEN", len(text))
print("HAS_LOAD_BUTTON", "do-load" in text)
print("HAS_JSON_BOX", "card-json" in text)
print("HAS_LOAD_ROUTE_JS", "manual/diy/load" in text)
