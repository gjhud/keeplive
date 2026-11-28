from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\cache_files_report.txt")
lines = []
for name in ("deck_card_cache", "deck_card_thumbs"):
    d = ROOT / name
    files = [p for p in d.iterdir() if p.is_file()] if d.exists() else []
    ext = Counter(p.suffix.lower() for p in files)
    lines.append("%s: %d files, ext=%s" % (name, len(files), dict(ext)))
    for p in files[:8]:
        lines.append("  %s %d bytes" % (p.name, p.stat().st_size))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
