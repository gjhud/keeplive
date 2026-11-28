import json
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(ROOT / "data" / "plugins"))
from watchmode.render import render_text_image

cfg = json.loads((ROOT / "data" / "config" / "watchmode_config.json").read_text(encoding="utf-8-sig"))
text = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\progress_watch_split_2.txt").read_text(encoding="utf-8").strip()
lines = text.splitlines()
limit = int(cfg["max_lines_per_image"])
tmp = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\live_match")
tmp.mkdir(parents=True, exist_ok=True)
sizes = []
for idx, start in enumerate(range(0, len(lines), limit), 1):
    chunk = "\n".join(lines[start : start + limit])
    p = tmp / f"chunk_{idx}.png"
    render_text_image(
        chunk, p,
        size=int(cfg["image_size"]), font_size=int(cfg["font_size"]),
        min_font_size=int(cfg["min_font_size"]), margin=int(cfg["margin"]),
        line_spacing=float(cfg["line_spacing"]),
        font_path=str(cfg.get("font_path") or ""), allow_grow=True,
    )
    with Image.open(p) as im:
        sizes.append((len(chunk.splitlines()), im.size))
print("EXPECTED_CHUNKS", sizes)
print("OBSERVED_LIVE", [(1280, 1119), (1280, 256)])
