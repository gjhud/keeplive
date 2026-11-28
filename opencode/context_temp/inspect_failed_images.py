import sys
from pathlib import Path

from PIL import Image, ImageSequence

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(ROOT / "data" / "plugins"))
from bilikards import card_crop

names = [
    "media_image_20261126223639372_b351.gif",
    "media_image_20261126223731214_7da0.gif",
    "media_image_20261126223811430_d234.jpg",
    "media_image_20261126223816237_693f.png",
    "media_image_20261126232534556_5340.jpg",
]
base = ROOT / "data" / "temp"
for name in names:
    path = base / name
    print("FILE", name, "bytes", path.stat().st_size, flush=True)
    with Image.open(path) as im:
        print("  image", im.format, im.mode, im.size, "frames", getattr(im, "n_frames", 1), flush=True)
        first = next(ImageSequence.Iterator(im)).convert("RGB")
    try:
        crops = card_crop.crop_card_images(first.tobytes() if False else b"")
    except Exception:
        pass
    # crop_card_images takes bytes; encode first frame as JPEG
    import io
    buf = io.BytesIO()
    first.save(buf, format="JPEG", quality=95)
    try:
        crops = card_crop.crop_card_images(buf.getvalue())
        print("  crops", len(crops), [len(c) for c in crops[:5]], flush=True)
    except Exception as exc:
        print("  crop error", type(exc).__name__, str(exc), flush=True)
