import base64
import hashlib
import hmac
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
cfg = json.loads((ROOT / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))
dash = cfg.get("dashboard", {})


def b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


header = b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
payload = b64(json.dumps({"username": str(dash.get("username") or "astrbot"), "exp": int(time.time()) + 3600}, separators=(",", ":")).encode())
sig = b64(hmac.new(str(dash.get("jwt_secret") or "").encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
token = f"{header}.{payload}.{sig}"


def get(url):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


status, body = get("http://127.0.0.1:6185/api/v1/plugins/bilikards/views/diy_editor")
data = json.loads(body.decode("utf-8"))["data"]
content_path = data["content_path"]
status, page = get("http://127.0.0.1:6185" + content_path)
print("PAGE_LOAD", status, "LEN", len(page),
      "DIY_TITLE", "DIY" in page.decode("utf-8", "replace"),
      "API_ROUTES", "manual/diy/render" in page.decode("utf-8", "replace"))
