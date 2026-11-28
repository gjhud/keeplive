import asyncio
import json
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
DATA = ROOT / "data" / "plugin_data" / "bilikards"
sys.path.insert(0, str(ROOT / "data" / "plugins"))

cards = json.loads((DATA / "deck_cards.json").read_text(encoding="utf-8"))["cards"]
card_id = list(cards.values())[1][0]
print("testing card_id:", card_id)

from bilikards import deck_code, deck_image

card = deck_code.DeckCard(
    import_id="02",
    card_id=card_id,
    name_zh="",
    name_en="",
    faction="",
    card_type="",
    rarity="",
    kredits=None,
    operation_cost=None,
    attack=None,
    defense=None,
    count=1,
)


async def run():
    import aiohttp

    started = time.monotonic()
    async with aiohttp.ClientSession() as session:
        image = await deck_image._download_card_image(session, asyncio.Semaphore(1), card)
    print("elapsed:", round(time.monotonic() - started, 2), "s")
    print("image:", image.size if image is not None else None)


asyncio.run(run())
cache = DATA / "deck_card_cache" / f"{card_id.lower()}.webp"
print("cache:", cache.exists(), cache.stat().st_size if cache.exists() else 0)
