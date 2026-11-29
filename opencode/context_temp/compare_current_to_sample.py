import importlib.util
from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_cmp", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

SAMPLE = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\temp\media_image_20261129122006641_5988.png"
)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\compare_current_to_sample.txt")
card = {
    "card_type": "order",
    "faction": "USA",
    "rarity": "Limited",
    "cost": 4,
    "name": "飞虎队",
    "description": "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。",
}
current = ct.render_template(card, None).convert("RGB")
current.save(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\feihu_current_v2.png")
scaled = current.resize((397, 551), Image.LANCZOS)

lines = []


def profile(img, label):
    px = img.load()
    w, h = img.size
    lines.append("=== %s %dx%d ===" % (label, w, h))
    rows = []
    for y in range(h):
        n = 0
        for x in range(5, w - 5):
            r, g, b = px[x, y]
            lum = (r * 299 + g * 587 + b * 114) // 1000
            if lum < 100:
                n += 1
        rows.append(n)
    bands, start = [], None
    for y, n in enumerate(rows):
        if n >= 8 and start is None:
            start = y
        elif n < 8 and start is not None:
            bands.append((start, y - 1))
            start = None
    if start is not None:
        bands.append((start, h - 1))
    for i, (y0, y1) in enumerate(bands):
        xs = []
        for y in range(y0, y1 + 1):
            for x in range(5, w - 5):
                r, g, b = px[x, y]
                lum = (r * 299 + g * 587 + b * 114) // 1000
                if lum < 100:
                    xs.append(x)
        if not xs:
            continue
        lines.append("band%d y=%d..%d h=%d x=%d..%d width=%d" % (
            i, y0, y1, y1 - y0 + 1, min(xs), max(xs), max(xs) - min(xs) + 1))
    lines.append("rows_360_500=" + ",".join("%d:%d" % (y, rows[y])
                                            for y in range(360, 501, 10)))


with Image.open(SAMPLE) as im:
    profile(im.convert("RGB"), "SAMPLE")
profile(scaled, "CURRENT_SCALED")
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
