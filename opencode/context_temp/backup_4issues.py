import shutil
from datetime import datetime
from pathlib import Path

PL = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
BK = Path.home() / "Desktop" / "备份" / f"four_issues_{STAMP}"
BK.mkdir(parents=True, exist_ok=True)
for name in ("main.py", "card_template.py", "deck_code.py", "README.md", "CHANGELOG.md"):
    src = PL / name
    if src.is_file():
        shutil.copy2(src, BK / name)
print("BACKUP_DIR", BK)
