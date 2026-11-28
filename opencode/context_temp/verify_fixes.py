import asyncio
import json
import sys
import types

ROOT = r"C:\Users\Administrator\Documents\默认项目"
sys.path.insert(0, ROOT + r"\data\plugins")

from bilikards import web_api
from bilikards.dynamic_fetch import DynamicClient

cfg = json.load(open(ROOT + r"\data\config\bilikards_config.json", encoding="utf-8-sig"))
cmd = json.load(open(ROOT + r"\data\cmd_config.json", encoding="utf-8-sig"))
web_api._plugin_config = cfg
web_api._context = types.SimpleNamespace(
    provider_manager=types.SimpleNamespace(providers_config=cmd["provider"])
)
print("vision providers:", [p["id"] for p in web_api._vision_providers()])
print("vision candidates:", web_api._vision_candidates())


async def check_bili():
    client = DynamicClient(timeout=12)
    try:
        items = await client.fetch(3)
        print("bili items:", len(items))
        for item in items:
            print(" -", item.get("type_label"), (item.get("title") or item.get("body") or "")[:60])
    except Exception as exc:
        print("bili error:", type(exc).__name__, exc)
    finally:
        await client.close()


asyncio.run(check_bili())
