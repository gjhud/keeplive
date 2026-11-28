import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode")
x0, y0, x1, y1 = 20, 490, 480, 585
a = np.array(Image.open(OUT / "order_name_before2.png").convert("RGB"), dtype=np.int16)[y0:y1, x0:x1]
b = np.array(Image.open(OUT / "order_name_after2.png").convert("RGB"), dtype=np.int16)[y0:y1, x0:x1]
da = a.max(axis=2) < 110
db = b.max(axis=2) < 110
removed = da & ~db
added = db & ~da


def centroid(mask):
    ys, xs = np.where(mask)
    if not len(ys):
        return None
    return (round(float(xs.mean() + x0), 3), round(float(ys.mean() + y0), 3))


cr, ca = centroid(removed), centroid(added)
print("REMOVED_CENTROID", cr, "N", int(removed.sum()))
print("ADDED_CENTROID", ca, "N", int(added.sum()))
if cr and ca:
    print("PRECISE_SHIFT_X", round(ca[0] - cr[0], 3), "SHIFT_Y", round(ca[1] - cr[1], 3))

expected = 10 / ct.OUT_PER_TEMPLATE_Y * ct.OUT_PER_TEMPLATE_Y
print("EXPECTED_OUTPUT_SHIFT", round(expected, 3), "TEMPLATE_SHIFT", round(10 / ct.OUT_PER_TEMPLATE_Y, 3))

dummy = Image.new("RGB", (650, 650))
draw = ImageDraw.Draw(dummy)
descs = {
    "short": "抽两张牌",
    "medium": "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。",
    "long": "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。随后从你的牌库中抽一张牌，并将其终身化；如果本回合已经打出过指令牌，则改为抽两张牌并随机销毁一张敌方单位。",
    "huge": "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。" * 8,
}
for label, desc in descs.items():
    size = ct._adaptive_body_size(draw, desc, 360, 536)
    print("DESC_SIZE", label, "CHARS", len(desc), "FONT", size)
    arr = np.array(Image.open(OUT / f"desc_{label}_after.png").convert("RGB"), dtype=np.int16) if (OUT / f"desc_{label}_after.png").exists() else None
    if arr is not None:
        crop = arr[598:695, 10:490]
        mask = crop.max(axis=2) < 110
        ys, xs = np.where(mask)
        print("  PIXELS", int(mask.sum()), "TOP", round(float(ys.min() + 598), 1) if len(ys) else None,
              "BOTTOM", round(float(ys.max() + 598), 1) if len(ys) else None)
