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
thumbs_before = {p.name for p in thumb_dir.glob("*")} if thumb_dir.exists() else set()

names = [
    "media_image_20261126223639372_b351.gif",
    "media_image_20261126223811430_d234.jpg",
    "media_image_20261126223816237_693f.png",
    "media_image_20261126232534556_5340.jpg",
]
base = ROOT / "data" / "temp"

for name in names:
    path = base / name
    with Image.open(path) as im:
        first = next(ImageSequence.Iterator(im)).convert("RGB")
    buf = io.BytesIO()
    first.save(buf, format="JPEG", quality=95)
    crops = card_crop.crop_card_images(buf.getvalue())
    print("TEST", name, "size", first.size, "crops", len(crops), "crop_bytes", [len(c) for c in crops], flush=True)
    for idx, crop in enumerate(crops[:2]):
        b64 = base64.b64encode(crop).decode("ascii")
        body = json.dumps(
            {"image": "data:image/jpeg;base64," + b64, "id": "DIAGTEST"},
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
                text = resp.read().decode("utf-8", "replace")
                status = resp.status
        except urllib.error.HTTPError as exc:
            text = exc.read().decode("utf-8", "replace")
            status = exc.code
        except Exception as exc:
            print("  FAIL", type(exc).__name__, str(exc)[:200], flush=True)
            continue
        print("  crop", idx, "status", status, "elapsed", round(time.monotonic() - started, 2), flush=True)
        try:
            data = json.loads(text)
            print("  msg", str(data.get("message") or "")[:200], flush=True)
            print("  extracted", json.dumps(data.get("extracted") or {}, ensure_ascii=True)[:800], flush=True)
            print("  errors", json.dumps(data.get("errors") or [], ensure_ascii=True)[:500], flush=True)
        except Exception:
            print("  raw", text.encode("ascii", "backslashreplace").decode("ascii")[:800], flush=True)
        cards_path.write_bytes(original)
        if thumb_dir.exists():
            for p in thumb_dir.glob("*"):
                if p.name not in thumbs_before:
                    p.unlink()

print("restored", flush=True)
