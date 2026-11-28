import base64
import hashlib
import hmac
import json
import time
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
thumb_dir = ROOT / "data" / "plugin_data" / "bilikards" / "deck_card_thumbs"
original = cards_path.read_bytes()
backups_before = {p.name for p in cards_path.parent.glob("deck_cards.json.bak.*")}
thumbs_before = {p.name for p in thumb_dir.glob("*")} if thumb_dir.exists() else set()
image = (ROOT / "data" / "plugin_data" / "bilikards" / "deck_card_cache" / "aa_barrage.webp").read_bytes()
b64 = base64.b64encode(image).decode("ascii")
body = json.dumps({"image": "data:image/webp;base64," + b64, "id": "02"}, ensure_ascii=False).encode("utf-8")

for i in range(2):
    req = urllib.request.Request(
        "http://127.0.0.1:6185/api/plug/bilikards/manual/cards/import-image",
        data=body,
        headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    started = time.monotonic()
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    print("run", i + 1, "status", resp.status, "elapsed", round(time.monotonic() - started, 2), flush=True)
    print("  extracted", json.dumps(data.get("extracted") or {}, ensure_ascii=True)[:800], flush=True)
    cards_path.write_bytes(original)

for p in cards_path.parent.glob("deck_cards.json.bak.*"):
    if p.name not in backups_before:
        p.unlink()
if thumb_dir.exists():
    for p in thumb_dir.glob("*"):
        if p.name not in thumbs_before:
            p.unlink()
print("restored", flush=True)
