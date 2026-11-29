"""Verify margin 35 with halved Latin: L2 narrower than L1, 2个 on line 3."""

import importlib.util
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

NEW_PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
OLD_PATH = Path(r"C:\Users\Administrator\Desktop\备份\margin35_20261129_1255\card_template.py")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_margin35.txt")
lines = []


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(name, condition, extra=""):
    lines.append(("PASS " if condition else "FAIL ") + name +
                 (" :: " + extra if extra else ""))


new = load("ct_m35_new", NEW_PATH)
old = load("ct_m35_old", OLD_PATH)
old.ASSET_DIR = new.ASSET_DIR
old.TEMPLATE_DIR = new.TEMPLATE_DIR
old.FONT_DIR = new.FONT_DIR
old.CJK_FONT = new.CJK_FONT

card_w = new.CARD_BOX[2] - new.CARD_BOX[0]
expected_width = card_w - 2 * 35 / new.OUT_PER_TEMPLATE_X
check("margin 35", new.TEXT_EDGE_MARGIN_PX == 35,
      str(new.TEXT_EDGE_MARGIN_PX))
check("body width ~362.92", abs(new.BODY_MAX_WIDTH - expected_width) < 1e-6,
      "%.3f" % new.BODY_MAX_WIDTH)
check("latin factor 0.575", abs(new.LATIN_BODY_FACTOR - 0.575) < 1e-9,
      str(new.LATIN_BODY_FACTOR))
check("baseline lift -12", new.LATIN_BASELINE_LIFT == -12,
      str(new.LATIN_BASELINE_LIFT))

latin_items = new._text_items("P-40 2", 26, False, new.LATIN_BODY_FACTOR)
latin_sizes = {getattr(font, "size", None) for _, font in latin_items}
check("latin glyph size 15", latin_sizes == {15}, str(latin_sizes))
check("Book font kept", "Franklin Gothic Book Regular.ttf" in
      str(getattr(latin_items[0][1], "path", "")))

spec = {
    "card_type": "order",
    "faction": "USA",
    "rarity": "Limited",
    "cost": 4,
    "name": "飞虎队",
    "description": "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。",
}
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
old_unit, _, _ = render(old, unit)
new_unit, _, new_unit_bodies = render(new, unit)

old_name_y = next(y for text, (_, y) in old_centered if text == "飞虎队")
new_name_y = next(y for text, (_, y) in new_centered if text == "飞虎队")
check("name unchanged", abs(new_name_y - old_name_y) < 1e-6,
      "old=%.3f new=%.3f" % (old_name_y, new_name_y))
body = new_bodies[0]
check("body width 362.92", abs(body[2] - expected_width) < 1e-6,
      "%.3f" % body[2])
check("body size 26", body[1] == 26, str(body[1]))
check("order lift -12", abs(body[4] + 12.0) < 1e-6, str(body[4]))
check("unit lift 0", all(abs(b[4]) < 1e-6 for b in new_unit_bodies),
      str(new_unit_bodies))

probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
wrapped = new._wrap_lines(draw, spec["description"], 26, expected_width,
                          new.LATIN_BODY_FACTOR)
joined = ["".join(ch for ch, _ in item) for item in wrapped]
widths = [sum(draw.textlength(ch, font=f) for ch, f in item)
          for item in wrapped]
check("three lines", len(joined) == 3, str(len(joined)))
check("line 1 ends 动", joined[0].endswith("动"), joined[0])
check("line 2 ends 召", joined[1].endswith("召"), joined[1])
check("line 3 contains 2个", "2个" in joined[2], joined[2])
diff = widths[0] - widths[1]
check("L2 narrower by ~20px", 18 <= diff <= 22,
      "L1=%.2f L2=%.2f diff=%.2f chars=%.2f" % (
          widths[0], widths[1], diff, diff / 26.0))
check("within width", all(w <= expected_width + 1e-6 for w in widths),
      str([round(w, 2) for w in widths]))

Y = 30
size = 26
factor = new.LATIN_BODY_FACTOR


def ink_bottom(text, lift):
    img = Image.new("RGBA", (900, 200), (0, 0, 0, 0))
    new._draw_body(ImageDraw.Draw(img), 400, Y, text, size, 880, bottom=190,
                   latin_factor=factor, baseline_lift=lift)
    box = img.getchannel("A").getbbox()
    bottom = box[3] if box else None
    img.close()
    return bottom


cjk_no = ink_bottom("召集使其获得动", 0.0)
lat_no = ink_bottom("P-40 2", 0.0)
cjk_fix = ink_bottom("召集使其获得动", new.LATIN_BASELINE_LIFT)
lat_fix = ink_bottom("P-40 2", new.LATIN_BASELINE_LIFT)
check("pre-fix Latin higher by 12", cjk_no - lat_no == 12,
      "cjk=%s latin=%s diff=%s" % (cjk_no, lat_no, cjk_no - lat_no))
check("post-fix bottoms aligned", abs(lat_fix - cjk_fix) <= 1,
      "cjk=%s latin=%s diff=%s" % (cjk_fix, lat_fix, lat_fix - cjk_fix))
check("CJK bottom unchanged", cjk_no == cjk_fix,
      "old=%s new=%s" % (cjk_no, cjk_fix))

check("output 500x702", new_card.size == (500, 702), str(new_card.size))
check("unit unchanged", ImageChops.difference(
    old_unit.convert("RGB"), new_unit.convert("RGB")).getbbox() is None)

for image in (old_card, new_card, old_unit, new_unit, probe):
    image.close()

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "PASS",
      sum(1 for line in lines if line.startswith("PASS")), "FAIL",
      sum(1 for line in lines if line.startswith("FAIL")))
