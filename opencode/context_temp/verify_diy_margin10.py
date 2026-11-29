"""Verify 10px edge margin and reduced Latin factor 1.15."""

import importlib.util
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

NEW_PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
OLD_PATH = Path(r"C:\Users\Administrator\Desktop\备份\diy_margin10_factor115_20261129_1205\card_template.py")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_diy_margin10.txt")
lines = []


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(name, condition, extra=""):
    lines.append(("PASS " if condition else "FAIL ") + name +
                 (" :: " + extra if extra else ""))


new = load("ct_m10_new", NEW_PATH)
old = load("ct_m10_old", OLD_PATH)
old.ASSET_DIR = new.ASSET_DIR
old.TEMPLATE_DIR = new.TEMPLATE_DIR
old.FONT_DIR = new.FONT_DIR
old.CJK_FONT = new.CJK_FONT

card_w = new.CARD_BOX[2] - new.CARD_BOX[0]
expected_width = card_w - 2 * 10 / new.OUT_PER_TEMPLATE_X
check("edge margin constant 10", new.TEXT_EDGE_MARGIN_PX == 10,
      str(new.TEXT_EDGE_MARGIN_PX))
check("body width derived for 10px",
      abs(new.BODY_MAX_WIDTH - expected_width) < 1e-6,
      "new=%.3f expected=%.3f" % (new.BODY_MAX_WIDTH, expected_width))
check("latin factor 1.15", new.LATIN_BODY_FACTOR == 1.15,
      str(new.LATIN_BODY_FACTOR))
check("order cap 26", new.ORDER_BODY_MAX_SIZE == 26,
      str(new.ORDER_BODY_MAX_SIZE))
check("unit cap 30", new.BODY_MAX_SIZE == 30, str(new.BODY_MAX_SIZE))
check("extra lift 7", new.EXTRA_LIFT_PX == 7, str(new.EXTRA_LIFT_PX))

spec = {
    "card_type": "order",
    "faction": "USA",
    "rarity": "Limited",
    "cost": 4,
    "name": "飞虎队",
    "description": "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。",
}
# Real 飞虎队 in diy_cards.json has no keywords field; keep the verified spec
# faithful to it.  A separate spec covers the keyword branch for position only.
spec_kw = dict(spec, keywords=["闪电战"])
unit = dict(spec, card_type="infantry", attack=2, defense=3, keywords=[])


def render(module, card_spec):
    centered, bodies = [], []
    orig_centered, orig_body = module._draw_centered, module._draw_body

    def wrap_centered(draw, xy, text, *args, **kwargs):
        centered.append((text, xy))
        return orig_centered(draw, xy, text, *args, **kwargs)

    def wrap_body(draw, cx, start_y, text, size, max_width,
                  bottom=module.BODY_BOTTOM, latin_factor=1.0):
        bodies.append((start_y, size, max_width, latin_factor))
        try:
            return orig_body(draw, cx, start_y, text, size, max_width,
                             bottom, latin_factor=latin_factor)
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
_, old_kw_centered, _ = render(old, spec_kw)
_, new_kw_centered, new_kw_bodies = render(new, spec_kw)
old_unit, _, _ = render(old, unit)
new_unit, _, new_unit_bodies = render(new, unit)

old_name_y = next(y for text, (_, y) in old_centered if text == "飞虎队")
new_name_y = next(y for text, (_, y) in new_centered if text == "飞虎队")
old_kw_y = next(y for text, (_, y) in old_kw_centered if text == "闪电战")
new_kw_y = next(y for text, (_, y) in new_kw_centered if text == "闪电战")
new_body_y, new_body_size, new_body_width, new_body_factor = new_bodies[0]

check("name lift unchanged", abs(new_name_y - old_name_y) < 1e-6,
      "old=%.3f new=%.3f" % (old_name_y, new_name_y))
check("keyword lift unchanged", abs(new_kw_y - old_kw_y) < 1e-6,
      "old=%.3f new=%.3f" % (old_kw_y, new_kw_y))
check("body uses 10px width", abs(new_body_width - expected_width) < 1e-6,
      "%.3f" % new_body_width)
check("body factor 1.15", abs(new_body_factor - 1.15) < 1e-6,
      str(new_body_factor))
check("body size 26 chosen", new_body_size == 26, str(new_body_size))

probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
wrapped = new._wrap_lines(draw, spec["description"], new_body_size,
                          new_body_width, new.LATIN_BODY_FACTOR)
first_line = "".join(ch for ch, _ in wrapped[0])
widest = max(sum(draw.textlength(ch, font=f) for ch, f in line)
             for line in wrapped)
edge_px = ((card_w - widest) / 2) * new.OUT_PER_TEMPLATE_X
check("first line starts 召集", first_line.startswith("召集"), first_line)
check("first line ends 动", first_line.endswith("动"), first_line)
check("widest line within width", widest <= new_body_width + 1e-6,
      "widest=%.2f limit=%.2f" % (widest, new_body_width))
check("edge margin at least 10px", edge_px >= 10,
      "margin=%.2fpx widest=%.2f" % (edge_px, widest))

latin_size = int(round(new_body_size * new.LATIN_BODY_FACTOR))
scaled_font = new._font(latin_size, cjk=False, bold=False)
cjk_font = new._font(new_body_size, cjk=True, bold=False)
items = new._text_items(spec["description"], new_body_size, False,
                        new.LATIN_BODY_FACTOR)
non_cjk = [ch for ch in spec["description"] if ord(ch) <= 0x2E80]
check("non-CJK chars found", len(non_cjk) > 0, repr(non_cjk))
check("all non-CJK use scaled font",
      all(font is scaled_font for ch, font in items if ord(ch) <= 0x2E80),
      "latin_size=%d" % latin_size)
check("CJK chars keep base size",
      all(font is cjk_font for ch, font in items if ord(ch) > 0x2E80))

check("output size 500x702", new_card.size == (500, 702), str(new_card.size))
check("unit width stays 360",
      all(abs(b[2] - 360) < 1e-6 for b in new_unit_bodies),
      str(new_unit_bodies))
check("unit factor stays 1.0",
      all(abs(b[3] - 1.0) < 1e-6 for b in new_unit_bodies),
      str(new_unit_bodies))
check("unit unchanged", ImageChops.difference(
    old_unit.convert("RGB"), new_unit.convert("RGB")).getbbox() is None)

for image in (old_card, new_card, old_unit, new_unit, probe):
    image.close()

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "PASS",
      sum(1 for line in lines if line.startswith("PASS")), "FAIL",
      sum(1 for line in lines if line.startswith("FAIL")))
