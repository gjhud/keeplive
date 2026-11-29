"""Verify width 0.62 + 1px Latin stroke, same height, margin 10."""

import importlib.util
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

NEW_PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
OLD_PATH = Path(
    r"C:\Users\Administrator\Desktop\备份\width_tune_20261129_1325\card_template.py"
)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_width062.txt")
lines = []


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(name, condition, extra=""):
    lines.append(("PASS " if condition else "FAIL ") + name +
                 (" :: " + extra if extra else ""))


new = load("ct_w62_new", NEW_PATH)
old = load("ct_w62_old", OLD_PATH)
old.ASSET_DIR = new.ASSET_DIR
old.TEMPLATE_DIR = new.TEMPLATE_DIR
old.FONT_DIR = new.FONT_DIR
old.CJK_FONT = new.CJK_FONT

card_w = new.CARD_BOX[2] - new.CARD_BOX[0]
expected_width = card_w - 2 * 10 / new.OUT_PER_TEMPLATE_X
check("margin 10", new.TEXT_EDGE_MARGIN_PX == 10, str(new.TEXT_EDGE_MARGIN_PX))
check("width 405.12", abs(new.BODY_MAX_WIDTH - expected_width) < 1e-6,
      "%.3f" % new.BODY_MAX_WIDTH)
check("width scale 0.62", abs(new.LATIN_BODY_WIDTH_SCALE - 0.62) < 1e-9,
      str(new.LATIN_BODY_WIDTH_SCALE))
check("stroke 1", new.LATIN_BODY_STROKE == 1, str(new.LATIN_BODY_STROKE))
check("lift -1", new.LATIN_BASELINE_LIFT == -1, str(new.LATIN_BASELINE_LIFT))
check("order size 29", new.ORDER_BODY_MAX_SIZE == 29,
      str(new.ORDER_BODY_MAX_SIZE))

probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
items = new._text_items("P-40 2", 29, False, 1.0, True, 0.62)
sizes = {getattr(font, "size", None) for _, font in items}
check("same glyph size", sizes == {29}, str(sizes))
check("Book font kept", "Franklin Gothic Book Regular.ttf" in
      str(getattr(items[0][1], "path", "")))
wide = new._text_width(draw, items, 1.0)
squeezed = new._text_width(draw, items, 0.62)
check("width factor applied", abs(squeezed - wide * 0.62) < 1e-6,
      "wide=%.3f squeezed=%.3f" % (wide, squeezed))

spec = {
    "card_type": "order", "faction": "USA", "rarity": "Limited", "cost": 4,
    "name": "飞虎队",
    "description": "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。",
}
unit = dict(spec, card_type="infantry", attack=2, defense=3, keywords=[])


def render(module, card_spec):
    bodies, centered = [], []
    orig_body, orig_centered = module._draw_body, module._draw_centered

    def wrap_body(d, cx, sy, text, size, max_width, *args, **kwargs):
        bodies.append((sy, size, max_width, kwargs))
        return orig_body(d, cx, sy, text, size, max_width, *args, **kwargs)

    def wrap_centered(d, xy, text, *args, **kwargs):
        centered.append((text, xy))
        return orig_centered(d, xy, text, *args, **kwargs)

    module._draw_body = wrap_body
    module._draw_centered = wrap_centered
    try:
        image = module.render_template(card_spec, None)
    finally:
        module._draw_body = orig_body
        module._draw_centered = orig_centered
    return image, centered, bodies


new_card, new_centered, new_bodies = render(new, spec)
old_unit, _, _ = render(old, unit)
new_unit, _, new_unit_bodies = render(new, unit)

body = new_bodies[0]
check("body width 405.12", abs(body[2] - expected_width) < 1e-6, "%.3f" % body[2])
check("body size 29", body[1] == 29, str(body[1]))
check("latin factor 1.0", body[3].get("latin_factor") == 1.0, str(body[3]))
check("latin stroke 1", body[3].get("latin_stroke") == 1, str(body[3]))
check("latin width scale 0.62", body[3].get("latin_width_scale") == 0.62, str(body[3]))
check("order lift -1", abs(body[3].get("baseline_lift", 0) + 1.0) < 1e-6,
      str(body[3].get("baseline_lift")))
check("unit untouched", all(
    b[1] == 30 and abs(b[2] - 360) < 1e-6 and
    b[3].get("latin_width_scale", 1.0) == 1.0 and
    b[3].get("latin_stroke", 0) == 0 and
    abs(b[3].get("baseline_lift", 0)) < 1e-6 for b in new_unit_bodies),
    str(new_unit_bodies))
check("unit pixels identical",
      ImageChops.difference(old_unit.convert("RGB"),
                            new_unit.convert("RGB")).getbbox() is None)
name_y = next(y for text, (_, y) in new_centered if text == "飞虎队")
check("name position unchanged", abs(name_y - (
    486 - (10 + new.EXTRA_LIFT_PX) / new.OUT_PER_TEMPLATE_Y)) < 1e-6,
    "%.3f" % name_y)

wrapped = new._wrap_lines(draw, spec["description"], 29, expected_width,
                          1.0, True, 0.62)
joined = ["".join(ch for ch, _ in item) for item in wrapped]
widths = [sum(new._char_width(draw, ch, font, 0.62) for ch, font in item)
          for item in wrapped]
check("three lines", len(joined) == 3, str(len(joined)))
check("line 1 ends 动", joined[0].endswith("动"), joined[0])
check("line 2 ends 召", joined[1].endswith("召"), joined[1])
check("line 3 contains 2个", "2个" in joined[2], joined[2])
diff = widths[0] - widths[1]
check("L2 narrower ~0.88 CJK", 24 <= diff <= 27,
      "L1=%.2f L2=%.2f diff=%.2f chars=%.2f" % (
          widths[0], widths[1], diff, diff / 29.0))
check("within width", all(w <= expected_width + 1e-6 for w in widths),
      str([round(w, 2) for w in widths]))

Y = 30


def ink_bottom(text):
    img = Image.new("RGBA", (900, 200), (0, 0, 0, 0))
    new._draw_body(ImageDraw.Draw(img), 400, Y, text, 29, 880, bottom=190,
                   latin_factor=1.0, baseline_lift=new.LATIN_BASELINE_LIFT,
                   latin_book=True, latin_width_scale=0.62,
                   latin_stroke=new.LATIN_BODY_STROKE)
    box = img.getchannel("A").getbbox()
    bottom = box[3] if box else None
    img.close()
    return bottom


cjk_bottom = ink_bottom("召集使其获得动")
lat_bottom = ink_bottom("P-40 2")
check("ink bottoms aligned", abs(lat_bottom - cjk_bottom) <= 1,
      "cjk=%s latin=%s diff=%s" % (cjk_bottom, lat_bottom,
                                   lat_bottom - cjk_bottom))
check("output 500x702", new_card.size == (500, 702), str(new_card.size))

for image in (new_card, old_unit, new_unit, probe):
    image.close()

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "PASS",
      sum(1 for line in lines if line.startswith("PASS")), "FAIL",
      sum(1 for line in lines if line.startswith("FAIL")))
