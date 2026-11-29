import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
PATH = ROOT / "card_template.py"
spec = importlib.util.spec_from_file_location("ct_book", PATH)
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

BOOK = ct.FONT_DIR / "Franklin Gothic Book Regular.ttf"
orig_font = ct._font


def book_font(size, cjk=False, bold=False):
    if not cjk and not bold:
        key = ("book", size)
        if key not in ct._FONT_CACHE:
            ct._FONT_CACHE[key] = ImageFont.truetype(str(BOOK), size)
        return ct._FONT_CACHE[key]
    return orig_font(size, cjk=cjk, bold=bold)


ct._font = book_font
ct._FONT_CACHE.clear()

text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_tune5_book.txt")
lines = []
size = 26
factor = ct.LATIN_BODY_FACTOR
card_w = ct.CARD_BOX[2] - ct.CARD_BOX[0]
start_y = 512 - (10 + ct.EXTRA_LIFT_PX) / ct.OUT_PER_TEMPLATE_Y

for margin in range(10, 31):
    width = card_w - 2 * margin / ct.OUT_PER_TEMPLATE_X
    wrapped = ct._wrap_lines(draw, text, size, width, factor)
    joined = ["".join(ch for ch, _ in line) for line in wrapped]
    third = joined[2] if len(joined) > 2 else ""
    first_ends_dong = joined[0].endswith("动") if joined else False
    fits = len(joined) * size * 1.2 <= ct.BODY_BOTTOM - start_y
    if "2个" in third and first_ends_dong:
        widest = max(sum(draw.textlength(ch, font=f) for ch, f in line)
                     for line in wrapped)
        edge = ((card_w - widest) / 2) * ct.OUT_PER_TEMPLATE_X
        lines.append("margin=%d width=%.2f lines=%d fits=%s first=%s L3=%s widest=%.1f edge=%.2f" % (
            margin, width, len(joined), fits, joined[0], third, widest, edge))
        break

Y = 60
for lift in range(0, 6):
    cjk_img = Image.new("RGBA", (200, 120), (0, 0, 0, 0))
    lat_img = Image.new("RGBA", (200, 120), (0, 0, 0, 0))
    ImageDraw.Draw(cjk_img).text((50, Y), "召", font=ct._font(size, cjk=True), fill=(0, 0, 0, 255))
    ImageDraw.Draw(lat_img).text((50, Y - lift), "2", font=ct._font(int(round(size * factor)), cjk=False), fill=(0, 0, 0, 255))
    cb = cjk_img.getchannel("A").getbbox()
    lb = lat_img.getchannel("A").getbbox()
    cjk_bottom, lat_bottom = cb[3], lb[3]
    cjk_center = (cb[1] + cb[3]) / 2
    lat_center = (lb[1] + lb[3]) / 2
    lines.append("lift=%d CJK bottom=%d center=%.1f LAT bottom=%d center=%.1f bottom_diff=%d center_diff=%.1f" % (
        lift, cjk_bottom, cjk_center, lat_bottom, lat_center,
        lat_bottom - cjk_bottom, lat_center - cjk_center))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
