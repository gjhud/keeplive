import asyncio
import io
import json
import os
import time

os.chdir(r"C:\Users\Administrator\Documents\默认项目")

from astrbot.core.utils.t2i.renderer import HtmlRenderer
from PIL import Image
import numpy as np

with open(r"C:\Users\Administrator\Documents\默认项目\data\cmd_config.json", encoding="utf-8-sig") as f:
    cfg = json.load(f)


async def main():
    renderer = HtmlRenderer()
    await renderer.initialize()
    text = "这是一段用于验证文转图修复效果的中文测试文本。" * 40
    start = time.time()
    result = await renderer.render_t2i(
        text,
        use_network=True,
        return_url=True,
        template_name=cfg.get("t2i_active_template") or "base",
        endpoint=cfg.get("t2i_endpoint") or None,
    )
    print("ELAPSED:", round(time.time() - start, 2))
    print("RESULT:", result)
    try:
        im = Image.open(result).convert("RGB")
        arr = np.asarray(im)
        flat = arr.reshape(-1, 3)
        print("SIZE:", im.size, "BYTES:", os.path.getsize(result))
        print("MEAN:", round(float(arr.mean()), 2))
        print("NON_WHITE_RATIO:", round(float((flat.min(axis=1) < 240).mean()), 4))
        print("UNIQUE_COLORS:", len(np.unique(flat, axis=0)))
    except Exception as exc:
        print("IMAGE_ERROR:", repr(exc))


asyncio.run(main())
