import base64
import hashlib
import hmac
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

root = Path(r"C:\Users\Administrator\Documents\默认项目")
cfg = json.loads((root / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))
secret = cfg["dashboard"]["jwt_secret"]


def b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def auth_header() -> str:
    header = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = b64url(
        json.dumps({"username": "astrbot", "exp": int(time.time()) + 3600}).encode()
    )
    signing = f"{header}.{payload}".encode()
    sig = b64url(hmac.new(secret.encode(), signing, hashlib.sha256).digest())
    return "Bearer " + f"{header}.{payload}.{sig}"


base = "http://127.0.0.1:6185"
headers = {"Authorization": auth_header(), "Content-Type": "application/json"}

if len(sys.argv) > 1:
    session_id = sys.argv[1]
    print("reusing session:", session_id)
else:
    url = base + "/api/v1/chat/sessions/new?" + urllib.parse.urlencode(
        {"platform_id": "webchat"}
    )
    with urllib.request.urlopen(
        urllib.request.Request(url, headers=headers), timeout=30
    ) as r:
        session_resp = json.loads(r.read().decode("utf-8"))
    print("new session:", json.dumps(session_resp, ensure_ascii=False)[:500])
    data = session_resp.get("data", session_resp)
    session_id = data.get("session_id") or data.get("id")
    if not session_id:
        raise SystemExit("no session_id in response")

body = json.dumps(
    {
        "session_id": session_id,
        "message": [{"type": "plain", "text": "请只回复：修复验证OK"}],
    }
).encode("utf-8")
req = urllib.request.Request(base + "/api/chat/send", data=body, headers=headers)
events = []
with urllib.request.urlopen(req, timeout=120) as r:
    for raw in r:
        line = raw.decode("utf-8", "replace").rstrip("\r\n")
        if line:
            events.append(line[:1000])
print("events:", len(events))
for line in events[-20:]:
    print(line)
print("OK")
