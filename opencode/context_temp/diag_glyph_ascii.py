import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\diag_glyph_ascii.txt")
lines = []
for ch in "，。：、！？（）「」‘’'":
    img = Image.new("L", (60, 60), 0)
    d = ImageDraw.Draw(img)
    font = ct._font(24, cjk=ord(ch) > 0x2E80)
    d.text((2, 2), ch, font=font, fill=255)
    arr = np.array(img)
    lines.append("CHAR " + repr(ch) + " U+%04X" % ord(ch))
    ys, xs = np.where(arr > 60)
    if len(ys):
        lines.append("  BBOX x=%d..%d y=%d..%d" % (xs.min(), xs.max(), ys.min(), ys.max()))
    for row in arr[::2]:
        lines.append("  " + "".join("#" if v > 100 else ("+" if v > 30 else ".") for v in row[::1]))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
