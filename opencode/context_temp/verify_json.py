import asyncio
import json
import logging
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(ROOT / "data" / "plugins"))
from bilikards import main

main.Image = SimpleNamespace(fromFileSystem=lambda path: {"__image_path__": str(path)})
plugin = main.BiliKards.__new__(main.BiliKards)
plugin.config = {"send_pics": True}
plugin.logger = logging.getLogger("verify_json")


class FakeEvent:
    def __init__(self, sender="vj", text=""):
        self.message_obj = SimpleNamespace(message_str=text)
        self.sender = sender

    def get_sender_id(self):
        return self.sender

    def plain_result(self, text):
        return {"type": "plain", "text": text}

    def chain_result(self, chain):
        return {"type": "chain", "chain": chain}


OUT = []


def log(line=""):
    OUT.append(str(line))


async def search(q):
    return [r async for r in plugin._manual_search(FakeEvent(), q)]


async def pick(text):
    return [r async for r in plugin.search_pick_card(FakeEvent(text=text))]


log("=== 用例 1：单结果直发 JSON ===")
rs = asyncio.run(search("155毫米榴弹炮1917"))
plain = [r["text"] for r in rs if r["type"] == "plain"]
js = [t for t in plain if t.lstrip().startswith("{")]
log(f"消息数={len(rs)}；JSON 条数={len(js)}")
p = json.loads(js[-1])
log(f"字段={list(p.keys())}")
log(f"内容={json.dumps(p, ensure_ascii=False)}")
log(f"仅三字段={list(p.keys()) == ['稀有度', 'ID', '国家']}")

log("")
log("=== 用例 2：#第N个 JSON ===")
rs = asyncio.run(pick("#第1个"))
js = [r["text"] for r in rs if r["type"] == "plain" and r["text"].lstrip().startswith("{")]
p = json.loads(js[-1])
log(f"字段={list(p.keys())}；内容={json.dumps(p, ensure_ascii=False)}")

log("")
log("=== 用例 3：多结果搜索 JSON 条数 ===")
rs = asyncio.run(search("6K"))
js = [r["text"] for r in rs if r["type"] == "plain" and r["text"].lstrip().startswith("{")]
log(f"消息数={len(rs)}；JSON 条数={len(js)}（应为 0，拼图不带 JSON）")

out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_json.txt")
out.write_text("\n".join(OUT), encoding="utf-8")
print("written", out, "lines", len(OUT))
