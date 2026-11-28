import subprocess
from pathlib import Path

known = Path.home() / ".ssh" / "known_hosts"
known.parent.mkdir(parents=True, exist_ok=True)

scan = subprocess.run(
    ["ssh-keyscan", "-t", "ed25519", "github.com"],
    capture_output=True,
    text=True,
    timeout=30,
)
lines = [ln for ln in scan.stdout.splitlines() if "github.com" in ln]
print("SCAN_RC", scan.returncode, "LINES", len(lines))
if lines:
    existing = known.read_text(encoding="utf-8", errors="replace") if known.exists() else ""
    added = 0
    with known.open("a", encoding="utf-8") as f:
        for ln in lines:
            if "github.com" not in existing:
                f.write(ln + "\n")
                added += 1
    print("ADDED", added)

verify = subprocess.run(
    ["ssh-keygen", "-F", "github.com", "-f", str(known)],
    capture_output=True,
    text=True,
)
print("FOUND", verify.returncode == 0)
print(verify.stdout.strip()[:200])

r = subprocess.run(
    ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", "-T", "git@github.com"],
    capture_output=True,
    text=True,
    timeout=45,
)
print("SSH_RC", r.returncode)
print("SSH_OUT", r.stdout.strip())
print("SSH_ERR", r.stderr.strip())
