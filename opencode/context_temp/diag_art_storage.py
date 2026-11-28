from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\art_storage_report.txt")
lines = []
for name in sorted(p.name for p in ROOT.iterdir()):
    p = ROOT / name
    if p.is_file():
        lines.append("FILE %-32s %10d bytes" % (name, p.stat().st_size))
    else:
        files = list(p.rglob("*"))
        total = sum(f.stat().st_size for f in files if f.is_file())
        lines.append("DIR  %-32s %10d bytes  %d entries" % (name, total, len(files)))

lines.append("")
diy = ROOT / "diy_cards.json"
lines.append("diy_cards.json content: " + (diy.read_text(encoding="utf-8")[:400] if diy.exists() else "MISSING"))
temp = ROOT / "temp_import_ids.json"
lines.append("temp_import_ids.json content: " + (temp.read_text(encoding="utf-8")[:400] if temp.exists() else "MISSING"))
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
