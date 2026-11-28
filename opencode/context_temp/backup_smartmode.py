import shutil
from datetime import datetime
from pathlib import Path

PL = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
BK = Path.home() / "Desktop" / "备份" / f"diy_smart_mode_{STAMP}"
BK.mkdir(parents=True, exist_ok=True)
for name in ("main.py", "card_template.py", "README.md", "CHANGELOG.md"):
    shutil.copy2(PL / name, BK / name)
print("BACKUP_DIR", BK)
