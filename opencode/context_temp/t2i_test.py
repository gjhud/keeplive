import asyncio
import os

os.chdir(r"C:\Users\Administrator\Documents\默认项目")

from astrbot.core.utils.t2i.local_strategy import LocalRenderStrategy
from PIL import Image
import numpy as np


async def main():
    text = "这是一段用于测试文字转图片功能的中文文本。" * 30
    p = await LocalRenderStrategy().render(text)
    print("PATH:", p)
    im = Image.open(p).convert("RGB")
    arr = np.asarray(im)
    print("SIZE:", im.size)
    print("MEAN:", round(float(arr.mean()), 2), "MIN:", arr.min(), "MAX:", arr.max())
    flat = arr.reshape(-1, 3)
    print("UNIQUE_COLORS:", len(np.unique(flat, axis=0)))
    print("NON_WHITE_RATIO:", round(float((flat.min(axis=1) < 240).mean()), 4))


asyncio.run(main())
