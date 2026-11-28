import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode")


def bitmap(ch, cjk):
    img = Image.new("L", (140, 140), 0)
    d = ImageDraw.Draw(img)
    font = ct._font(80, cjk=cjk)
    d.text((10, 10), ch, font=font, fill=255)
    return np.array(img)


ref_apos_cjk = bitmap("'", True)
ref_apos_latin = bitmap("'", False)
print("APOS_CJK_SUM", int(ref_apos_cjk.sum()), "APOS_LATIN_SUM", int(ref_apos_latin.sum()))

for ch in "，。：、！？（）「」“”‘’；…—·":
    arr = bitmap(ch, ord(ch) > 0x2E80)
    same_cjk = bool(np.array_equal(arr, ref_apos_cjk))
    same_latin = bool(np.array_equal(arr, ref_apos_latin))
    print("GLYPH", repr(ch), "U+%04X" % ord(ch), "INK", int(arr.sum()),
          "EQ_APOS_CJK", same_cjk, "EQ_APOS_LATIN", same_latin)

# Render the whole description and save it for visual inspection.
desc = "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。（测试）「闪击」、闪击！"
card = {
    "name": "标点测试", "faction": "Germany", "card_type": "order",
    "rarity": "Elite", "cost": 2, "description": desc,
}
(OUT / "punct_test.png").write_bytes(ct.render_template_png(card, None))
print("RENDER_SAVED", OUT / "punct_test.png")
