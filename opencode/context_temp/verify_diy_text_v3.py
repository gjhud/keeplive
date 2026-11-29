"""Verification for lifting order-card body text by 10 output pixels."""

import importlib.util
from pathlib import Path

from PIL import Image, ImageChops

NEW_PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
PREV_PATH = Path(r"C:\Users\Administrator\Desktop\备份\diy_text_shift10_20261129_1125\card_template.py")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_diy_text_v3.txt")
lines = []


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(name, condition, extra=""):
    lines.append(("PASS " if condition else "FAIL ") + name + (" :: " + extra if extra else ""))


new = load("ct_shifted", NEW_PATH)
prev = load("ct_before_shift", PREV_PATH)
prev.ASSET_DIR = new.ASSET_DIR
prev.TEMPLATE_DIR = new.TEMPLATE_DIR
prev.FONT_DIR = new.FONT_DIR
prev.CJK_FONT = new.CJK_FONT


def render(module, spec):
    original = module._draw_body
    calls = []

    def wrapper(draw, cx, start_y, text, size, max_width, bottom=module.BODY_BOTTOM):
        calls.append(start_y)
        return original(draw, cx, start_y, text, size, max_width, bottom)

    module._draw_body = wrapper
    try:
        image = module.render_template(spec, None)
    finally:
        module._draw_body = original
    return image, calls[0]


order = {
    "card_type": "order",
    "faction": "Germany",
    "rarity": "Standard",
    "cost": 3,
    "name": "闪击指令",
    "description": "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。",
    "keywords": [],
}
order_kw = dict(order, keywords=["闪电战"])
unit = dict(order, card_type="infantry", attack=2, defense=3)

prev_order, prev_y = render(prev, order)
new_order, new_y = render(new, order)
prev_kw, prev_kw_y = render(prev, order_kw)
new_kw, new_kw_y = render(new, order_kw)
prev_unit, prev_unit_y = render(prev, unit)
new_unit, new_unit_y = render(new, unit)

expected_plain = 512 - 10 / new.OUT_PER_TEMPLATE_Y
expected_kw = 537 - 10 / new.OUT_PER_TEMPLATE_Y
check("plain body y lifted", abs(new_y - expected_plain) < 1e-6,
      "prev=%.3f new=%.3f expected=%.3f" % (prev_y, new_y, expected_plain))
check("keyword body y lifted", abs(new_kw_y - expected_kw) < 1e-6,
      "prev=%.3f new=%.3f expected=%.3f" % (prev_kw_y, new_kw_y, expected_kw))
check("lift equals 10 output px", abs((prev_y - new_y) * new.OUT_PER_TEMPLATE_Y - 10) < 1e-6,
      "%.6f" % ((prev_y - new_y) * new.OUT_PER_TEMPLATE_Y))
check("unit body untouched", prev_unit_y == new_unit_y,
      "prev=%.3f new=%.3f" % (prev_unit_y, new_unit_y))
check("output size 500x702", new_order.size == (500, 702), str(new_order.size))

body_box = (100, 560, 500, 702)
diff_order = ImageChops.difference(
    prev_order.crop(body_box).convert("RGB"), new_order.crop(body_box).convert("RGB")
)
check("order body pixels moved", diff_order.getbbox() is not None,
      "bbox=%s" % (diff_order.getbbox(),))
diff_unit = ImageChops.difference(prev_unit.convert("RGB"), new_unit.convert("RGB"))
check("unit pixels unchanged", diff_unit.getbbox() is None,
      "bbox=%s" % (diff_unit.getbbox(),))

for image in (prev_order, new_order, prev_kw, new_kw, prev_unit, new_unit):
    image.close()
diff_order.close()
diff_unit.close()

OUT.write_text("\n".join(lines), encoding="utf-8")
print(
    "WROTE",
    OUT,
    "PASS",
    sum(1 for line in lines if line.startswith("PASS")),
    "FAIL",
    sum(1 for line in lines if line.startswith("FAIL")),
)
