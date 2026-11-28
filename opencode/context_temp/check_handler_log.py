from pathlib import Path

p = Path(r"C:\Users\Administrator\Documents\默认项目\astrbot.log")
raw = p.read_bytes()
try:
    text = raw.decode("gbk")
except UnicodeDecodeError:
    text = raw.decode("utf-8", "replace")
hits = [
    line
    for line in text.splitlines()
    if "search_pick_card" in line
    or "search_next_page" in line
    or "Added handler" in line and "bilikards" in line
]
out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\check_handler_log.txt")
out.write_text("\n".join(hits[-30:]) or "（无匹配）", encoding="utf-8")
print("hits", len(hits))
