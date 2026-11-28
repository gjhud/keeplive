import asyncio
import base64
import os
from pathlib import Path

os.chdir(r"C:\Users\Administrator\Documents\默认项目")

from astrbot.core.message.components import Image

p = r"C:\Users\Administrator\Documents\默认项目\data\temp\io_temp_img_1795836210_b4655ad9.jpg"


async def main():
    comp = Image.fromFileSystem(p)
    print("FILE URI:", comp.file)
    print("PATH:", comp.path)
    try:
        bs64 = await comp.convert_to_base64()
        raw = base64.b64decode(bs64)
        print("B64_LEN:", len(bs64), "RAW_LEN:", len(raw))
        print("MATCH:", raw == Path(p).read_bytes())
    except Exception as exc:
        print("ERROR:", repr(exc))


asyncio.run(main())
