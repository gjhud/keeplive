import asyncio
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.main as mod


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


def short(item):
    kind, payload = item
    if kind == "plain":
        return "PLAIN " + str(payload).replace("\n", " | ")[:180]
    return "CHAIN IMAGE" if payload else "CHAIN EMPTY"


async def run():
    mod._diy_mode.clear()
    ev = FakeEvent()

    print("STEP1 ENTER")
    out = [x async for x in plugin._manual_diy(ev, "")]
    for item in out:
        print(" ", short(item))
    print("  MODE", list(mod._diy_mode))

    print("STEP2 FIELD_IN_MODE")
    ev = FakeEvent("名=模式测试 阵营=德国 类型=坦克 稀有度=精英 费=3 攻=4 防=2 描述=闪击，部署时抽一张牌")
    out = [x async for x in plugin.diy_mode_message(ev)]
    for item in out:
        print(" ", short(item))

    print("STEP3 SECOND_FIELD")
    ev = FakeEvent("名=第二张 阵营=美国 类型=指令 费=2 描述=抽两张牌")
    out = [x async for x in plugin.diy_mode_message(ev)]
    for item in out:
        print(" ", short(item))

    print("STEP4 JSON_IN_MODE")
    ev = FakeEvent('{"name":"JSON卡","faction":"日本","card_type":"战斗机","cost":1,"attack":2,"defense":1}')
    out = [x async for x in plugin.diy_mode_message(ev)]
    for item in out:
        print(" ", short(item))

    print("STEP5 PREFIX_FIELD")
    ev = FakeEvent("#名=带前缀 阵营=德国 类型=坦克 费=2 攻=3 防=2")
    out = [x async for x in plugin.diy_mode_message(ev)]
    for item in out:
        print(" ", short(item))

    print("STEP6 COMMAND_SKIPPED_IN_HOOK")
    ev = FakeEvent("kards diy exit")
    out = [x async for x in plugin.diy_mode_message(ev)]
    print("  RESULTS", len(out), "MODE", list(mod._diy_mode))

    print("STEP7 EXIT")
    ev = FakeEvent()
    out = [x async for x in plugin._manual_diy(ev, "exit")]
    for item in out:
        print(" ", short(item))
    print("  MODE", list(mod._diy_mode))

    print("STEP8 AFTER_EXIT_IGNORED")
    ev = FakeEvent("名=退出后不应渲染 费=1")
    out = [x async for x in plugin.diy_mode_message(ev)]
    print("  RESULTS", len(out))

    print("STEP9 FIELD_COMMAND_ARMS_MODE")
    ev = FakeEvent()
    out = [x async for x in plugin._manual_diy(ev, "名=字段进入 阵营=德国 类型=坦克 费=1 攻=2 防=3")]
    for item in out:
        print(" ", short(item))
    print("  MODE", list(mod._diy_mode))

    print("STEP10 CONTINUE_AFTER_FIELD_COMMAND")
    ev = FakeEvent("名=续接 阵营=日本 类型=轰炸机 费=4 攻=5 防=1")
    out = [x async for x in plugin.diy_mode_message(ev)]
    for item in out:
        print(" ", short(item))

    print("STEP11 HELP_AND_LIST_DO_NOT_ARM")
    mod._diy_mode.clear()
    for arg in ("help", "list"):
        out = [x async for x in plugin._manual_diy(FakeEvent(), arg)]
        print(" ", arg, "RESULTS", len(out), "MODE", list(mod._diy_mode))

    mod._diy_enter_mode(FakeEvent())
    print("STEP12 BAD_FIELD_HINT")
    ev = FakeEvent("这不是字段")
    out = [x async for x in plugin.diy_mode_message(ev)]
    print("  RESULTS", len(out), out[0][1].replace("\n", " | ")[:90] if out else "")

    print("STEP13 IMAGE_ONLY")
    art_path = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\num_after.png")
    try:
        from astrbot.core.message.components import Image

        images = [Image.fromFileSystem(str(art_path))]
        ev = FakeEvent("", images)
        out = [x async for x in plugin.diy_mode_message(ev)]
        for item in out:
            print(" ", short(item))
    except Exception as exc:
        print("  SKIP", type(exc).__name__, str(exc)[:120])

    mod._diy_mode.clear()
    print("CLEANED_MODE", list(mod._diy_mode))


asyncio.run(run())
