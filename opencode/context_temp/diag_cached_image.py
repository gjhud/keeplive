from pathlib import Path
from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards\deck_card_cache")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\cached_image_report.txt")
lines = []
for name in ("1005th_rifles.webp", "aa_barrage.webp", "102nd_rifles_vet.webp"):
    p = ROOT / name
    if not p.exists():
        lines.append("%s MISSING" % name)
        continue
    with Image.open(p) as im:
        lines.append("%s size=%s mode=%s format=%s" % (name, im.size, im.mode, im.format))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
