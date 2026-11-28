import asyncio
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct
import bilikards.main as mod

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode")
STORE = ROOT.parent / "plugin_data" / "bilikards" / "diy_cards.json"
ORIGINAL = STORE.read_text(encoding="utf-8") if STORE.exists() else None

print("ISSUE1 parse 炮兵:", mod._diy_parse_fields("类型=炮兵")[0])
print("ISSUE1 template:", ct._template_path("artillery", 3).name)
print("ISSUE1 fallback:", ct._template_path("炮兵", 3).name)

card = {
    "name": "标点", "faction": "Germany", "card_type": "order",
    "rarity": "Elite", "cost": 2,
    "description": "，。：、！？（）「」",
}
img = ct.render_template(card, None)
arr = np.array(img.convert("RGB"), dtype=np.int16)
mask = arr[598:700, 10:490].max(axis=2) < 130
ys, xs = np.where(mask)
print("ISSUE4 ink y range:", int(ys.min() + 598), int(ys.max() + 598),
      "ink x range:", int(xs.min() + 10), int(xs.max() + 10))

# Compare a single punctuation glyph position against a Chinese char position.
def bbox_for(text):
    c = dict(card)
    c["description"] = text
    a = np.array(ct.render_template(c, None).convert("RGB"), dtype=np.int16)
    m = a[598:700, 10:490].max(axis=2) < 130
    yy, xx = np.where(m)
    return (int(yy.min() + 598), int(yy.max() + 598)) if len(yy) else None

print("ISSUE4 chinese bbox:", bbox_for("中中中"))
print("ISSUE4 comma bbox:", bbox_for("，，，"))
print("ISSUE4 colon bbox:", bbox_for("：：："))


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


async def collect(coro):
    return [item async for item in coro]


async def run():
    mod._diy_mode.clear()
    STORE.write_text("[]", encoding="utf-8")
    await collect(plugin._manual_diy(FakeEvent(), ""))
    out = await collect(plugin.diy_mode_message(FakeEvent("名=炮兵卡 类型=炮兵 描述=测试，标点：生效。")))
    print("ISSUE2 message count:", len(out))
    for kind, payload in out:
        if kind == "plain":
            print("ISSUE2 unexpected plain:", str(payload)[:60])
        else:
            types = [type(p).__name__ for p in payload]
            texts = [getattr(p, "text", "") for p in payload]
            print("ISSUE2 chain parts:", types, "captions:", texts)
    rec = json.loads(STORE.read_text(encoding="utf-8"))[0]
    print("ISSUE1 saved type:", rec.get("card_type"))

    mod._diy_mode.clear()
    if ORIGINAL is None:
        STORE.unlink(missing_ok=True)
    else:
        STORE.write_text(ORIGINAL, encoding="utf-8")
    print("RESTORED", STORE)


asyncio.run(run())
