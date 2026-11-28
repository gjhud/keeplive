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
    def __init__(self, text=""):
        self._text = text
        self.message_obj = type("Msg", (), {"message_str": text})()

    def plain_result(self, text):
        return ("plain", str(text))

    def chain_result(self, parts):
        return ("chain", parts)

    def get_messages(self):
        return []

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


async def collect(coro):
    return [item async for item in coro]


for label, text in (
    ("CN", "插画x=1 插画y=9 缩放=1.2"),
    ("ALIAS", "左移=-1 上移=-9 放缩=0.8"),
    ("SHORT", "x=2 y=-3 zoom=1.5"),
    ("JSON", '{"name":"卡","art_x":3,"art_y":-4,"art_scale":1.1}'),
    ("FULL", "名=测试卡 插画x=1 插画y=9 缩放=1.2 费=2"),
):
    spec, error = mod._diy_parse_fields(text)
    print("PARSE", label, "ERROR", error, "SPEC", spec)


async def run():
    mod._diy_mode.clear()
    STORE.write_text("[]", encoding="utf-8")
    await collect(plugin._manual_diy(FakeEvent(), ""))
    await collect(plugin.diy_mode_message(FakeEvent("名=位移卡 插画x=1 插画y=9 缩放=1.2")))
    rec = next(c for c in cards() if c.get("id") == "DIY-01")
    print("MODE_SAVED", {k: rec.get(k) for k in ("id", "name", "art_x", "art_y", "art_scale")})
    await collect(plugin.diy_mode_message(FakeEvent("描述=测试保留")))
    rec = next(c for c in cards() if c.get("id") == "DIY-01")
    print("AFTER_SECOND", {k: rec.get(k) for k in ("id", "name", "art_x", "art_y", "art_scale", "description")})
    mod._diy_mode.clear()
    if ORIGINAL is None:
        STORE.unlink(missing_ok=True)
    else:
        STORE.write_text(ORIGINAL, encoding="utf-8")
    print("RESTORED", STORE, "REMAIN", len(cards()))


asyncio.run(run())
