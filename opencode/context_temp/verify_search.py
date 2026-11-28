import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
PLUGINS = ROOT / "data" / "plugins"
sys.path.insert(0, str(PLUGINS))

from bilikards import deck_code, manual_deck

OUT = []
OUT.append("=== 卡表规模 ===")
OUT.append(f"deck_code.CARDS 数量: {len(deck_code.CARDS)}")

OUT.append("")
OUT.append("=== _parse_stat_token 语法解析 ===")
for token in [
    "6K", "6K2", "5/4", "3/5/4", "6K/5/4", "6K2/5/4",
    "费用6", "6费", "攻击5", "5攻", "行动2", "op=2", "atk:5", "defense4",
    "坦克", "德国",
]:
    OUT.append(f"{token!r:14} -> {manual_deck._parse_stat_token(token)}")

OUT.append("")
OUT.append("=== search_cards 实查（limit=5）===")
queries = [
    "德国 坦克",
    "6K",
    "6K2",
    "5/4",
    "闪击",
    "DIY",
    "不存在卡牌XYZ",
]
for query in queries:
    ids = manual_deck.search_cards(query, limit=5)
    names = []
    for import_id in ids:
        info = deck_code.CARDS.get(import_id)
        if info:
            names.append(f"{import_id}={info[1] or info[2]}")
    OUT.append(f"{query!r}: 命中前 5={names}")

OUT.append("")
OUT.append("=== 空格不敏感验证 ===")
space_cards = [
    (i, info) for i, info in deck_code.CARDS.items()
    if isinstance(info, list) and len(info) > 2 and " " in str(info[1] or "")
]
if space_cards:
    i, info = space_cards[0]
    compact_name = manual_deck.compact_text(info[1])
    ids = manual_deck.search_cards(compact_name, limit=5)
    OUT.append(f"样例卡: {i}={info[1]!r}, 去空格查询 {compact_name!r} -> {ids[:5]}")
else:
    OUT.append("卡表中无中文名带空格的样例")

OUT.append("")
OUT.append("=== find_cards 深度回退验证 ===")
for query in ["DIY", "不存在卡牌XYZ"]:
    shallow = manual_deck.find_cards(query, limit=5, deep=False)
    deep = manual_deck.find_cards(query, limit=5, deep=True)
    OUT.append(f"{query!r}: deep=False -> {shallow}; deep=True -> {deep}")

OUT.append("")
OUT.append("=== 全量统计 ===")
all_6k = manual_deck.search_cards("6K", limit=0)
all_tank = manual_deck.search_cards("坦克", limit=0)
all_germany = manual_deck.search_cards("德国", limit=0)
OUT.append(f"6K 全量命中: {len(all_6k)}")
OUT.append(f"坦克 全量命中: {len(all_tank)}")
OUT.append(f"德国 全量命中: {len(all_germany)}")

path = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\bilikards_search_verify.txt")
path.write_text("\n".join(OUT), encoding="utf-8")
print("written", path, "lines", len(OUT))
