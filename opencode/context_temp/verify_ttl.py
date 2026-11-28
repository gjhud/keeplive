import asyncio
import logging
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
PLUGINS = ROOT / "data" / "plugins"
sys.path.insert(0, str(PLUGINS))

from bilikards import main

main.Image = SimpleNamespace(fromFileSystem=lambda path: {"__image_path__": str(path)})

OUT = []


def log(line=""):
    OUT.append(str(line))


plugin = main.BiliKards.__new__(main.BiliKards)
plugin.config = {"send_pics": True}
plugin.logger = logging.getLogger("verify_ttl")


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


async def search(query):
    return [r async for r in plugin._manual_search(FakeEvent(), query)]


async def pick(text):
    return [r async for r in plugin.search_pick_card(FakeEvent(text=text))]


log("=== 用例 1：常量 ===")
log(f"SEARCH_PAGE_TTL = {main.SEARCH_PAGE_TTL}（应为 300）")
log(f"PENDING_IMPORT_TTL = {main.PENDING_IMPORT_TTL}（应仍为 60）")
log(f"DEFAULT_CACHE_TTL = {main.DEFAULT_CACHE_TTL}（应仍为 300）")

log("")
log("=== 用例 2：新建状态的实际有效期 ===")
asyncio.run(search("155毫米榴弹炮1917"))
state = main._search_pages.get("verify")
remaining = state.expires_at - time.time()
log(f"expires_at - now = {remaining:.3f} 秒（应在 299~300）")
log(f"是否约 5 分钟：{299 <= remaining <= 300}")

log("")
log("=== 用例 3：过期边界（now - 1 秒） ===")
state.expires_at = time.time() - 1
results = asyncio.run(pick("#第1个"))
log(f"消息数={len(results)}；内容={results[0]['text'] if results else '无'}")
log(f"过期后状态已清除={'verify' not in main._search_pages}")

log("")
log("=== 用例 4：未过期边界（now + 299 秒） ===")
asyncio.run(search("155毫米榴弹炮1917"))
state = main._search_pages.get("verify")
state.expires_at = time.time() + 299
results = asyncio.run(pick("#第1个"))
log(f"消息数={len(results)}（应为 3：文字+单卡图+JSON）")
log(f"首条={results[0]['text'] if results else '无'}")

log("")
log("=== 用例 5：文档一致性 ===")
readme = (PLUGINS / "bilikards" / "README.md").read_text(encoding="utf-8")
log(f"README 含「搜索状态保留 5 分钟」：{'搜索状态保留 5 分钟' in readme}")
log(f"README 含旧「搜索状态保留 10 分钟」：{'搜索状态保留 10 分钟' in readme}")

out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_ttl.txt")
out.write_text("\n".join(OUT), encoding="utf-8")
print("written", out, "lines", len(OUT))
