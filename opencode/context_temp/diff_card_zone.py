import importlib.util
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_diff", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

SAMPLE = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\temp\media_image_20261129122006641_5988.png"
)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\diff_card_zone.txt")
card = {
    "card_type": "order",
    "faction": "USA",
    "rarity": "Limited",
    "cost": 4,
    "name": "飞虎队",
    "description": "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。",
}
current = ct.render_template(card, None).convert("RGB").resize((397, 551), Image.LANCZOS)
lines = []
with Image.open(SAMPLE) as im:
    sample = im.convert("RGB")
    lines.append("sample=%s current=%s" % (sample.size, current.size))

    # Compare row profiles in the card text zone, excluding edge UI.
    for label, img in [("SAMPLE", sample), ("CURRENT", current)]:
        px = img.load()
        lines.append("=== %s row profile x=30..385 ===" % label)
        rows = []
        for y in range(385, 515):
            n = 0
            for x in range(30, 386):
                r, g, b = px[x, y]
                lum = (r * 299 + g * 587 + b * 114) // 1000
                if lum < 105:
                    n += 1
            rows.append(n)
        bands, start = [], None
        for i, n in enumerate(rows):
            y = 385 + i
            if n >= 6 and start is None:
                start = y
            elif n < 6 and start is not None:
                bands.append((start, y - 1))
                start = None
        if start is not None:
            bands.append((start, 514))
        for j, (y0, y1) in enumerate(bands):
            xs = []
            for y in range(y0, y1 + 1):
                for x in range(30, 386):
                    r, g, b = px[x, y]
                    lum = (r * 299 + g * 587 + b * 114) // 1000
                    if lum < 105:
                        xs.append(x)
            lines.append("band%d y=%d..%d h=%d x=%d..%d width=%d" % (
                j, y0, y1, y1 - y0 + 1, min(xs), max(xs), max(xs) - min(xs) + 1))

    # Absolute pixel difference in the text zone.
    crop_box = (30, 385, 386, 515)
    s_crop = sample.crop(crop_box)
    c_crop = current.crop(crop_box)
    diff = ImageChops.difference(s_crop, c_crop)
    bbox = diff.getbbox()
    lines.append("diff_bbox_in_crop=%s" % (bbox,))
    hist = diff.convert("L").histogram()
    total = sum(hist)
    over30 = sum(hist[31:])
    over60 = sum(hist[61:])
    lines.append("diff_pixels total=%d over30=%d (%.1f%%) over60=%d (%.1f%%)" % (
        total, over30, 100.0 * over30 / total, over60, 100.0 * over60 / total))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
