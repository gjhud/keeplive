import subprocess

r = subprocess.run(
    ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", "-T", "git@github.com"],
    capture_output=True,
    text=True,
    timeout=45,
)
print("RC", r.returncode)
print("STDOUT", r.stdout.strip())
print("STDERR", r.stderr.strip())
