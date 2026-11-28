import base64
import io
import json
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode")
cfg = json.loads((ROOT / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))
src = cfg["provider_sources"][0]
key = src["key"][0]
base = src["api_base"].rstrip("/")

p = ROOT / "data" / "plugin_data" / "bilikards" / "deck_card_cache" / "155_c_modle_1917.webp"
im = Image.open(p).convert("RGB")
buf = io.BytesIO()
im.save(buf, "JPEG", quality=92)
data_url = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

prompt = (
    "Look at this KARDS card image. The card title uses a font. "
    "Reply with ONLY a compact JSON array of the closest Windows font FILE NAMES "
    "(e.g. [\"impact.ttf\",\"arialbd.ttf\"]), at most 5 items, no explanation, no markdown."
)
body = {
    "model": "Sage-S2.1-Flash",
    "store": False,
    "max_output_tokens": 4000,
    "input": [{"role": "user", "content": [
        {"type": "input_text", "text": prompt},
        {"type": "input_image", "image_url": data_url},
    ]}],
}
req = urllib.request.Request(
    base + "/responses",
    data=json.dumps(body).encode("utf-8"),
    headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=180) as resp:
    result = json.loads(resp.read().decode("utf-8"))
texts = []
for item in result.get("output", []):
    if item.get("type") == "message":
        for part in item.get("content", []):
            if part.get("type") == "output_text":
                texts.append(part.get("text", ""))
text = "".join(texts).strip()
print("MODEL_TEXT", repr(text))
print("OUTPUT_LEN", len(text))
print("STATUS", result.get("status"), "INCOMPLETE", result.get("incomplete_details"))
(OUT / "font_guess.txt").write_text(text, encoding="utf-8")
