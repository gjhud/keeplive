import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.main as mod
import bilikards.web_api as wa

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_diy_exit.txt")
STORE = wa.DIY_CARDS_FILE
ORIGINAL = STORE.read_text(encoding="utf-8") if STORE.exists() else None
lines = []


class FakeEvent:
    def __init__(self, text="", sender="u1"):
        self._text = text
        self.message_obj = type("Msg", (), {"message_str": text})()
        self._sender = sender

    def plain_result(self, text):
        return ("plain", str(text))

    def chain_result(self, parts):
        return ("chain", parts)

    def get_messages(self):
        return []

    def get_message_str(self):
        return self._text

    def get_sender_id(self):
        return self._sender

    def get_session_id(self):
        return "s1"


plugin = mod.BiliKards.__new__(mod.BiliKards)
plugin.config = {}
plugin.logger = mod.logger


async def collect(coro):
    return [item async for item in coro]


def texts(out):
    return [payload for kind, payload in out if kind == "plain"]


def active():
    return mod._diy_mode_key(FakeEvent()) in mod._diy_mode


def cards():
    return json.loads(STORE.read_text(encoding="utf-8"))


async def enter():
    return await collect(plugin._manual_diy(FakeEvent(""), "new"))


async def run():
    mod._diy_mode.clear()
    STORE.write_text("[]", encoding="utf-8")

    lines.append("=== standalone exit words ===")
    for word in ["退出", "exit", "结束", "quit", "bye", "退出diy", "#退出", "/exit"]:
        await enter()
        out = await collect(plugin.diy_mode_message(FakeEvent(word)))
        lines.append(
            "%-10s active=%-5s replies=%d text=%s"
            % (word, active(), len(out), " / ".join(texts(out))[:140].replace("\n", " | "))
        )

    lines.append("")
    lines.append("=== edit then standalone exit ===")
    await enter()
    await collect(plugin.diy_mode_message(FakeEvent("名=飞虎队 类型=战斗机 描述=测试，标点。")))
    out = await collect(plugin.diy_mode_message(FakeEvent("退出")))
    lines.append("exit text: " + " / ".join(texts(out)).replace("\n", " | "))
    lines.append("active after exit: %s" % active())
    lines.append("stored: %s" % json.dumps(cards(), ensure_ascii=False))

    lines.append("")
    lines.append("=== kards diy last resumes most recent ===")
    out = await collect(plugin._manual_diy(FakeEvent(""), "last"))
    lines.append("replies=%d active=%s" % (len(out), active()))
    lines.append("caption: " + " / ".join(texts(out)).replace("\n", " | "))
    await collect(plugin.diy_mode_message(FakeEvent("防=5")))
    lines.append("after edit stored: %s" % json.dumps(cards(), ensure_ascii=False))
    await collect(plugin.diy_mode_message(FakeEvent("exit")))

    lines.append("")
    lines.append("=== kards diy new creates a fresh card ===")
    out = await collect(plugin._manual_diy(FakeEvent(""), "new"))
    lines.append("text: " + " / ".join(texts(out)).split(" | ")[0])
    lines.append("stored ids: %s" % [c.get("id") for c in cards()])
    await collect(plugin.diy_mode_message(FakeEvent("退出")))

    lines.append("")
    lines.append("=== art storage round-trip ===")
    art_url = "data:image/png;base64," + "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg=="
    mod._diy_save_card({"id": "DIY-ART", "name": "带图卡", "art": art_url})
    stored_art = next(c.get("art", "") for c in cards() if c.get("id") == "DIY-ART")
    lines.append("art stored in diy_cards.json: %s (len=%d)" % (
        stored_art.startswith("data:image/png;base64,"), len(stored_art)))
    try:
        img = wa._decode_diy_art(stored_art)
        lines.append("art decodes to image: %s size=%s" % (img is not None, getattr(img, "size", None)))
    except Exception as exc:
        lines.append("art decode failed: %r" % (exc,))

    mod._diy_mode.clear()
    if ORIGINAL is None:
        STORE.unlink(missing_ok=True)
    else:
        STORE.write_text(ORIGINAL, encoding="utf-8")
    lines.append("")
    lines.append("RESTORED_STORE " + STORE.read_text(encoding="utf-8")[:120])


asyncio.run(run())
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "LINES", len(lines))
