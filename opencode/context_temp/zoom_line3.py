import importlib.util
from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_z", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)
SAMPLE = Path(
    r"C:\Users\Administrator\Documents\默认项目\data\temp\media_image_20261129122006641_5988.png"
)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\zoom_line3.txt")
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
    for label, img, y0 in [("SAMPLE", sample, 490), ("CURRENT", current, 495)]:
        crop = img.crop((160, y0, 220, y0 + 22))
        lines.append("=== %s line3 crop x=160..220 y=%d..%d ===" % (
            label, y0, y0 + 21))
        px = crop.load()
        for y in range(crop.size[1]):
            row = []
            for x in range(crop.size[0]):
                r, g, b = px[x, y]
                lum = (r * 299 + g * 587 + b * 114) // 1000
                row.append("#" if lum < 90 else ("+" if lum < 125 else "."))
            lines.append("".join(row))
        # Per-x ink bottom for the first 30 columns.
        bottoms = []
        for x in range(crop.size[0]):
            ys = [y for y in range(crop.size[1])
                  if (lambda r, g, b: (r * 299 + g * 587 + b * 114) // 1000 < 90)(*px[x, y])]
            bottoms.append(max(ys) if ys else -1)
        lines.append("ink_bottom_by_x=%s" % bottoms)
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
