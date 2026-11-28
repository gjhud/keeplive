import shutil
from datetime import datetime
from pathlib import Path

BK = Path.home() / "Desktop" / "备份"
CUTOFF = datetime(2026, 11, 28, 20, 0, 0)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\backup_delete_report.txt")

targets = []
for item in BK.iterdir():
    stamp = datetime.fromtimestamp(item.stat().st_mtime)
    if stamp < CUTOFF:
        targets.append((stamp, item))
targets.sort(reverse=True)

lines = ["DELETED %d items (mtime < 2026-11-28 20:00:00):" % len(targets)]
for stamp, item in targets:
    before = None
    if item.is_dir():
        before = sum(f.stat().st_size for f in item.rglob("*") if f.is_file())
    else:
        before = item.stat().st_size
    try:
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()
        status = "OK"
    except Exception as exc:
        status = "FAIL " + repr(exc)
    lines.append("  %s | %s | %s | %s bytes" % (
        status, stamp.strftime("%Y-%m-%d %H:%M:%S"),
        "DIR" if item.is_dir() else "FILE", item.name))
    lines[-1] = lines[-1].replace(" | %s bytes" % before, " | %d bytes" % before)

remaining = sorted(
    ((datetime.fromtimestamp(i.stat().st_mtime), i.name,
      "DIR" if i.is_dir() else "FILE") for i in BK.iterdir()),
    reverse=True)
lines.append("")
lines.append("REMAINING %d items:" % len(remaining))
for stamp, name, kind in remaining:
    lines.append("  %s | %s | %s" % (stamp.strftime("%Y-%m-%d %H:%M:%S"), kind, name))
lines.append("")
lines.append("LATEST %s" % (remaining[0][1] if remaining else "NONE"))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "DELETED", len(targets), "REMAINING", len(remaining))
