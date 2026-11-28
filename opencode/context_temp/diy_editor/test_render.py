from pathlib import Path

from PIL import Image

from card_render import render_card, render_card_png

HERE = Path(__file__).resolve().parent
spec = {
    "id": "DIY-TEST", "name": "第 580 步兵团", "name_en": "580th RIFLES",
    "faction": "France", "card_type": "infantry", "rarity": "Special",
    "cost": 3, "attack": 2, "defense": 4,
    "description": "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。",
    "keywords": ["动员"],
}
img = render_card(spec)
out = HERE / "sample.png"
img.save(out)
print("SIZE", img.size)
print("MODE", img.mode)
print("PATH", out)
png = render_card_png(spec)
print("PNG_BYTES", len(png))
print("CORNERS", img.getpixel((0, 0)), img.getpixel((499, 701)))
