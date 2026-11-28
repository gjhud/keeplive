import shutil
from datetime import datetime
from pathlib import Path

PL = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
BK = Path.home() / "Desktop" / "备份" / f"art_offset_{STAMP}"
BK.mkdir(parents=True, exist_ok=True)
files = [
    PL / "card_template.py",
    PL / "main.py",
    PL / "views" / "diy_editor" / "index.html",
    PL / "README.md",
    PL / "CHANGELOG.md",
]
for src in files:
    shutil.copy2(src, BK / src.name)
print("BACKUP_DIR", BK, "FILES", len(files))
