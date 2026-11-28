"""Daily snapshot job for gjhud/keeplive: rebuild, verify, commit and push."""

import json
import shutil
import subprocess
import urllib.request
from datetime import datetime
from pathlib import Path

TMP = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode")
PYTHON = r"C:\Users\Administrator\AppData\Roaming\uv\tools\astrbot\Scripts\python.exe"
GIT = r"C:\Program Files\Git\cmd\git.exe"
REPO = TMP / "keeplive_repo"
STAGE = TMP / "keepalive_stage"
BUILD = TMP / "build_keepalive_stage.py"
VERIFY = TMP / "verify_stage.py"
VERIFY_OUT = TMP / "verify_stage.txt"
PUSH_MSG = TMP / "push_msg.py"
REPORT = TMP / "daily_keepalive_snapshot.txt"
NOTICE = TMP / "daily_keepalive_notice.txt"
API = "https://api.github.com/repos/gjhud/keeplive/branches/main"

now = datetime.now()
lines = ["每日快照 %s" % now.strftime("%Y-%m-%d %H:%M:%S"), ""]


def run(args, timeout=600):
    proc = subprocess.run(args, capture_output=True, timeout=timeout)
    out = (proc.stdout or b"").decode("utf-8", "replace")
    err = (proc.stderr or b"").decode("utf-8", "replace")
    return proc.returncode, out, err


def last_line(text):
    lines = [line for line in text.splitlines() if line.strip()]
    return lines[-1][:200] if lines else ""


ok = True
try:
    code, out, err = run([PYTHON, str(BUILD)])
    lines.append("BUILD rc=%d %s" % (code, last_line(out) or last_line(err)))
    if code != 0:
        ok = False
        lines.append("BUILD FAILED")

    if ok:
        code, out, err = run([PYTHON, str(VERIFY)])
        text = VERIFY_OUT.read_text(encoding="utf-8") if VERIFY_OUT.exists() else ""
        secret_line = next(
            (line for line in text.splitlines() if line.startswith("SECRET_HITS")),
            "SECRET_HITS ?",
        )
        bad_required = [
            line
            for line in text.splitlines()
            if line.startswith("REQUIRED ") and line.endswith("False")
        ]
        lines.append(
            "VERIFY rc=%d %s bad_required=%d"
            % (code, secret_line, len(bad_required))
        )
        if code != 0 or secret_line != "SECRET_HITS 0" or bad_required:
            ok = False
            lines.append("VERIFY FAILED: " + "; ".join(bad_required[:5]))

    if ok:
        shutil.copytree(STAGE, REPO, dirs_exist_ok=True)
        code, out, err = run([GIT, "-C", str(REPO), "add", "-A"])
        lines.append("COPY_AND_ADD rc=%d" % code)
        if code != 0:
            ok = False
            lines.append("GIT ADD FAILED " + last_line(err))

    if ok:
        code, out, err = run([GIT, "-C", str(REPO), "diff", "--cached", "--quiet"])
        if code == 0:
            lines.append("COMMIT skipped: no changes")
        else:
            message = "Daily snapshot " + now.strftime("%Y-%m-%d %H:%M")
            code, out, err = run([GIT, "-C", str(REPO), "commit", "-m", message])
            lines.append("COMMIT rc=%d %s" % (code, last_line(out) or last_line(err)))
            if code != 0:
                ok = False

    if ok:
        code, out, err = run([GIT, "-C", str(REPO), "push", "origin", "main"])
        lines.append("PUSH rc=%d %s" % (code, last_line(out) or last_line(err)))
        if code != 0:
            ok = False

    if ok:
        code, local_out, err = run([GIT, "-C", str(REPO), "rev-parse", "HEAD"])
        local_sha = local_out.strip()
        req = urllib.request.Request(
            API, headers={"User-Agent": "opencode", "Accept": "application/vnd.github+json"}
        )
        remote_sha = json.load(urllib.request.urlopen(req, timeout=60))["commit"]["sha"]
        lines.append(
            "SHA local=%s remote=%s match=%s"
            % (local_sha[:7], remote_sha[:7], local_sha == remote_sha)
        )
        if local_sha != remote_sha:
            ok = False
except Exception as exc:
    ok = False
    lines.append("ERROR " + repr(exc))

lines.append("")
lines.append("RESULT " + ("OK" if ok else "FAILED"))
REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
NOTICE.write_text(
    "每日快照 %s：%s"
    % (
        now.strftime("%Y-%m-%d %H:%M"),
        "上传成功，SHA 见 daily_keepalive_snapshot.txt"
        if ok
        else "失败，详见 daily_keepalive_snapshot.txt",
    ),
    encoding="utf-8",
)
try:
    subprocess.run([PYTHON, str(PUSH_MSG), str(NOTICE)], capture_output=True, timeout=120)
except Exception:
    pass
print("\n".join(lines))
