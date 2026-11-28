import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(ROOT / "data" / "plugins"))

from astrbot.api.event import MessageEventResult
from astrbot.api.message_components import Image, Plain
from watchmode.main import WatchModePlugin

plugin = object.__new__(WatchModePlugin)
plugin.config = {}
plugin.image_dir = ROOT / "data" / "temp" / "watchmode"
plugin.image_dir.mkdir(parents=True, exist_ok=True)

img = Image.fromFileSystem(str(ROOT / "data" / "plugins" / "watchmode" / "white_image.png"))

print("== list chain with image ==")
chain = [Plain("kards s 78"), img]
out = plugin._to_image_chain(chain)
print("unchanged:", out is chain, "len:", len(out), "image kept:", any(isinstance(c, Image) for c in out))

print("== chain_result-style result with image ==")
result = MessageEventResult()
result.chain = [Plain("搜索结果"), img]
out = plugin._to_image_chain(result)
print("unchanged:", out is result, "image kept:", any(isinstance(c, Image) for c in plugin._components(out)))

print("== plain text list ==")
plain = [Plain("普通文本")]
out = plugin._to_image_chain(plain)
print("new list:", isinstance(out, list), "original untouched:", len(plain) == 1, "has image:", any(isinstance(c, Image) for c in out))
