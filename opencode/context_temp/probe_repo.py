import json
import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\repo_probe.txt")
lines = []

try:
    req = urllib.request.Request(
        "https://api.github.com/repos/gjhud/astrbot_plugin_bili_kards",
        headers={"User-Agent": "opencode", "Accept": "application/vnd.github+json"},
    )
    data = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
    lines.append("REPO full_name=%s" % data.get("full_name"))
    lines.append("REPO private=%s" % data.get("private"))
    lines.append("REPO default_branch=%s" % data.get("default_branch"))
    lines.append("REPO html_url=%s" % data.get("html_url"))
except Exception as exc:
    lines.append("REPO API ERROR %s" % exc)

clone = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\bilikards_upstream")
live = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
lines.append("")
lines.append("CLONE_GITIGNORE")
lines.append((clone / ".gitignore").read_text(encoding="utf-8"))

clone_names = {p.name for p in clone.iterdir() if p.name != ".git"}
live_names = {p.name for p in live.iterdir()}
lines.append("ONLY_IN_CLONE %s" % sorted(clone_names - live_names))
lines.append("ONLY_IN_LIVE %s" % sorted(live_names - clone_names))

lines.append("")
lines.append("DIFFERING_FILES")
for name in sorted(clone_names & live_names):
    cp, lp = clone / name, live / name
    if cp.is_file() and lp.is_file():
        if cp.read_bytes() != lp.read_bytes():
            lines.append("  %s clone=%d live=%d" % (name, cp.stat().st_size, lp.stat().st_size))
    elif cp.is_dir() and lp.is_dir():
        cf = {p.relative_to(cp).as_posix() for p in cp.rglob("*") if p.is_file()}
        lf = {p.relative_to(lp).as_posix() for p in lp.rglob("*") if p.is_file()}
        if cf != lf:
            lines.append("  DIR %s only_clone=%s only_live=%s" % (
                name, sorted(cf - lf)[:12], sorted(lf - cf)[:12]))
        else:
            changed = [p for p in cf if (cp / p).read_bytes() != (lp / p).read_bytes()]
            if changed:
                lines.append("  DIR %s changed=%d %s" % (name, len(changed), sorted(changed)[:12]))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "LINES", len(lines))
