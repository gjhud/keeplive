import json
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
DATA = ROOT / "data" / "plugin_data" / "bilikards"
OUT = []

OUT.append("=== 数据目录 ===")
if DATA.exists():
    for p in sorted(DATA.iterdir()):
        if p.is_dir():
            n = sum(1 for _ in p.rglob("*") if _.is_file())
            OUT.append(f"[目录] {p.name}: {n} 个文件")
        else:
            OUT.append(f"[文件] {p.name}: {p.stat().st_size} 字节")
else:
    OUT.append("数据目录不存在")

cards_path = DATA / "deck_cards.json"
if cards_path.exists():
    cards = json.loads(cards_path.read_text(encoding="utf-8-sig"))
    items = cards.get("cards") if isinstance(cards, dict) else cards
    OUT.append(f"运行时卡表卡牌数: {len(items) if isinstance(items, dict) else '未知'}")
    OUT.append(f"运行时卡表 meta: {cards.get('meta') if isinstance(cards, dict) else ''}")

OUT.append("")
OUT.append("=== 日志中的 bilikards ===")
raw = (ROOT / "astrbot.log").read_bytes()
text = None
for enc in ("gbk", "utf-8"):
    try:
        text = raw.decode(enc)
        break
    except UnicodeDecodeError:
        continue
lines = (text or raw.decode("gbk", "replace")).splitlines()
hits = [line for line in lines if "bilikards" in line.lower() or "kards" in line.lower()]
OUT.extend(hits[-40:] if hits else ["（无匹配）"])

path = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\bilikards_runtime.txt")
path.write_text("\n".join(OUT), encoding="utf-8")
print("lines", len(OUT))
