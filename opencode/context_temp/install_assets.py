import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
PL = ROOT / "data" / "plugins" / "bilikards"
SRC = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\kards_builder_ref\assets")
DST = PL / "assets" / "kards_builder"

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
BK = Path.home() / "Desktop" / "备份" / f"template_assets_{STAMP}"
BK.mkdir(parents=True, exist_ok=True)
for name in ("diy_card.py", "main.py", "README.md", "CHANGELOG.md"):
    shutil.copy2(PL / name, BK / name)
print("BACKUP_DIR", BK)

for sub in ("Templates", "Fonts"):
    src = SRC / sub
    dst = DST / sub
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
count = sum(1 for p in DST.rglob("*") if p.is_file())
size = sum(p.stat().st_size for p in DST.rglob("*") if p.is_file())
print("INSTALLED", count, "files", round(size / 1048576, 2), "MB", DST)
