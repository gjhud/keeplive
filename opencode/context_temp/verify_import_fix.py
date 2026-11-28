import base64
import hashlib
import hmac
import io
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image, ImageSequence

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(ROOT / "data" / "plugins"))
from bilikards import card_crop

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

print("== crop guard ==", flush=True)
for name in ["media_image_20261126223639372_b351.gif"]:
    path = ROOT / "data" / "temp" / name
    try:
        card_crop.crop_card_images(path.read_bytes())
        print("UNEXPECTED accepted", name, flush=True)
    except ValueError as exc:
        print("rejected", name, str(exc), flush=True)

tiny = io.BytesIO()
Image.new("RGB", (100, 100), "white").save(tiny, "JPEG")
try:
    card_crop.crop_card_images(tiny.getvalue())
    print("UNEXPECTED accepted tiny", flush=True)
except ValueError as exc:
    print("rejected tiny", str(exc), flush=True)


def post_import(image_bytes: bytes, card_id: str):
    b64 = base64.b64encode(image_bytes).decode("ascii")
    body = json.dumps(
        {"image": "data:image/jpeg;base64," + b64, "id": card_id},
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
            return resp.status, resp.read().decode("utf-8", "replace"), time.monotonic() - started
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace"), time.monotonic() - started


def msg(raw: str) -> str:
    try:
        data = json.loads(raw)
        return str(data.get("message") or data.get("data", {}).get("message") or "")[:400]
    except Exception:
        return raw[:400]


print("== full card ==", flush=True)
full = (ROOT / "data" / "plugin_data" / "bilikards" / "deck_card_cache" / "aa_barrage.webp").read_bytes()
status, raw, elapsed = post_import(full, "02")
print("status", status, "elapsed", round(elapsed, 2), flush=True)
try:
    data = json.loads(raw)
    print("extracted", json.dumps(data.get("extracted") or {}, ensure_ascii=True)[:500], flush=True)
except Exception:
    print("raw", raw.encode("ascii", "backslashreplace").decode("ascii")[:500], flush=True)
cards_path.write_bytes(original)

print("== art only ==", flush=True)
art_path = ROOT / "data" / "temp" / "media_image_20261126223811430_d234.jpg"
with Image.open(art_path) as im:
    art = im.convert("RGB")
buf = io.BytesIO()
art.save(buf, "JPEG", quality=95)
art_crop = card_crop.crop_card_images(buf.getvalue())[0]
status, raw, elapsed = post_import(art_crop, "DIAGTEST")
print("status", status, "elapsed", round(elapsed, 2), flush=True)
print("message", msg(raw).encode("ascii", "backslashreplace").decode("ascii"), flush=True)
cards_path.write_bytes(original)

for p in cards_path.parent.glob("deck_cards.json.bak.*"):
    if p.name not in backups_before:
        p.unlink()
if thumb_dir.exists():
    for p in thumb_dir.glob("*"):
        if p.name not in thumbs_before:
            p.unlink()
print("restored", flush=True)
