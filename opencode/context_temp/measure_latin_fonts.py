from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_DIR = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\assets\kards_builder\Fonts"
)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\measure_latin_fonts.txt")
lines = []
SIZE = 30
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)

for path in sorted(FONT_DIR.glob("*.ttf")):
    try:
        font = ImageFont.truetype(str(path), SIZE)
    except OSError:
        continue
    metrics = []
    for ch in ("P", "-", "4", "0", "2"):
        box = font.getbbox(ch)
        metrics.append("%s adv=%.2f ink_h=%d bbox=%s" % (
            ch, draw.textlength(ch, font=font), box[3] - box[1], box))
    lines.append("FONT %s" % path.name)
    lines.extend("  " + item for item in metrics)

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "FONTS", sum(1 for line in lines if line.startswith("FONT")))
