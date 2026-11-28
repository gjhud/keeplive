import importlib.util
import sys
from pathlib import Path

from PIL import Image

RENDER = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\watchmode\render.py")
spec = importlib.util.spec_from_file_location("watchmode_render", RENDER)
mod = importlib.util.module_from_spec(spec)
sys.modules["watchmode_render"] = mod
spec.loader.exec_module(mod)

out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\question_long.png")
text = "【需答复】 需要你确认输出目录\n" + "\n".join(
    f"{i:03d} 输出目录= C:\\Users\\Administrator\\Documents\\默认项目\\输出\\很长的路径示例"
    for i in range(120)
)
path = mod.render_text_image(
    text,
    out,
    size=720,
    font_size=32,
    min_font_size=14,
    margin=48,
    line_spacing=1.5,
    allow_grow=True,
)
with Image.open(path) as image:
    print("size", image.size)
    assert image.size[1] > 720, "长文本未增高"
    assert image.size[0] == 3600, "问题图片宽度应保持 3600，避免 QQ 过度压缩"
print("OK", path, "chars", len(text))
