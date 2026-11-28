import shutil
from pathlib import Path

LIVE = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
CLONE = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\bilikards_upstream")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\sync_to_repo_report.txt")
SKIP_TOP = {"assets", "fonts", "__pycache__"}
SKIP_SUFFIX = {".pyc"}

copied = []
skipped = []
for src in sorted(LIVE.rglob("*")):
    rel = src.relative_to(LIVE)
    top = rel.parts[0]
    if top in SKIP_TOP or "__pycache__" in rel.parts or src.suffix in SKIP_SUFFIX:
        skipped.append(rel.as_posix())
        continue
    dst = CLONE / rel
    if src.is_dir():
        dst.mkdir(parents=True, exist_ok=True)
        continue
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    copied.append(rel.as_posix())

gi = CLONE / ".gitignore"
text = gi.read_text(encoding="utf-8")
marker = "# 真实 KARDS 模板与衍生字体因授权原因不入库，本地可自行放置后回退生效"
extra = []
if "assets/" not in text:
    extra.append("assets/")
if "fonts/" not in text:
    extra.append("fonts/")
if extra:
    lines = [line for line in text.splitlines() if line.strip()]
    lines.append(marker)
    lines.extend(extra)
    gi.write_text("\n".join(lines) + "\n", encoding="utf-8")

OUT.write_text(
    "COPIED %d\n%s\n\nSKIPPED %d\n%s\n" % (
        len(copied), "\n".join(copied), len(skipped), "\n".join(skipped)),
    encoding="utf-8",
)
print("WROTE", OUT, "COPIED", len(copied), "SKIPPED", len(skipped))
