import asyncio
from astrbot.api.message_components import Image
from astrbot.core.utils.media_utils import MediaResolver, is_file_uri

path = r"C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards\deck_images\search_c3b6dad21ee12fb8.jpg"
img = Image.fromFileSystem(path)
print("file:", img.file)
print("is_file_uri:", is_file_uri(img.file))
resolver = MediaResolver(img.file, media_type="image")


async def main():
    async with resolver.as_path() as resolved:
        print("resolved:", resolved.path, "exists:", resolved.path.exists())
        try:
            b64 = resolved.to_base64()
            print("base64 len:", len(b64), "prefix:", b64[:30])
        except Exception as exc:
            print("to_base64 failed:", type(exc).__name__, exc)
    try:
        b64 = await resolver.to_base64()
        print("async to_base64 len:", len(b64))
    except Exception as exc:
        print("async to_base64 failed:", type(exc).__name__, exc)


asyncio.run(main())
