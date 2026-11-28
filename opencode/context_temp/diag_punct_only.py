import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\diag_punct_only.txt")
card = {
    "name": "标点", "faction": "Germany", "card_type": "order",
    "rarity": "Elite", "cost": 2,
    "description": "，。：、！？（）「」",
}
img = ct.render_template(card, None)
arr = np.array(img.convert("RGB"), dtype=np.int16)
crop = arr[600:700, 10:490]
mask = crop.max(axis=2) < 130
lines = []
for y in range(0, mask.shape[0], 2):
    row = []
    for x in range(0, mask.shape[1], 2):
        ratio = mask[y:y + 2, x:x + 2].mean()
        row.append("#" if ratio > 0.35 else ("+" if ratio > 0.1 else "."))
    lines.append("".join(row).rstrip())
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
