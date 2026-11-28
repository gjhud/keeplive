from collections import Counter
from pathlib import Path

BASE = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_card_images.txt")
lines = []

for name in ("deck_card_cache", "deck_images", "deck_card_thumbs"):
    root = BASE / name
    files = [p for p in root.rglob("*") if p.is_file()] if root.exists() else []
    total = sum(p.stat().st_size for p in files)
    counter = Counter(p.suffix.lower() for p in files)
    big = sorted(files, key=lambda p: p.stat().st_size, reverse=True)[:5]
    lines.append(
        "DIR %s files=%d MB=%.1f suffixes=%s"
        % (name, len(files), total / 1048576, dict(counter))
    )
    for p in big:
        lines.append(
            "  BIG %s %d KB" % (p.relative_to(root).as_posix(), p.stat().st_size // 1024)
        )
    for p in sorted(files)[:5]:
        lines.append("  SAMPLE %s" % p.relative_to(root).as_posix())

lines.append("")
lines.append("CURRENT_STAGE")
stage = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\keepalive_stage")
if stage.exists():
    files = [p for p in stage.rglob("*") if p.is_file()]
    lines.append("STAGE_FILES %d MB=%.1f" % (len(files), sum(p.stat().st_size for p in files) / 1048576))
    for name in ("deck_card_cache", "deck_images", "deck_card_thumbs"):
        p = stage / "astrbot/plugin_data/bilikards" / name
        lines.append("STAGE_DIR %s %s" % (name, p.exists()))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
