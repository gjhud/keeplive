import shutil
from datetime import datetime
from pathlib import Path

PL = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
BK = Path.home() / "Desktop" / "备份" / f"num_shift_{STAMP}"
BK.mkdir(parents=True, exist_ok=True)
for name in ("card_template.py", "diy_card.py", "README.md", "CHANGELOG.md"):
    shutil.copy2(PL / name, BK / name)
print("BACKUP_DIR", BK)
