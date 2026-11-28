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

body = json.dumps({"query": "1005th_rifles"}).encode("utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:6185/api/plug/bilikards/manual/diy/load",
    data=body,
    headers={"Content-Type": "application/json", "Authorization": "Bearer " + token},
    method="POST",
)
with urllib.request.urlopen(req, timeout=60) as resp:
    out = json.loads(resp.read().decode("utf-8"))

report = {
    "ok": out.get("ok"),
    "name": out.get("name"),
    "import_id": out.get("import_id"),
    "has_art": out.get("has_art"),
    "spec_name": (out.get("spec") or {}).get("name"),
    "json_keys": sorted((out.get("json") or {}).keys()),
    "art_prefix": str(out.get("art") or "")[:60],
}
Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\diy_load_route_report.txt").write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("WROTE route report", report["ok"], report["name"], report["has_art"])
