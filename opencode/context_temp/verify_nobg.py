import asyncio
import json
import logging
import sys
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(ROOT / "data" / "plugins"))
from bilikards import deck_image, main, manual_deck

main.Image = SimpleNamespace(fromFileSystem=lambda path: {"__image_path__": str(path)})
plugin = main.BiliKards.__new__(main.BiliKards)
plugin.config = {"send_pics": True}
plugin.logger = logging.getLogger("verify_nobg")


class FakeEvent:
    def __init__(self, sender="vnb", text=""):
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


log("=== 用例 1：有本地图的卡 ===")
catalog = manual_deck.card_catalog()
item = catalog[0]
path = deck_image.render_single_card(item, "test", 1, 1)
with Image.open(path) as im:
    log(f"card_id={item['card_id']}；输出尺寸={im.size}；格式={im.format}")
src = deck_image._local_thumb(item["card_id"])
log(f"源图尺寸={src.size if src else '无'}；与源图一致={im.size == src.size if src else False}")

log("")
log("=== 用例 2：无本地图的卡（占位） ===")
fake = {"card_id": "no_such_card_xyz", "name": "测试卡", "faction": "Germany"}
path2 = deck_image.render_single_card(fake, "test", 1, 1)
with Image.open(path2) as im2:
    log(f"占位图尺寸={im2.size}；格式={im2.format}；应为 (500, 702)={im2.size == (500, 702)}")

log("")
log("=== 用例 3：完整发送流程 ===")
rs = asyncio.run(search("155毫米榴弹炮1917"))
log(f"消息数={len(rs)}（应为 3）")
imgs = [r for r in rs if r["type"] == "chain"]
js = [r["text"] for r in rs if r["type"] == "plain" and r["text"].lstrip().startswith("{")]
log(f"图片条数={len(imgs)}；JSON 条数={len(js)}")
if imgs:
    p = imgs[0]["chain"][0]["__image_path__"]
    with Image.open(p) as im3:
        log(f"发送图片尺寸={im3.size}（应为卡图原尺寸，非 1200x1277）")
log(f"JSON={json.dumps(json.loads(js[-1]), ensure_ascii=False) if js else '无'}")

out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_nobg.txt")
out.write_text("\n".join(OUT), encoding="utf-8")
print("written", out, "lines", len(OUT))
