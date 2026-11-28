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
keys = ("Search grid", "下一页", "搜索结果已过期", "kards s", "kards_card_search", "卡牌搜索")
hits = [line for line in lines if any(k in line for k in keys)]
out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\check_search_log.txt")
out.write_text("\n".join(hits[-60:]) or "（无匹配）", encoding="utf-8")
print("hits", len(hits))
