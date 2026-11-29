"""Verify Latin/CJK ink-bottom alignment plus 10px margin and 1.15 factor."""

import importlib.util
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

NEW_PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
OLD_PATH = Path(r"C:\Users\Administrator\Desktop\备份\diy_baseline2_20261129_1210\card_template.py")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_diy_baseline.txt")
lines = []


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(name, condition, extra=""):
    lines.append(("PASS " if condition else "FAIL ") + name +
                 (" :: " + extra if extra else ""))


new = load("ct_base_new", NEW_PATH)
old = load("ct_base_old", OLD_PATH)
old.ASSET_DIR = new.ASSET_DIR
old.TEMPLATE_DIR = new.TEMPLATE_DIR
old.FONT_DIR = new.FONT_DIR
old.CJK_FONT = new.CJK_FONT

card_w = new.CARD_BOX[2] - new.CARD_BOX[0]
expected_width = card_w - 2 * 10 / new.OUT_PER_TEMPLATE_X
check("edge margin 10", new.TEXT_EDGE_MARGIN_PX == 10,
      str(new.TEXT_EDGE_MARGIN_PX))
check("body width 405.12", abs(new.BODY_MAX_WIDTH - expected_width) < 1e-6,
      "%.3f" % new.BODY_MAX_WIDTH)
check("latin factor 1.15", new.LATIN_BODY_FACTOR == 1.15,
      str(new.LATIN_BODY_FACTOR))
check("baseline lift 2", new.LATIN_BASELINE_LIFT == 2,
      str(new.LATIN_BASELINE_LIFT))
check("order cap 26", new.ORDER_BODY_MAX_SIZE == 26,
      str(new.ORDER_BODY_MAX_SIZE))
check("unit cap 30", new.BODY_MAX_SIZE == 30, str(new.BODY_MAX_SIZE))

spec = {
    "card_type": "order",
    "faction": "USA",
    "rarity": "Limited",
    "cost": 4,
    "name": "飞虎队",
    "description": "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。",
}
spec_kw = dict(spec, keywords=["闪电战"])
unit = dict(spec, card_type="infantry", attack=2, defense=3, keywords=[])


def render(module, card_spec):
    centered, bodies = [], []
    orig_centered, orig_body = module._draw_centered, module._draw_body

    def wrap_centered(draw, xy, text, *args, **kwargs):
        centered.append((text, xy))
        return orig_centered(draw, xy, text, *args, **kwargs)

    def wrap_body(draw, cx, start_y, text, size, max_width,
                  bottom=module.BODY_BOTTOM, latin_factor=1.0,
                  baseline_lift=0.0):
        bodies.append((start_y, size, max_width, latin_factor, baseline_lift))
        try:
            return orig_body(draw, cx, start_y, text, size, max_width, bottom,
                             latin_factor=latin_factor,
                             baseline_lift=baseline_lift)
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


old_card, old_centered, _ = render(old, spec)
new_card, new_centered, new_bodies = render(new, spec)
_, old_kw_centered, _ = render(old, spec_kw)
_, new_kw_centered, _ = render(new, spec_kw)
old_unit, _, _ = render(old, unit)
new_unit, _, new_unit_bodies = render(new, unit)

old_name_y = next(y for text, (_, y) in old_centered if text == "飞虎队")
new_name_y = next(y for text, (_, y) in new_centered if text == "飞虎队")
old_kw_y = next(y for text, (_, y) in old_kw_centered if text == "闪电战")
new_kw_y = next(y for text, (_, y) in new_kw_centered if text == "闪电战")
body = new_bodies[0]
check("name unchanged", abs(new_name_y - old_name_y) < 1e-6,
      "old=%.3f new=%.3f" % (old_name_y, new_name_y))
check("keyword unchanged", abs(new_kw_y - old_kw_y) < 1e-6,
      "old=%.3f new=%.3f" % (old_kw_y, new_kw_y))
check("body width 405.12", abs(body[2] - expected_width) < 1e-6,
      "%.3f" % body[2])
check("body factor 1.15", abs(body[3] - 1.15) < 1e-6, str(body[3]))
check("order baseline lift 2", abs(body[4] - 2.0) < 1e-6, str(body[4]))
check("unit baseline lift 0", all(abs(b[4]) < 1e-6 for b in new_unit_bodies),
      str(new_unit_bodies))

Y = 30
size = 26
factor = new.LATIN_BODY_FACTOR


def ink_bottom(text, lift):
    img = Image.new("RGBA", (900, 120), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    new._draw_body(draw, 400, Y, text, size, 880, bottom=110,
                   latin_factor=factor, baseline_lift=lift)
    box = img.getchannel("A").getbbox()
    bottom = box[3] if box else None
    img.close()
    return bottom


cjk_no_lift = ink_bottom("召集使其获得动", 0.0)
lat_no_lift = ink_bottom("P-40 2", 0.0)
cjk_lift = ink_bottom("召集使其获得动", new.LATIN_BASELINE_LIFT)
lat_lift = ink_bottom("P-40 2", new.LATIN_BASELINE_LIFT)
check("pre-fix Latin bottom lower by 2",
      lat_no_lift - cjk_no_lift == 2,
      "cjk=%s latin=%s diff=%s" % (
          cjk_no_lift, lat_no_lift, lat_no_lift - cjk_no_lift))
check("post-fix bottoms aligned",
      abs(lat_lift - cjk_lift) <= 1,
      "cjk=%s latin=%s diff=%s" % (cjk_lift, lat_lift, lat_lift - cjk_lift))
check("CJK bottom unchanged by lift", cjk_no_lift == cjk_lift,
      "old=%s new=%s" % (cjk_no_lift, cjk_lift))

probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
wrapped = new._wrap_lines(draw, spec["description"], size, expected_width,
                          factor)
first_line = "".join(ch for ch, _ in wrapped[0])
widest = max(sum(draw.textlength(ch, font=f) for ch, f in line)
             for line in wrapped)
edge_px = ((card_w - widest) / 2) * new.OUT_PER_TEMPLATE_X
check("first line ends 动", first_line.endswith("动"), first_line)
check("within width", widest <= expected_width + 1e-6,
      "widest=%.2f limit=%.2f" % (widest, expected_width))
check("edge margin >= 10px", edge_px >= 10, "margin=%.2f" % edge_px)
check("output 500x702", new_card.size == (500, 702), str(new_card.size))
check("unit unchanged", ImageChops.difference(
    old_unit.convert("RGB"), new_unit.convert("RGB")).getbbox() is None)

for image in (old_card, new_card, old_unit, new_unit, probe):
    image.close()

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "PASS",
      sum(1 for line in lines if line.startswith("PASS")), "FAIL",
      sum(1 for line in lines if line.startswith("FAIL")))
