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
secret = str(cfg["dashboard"]["jwt_secret"])
username = str(cfg["dashboard"].get("username") or "astrbot")


def b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


header = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
payload = b64url(json.dumps({"username": username, "exp": int(time.time()) + 3600}, separators=(",", ":")).encode())
sig = b64url(hmac.new(secret.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
TOKEN = f"{header}.{payload}.{sig}"

cards_path = ROOT / "data" / "plugin_data" / "bilikards" / "deck_cards.json"
original = cards_path.read_bytes()
image_path = ROOT / "data" / "plugin_data" / "bilikards" / "deck_card_cache" / "aa_barrage.webp"
b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")

body = json.dumps(
    {"image": "data:image/webp;base64," + b64, "id": "02"},
    ensure_ascii=False,
).encode("utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:6185/api/plug/bilikards/manual/cards/import-image",
    data=body,
    headers={
        "Authorization": "Bearer " + TOKEN,
        "Content-Type": "application/json; charset=utf-8",
    },
    method="POST",
)
started = time.monotonic()
try:
    with urllib.request.urlopen(req, timeout=180) as resp:
        raw = resp.read().decode("utf-8", "replace")
        print("STATUS", resp.status, "ELAPSED", round(time.monotonic() - started, 2), flush=True)
        print("BODY", raw.encode("ascii", "backslashreplace").decode("ascii")[:3000], flush=True)
except urllib.error.HTTPError as exc:
    raw = exc.read().decode("utf-8", "replace")
    print("HTTP", exc.code, "ELAPSED", round(time.monotonic() - started, 2), flush=True)
    print("BODY", raw.encode("ascii", "backslashreplace").decode("ascii")[:3000], flush=True)
except Exception as exc:
    print("FAIL", type(exc).__name__, str(exc), flush=True)
finally:
    cards_path.write_bytes(original)
    print("restored deck_cards.json", flush=True)
