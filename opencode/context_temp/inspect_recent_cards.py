import io
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
import card_crop  # noqa: E402

root = Path(r"C:\Users\Administrator\Documents\默认项目\data\temp")
files = sorted(
    [
        p
        for p in root.glob("media_image_*.jpg")
        if p.stat().st_size > 30000
    ],
    key=lambda p: p.stat().st_mtime,
    reverse=True,
)[:12]

for path in files:
    with Image.open(path) as im:
        im = im.convert("RGB")
        scale = min(1.0, card_crop.DETECT_MAX_SIDE / max(im.size))
        small = im.resize(
            (max(1, int(im.width * scale)), max(1, int(im.height * scale))),
            Image.LANCZOS,
        )
        boxes = card_crop._component_boxes(card_crop._content_mask(small))
        scaled = [(int(x0 / scale), int(y0 / scale), int(x1 / scale), int(y1 / scale)) for x0, y0, x1, y1 in boxes]
        print(path.name, im.size, f"scale={scale:.3f}", "legacy_boxes=", scaled)
