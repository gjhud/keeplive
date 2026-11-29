import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
spec = importlib.util.spec_from_file_location("ct_ink", PATH)
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_visual_ink.txt")
lines = []


def ink_box(text, size, factor):
    img = Image.new("RGBA", (900, 120), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    ct._draw_body(draw, 400, 30, text, size, 880, bottom=110,
                  latin_factor=factor)
    bbox = img.getchannel("A").getbbox()
    if not bbox:
        return None
    return bbox[3] - bbox[1], bbox[2] - bbox[0], bbox


base = 25
for factor in (1.0, 1.1, 1.15, 1.2, 1.25, 1.3, 1.35):
    cjk = ink_box("召集使其获得动", base, factor)
    lat = ink_box("P-40 2", base, factor)
    lines.append(
        "factor=%.2f latin_size=%d CJK_h=%s CJK_w=%s LAT_h=%s LAT_w=%s ratio=%s" % (
            factor, int(round(base * factor)),
            cjk[0] if cjk else None, cjk[1] if cjk else None,
            lat[0] if lat else None, lat[1] if lat else None,
            "%.3f" % (lat[0] / cjk[0]) if cjk and lat and cjk[0] else None,
        )
    )

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
