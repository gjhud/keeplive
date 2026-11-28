import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode")

art = Image.new("RGB", (800, 600), (35, 40, 48))
from PIL import ImageDraw

ImageDraw.Draw(art).rectangle((340, 240, 460, 360), fill=(255, 255, 255))

base = {
    "name": "位移测试",
    "faction": "Germany",
    "card_type": "tank",
    "rarity": "Elite",
    "cost": 3,
    "attack": 4,
    "defense": 2,
}

cases = {
    "default": {},
    "left1_up9": {"art_x": 1, "art_y": 9},
    "right1_down9": {"art_x": -1, "art_y": -9},
    "zoom14": {"art_scale": 1.4},
    "zoom07": {"art_scale": 0.7},
}


def white_centroid(png_path):
    arr = np.array(Image.open(png_path).convert("RGB"), dtype=np.int16)
    x0, y0, x1, y1 = 20, 10, 480, 535
    crop = arr[y0:y1, x0:x1]
    mask = (crop.min(axis=2) >= 245)
    ys, xs = np.where(mask)
    if not len(ys):
        return None, 0
    return (round(float(xs.mean() + x0), 2), round(float(ys.mean() + y0), 2)), len(ys)


results = {}
for label, extra in cases.items():
    spec = dict(base)
    spec.update(extra)
    path = OUT / f"art_offset_{label}.png"
    path.write_bytes(ct.render_template_png(spec, art))
    centroid, count = white_centroid(path)
    results[label] = (centroid, count)
    print(label, "CENTROID", centroid, "WHITE_PX", count, "BYTES", path.stat().st_size)

ref = results["default"][0]
for label in ("left1_up9", "right1_down9", "zoom14", "zoom07"):
    cur = results[label][0]
    if ref and cur:
        print("DELTA", label, "DX", round(cur[0] - ref[0], 2), "DY", round(cur[1] - ref[1], 2))
print("ART_RATIO_ZOOM14", round(results["zoom14"][1] / results["default"][1], 2))
print("ART_RATIO_ZOOM07", round(results["zoom07"][1] / results["default"][1], 2))
