import re
from pathlib import Path

STAGE = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\keepalive_stage")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_stage.txt")
PAT = re.compile(
    r"(BEGIN [A-Z ]*PRIVATE KEY|<REDACTED>|"
    r"<REDACTED>|"
    r"<REDACTED>|"
    r"<REDACTED>|pbkdf2_sha256\$|sk-[A-Za-z0-9_-]{20,})"
)
lines = []
files = [p for p in STAGE.rglob("*") if p.is_file()]
hits = []
for p in files:
    if p.stat().st_size < 8_000_000:
        text = p.read_text(encoding="utf-8", errors="ignore")
        if PAT.search(text):
            hits.append(p.relative_to(STAGE).as_posix())
lines.append("FILES %d" % len(files))
lines.append("SECRET_HITS %d" % len(hits))
lines.extend("  HIT " + h for h in hits)
required = [
    "astrbot/config/cmd_config.json",
    "astrbot/config/bilikards_config.json",
    "astrbot/plugins/bilikards/main.py",
    "astrbot/plugins/opencode_bridge/main.py",
    "astrbot/plugins/watchmode/main.py",
    "astrbot/plugin_data/bilikards/diy_cards.json",
    "astrbot/plugin_data/bilikards/deck_cards.json",
    "astrbot/plugin_data/bilikards/deck_card_cache/101_infantry_regiment.webp",
    "astrbot/plugin_data/bilikards/deck_images/deck_4c326dc5ca86f9f4_cards.jpg",
    "opencode/config/service.json",
    "opencode/context/opencode.db",
    "opencode/context/opencode.db-wal",
    "opencode/install/package.json",
    "MANIFEST.md",
    "RESTORE.md",
]
for rel in required:
    p = STAGE / rel
    lines.append("REQUIRED %s %s" % (rel, p.is_file()))
for rel in [
    "astrbot/config/cmd_config.json",
    "opencode/config/service.json",
]:
    p = STAGE / rel
    if p.is_file():
        text = p.read_text(encoding="utf-8")
        lines.append("REDACTED_COUNT %s %d" % (rel, text.count("<REDACTED>")))
lines.append("SSH_KEY_PRESENT %s" % (STAGE / "astrbot/scripts/github_ssh_key.txt").exists())
lines.append("ASSETS_PRESENT %s" % (STAGE / "astrbot/plugins/bilikards/assets").exists())
lines.append("FONTS_PRESENT %s" % (STAGE / "astrbot/plugins/bilikards/fonts").exists())
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "HITS", len(hits))
