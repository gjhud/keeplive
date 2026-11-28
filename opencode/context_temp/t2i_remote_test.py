import asyncio
import io
import os

os.chdir(r"C:\Users\Administrator\Documents\默认项目")

import aiohttp
from astrbot.core.utils.t2i.renderer import HtmlRenderer
from PIL import Image
import numpy as np


async def main():
    renderer = HtmlRenderer()
    await renderer.initialize()
    text = "这是一段用于测试文字转图片功能的中文文本。" * 30
    result = await renderer.render_t2i(
        text,
        use_network=True,
        return_url=True,
        template_name="base",
    )
    print("RESULT:", result)
    if not str(result).startswith("http"):
        return
    async with aiohttp.ClientSession(trust_env=True) as session:
        async with session.get(result, timeout=aiohttp.ClientTimeout(total=60)) as resp:
            print("HTTP:", resp.status, "CTYPE:", resp.headers.get("Content-Type"))
            data = await resp.read()
    print("BYTES:", len(data))
    try:
        im = Image.open(io.BytesIO(data)).convert("RGB")
        arr = np.asarray(im)
        flat = arr.reshape(-1, 3)
        print("SIZE:", im.size)
        print("MEAN:", round(float(arr.mean()), 2))
        print("UNIQUE_COLORS:", len(np.unique(flat, axis=0)))
        print("NON_WHITE_RATIO:", round(float((flat.min(axis=1) < 240).mean()), 4))
    except Exception as exc:
        print("NOT_IMAGE:", repr(exc), data[:200])


asyncio.run(main())
