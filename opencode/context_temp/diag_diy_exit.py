import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.main as mod
import bilikards.web_api as wa
import bilikards.data_paths as dp

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\diag_diy_exit.txt")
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

    def get_group_id(self):
        return "g1"


plugin = mod.BiliKards.__new__(mod.BiliKards)
plugin.config = {}
plugin.logger = mod.logger


async def collect(coro):
    return [item async for item in coro]


def dump(label):
    data = json.loads(STORE.read_text(encoding="utf-8"))
    lines.append("STORE %s -> %s" % (label, json.dumps(data, ensure_ascii=False)[:600]))


async def run():
    mod._diy_mode.clear()
    STORE.write_text("[]", encoding="utf-8")

    lines.append("STEP 1: kards diy")
    out = await collect(plugin._manual_diy(FakeEvent(""), ""))
    lines.append("  replies=%d" % len(out))
    dump("after enter")

    lines.append("STEP 2: in-mode edit 名=测试 类型=炮兵 描述=你好，世界")
    out = await collect(plugin.diy_mode_message(
        FakeEvent("名=测试 类型=炮兵 描述=你好，世界")))
    lines.append("  replies=%d" % len(out))
    dump("after edit")

    lines.append("STEP 3: standalone 退出")
    out = await collect(plugin.diy_mode_message(FakeEvent("退出")))
    lines.append("  replies=%d" % len(out))
    for kind, payload in out:
        lines.append("  %s %s" % (kind, str(payload)[:160]))
    lines.append("  MODE_STILL_ACTIVE %s" % (mod._diy_mode_key(FakeEvent()) in mod._diy_mode))
    dump("after standalone 退出")

    lines.append("STEP 4: kards diy exit")
    out = await collect(plugin._manual_diy(FakeEvent(""), "exit"))
    lines.append("  replies=%d" % len(out))
    for kind, payload in out:
        lines.append("  %s %s" % (kind, str(payload)[:160]))
    lines.append("  MODE_STILL_ACTIVE %s" % (mod._diy_mode_key(FakeEvent()) in mod._diy_mode))
    dump("after command exit")

    lines.append("STEP 5: kards diy list")
    out = await collect(plugin._manual_diy(FakeEvent(""), "list"))
    for kind, payload in out:
        lines.append("  %s %s" % (kind, str(payload)[:400]))

    lines.append("STEP 6: kards diy show DIY-01")
    out = await collect(plugin._manual_diy(FakeEvent(""), "show DIY-01"))
    lines.append("  replies=%d" % len(out))

    lines.append("PATHS:")
    lines.append("  DIY_CARDS_FILE = %s" % STORE)
    lines.append("  THUMB_DIR = %s" % dp.THUMB_DIR)
    if dp.THUMB_DIR.exists():
        thumbs = list(dp.THUMB_DIR.glob("*.jpg"))
        lines.append("  THUMB_COUNT %d" % len(thumbs))
        for t in thumbs[:10]:
            lines.append("    %s %d bytes" % (t.name, t.stat().st_size))

    mod._diy_mode.clear()
    if ORIGINAL is None:
        STORE.unlink(missing_ok=True)
    else:
        STORE.write_text(ORIGINAL, encoding="utf-8")
    lines.append("RESTORED_STORE")


asyncio.run(run())
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "LINES", len(lines))
