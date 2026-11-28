import sys
from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(ROOT / "data" / "plugins"))
from watchmode import render

out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\yellow_test.png")
p = render.render_text_image(
    "任务完成\n背景已改为黄色", output=out, size=256, font_size=24, allow_grow=True
)
with Image.open(p) as im:
    rgb = im.convert("RGB")
    corners = [rgb.getpixel((0, 0)), rgb.getpixel((rgb.width - 1, 0)), rgb.getpixel((0, rgb.height - 1))]
    print("path", p)
    print("size", rgb.size)
    print("corners", corners)
    print("all_yellow", all(c == (255, 255, 0) for c in corners))
    print("background_const", render.BACKGROUND)
