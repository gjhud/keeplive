import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode")

order = {
    "name": "光影之刃", "faction": "Germany", "card_type": "order",
    "rarity": "Elite", "cost": 2, "description": "抽两张牌",
}
(OUT / "order_name_before2.png").write_bytes(ct.render_template_png(order, None))

for label, desc in (
    ("short", "抽两张牌"),
    ("medium", "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。"),
    ("long", "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。随后从你的牌库中抽一张牌，并将其终身化；如果本回合已经打出过指令牌，则改为抽两张牌并随机销毁一张敌方单位。"),
):
    card = dict(order)
    card["description"] = desc
    (OUT / f"desc_{label}_before.png").write_bytes(ct.render_template_png(card, None))
    print("BASELINE", label, "CHARS", len(desc))
