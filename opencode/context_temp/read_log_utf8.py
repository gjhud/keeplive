import pathlib

src = pathlib.Path(r"C:\Users\Administrator\Documents\默认项目\astrbot.log")
raw = src.read_bytes()
lines = []
for enc in ("utf-8", "gbk"):
    try:
        lines = raw.decode(enc).splitlines()
        used = enc
        break
    except UnicodeDecodeError:
        continue
out = [f"encoding={used}"] + lines[-25:]
pathlib.Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\log_utf8.txt").write_text(
    "\n".join(out), encoding="utf-8"
)
print("lines", len(lines), "enc", used)
