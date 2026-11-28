import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\diag_anchor_lm.txt")
lines = []
for ch in "中，。：、'A":
    font = ct._font(24, cjk=ord(ch) > 0x2E80)
    for anchor in ("lm", None):
        img = Image.new("L", (80, 80), 0)
        d = ImageDraw.Draw(img)
        if anchor:
            d.text((40, 40), ch, font=font, fill=255, anchor=anchor)
        else:
            d.text((40, 40 - 22), ch, font=font, fill=255)
        arr = np.array(img)
        ys, xs = np.where(arr > 60)
        bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(ys) else None
        lines.append("CHAR %r ANCHOR %s BBOX %s" % (ch, anchor, bbox))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
