"""Verify soft-bold order name sits between no outline and opaque outline."""

import importlib.util
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

NEW_PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
NONE_PATH = Path(r"C:\Users\Administrator\Desktop\备份\diy_text_shift10_20261129_1125\card_template.py")
HARD_PATH = Path(r"C:\Users\Administrator\Desktop\备份\diy_text_tune_20261129_1120\card_template.py")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_diy_softbold.txt")
lines = []


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(name, condition, extra=""):
    lines.append(("PASS " if condition else "FAIL ") + name + (" :: " + extra if extra else ""))


new = load("ct_soft", NEW_PATH)
none = load("ct_none", NONE_PATH)
hard = load("ct_hard", HARD_PATH)
for module in (none, hard):
    module.ASSET_DIR = new.ASSET_DIR
    module.TEMPLATE_DIR = new.TEMPLATE_DIR
    module.FONT_DIR = new.FONT_DIR
    module.CJK_FONT = new.CJK_FONT

check("soft alpha constant", new.NAME_SOFT_BOLD_ALPHA == 85,
      str(new.NAME_SOFT_BOLD_ALPHA))
check("soft_bold_alpha parameter present",
      "soft_bold_alpha=0" in NEW_PATH.read_text(encoding="utf-8"))

order = {
    "card_type": "order",
    "faction": "Germany",
    "rarity": "Standard",
    "cost": 3,
    "name": "闪击指令",
    "description": "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。",
    "keywords": [],
}
unit = dict(order, card_type="infantry", attack=2, defense=3)

none_order = none.render_template(order, None)
hard_order = hard.render_template(order, None)
soft_order = new.render_template(order, None)
none_unit = none.render_template(unit, None)
soft_unit = new.render_template(unit, None)

check("output size 500x702", soft_order.size == (500, 702), str(soft_order.size))
check("unit unchanged", ImageChops.difference(
    none_unit.convert("RGB"), soft_unit.convert("RGB")).getbbox() is None)

name_box = (100, 515, 500, 558)
ref = none_order.crop(name_box).convert("L")


def delta(image):
    crop = image.crop(name_box).convert("L")
    return sum(ImageStat.Stat(ImageChops.difference(ref, crop)).mean)


soft_delta = delta(soft_order)
hard_delta = delta(hard_order)
check("soft bold adds weight", soft_delta > 0, "delta=%.4f" % soft_delta)
check("soft lighter than hard outline", soft_delta < hard_delta,
      "soft=%.4f hard=%.4f" % (soft_delta, hard_delta))

for image in (none_order, hard_order, soft_order, none_unit, soft_unit):
    image.close()
ref.close()

OUT.write_text("\n".join(lines), encoding="utf-8")
print(
    "WROTE",
    OUT,
    "PASS",
    sum(1 for line in lines if line.startswith("PASS")),
    "FAIL",
    sum(1 for line in lines if line.startswith("FAIL")),
)
