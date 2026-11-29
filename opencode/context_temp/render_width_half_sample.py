import importlib.util
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_sample", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

card = ct.render_template({
    "card_type": "order",
    "faction": "USA",
    "rarity": "Limited",
    "cost": 4,
    "name": "飞虎队",
    "description": "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。",
}, None)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\width_half_sample.png")
card.save(OUT)
card.close()
print("WROTE", OUT)
