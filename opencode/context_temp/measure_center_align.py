import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_center", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\measure_center_align.txt")
SIZE = 27
Y = 30
cjk_font = ImageFont.truetype(str(ct.CJK_FONT), SIZE)
lat_font = ImageFont.truetype(
    str(ct.FONT_DIR / "Franklin Gothic Book Regular.ttf"), SIZE)


def bbox(text, font, stroke):
    img = Image.new("RGBA", (900, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((400, Y), text, font=font, fill=ct.BODY_COLOR,
           stroke_width=stroke, stroke_fill=ct.BODY_COLOR)
    box = img.getchannel("A").getbbox()
    img.close()
    return box


cjk = bbox("召集使其获得动", cjk_font, 0)
lat = bbox("P-40 2", lat_font, ct.LATIN_BODY_STROKE)
cjk_center = (cjk[1] + cjk[3]) / 2.0
lat_center = (lat[1] + lat[3]) / 2.0
delta = cjk_center - lat_center
lines = [
    "size=%d stroke=%d" % (SIZE, ct.LATIN_BODY_STROKE),
    "cjk bbox top=%s bottom=%s center=%.2f" % (cjk[1], cjk[3], cjk_center),
    "latin bbox top=%s bottom=%s center=%.2f" % (lat[1], lat[3], lat_center),
    "cjk_center - latin_center = %.2f" % delta,
    "new LATIN_BASELINE_LIFT = %.2f" % (lat_center - cjk_center),
]
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
