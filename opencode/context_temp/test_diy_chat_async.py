import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.main as mod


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


async def collect(arg):
    out = []
    async for item in plugin._manual_diy(event, arg):
        out.append(item)
    return out


async def main():
    for label, arg in (
        ("HELP", ""),
        ("LIST", "list"),
        ("RENDER", "名=闪电部队 阵营=德国 类型=坦克 稀有度=精英 费=3 攻=4 防=2 描述=闪击，部署时抽一张牌"),
        ("SAVE", "save 名=验证卡 阵营=美国 类型=指令 费=2 描述=抽两张牌"),
        ("LIST2", "list"),
        ("SHOW", "show DIY-01"),
        ("BAD", "show 不存在"),
    ):
        for kind, payload in await collect(arg):
            if kind == "plain":
                print(label, "PLAIN", str(payload)[:140].replace("\n", " | "))
            else:
                print(label, "CHAIN", "IMAGE" if payload else "EMPTY")

    store = ROOT.parent / "plugin_data" / "bilikards" / "diy_cards.json"
    if store.exists():
        store.write_text("[]", encoding="utf-8")
        print("CLEANED", store, "REMAIN 0")


asyncio.run(main())
