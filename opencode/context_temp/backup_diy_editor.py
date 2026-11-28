import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
PL = ROOT / "data" / "plugins" / "bilikards"
UP = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\bilikards_upstream")
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
BK = Path.home() / "Desktop" / "备份" / f"diy_editor_{STAMP}"
BK.mkdir(parents=True, exist_ok=True)

# before（上游原始，修改前）
(BK / "before").mkdir()
for name in ("web_api.py", "README.md"):
    shutil.copy2(UP / name, BK / "before" / name)

# after（本次改动后的实际文件）
(BK / "after").mkdir()
for name in ("web_api.py", "README.md", "diy_card.py"):
    shutil.copy2(PL / name, BK / "after" / name)
(BK / "after" / "views_diy_editor").mkdir()
shutil.copy2(PL / "views" / "diy_editor" / "index.html",
             BK / "after" / "views_diy_editor" / "index.html")

print("BACKUP_DIR", BK)
for p in sorted(BK.rglob("*")):
    if p.is_file():
        print(" ", p.relative_to(BK), p.stat().st_size)
