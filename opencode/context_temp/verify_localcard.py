import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.main as mod
import bilikards.web_api as wa
import bilikards.manual_deck as md

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_localcard.txt")
STORE = wa.DIY_CARDS_FILE
ORIGINAL = STORE.read_text(encoding="utf-8") if STORE.exists() else None
lines = []

lines.append("=== web_api.local_card_design by card_id ===")
r = wa.local_card_design("1005th_rifles")
lines.append("found=%s name=%s import_id=%s has_art=%s" % (
    r.get("found"), r.get("name"), r.get("import_id"), r.get("has_art")))
lines.append("art_prefix=%s" % str(r.get("art", ""))[:50])
lines.append("spec=%s" % json.dumps(r.get("spec", {}), ensure_ascii=False)[:500])
lines.append("json_keys=%s" % sorted(r.get("json", {}).keys()))

lines.append("")
lines.append("=== web_api.local_card_design by Chinese name ===")
catalog = md.card_catalog()
chosen = catalog[0]
cn_name = chosen["name"]
r2 = wa.local_card_design(cn_name)
lines.append("query=%s found=%s name=%s import_id=%s has_art=%s" % (
    cn_name, r2.get("found"), r2.get("name"), r2.get("import_id"), r2.get("has_art")))

lines.append("")
lines.append("=== missing card ===")
r3 = wa.local_card_design("绝对不存在的卡abc")
lines.append("found=%s error=%s" % (r3.get("found"), r3.get("error")))


class FakeEvent:
    def __init__(self, text=""):
        self._text = text
        self.message_obj = type("Msg", (), {"message_str": text})()
        self._sender = "u1"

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
        return "s-local"


plugin = mod.BiliKards.__new__(mod.BiliKards)
plugin.config = {}
plugin.logger = mod.logger


async def collect(coro):
    return [item async for item in coro]


async def run():
    mod._diy_mode.clear()
    STORE.write_text("[]", encoding="utf-8")
    lines.append("")
    lines.append("=== chat: kards diy load 1005th_rifles ===")
    out = await collect(plugin._manual_diy(FakeEvent(), "load 1005th_rifles"))
    lines.append("replies=%d" % len(out))
    for kind, payload in out:
        if kind == "plain":
            lines.append("plain: " + str(payload)[:300].replace("\n", " | "))
        else:
            lines.append("chain parts: %s" % [type(p).__name__ for p in payload])
            lines.append("caption: %s" % [getattr(p, "text", "") for p in payload][:1])
    lines.append("mode_active=%s" % (mod._diy_mode_key(FakeEvent()) in mod._diy_mode))
    saved = json.loads(STORE.read_text(encoding="utf-8"))
    lines.append("saved_cards=%d" % len(saved))
    if saved:
        card = saved[0]
        lines.append("saved_id=%s name=%s source_card_id=%s" % (
            card.get("id"), card.get("name"), card.get("source_card_id")))
        lines.append("saved_art_prefix=%s len=%d" % (
            str(card.get("art", ""))[:45], len(str(card.get("art", "")))))

    lines.append("")
    lines.append("=== in-mode edit after load ===")
    out = await collect(plugin.diy_mode_message(FakeEvent("防=9 描述=改过的描述")))
    lines.append("replies=%d" % len(out))
    saved = json.loads(STORE.read_text(encoding="utf-8"))
    lines.append("after_edit=%s" % json.dumps(
        {k: v for k, v in saved[0].items() if k != "art"}, ensure_ascii=False)[:400])
    await collect(plugin.diy_mode_message(FakeEvent("退出")))

    mod._diy_mode.clear()
    if ORIGINAL is None:
        STORE.unlink(missing_ok=True)
    else:
        STORE.write_text(ORIGINAL, encoding="utf-8")
    lines.append("")
    lines.append("RESTORED_STORE")


asyncio.run(run())
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "LINES", len(lines))
