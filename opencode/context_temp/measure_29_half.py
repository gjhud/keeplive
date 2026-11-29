import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_m29", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\measure_29_half.txt")
lines = []
text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
width = (ct.CARD_BOX[2] - ct.CARD_BOX[0]) - 2 * 10 / ct.OUT_PER_TEMPLATE_X
lines.append("width(margin=10)=%.2f" % width)

BOOK = ct.FONT_DIR / "Franklin Gothic Book Regular.ttf"

for size in (28, 29, 30):
    cjk = ImageFont.truetype(str(ct.CJK_FONT), size)
    lat = ImageFont.truetype(str(BOOK), size)
    img = Image.new("RGBA", (900, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((400, 30), "召集使其获得动", font=cjk, fill=ct.BODY_COLOR)
    cjk_bottom = img.getchannel("A").getbbox()[3]
    img2 = Image.new("RGBA", (900, 200), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(img2)
    d2.text((400, 30), "P-40 2", font=lat, fill=ct.BODY_COLOR)
    lat_bottom = img2.getchannel("A").getbbox()[3]
    lines.append(
        "size=%d cjk_bottom=%s latin_bottom=%s cjk_minus_latin=%s lift_needed=%s"
        % (size, cjk_bottom, lat_bottom, cjk_bottom - lat_bottom,
           -(cjk_bottom - lat_bottom))
    )
    img.close()
    img2.close()

    for scale in (0.5, 0.6, 0.7):
        wrapped, cur, w = [], [], 0.0
        for ch in text:
            font = cjk if ord(ch) > 0x2E80 else lat
            cw = draw.textlength(ch, font=font)
            if ord(ch) <= 0x2E80:
                cw *= scale
            if cur and w + cw > width:
                wrapped.append(cur)
                cur, w = [], 0.0
            cur.append((ch, cw))
            w += cw
        if cur:
            wrapped.append(cur)
        joined = ["".join(ch for ch, _ in item) for item in wrapped]
        widths = [sum(cw for _, cw in item) for item in wrapped]
        diff = widths[0] - widths[1] if len(widths) >= 2 else 0.0
        lines.append(
            "size=%d scale=%.2f lines=%d diff=%.2f chars=%.2f | %s | %s | %s"
            % (size, scale, len(joined), diff, diff / size,
               joined[0], joined[1] if len(joined) > 1 else "",
               joined[2] if len(joined) > 2 else ""))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
