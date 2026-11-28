import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode")
dummy = Image.new("RGB", (650, 650))
draw = ImageDraw.Draw(dummy)

base = {
    "name": "测试卡", "faction": "Germany", "rarity": "Elite",
    "cost": 3, "attack": 4, "defense": 2,
}
descs = {
    "short": "抽两张牌",
    "medium": "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。",
    "long": "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。随后从你的牌库中抽一张牌，并将其终身化；如果本回合已经打出过指令牌，则改为抽两张牌并随机销毁一张敌方单位。",
    "huge": "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。" * 8,
}

for kind, extra in (("UNIT", {"card_type": "tank"}), ("ORDER", {"card_type": "order"})):
    base_card = dict(base)
    base_card.update(extra)
    text_y = 504 if kind == "UNIT" else 536
    for label, desc in descs.items():
        size = ct._adaptive_body_size(draw, desc, 360, text_y)
        card = dict(base_card)
        card["description"] = desc
        raw = ct.render_template_png(card, None)
        path = OUT / f"final_{kind}_{label}.png"
        path.write_bytes(raw)
        arr = np.array(Image.open(path).convert("RGB"), dtype=np.int16)
        crop = arr[598:695, 10:490]
        mask = crop.max(axis=2) < 110
        ys, _ = np.where(mask)
        bottom = round(float(ys.max() + 598), 1) if len(ys) else None
        print(kind, label.upper(), "CHARS", len(desc), "FONT", size,
              "BOTTOM", bottom, "LIMIT", 692.4, "OK", (bottom is None or bottom <= 693),
              "BYTES", len(raw))
