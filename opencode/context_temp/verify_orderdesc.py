import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode")

order = {
    "name": "光影之刃", "faction": "Germany", "card_type": "order",
    "rarity": "Elite", "cost": 2,
}
(OUT / "order_name_after2.png").write_bytes(ct.render_template_png(order, None))


def dark_centroid(path, box, cutoff=110):
    arr = np.array(Image.open(path).convert("RGB"), dtype=np.int16)
    x0, y0, x1, y1 = box
    crop = arr[y0:y1, x0:x1]
    mask = crop.max(axis=2) < cutoff
    ys, xs = np.where(mask)
    if not len(ys):
        return None, 0
    return (round(float(xs.mean() + x0), 2), round(float(ys.mean() + y0), 2)), len(ys)


before, cb = dark_centroid(OUT / "order_name_before2.png", (20, 500, 480, 580))
after, ca = dark_centroid(OUT / "order_name_after2.png", (20, 500, 480, 580))
print("NAME_BEFORE", before, "PX", cb)
print("NAME_AFTER", after, "PX", ca)
if before and after:
    print("NAME_DELTA_X", round(after[0] - before[0], 2),
          "DELTA_Y", round(after[1] - before[1], 2))

dummy = Image.new("RGB", (650, 650))
draw = ImageDraw.Draw(dummy)
descs = {
    "short": "抽两张牌",
    "medium": "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。",
    "long": "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。随后从你的牌库中抽一张牌，并将其终身化；如果本回合已经打出过指令牌，则改为抽两张牌并随机销毁一张敌方单位。",
}
for label, desc in descs.items():
    size = ct._adaptive_body_size(draw, desc, 360, 536)
    card = dict(order)
    card["description"] = desc
    path = OUT / f"desc_{label}_after.png"
    path.write_bytes(ct.render_template_png(card, None))
    arr = np.array(Image.open(path).convert("RGB"), dtype=np.int16)
    crop = arr[600:702, 10:490]
    mask = crop.max(axis=2) < 110
    ys, xs = np.where(mask)
    top = round(float(ys.min() + 600), 1) if len(ys) else None
    bottom = round(float(ys.max() + 600), 1) if len(ys) else None
    print("DESC", label, "CHARS", len(desc), "FONT_SIZE", size,
          "DARK_PX", int(mask.sum()), "TOP", top, "BOTTOM", bottom,
          "BYTES", path.stat().st_size)
