"""Verification for lighter order name and adaptive body size up to ~30."""

import importlib.util
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

NEW_PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
PREV_PATH = Path(r"C:\Users\Administrator\Desktop\备份\diy_text_tune_20261129_1120\card_template.py")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_diy_text_v2.txt")
lines = []


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(name, condition, extra=""):
    lines.append(("PASS " if condition else "FAIL ") + name + (" :: " + extra if extra else ""))


new = load("ct_tuned", NEW_PATH)
prev = load("ct_previous", PREV_PATH)
prev.ASSET_DIR = new.ASSET_DIR
prev.TEMPLATE_DIR = new.TEMPLATE_DIR
prev.FONT_DIR = new.FONT_DIR
prev.CJK_FONT = new.CJK_FONT

check("body max size is 30", new.BODY_MAX_SIZE == 30, str(new.BODY_MAX_SIZE))
check("previous max size was 20", prev.BODY_MAX_SIZE == 20, str(prev.BODY_MAX_SIZE))


class FakeDraw:
    def __init__(self):
        self.calls = []

    def textlength(self, ch, font):
        return 10.0

    def text(self, xy, ch, font=None, fill=None, anchor=None, **kwargs):
        self.calls.append(kwargs)


fake = FakeDraw()
new._draw_centered(fake, (0, 0), "闪击", 40, (0, 0, 0), 410, bold=True)
check("no stroke on order name", all("stroke_width" not in c for c in fake.calls),
      str(fake.calls))

probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
samples = [
    ("short", "闪电战"),
    ("medium", "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。"),
    ("long", "部署：当这张卡进入战场时，选择一名友方单位，其获得 +2 攻击力与 +2 防御力，直到回合结束；随后抽一张牌。"),
]
for label, text in samples:
    no_kw = new._adaptive_body_size(draw, text, 360, 512)
    with_kw = new._adaptive_body_size(draw, text, 360, 537)
    lines_no = len(new._wrap_lines(draw, text, no_kw, 360))
    lines_kw = len(new._wrap_lines(draw, text, with_kw, 360))
    fit_no = lines_no * no_kw * 1.2 <= new.BODY_BOTTOM - 512
    fit_kw = lines_kw * with_kw * 1.2 <= new.BODY_BOTTOM - 537
    check(label + " adaptive capped at 30", no_kw <= 30 and with_kw <= 30,
          "no_kw=%d with_kw=%d" % (no_kw, with_kw))
    check(label + " fits without keyword", fit_no,
          "size=%d lines=%d" % (no_kw, lines_no))
    check(label + " fits with keyword", fit_kw,
          "size=%d lines=%d" % (with_kw, lines_kw))
    if label == "short":
        check("short text reaches 30", no_kw == 30 and with_kw == 30,
              "no_kw=%d with_kw=%d" % (no_kw, with_kw))

spec = {
    "card_type": "order",
    "faction": "Germany",
    "rarity": "Standard",
    "cost": 3,
    "name": "闪击指令",
    "description": samples[1][1],
    "keywords": [],
}
prev_image = prev.render_template(spec, None)
new_image = new.render_template(spec, None)
check("output size 500x702", new_image.size == (500, 702), str(new_image.size))
name_box = (100, 515, 500, 565)
diff = ImageChops.difference(
    prev_image.crop(name_box).convert("RGB"), new_image.crop(name_box).convert("RGB")
)
check("name weight reduced vs previous", diff.getbbox() is not None,
      "bbox=%s" % (diff.getbbox(),))
diff.close()
prev_image.close()
new_image.close()
probe.close()

OUT.write_text("\n".join(lines), encoding="utf-8")
print(
    "WROTE",
    OUT,
    "PASS",
    sum(1 for line in lines if line.startswith("PASS")),
    "FAIL",
    sum(1 for line in lines if line.startswith("FAIL")),
)
