from datetime import datetime
from pathlib import Path

BK = Path.home() / "Desktop" / "备份"
rows = []
for item in BK.iterdir():
    if item.is_dir():
        stamp = datetime.fromtimestamp(item.stat().st_mtime)
        try:
            size = sum(f.stat().st_size for f in item.rglob("*") if f.is_file())
        except Exception:
            size = -1
        rows.append((stamp, item.name, size, "DIR"))
    else:
        stamp = datetime.fromtimestamp(item.stat().st_mtime)
        rows.append((stamp, item.name, item.stat().st_size, "FILE"))
rows.sort(reverse=True)
for stamp, name, size, kind in rows:
    print("%s | %s | %s | %s bytes" % (stamp.strftime("%Y-%m-%d %H:%M:%S"), kind, name, size))
print("TOTAL", len(rows))
