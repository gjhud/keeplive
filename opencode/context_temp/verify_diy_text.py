"""Single-card verification for DIY order name weight and body placement."""

import importlib.util
from pathlib import Path

from PIL import ImageChops

NEW_PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
OLD_PATH = Path(r"C:\Users\Administrator\Desktop\备份\diy_text_bold_20261129_1015\card_template.py")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_diy_text.txt")
lines = []


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(name, condition, extra=""):
    lines.append(("PASS " if condition else "FAIL ") + name + (" :: " + extra if extra else ""))


new = load("ct_new", NEW_PATH)
old = load("ct_old", OLD_PATH)
# The backup copy has no assets beside it; point it at the live asset tree.
old.ASSET_DIR = new.ASSET_DIR
old.TEMPLATE_DIR = new.TEMPLATE_DIR
old.FONT_DIR = new.FONT_DIR
old.CJK_FONT = new.CJK_FONT


def render(module, spec):
    original = module._draw_body
    calls = []

    def wrapper(draw, cx, start_y, text, size, max_width, bottom=module.BODY_BOTTOM):
        calls.append((start_y, size))
        return original(draw, cx, start_y, text, size, max_width, bottom)

    module._draw_body = wrapper
    try:
        image = module.render_template(spec, None)
    finally:
        module._draw_body = original
    return image, calls


def diff_box(a, b, box):
    crop_a = a.crop(box)
    crop_b = b.crop(box)
    diff = ImageChops.difference(crop_a.convert("RGB"), crop_b.convert("RGB"))
    bbox = diff.getbbox()
    changed = sum(1 for px in diff.getdata() if px != (0, 0, 0))
    crop_a.close()
    crop_b.close()
    diff.close()
    return bbox, changed


spec_plain = {
    "card_type": "order",
    "faction": "Germany",
    "rarity": "Standard",
    "cost": 3,
    "name": "闪击指令",
    "description": "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。",
    "keywords": [],
}
spec_keyword = dict(spec_plain, keywords=["闪电战"])

old_plain, old_plain_calls = render(old, spec_plain)
new_plain, new_plain_calls = render(new, spec_plain)
old_kw, old_kw_calls = render(old, spec_keyword)
new_kw, new_kw_calls = render(new, spec_keyword)

check("old no-keyword body y", old_plain_calls[0][0] == 536, str(old_plain_calls))
check("new no-keyword body y", new_plain_calls[0][0] == 512, str(new_plain_calls))
check("old keyword body y", old_kw_calls[0][0] == 536, str(old_kw_calls))
check("new keyword body y", new_kw_calls[0][0] == 537, str(new_kw_calls))
check("output size", new_plain.size == (500, 702), str(new_plain.size))

name_box = (100, 515, 500, 565)
body_box = (100, 570, 500, 702)
name_bbox, name_changed = diff_box(old_plain, new_plain, name_box)
body_bbox, body_changed = diff_box(old_plain, new_plain, body_box)
check("order name weight changed", name_changed > 0, "changed_px=%d bbox=%s" % (name_changed, name_bbox))
check("body placement changed", body_changed > 0, "changed_px=%d bbox=%s" % (body_changed, body_bbox))
check("render memory bounded", new_plain.size[0] * new_plain.size[1] == 351000)

class FakeDraw:
    def __init__(self):
        self.calls = []

    def textlength(self, ch, font):
        return 10.0

    def text(self, xy, ch, font=None, fill=None, anchor=None, **kwargs):
        self.calls.append(kwargs)


fake_bold = FakeDraw()
new._draw_centered(fake_bold, (0, 0), "闪击", 40, (0, 0, 0), 410,
                   bold=True, thicken_cjk=True)
check("stroke applied to CJK", len(fake_bold.calls) == 2
      and all(c.get("stroke_width") == 1 for c in fake_bold.calls),
      str(fake_bold.calls))
fake_plain = FakeDraw()
new._draw_centered(fake_plain, (0, 0), "闪击", 40, (0, 0, 0), 410,
                   bold=True, thicken_cjk=False)
check("no stroke when disabled", all("stroke_width" not in c for c in fake_plain.calls),
      str(fake_plain.calls))

for image in (old_plain, new_plain, old_kw, new_kw):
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
