from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\fonts\kards_card_font.ttf"
)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_stroke_alpha_result.txt")
lines = []
font = ImageFont.truetype(str(FONT), 30)


def alpha_hist(stroke_fill):
    image = Image.new("RGBA", (80, 50), (255, 255, 255, 255))
    draw = ImageDraw.Draw(image)
    draw.text((4, 4), "闪", font=font, fill=(0, 0, 0, 255),
              anchor="lt", stroke_width=1, stroke_fill=stroke_fill)
    counts = {}
    for r, g, b, a in image.getdata():
        if (r, g, b) != (255, 255, 255):
            counts[a] = counts.get(a, 0) + 1
    image.close()
    return dict(sorted(counts.items()))


lines.append("opaque_stroke " + str(alpha_hist((0, 0, 0, 255))))
lines.append("alpha100_stroke " + str(alpha_hist((0, 0, 0, 100))))
lines.append("alpha40_stroke " + str(alpha_hist((0, 0, 0, 40))))
lines.append("no_stroke " + str(alpha_hist(None)))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
