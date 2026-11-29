import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PATH = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\card_template.py"
)
spec = importlib.util.spec_from_file_location("ct_render_current", PATH)
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

card = {
    "card_type": "order",
    "faction": "USA",
    "rarity": "Limited",
    "cost": 4,
    "name": "飞虎队",
    "description": "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。",
    "keywords": ["闪电战"],
}
image = ct.render_template(card, None)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\feihu_current.png")
image.save(OUT)

# Measure ink height and advance for the fonts actually used at the chosen size.
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
body_size = ct._adaptive_body_size(
    draw, card["description"], ct.BODY_MAX_WIDTH,
    522.640, max_size=ct.ORDER_BODY_MAX_SIZE,
    latin_factor=ct.LATIN_BODY_FACTOR,
)
latin_size = int(round(body_size * ct.LATIN_BODY_FACTOR))
lines = [
    "saved=%s size=%s" % (OUT, image.size),
    "body_size=%d latin_size=%d factor=%.2f" % (
        body_size, latin_size, ct.LATIN_BODY_FACTOR),
]
for label, path, size, chars in [
    ("CJK", ct.CJK_FONT, body_size, "召集动2"),
    ("Franklin", ct.FONT_DIR / "Franklin Gothic Medium Cond Regular.ttf",
     latin_size, "P40- 2"),
]:
    font = ImageFont.truetype(str(path), size)
    for ch in chars:
        box = font.getbbox(ch)
        lines.append("%s size=%d ch=%s ink_h=%d advance=%.2f bbox=%s" % (
            label, size, ch, box[3] - box[1], font.getlength(ch), box))
txt = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\feihu_current_metrics.txt")
txt.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, txt)
