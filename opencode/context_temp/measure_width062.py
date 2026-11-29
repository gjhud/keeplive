import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_w62", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\measure_width062.txt")
text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
lines = []

for scale in (0.5, 0.6, 0.62, 0.65, 0.7):
    wrapped = ct._wrap_lines(draw, text, 29, ct.BODY_MAX_WIDTH, 1.0, True, scale)
    joined = ["".join(ch for ch, _ in item) for item in wrapped]
    widths = [sum(ct._char_width(draw, ch, font, scale) for ch, font in item)
              for item in wrapped]
    diff = widths[0] - widths[1] if len(widths) >= 2 else 0.0
    lines.append(
        "scale=%.2f lines=%d diff=%.2f chars=%.2f | %s | %s | %s"
        % (scale, len(joined), diff, diff / 29.0, joined[0],
           joined[1] if len(joined) > 1 else "",
           joined[2] if len(joined) > 2 else ""))

cjk = ImageFont.truetype(str(ct.CJK_FONT), 29)
book = ImageFont.truetype(str(ct.FONT_DIR / "Franklin Gothic Book Regular.ttf"), 29)
for stroke in (0, 1):
    img = Image.new("RGBA", (900, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((400, 30), "召集使其获得动", font=cjk, fill=ct.BODY_COLOR)
    cjk_bottom = img.getchannel("A").getbbox()[3]
    img.close()
    img2 = Image.new("RGBA", (900, 200), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(img2)
    d2.text((400, 30), "P-40 2", font=book, fill=ct.BODY_COLOR,
            stroke_width=stroke, stroke_fill=ct.BODY_COLOR)
    lat_bottom = img2.getchannel("A").getbbox()[3]
    img2.close()
    lines.append(
        "stroke=%d cjk_bottom=%s latin_bottom=%s lift_needed=%s"
        % (stroke, cjk_bottom, lat_bottom, cjk_bottom - lat_bottom))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
