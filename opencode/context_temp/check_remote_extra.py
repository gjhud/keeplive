import re
from pathlib import Path

REPO = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\keeplive_repo")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\check_remote_extra.txt")
PAT = re.compile(
    r"(BEGIN [A-Z ]*PRIVATE KEY|<REDACTED>|"
    r"<REDACTED>|"
    r"<REDACTED>|"
    r"<REDACTED>|pbkdf2_sha256\$|sk-[A-Za-z0-9_-]{20,})"
)
extra = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\remote_extra.txt").read_text(
    encoding="utf-8"
).splitlines()
lines = []
for rel in extra:
    if not rel:
        continue
    p = REPO / rel
    if not p.is_file():
        lines.append("MISSING " + rel)
        continue
    text = p.read_text(encoding="utf-8", errors="replace")
    hit = PAT.search(text)
    lines.append("%s %s %d" % ("HIT" if hit else "CLEAN", rel.split("/")[-1], len(text)))
    if hit:
        lines.append("  MATCH " + repr(hit.group())[:80])
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "HITS", sum(1 for line in lines if line.startswith("HIT")))
