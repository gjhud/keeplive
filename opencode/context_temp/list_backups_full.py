from datetime import datetime
from pathlib import Path

BK = Path.home() / "Desktop" / "备份"
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\backup_full_list.txt")

rows = []
for item in BK.iterdir():
    stamp = datetime.fromtimestamp(item.stat().st_mtime)
    if item.is_dir():
        try:
            size = sum(f.stat().st_size for f in item.rglob("*") if f.is_file())
        except Exception:
            size = -1
        kind = "DIR"
    else:
        size = item.stat().st_size
        kind = "FILE"
    rows.append((stamp, kind, item.name, size))

rows.sort(reverse=True)
cutoff = datetime(2026, 11, 28, 20, 0, 0)
lines = []
for stamp, kind, name, size in rows:
    mark = "DELETE" if stamp < cutoff else "KEEP  "
    lines.append("%s | %s | %s | %s | %s bytes" % (
        mark, stamp.strftime("%Y-%m-%d %H:%M:%S"), kind, name, size))
lines.append("TOTAL %d  DELETE_COUNT %d  KEEP_COUNT %d" % (
    len(rows), sum(1 for r in rows if r[0] < cutoff),
    sum(1 for r in rows if r[0] >= cutoff)))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "TOTAL", len(rows))
