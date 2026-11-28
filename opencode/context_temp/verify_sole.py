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

from bilikards import main, manual_deck

main.Image = SimpleNamespace(fromFileSystem=lambda path: {"__image_path__": str(path)})

OUT = []


def log(line=""):
    OUT.append(str(line))


plugin = main.BiliKards.__new__(main.BiliKards)
plugin.config = {"send_pics": True}
plugin.logger = logging.getLogger("verify_sole")


class FakeEvent:
    def __init__(self, sender="verify", text=""):
        self.message_obj = SimpleNamespace(message_str=text)
        self.sender = sender

    def get_sender_id(self):
        return self.sender

    def plain_result(self, text):
        return {"type": "plain", "text": text}

    def chain_result(self, chain):
        return {"type": "chain", "chain": chain}


async def collect_search(query, sender="verify"):
    return [r async for r in plugin._manual_search(FakeEvent(sender), query)]


async def collect_pick(text, sender="verify"):
    return [r async for r in plugin.search_pick_card(FakeEvent(sender, text))]


log("=== 用例 1：唯一命中 155毫米榴弹炮1917 ===")
results = asyncio.run(collect_search("155毫米榴弹炮1917"))
log(f"消息数={len(results)}（应为 3：文字+单卡图+JSON）")
for item in results:
    if item["type"] == "plain" and item["text"].lstrip().startswith("{"):
        payload = json.loads(item["text"])
        log(f"JSON id={payload.get('id')}, name={payload.get('name')}")
    elif item["type"] == "plain":
        log(f"文字: {item['text']}")
    else:
        log(f"图片: {item['chain'][0]}")
state = main._search_pages.get("verify")
log(f"状态: ids={state.ids if state else None}, page={state.page if state else None}")

log("")
log("=== 用例 2：复用状态发 #第1个 ===")
results = asyncio.run(collect_pick("#第1个"))
log(f"消息数={len(results)}；首条={results[0]['text'] if results else '无'}")

log("")
log("=== 用例 3：多命中 6K 仍走分页 ===")
results = asyncio.run(collect_search("6K"))
log(f"消息数={len(results)}（应为 2：文字+拼图）")
log(f"首条: {results[0]['text'].splitlines()[0] if results else '无'}")
if len(results) > 1:
    log(f"图片: {results[1]['chain'][0]}")
state = main._search_pages.get("verify")
log(f"状态 ids 数量={len(state.ids) if state else 0}")

log("")
log("=== 用例 4：无结果 ===")
results = asyncio.run(collect_search("不存在卡牌XYZ"))
log(f"消息数={len(results)}；内容={results[0]['text'] if results else '无'}")
log(f"状态已清除={'verify' not in main._search_pages}")

out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_sole.txt")
out.write_text("\n".join(OUT), encoding="utf-8")
print("written", out, "lines", len(OUT))
