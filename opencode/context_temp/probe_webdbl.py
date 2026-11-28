import base64
import hashlib
import hmac
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")


def b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


cfg = json.loads((ROOT / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))
dash = cfg.get("dashboard", {})
header = b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
payload = b64(json.dumps({"username": str(dash.get("username") or "astrbot"), "exp": int(time.time()) + 3600}, separators=(",", ":")).encode())
sig = b64(hmac.new(str(dash.get("jwt_secret") or "").encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
token = f"{header}.{payload}.{sig}"

card_id = "aa_barrage"
candidates = [
    f"http://127.0.0.1:6185/api/plugin/bilikards/manual/card-image?card_id={card_id}",
    f"http://127.0.0.1:6185/bilikards/manual/card-image?card_id={card_id}",
    f"http://127.0.0.1:6185/astrbot_plugin_bili_kards/manual/card-image?card_id={card_id}",
    f"http://127.0.0.1:6185/api/plugin/page/bilikards/manual/card-image?card_id={card_id}",
    f"http://127.0.0.1:6185/api/plugin/astrbot_plugin_bili_kards/manual/card-image?card_id={card_id}",
    f"http://127.0.0.1:6185/api/plugin/page/astrbot_plugin_bili_kards/manual/card-image?card_id={card_id}",
]

out = []
for url in candidates:
    try:
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"}, method="GET")
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read().decode("utf-8", "replace")
            out.append(f"{resp.status} {url}\n    {body[:200]}")
    except urllib.error.HTTPError as exc:
        out.append(f"{exc.code} {url}\n    {exc.read().decode('utf-8', 'replace')[:200]}")
    except Exception as exc:
        out.append(f"ERR {url} {type(exc).__name__}: {exc}")

# Also fetch bridge-sdk.js with auth to see how apiGet builds URLs.
try:
    req = urllib.request.Request(
        "http://127.0.0.1:6185/api/plugin/page/bridge-sdk.js",
        headers={"Authorization": f"Bearer {token}"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        js = resp.read().decode("utf-8", "replace")
    out.append(f"\n=== bridge-sdk.js ({len(js)} chars) ===")
    for line in js.splitlines():
        if "apiGet" in line or "base" in line.lower() or "prefix" in line.lower() or "fetch(" in line:
            out.append("    " + line.strip()[:300])
except Exception as exc:
    out.append(f"bridge-sdk.js ERR {type(exc).__name__}: {exc}")

path = r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_webdbl.txt"
Path(path).write_text("\n".join(out), encoding="utf-8")
print("written", path, "lines", len(out))
