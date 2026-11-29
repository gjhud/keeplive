import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
spec = importlib.util.spec_from_file_location("ct_base", PATH)
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

Y = 60
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_baseline.txt")
lines = []


def ink_bottom(ch, font, size):
    img = Image.new("RGBA", (120, 160), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.text((40, Y), ch, font=font, fill=(0, 0, 0, 255))
    box = img.getchannel("A").getbbox()
    return (box[1], box[3]) if box else (None, None), (box[3] - Y if box else None)


for cjk_size in (11, 20, 25, 26, 30):
    lat_size = int(round(cjk_size * ct.LATIN_BODY_FACTOR))
    cjk_font = ct._font(cjk_size, cjk=True)
    lat_font = ct._font(lat_size, cjk=False)
    cjk_top_bot, cjk_bottom = ink_bottom("召", cjk_font, cjk_size)
    lat_top_bot, lat_bottom = ink_bottom("P", lat_font, lat_size)
    lines.append(
        "cjk_size=%d lat_size=%d CJK top=%s bottom_offset=%s LAT top=%s bottom_offset=%s diff=%s" % (
            cjk_size, lat_size,
            cjk_top_bot[0] - Y, cjk_bottom,
            lat_top_bot[0] - Y, lat_bottom,
            (lat_bottom - cjk_bottom) if lat_bottom is not None and cjk_bottom is not None else None,
        )
    )

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
