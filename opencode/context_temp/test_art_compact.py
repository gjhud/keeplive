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


cases = [
    ("FULLWIDTH", "插画=1，9~1.2"),
    ("ASCII", "插画=1,9~1.2"),
    ("NEGATIVE", "插画=-1，-9~0.8"),
    ("ONLY_ZOOM", "插画=~1.5"),
    ("ONLY_XY", "插画=1，9"),
    ("MIXED_WITH_OTHER", "名=紧凑卡 插画=2，-3~1.1 费=2"),
    ("ALIAS", "位移=1，9~1.2"),
    ("OLD_FIELDS", "插画x=1 插画y=9 缩放=1.2"),
    ("BAD", "插画=abc"),
    ("HALF_XY", "插画=1~1.2"),
]
for label, text in cases:
    spec, error = mod._diy_parse_fields(text)
    print("PARSE", label, "ERROR", error, "SPEC", spec)


async def run():
    mod._diy_mode.clear()
    STORE.write_text("[]", encoding="utf-8")
    await collect(plugin._manual_diy(FakeEvent(), ""))
    await collect(plugin.diy_mode_message(FakeEvent("名=紧凑卡 插画=1，9~1.2")))
    rec = next(c for c in cards() if c.get("id") == "DIY-01")
    print("MODE_SAVED", {k: rec.get(k) for k in ("id", "name", "art_x", "art_y", "art_scale")})
    await collect(plugin.diy_mode_message(FakeEvent("描述=保留检查")))
    rec = next(c for c in cards() if c.get("id") == "DIY-01")
    print("AFTER_SECOND", {k: rec.get(k) for k in ("id", "art_x", "art_y", "art_scale", "description")})
    mod._diy_mode.clear()
    if ORIGINAL is None:
        STORE.unlink(missing_ok=True)
    else:
        STORE.write_text(ORIGINAL, encoding="utf-8")
    print("RESTORED", STORE, "REMAIN", len(cards()))


asyncio.run(run())
