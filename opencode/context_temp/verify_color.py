import sys
from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(ROOT / "data" / "plugins"))
from watchmode import render

TMP = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode")


def sample(text, name):
    p = TMP / name
    render.render_text_image(text, p, size=256, font_size=24, allow_grow=True)
    with Image.open(p) as im:
        rgb = im.convert("RGB")
        corners = [
            rgb.getpixel((0, 0)),
            rgb.getpixel((rgb.width - 1, 0)),
            rgb.getpixel((0, rgb.height - 1)),
        ]
    return rgb.size, corners


size1, c1 = sample("任务完成\n进度汇报图片", "color_progress.png")
size2, c2 = sample("【需答复】\n请确认下一步方案", "color_question.png")
size3, c3 = sample("  【需答复】\n带前导空格", "color_question_pad.png")
size4, c4 = sample("普通文本", "color_override.png")

print("progress", size1, c1, "all_white", all(c == (255, 255, 255) for c in c1))
print("question", size2, c2, "all_red", all(c == (255, 0, 0) for c in c2))
print("question_pad", size3, c3, "all_red", all(c == (255, 0, 0) for c in c3))
print("constants", render.BACKGROUND, render.QUESTION_BACKGROUND, render.QUESTION_TEXT)
