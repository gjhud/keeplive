import json
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.main as mod

print("PARSE_FIELDS", json.dumps(
    mod._diy_parse_fields("名=闪电部队 阵营=德国 类型=坦克 稀有度=精英 费=3 攻=4 防=2 关键词=闪击,守护")[0],
    ensure_ascii=False,
))
print("PARSE_JSON", json.dumps(
    mod._diy_parse_fields('{"name":"测试卡","faction":"USA","cost":2}')[0],
    ensure_ascii=False,
))
print("ENUM_CN", mod._diy_enum_value("德国", mod.deck_code.FACTION_CN))
print("ART_NONE", mod._diy_art_image(""))


class FakeEvent:
    def __init__(self):
        self.messages = []

    def plain_result(self, text):
        return ("plain", text)

    def chain_result(self, parts):
        return ("chain", parts)

    def get_messages(self):
        return self.messages


plugin = mod.BiliKards.__new__(mod.BiliKards)
plugin.config = {}
plugin.logger = mod.logger
event = FakeEvent()

for label, arg in (
    ("HELP", ""),
    ("LIST", "list"),
    ("RENDER", "名=闪电部队 阵营=德国 类型=坦克 稀有度=精英 费=3 攻=4 防=2 描述=闪击，部署时抽一张牌"),
    ("SAVE", "save 名=验证卡 阵营=美国 类型=指令 费=2 描述=抽两张牌"),
    ("LIST2", "list"),
    ("SHOW", "show DIY-01"),
    ("BAD", "show 不存在"),
):
    results = []
    for item in plugin._manual_diy(event, arg):
        results.append(item[0])
        if item[0] == "plain":
            print(label, "PLAIN", str(item[1])[:120].replace("\n", " | "))
        else:
            print(label, "CHAIN", "IMAGE" if item[1] else "EMPTY")

store = ROOT.parent / "plugin_data" / "bilikards" / "diy_cards.json"
if store.exists():
    cards = json.loads(store.read_text("utf-8"))
    cards = [c for c in cards if c.get("id") != "DIY-01"]
    store.write_text(json.dumps(cards, ensure_ascii=False, indent=2), encoding="utf-8")
    print("CLEANED", store, "REMAIN", len(cards))
