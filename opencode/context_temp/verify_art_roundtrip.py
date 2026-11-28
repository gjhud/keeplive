import base64
import io
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.web_api as wa

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\art_roundtrip_report.txt")
buf = io.BytesIO()
Image.new("RGB", (12, 8), (200, 30, 40)).save(buf, format="PNG")
url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
img = wa._diy_art(url)
lines = [
    "stored art prefix: %s" % url[:34],
    "decoded image: %s size=%s" % (img is not None, getattr(img, "size", None)),
    "decode via main field path uses web_api._diy_art(entry['art'])",
    "DIY art stored inside diy_cards.json as base64 data URL",
    "imported card art stored as JPEG in deck_card_thumbs/<card_id>.jpg",
]
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
