import asyncio
import json
import logging
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
PLUGINS = ROOT / "data" / "plugins"
sys.path.insert(0, str(PLUGINS))

from bilikards import deck_image, main, manual_deck

# Avoid constructing a real AstrBot Image component in the stub event.
main.Image = SimpleNamespace(fromFileSystem=lambda path: {"__image_path__": str(path)})

OUT = []


def log(line=""):
    OUT.append(str(line))


plugin = main.BiliKards.__new__(main.BiliKards)
plugin.config = {"send_pics": True}
plugin.logger = logging.getLogger("verify_pick")


class FakeEvent:
    def __init__(self, text, sender="verify"):
        self.message_obj = SimpleNamespace(message_str=text)
        self.sender = sender

    def get_sender_id(self):
        return self.sender

    def plain_result(self, text):
        return {"type": "plain", "text": text}

    def chain_result(self, chain):
        return {"type": "chain", "chain": chain}


def make_state(query, ids, page=1, ttl=600):
    return main.SearchPage(
        query=query, ids=ids, page=page, expires_at=time.time() + ttl
    )


async def collect(event):
    return [result async for result in plugin.search_pick_card(event)]


ids = manual_deck.search_cards("6K", limit=0)[:20]
log("=== 测试准备 ===")
log(f"搜索 6K 取前 20 张，首张={ids[0]}，第 16 张={ids[15]}")

main._search_pages["verify"] = make_state("6K", ids)

log("")
log("=== 用例 1：#第1个 ===")
results = asyncio.run(collect(FakeEvent("#第1个")))
log(f"消息数={len(results)}")
for item in results:
    if item["type"] == "plain":
        text = item["text"]
        log(f"plain: {text[:120]}{'...' if len(text) > 120 else ''}")
    else:
        log(f"chain image: {item['chain'][0]}")
if len(results) == 3:
    payload = json.loads(results[2]["text"])
    log(f"JSON 可解析: id={payload.get('id')}, name={payload.get('name')}, keys={len(payload)}")

log("")
log("=== 用例 2：##第2个 ===")
results = asyncio.run(collect(FakeEvent("##第2个")))
log(f"消息数={len(results)}；首条={results[0]['text'] if results else '无'}")

log("")
log("=== 用例 3：/#第16个（超出本页，按全量） ===")
results = asyncio.run(collect(FakeEvent("/#第16个")))
log(f"消息数={len(results)}；首条={results[0]['text'] if results else '无'}")
if len(results) == 3:
    payload = json.loads(results[2]["text"])
    log(f"JSON id={payload.get('id')}")

log("")
log("=== 用例 4：越界 #第0个 / #第999个 ===")
for text in ("#第0个", "#第999个"):
    results = asyncio.run(collect(FakeEvent(text)))
    log(f"{text}: 消息数={len(results)}；内容={results[0]['text'] if results else '无'}")

log("")
log("=== 用例 5：单独 # 不触发新监听 ===")
results = asyncio.run(collect(FakeEvent("#")))
log(f"消息数={len(results)}（应为 0，翻页由原监听处理）")

log("")
log("=== 用例 6：状态过期 ===")
main._search_pages["verify"] = make_state("6K", ids, ttl=-1)
results = asyncio.run(collect(FakeEvent("#第1个")))
log(f"消息数={len(results)}；内容={results[0]['text'] if results else '无'}")
main._search_pages["verify"] = make_state("6K", ids)

log("")
log("=== 用例 7：send_pics=false ===")
plugin.config = {"send_pics": False}
results = asyncio.run(collect(FakeEvent("#第1个")))
log(f"消息数={len(results)}（应为 2：文字+JSON）")
plugin.config = {"send_pics": True}

log("")
log("=== 用例 8：直接渲染单卡图 ===")
item = {
    "id": ids[0],
    "card_id": deck_image.deck_code.CARDS[ids[0]][0],
    "name": deck_image.deck_code.CARDS[ids[0]][1],
    "faction": deck_image.deck_code.CARDS[ids[0]][3],
    "cost": deck_image.deck_code.CARDS[ids[0]][6],
}
path = deck_image.render_single_card(item, "6K", 1, 20)
from PIL import Image as PILImage

with PILImage.open(path) as image:
    size = image.size
log(f"图片路径={path}")
log(f"尺寸={size}，字节={path.stat().st_size}")

out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_pick.txt")
out.write_text("\n".join(OUT), encoding="utf-8")
print("written", out, "lines", len(OUT))
