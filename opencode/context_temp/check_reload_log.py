from pathlib import Path

p = Path(r"C:\Users\Administrator\Documents\默认项目\astrbot.log")
raw = p.read_bytes()
text = None
for enc in ("gbk", "utf-8"):
    try:
        text = raw.decode(enc)
        break
    except UnicodeDecodeError:
        continue
text = text or raw.decode("gbk", "replace")
lines = text.splitlines()
hits = [
    line
    for line in lines
    if "bilikards" in line.lower() or "kards" in line.lower()
]
out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\check_reload_log.txt")
out.write_text("\n".join(hits[-40:]) or "（无匹配）", encoding="utf-8")
print("hits", len(hits))
