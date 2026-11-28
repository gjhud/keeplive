import base64
import hashlib
import hmac
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
cfg = json.loads((ROOT / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))
s = cfg["dashboard"]["jwt_secret"]
u = cfg["dashboard"]["username"]


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


h = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
n = int(time.time())
p = b64(json.dumps({"sub": u, "username": u, "iat": n, "exp": n + 3600}).encode())
token = h + "." + p + "." + b64(hmac.new(s.encode(), (h + "." + p).encode(), hashlib.sha256).digest())

out = []
for path in ("/api/plugin/list", "/api/plugins/list", "/api/plugin/get?name=watchmode"):
    try:
        req = urllib.request.Request("http://127.0.0.1:6185" + path, headers={"Authorization": "Bearer " + token})
        data = urllib.request.urlopen(req, timeout=10).read().decode("utf-8", "replace")
        out.append(path + " => " + data[:2000])
    except Exception as exc:
        out.append(path + " ERR " + str(exc)[:200])

Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\plugin_api_probe.txt").write_text(
    "\n".join(out), encoding="utf-8")
print("WROTE probe")
