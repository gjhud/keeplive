"""Verify 7px lift, Latin size compensation, and 飞虎队 first-line wrap."""

import importlib.util
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

NEW_PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
OLD_PATH = Path(r"C:\Users\Administrator\Desktop\备份\diy_shift7_size22_20261129_1145\card_template.py")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_diy_tune.txt")
lines = []


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(name, condition, extra=""):
    lines.append(("PASS " if condition else "FAIL ") + name + (" :: " + extra if extra else ""))


new = load("ct_tuned", NEW_PATH)
old = load("ct_old", OLD_PATH)
for module in (old,):
    module.ASSET_DIR = new.ASSET_DIR
    module.TEMPLATE_DIR = new.TEMPLATE_DIR
    module.FONT_DIR = new.FONT_DIR
    module.CJK_FONT = new.CJK_FONT

check("unit body max stays 30", new.BODY_MAX_SIZE == 30, str(new.BODY_MAX_SIZE))
check("order body max 22", new.ORDER_BODY_MAX_SIZE == 22, str(new.ORDER_BODY_MAX_SIZE))
check("latin factor 1.35", new.LATIN_BODY_FACTOR == 1.35, str(new.LATIN_BODY_FACTOR))
check("extra lift 7", new.EXTRA_LIFT_PX == 7, str(new.EXTRA_LIFT_PX))

spec = {
    "card_type": "order",
    "faction": "USA",
    "rarity": "Limited",
    "cost": 4,
    "name": "飞虎队",
    "description": "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。",
    "keywords": ["闪电战"],
}
unit = dict(spec, card_type="infantry", attack=2, defense=3, keywords=[])


def render(module, card_spec):
    centered = []
    bodies = []
    orig_centered = module._draw_centered
    orig_body = module._draw_body

    def wrap_centered(draw, xy, text, *args, **kwargs):
        centered.append((text, xy))
        return orig_centered(draw, xy, text, *args, **kwargs)

    def wrap_body(draw, cx, start_y, text, size, max_width,
                  bottom=module.BODY_BOTTOM, latin_factor=1.0):
        bodies.append((start_y, size))
        try:
            return orig_body(draw, cx, start_y, text, size, max_width, bottom,
                             latin_factor=latin_factor)
        except TypeError:
            return orig_body(draw, cx, start_y, text, size, max_width, bottom)

    module._draw_centered = wrap_centered
    module._draw_body = wrap_body
    try:
        image = module.render_template(card_spec, None)
    finally:
        module._draw_centered = orig_centered
        module._draw_body = orig_body
    return image, centered, bodies


old_card, old_centered, old_bodies = render(old, spec)
new_card, new_centered, new_bodies = render(new, spec)
old_unit, _, old_unit_bodies = render(old, unit)
new_unit, _, new_unit_bodies = render(new, unit)

old_name_y = next(y for text, (_, y) in old_centered if text == "飞虎队")
new_name_y = next(y for text, (_, y) in new_centered if text == "飞虎队")
old_kw_y = next(y for text, (_, y) in old_centered if text == "闪电战")
new_kw_y = next(y for text, (_, y) in new_centered if text == "闪电战")
old_body_y, _ = old_bodies[0]
new_body_y, new_body_size = new_bodies[0]

check("name lifted 7 output px",
      abs((old_name_y - new_name_y) * new.OUT_PER_TEMPLATE_Y - 7) < 1e-6,
      "old=%.3f new=%.3f" % (old_name_y, new_name_y))
check("keyword lifted 7 output px",
      abs((old_kw_y - new_kw_y) * new.OUT_PER_TEMPLATE_Y - 7) < 1e-6,
      "old=%.3f new=%.3f" % (old_kw_y, new_kw_y))
check("body lifted 7 output px",
      abs((old_body_y - new_body_y) * new.OUT_PER_TEMPLATE_Y - 7) < 1e-6,
      "old=%.3f new=%.3f" % (old_body_y, new_body_y))
check("body size is 22", new_body_size == 22, str(new_body_size))

probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
wrapped = new._wrap_lines(ImageDraw.Draw(probe), spec["description"],
                          new_body_size, 360, new.LATIN_BODY_FACTOR)
first_line = "".join(ch for ch, _ in wrapped[0])
check("first line starts with 召集", first_line.startswith("召集"), first_line)
check("first line ends with 动", first_line.endswith("动"), first_line)

latin_items = new._text_items("P40", 22, False, new.LATIN_BODY_FACTOR)
expected_latin_font = new._font(30, cjk=False, bold=False)
check("non-CJK uses scaled font", all(font is expected_latin_font for _, font in latin_items),
      str([new._font(30, cjk=False, bold=False) is font for _, font in latin_items]))
cjk_items = new._text_items("动", 22, False, new.LATIN_BODY_FACTOR)
check("CJK keeps base size", cjk_items[0][1] is new._font(22, cjk=True, bold=False))

check("output size 500x702", new_card.size == (500, 702), str(new_card.size))
check("unit untouched", ImageChops.difference(
    old_unit.convert("RGB"), new_unit.convert("RGB")).getbbox() is None)
check("unit body y unchanged", old_unit_bodies[0][0] == new_unit_bodies[0][0],
      "old=%.3f new=%.3f" % (old_unit_bodies[0][0], new_unit_bodies[0][0]))

for image in (old_card, new_card, old_unit, new_unit, probe):
    image.close()

OUT.write_text("\n".join(lines), encoding="utf-8")
print(
    "WROTE",
    OUT,
    "PASS",
    sum(1 for line in lines if line.startswith("PASS")),
    "FAIL",
    sum(1 for line in lines if line.startswith("FAIL")),
)
