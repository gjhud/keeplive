import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.main as mod

STORE = ROOT.parent / "plugin_data" / "bilikards" / "diy_cards.json"
ORIGINAL = STORE.read_text(encoding="utf-8") if STORE.exists() else None


class FakeEvent:
    def __init__(self, text="", images=None):
        self._text = text
        self.messages = images or []
        self.message_obj = type("Msg", (), {"message_str": text})()

    def plain_result(self, text):
        return ("plain", str(text))

    def chain_result(self, parts):
        return ("chain", parts)

    def get_messages(self):
        return self.messages

    def get_message_str(self):
        return self._text

    def get_sender_id(self):
        return "test-user"

    def get_session_id(self):
        return "test-session"


plugin = mod.BiliKards.__new__(mod.BiliKards)
plugin.config = {}
plugin.logger = mod.logger


def cards():
    return json.loads(STORE.read_text(encoding="utf-8")) if STORE.exists() else []


def card(cid):
    return next((c for c in cards() if str(c.get("id")) == cid), None)


def short(item):
    kind, payload = item
    if kind == "plain":
        return "PLAIN " + str(payload).replace("\n", " | ")[:150]
    return "CHAIN IMAGE" if payload else "CHAIN EMPTY"


async def collect(coro):
    return [item async for item in coro]


async def run():
    mod._diy_mode.clear()
    STORE.write_text("[]", encoding="utf-8")

    print("STEP1 ENTER_CREATES_CARD")
    out = await collect(plugin._manual_diy(FakeEvent(), ""))
    for item in out:
        print(" ", short(item))
    print("  CARDS", [c.get("id") for c in cards()], "MODE", list(mod._diy_mode.values())[0]["id"])

    print("STEP2 FIRST_EDIT")
    ev = FakeEvent("名=测试卡 阵营=德国 类型=坦克 费=3 攻=4 防=2")
    out = await collect(plugin.diy_mode_message(ev))
    for item in out:
        print(" ", short(item))
    rec = card("DIY-01")
    print("  SAVED", {k: rec.get(k) for k in ("id", "name", "faction", "card_type", "cost", "attack", "defense")})

    print("STEP3 SECOND_EDIT_MERGES")
    ev = FakeEvent("描述=闪击，部署时抽一张牌 稀有度=精英")
    out = await collect(plugin.diy_mode_message(ev))
    for item in out:
        print(" ", short(item))
    rec = card("DIY-01")
    print("  SAVED", {k: rec.get(k) for k in ("id", "name", "cost", "description", "rarity")})

    print("STEP4 IMAGE_ONLY_EDIT")
    art_path = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\num_after.png")
    from astrbot.core.message.components import Image

    out = await collect(plugin.diy_mode_message(FakeEvent("", [Image.fromFileSystem(str(art_path))])))
    for item in out:
        print(" ", short(item))
    rec = card("DIY-01")
    print("  ART_SAVED", bool(rec.get("art")), "LEN", len(str(rec.get("art") or "")))

    print("STEP5 SHOW_REBINDS_SAME_CARD")
    out = await collect(plugin._manual_diy(FakeEvent(), "show DIY-01"))
    for item in out:
        print(" ", short(item))
    print("  MODE_ID", list(mod._diy_mode.values())[0]["id"])
    out = await collect(plugin.diy_mode_message(FakeEvent("关键词=闪击")))
    for item in out:
        print(" ", short(item))
    print("  KEYWORDS", card("DIY-01").get("keywords"), "NAME", card("DIY-01").get("name"))

    print("STEP6 EXIT")
    out = await collect(plugin._manual_diy(FakeEvent(), "exit"))
    for item in out:
        print(" ", short(item))
    print("  MODE", list(mod._diy_mode), "CARD_COUNT", len(cards()))

    print("STEP7 AFTER_EXIT_IGNORED")
    out = await collect(plugin.diy_mode_message(FakeEvent("名=退出后不应写入")))
    print("  RESULTS", len(out), "CARD_COUNT", len(cards()))

    print("STEP8 REENTER_NEW_CARD")
    out = await collect(plugin._manual_diy(FakeEvent(), ""))
    for item in out:
        print(" ", short(item))
    print("  CARDS", [c.get("id") for c in cards()], "MODE", list(mod._diy_mode.values())[0]["id"])
    await collect(plugin.diy_mode_message(FakeEvent("名=第二张卡 费=1")))
    print("  CARD2_NAME", card("DIY-02").get("name"), "CARD1_NAME", card("DIY-01").get("name"))

    print("STEP9 SAVE_UPDATES_ONE_CARD")
    out = await collect(plugin._manual_diy(FakeEvent(), "save id=DIY-01 名=覆盖测试"))
    for item in out:
        print(" ", short(item))
    print("  CARD1_NAME", card("DIY-01").get("name"), "CARD2_NAME", card("DIY-02").get("name"))

    print("STEP10 HELP_LIST_DO_NOT_BIND")
    mod._diy_mode.clear()
    for arg in ("help", "list"):
        out = await collect(plugin._manual_diy(FakeEvent(), arg))
        print(" ", arg, "RESULTS", len(out), "MODE", len(mod._diy_mode))

    print("STEP11 FIELD_COMMAND_NEW_CARD_AND_SAVE")
    out = await collect(plugin._manual_diy(FakeEvent(), "名=命令建卡 阵营=美国 类型=指令 费=2"))
    for item in out:
        print(" ", short(item))
    print("  CARDS", [(c.get("id"), c.get("name")) for c in cards()], "MODE", list(mod._diy_mode.values())[0]["id"])

    mod._diy_mode.clear()
    if ORIGINAL is None:
        STORE.unlink(missing_ok=True)
    else:
        STORE.write_text(ORIGINAL, encoding="utf-8")
    print("RESTORED", STORE, "REMAIN", len(cards()))


asyncio.run(run())
