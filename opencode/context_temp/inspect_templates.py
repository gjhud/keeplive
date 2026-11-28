from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\kards_builder_ref\assets")
files = sorted(p for p in ROOT.rglob("*") if p.is_file())
print("COUNT", len(files), "MB", round(sum(p.stat().st_size for p in files) / 1048576, 2))
for p in files:
    if "Templates/Units/" in str(p).replace("\\", "/") or "Templates/Orders" in str(p).replace("\\", "/") or "Rarity" in str(p):
        try:
            im = Image.open(p)
            print("IMG", p.relative_to(ROOT).as_posix(), im.size, im.mode)
        except Exception as exc:
            print("BAD", p.name, exc)
