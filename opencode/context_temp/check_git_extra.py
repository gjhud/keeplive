import re
import subprocess
from pathlib import Path

GIT = r"C:\Program Files\Git\cmd\git.exe"
REPO = r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\keeplive_repo"
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\check_git_extra.txt")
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
    proc = subprocess.run(
        [GIT, "-C", REPO, "show", "HEAD:" + rel],
        capture_output=True,
    )
    if proc.returncode != 0:
        lines.append("MISSING_GIT " + rel.split("/")[-1] + " " + proc.stderr.decode("utf-8", "replace").strip()[:100])
        continue
    text = proc.stdout.decode("utf-8", errors="replace")
    hit = PAT.search(text)
    lines.append("%s %s %d" % ("HIT" if hit else "CLEAN", rel.split("/")[-1], len(text)))
    if hit:
        lines.append("  MATCH " + repr(hit.group())[:80])
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "HITS", sum(1 for line in lines if line.startswith("HIT")))
