import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_mh", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\measure_half_lift.txt")
lines = []
SIZE = 26
Y = 30


def ink_bottom(text, glyph_size, cjk, latin_book):
    img = Image.new("RGBA", (900, 120), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = ct._font(glyph_size, cjk=cjk, bold=False, latin_book=latin_book)
    draw.text((400, Y), text, font=font, fill=ct.BODY_COLOR)
    box = img.getchannel("A").getbbox()
    bottom = box[3] if box else None
    img.close()
    return bottom


for factor in (1.15, 1.0, 0.8, 0.7, 0.6, 0.575, 0.5):
    latin_size = max(1, int(round(SIZE * factor)))
    cjk_b = ink_bottom("召集使其获得动", SIZE, True, False)
    lat_b = ink_bottom("P-40 2", latin_size, False, True)
    lines.append(
        "factor=%.3f latin_size=%d cjk_bottom=%s latin_bottom=%s diff=%s lift_needed=%s"
        % (factor, latin_size, cjk_b, lat_b,
           (lat_b - cjk_b) if (cjk_b is not None and lat_b is not None) else "?",
           max(0, lat_b - cjk_b) if (cjk_b is not None and lat_b is not None) else "?"))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
