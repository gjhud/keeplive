import os
import shutil
import subprocess
from pathlib import Path

LOCAL = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
UP = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\bilikards_upstream")

# 需要排除的：.git（克隆仓库自身）、__pycache__、gitignore 排除的数据目录
EXCLUDE_DIRS = {".git", "__pycache__", "data", "picture", "root"}
EXCLUDE_FILES = {".gitignore"}  # 保留远端的 .gitignore，避免本地意外改动覆盖
copied = []
for item in LOCAL.iterdir():
    if item.name in EXCLUDE_DIRS or item.name in EXCLUDE_FILES:
        continue
    if item.is_dir():
        dst = UP / item.name
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(item, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        copied.append(item.name + "/")
    elif item.is_file():
        shutil.copy2(item, UP / item.name)
        copied.append(item.name)

print("COPIED", len(copied), "items")

env_path = (
    subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "[Environment]::GetEnvironmentVariable('Path','Machine')+';'+[Environment]::GetEnvironmentVariable('Path','User')"],
        capture_output=True, text=True,
    ).stdout.strip()
)


ENV = os.environ.copy()
ENV["PATH"] = env_path
ENV["HOME"] = str(Path.home())


GIT_EXE = r"C:\Program Files\Git\cmd\git.exe"


def git(*args):
    r = subprocess.run(
        [GIT_EXE, "-C", str(UP), *args],
        capture_output=True, text=True, env=ENV,
    )
    print("GIT", " ".join(args), "RC", r.returncode)
    if r.stdout.strip():
        print(r.stdout.strip()[:2000])
    if r.stderr.strip():
        print("ERR", r.stderr.strip()[:1000])
    return r


git("status", "--short")
git("add", "-A")
git("commit", "-m", "Update bilikards: card search pick, sole-hit, 5min TTL, JSON fields, no-bg art, web preview, image colors")
git("push", "origin", "HEAD")
print("HEAD", git("rev-parse", "--short", "HEAD").stdout.strip())
