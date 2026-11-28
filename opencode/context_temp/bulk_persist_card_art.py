import asyncio
import json
import sys
import time
from pathlib import Path

import aiohttp

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
DATA = ROOT / "data" / "plugin_data" / "bilikards"
sys.path.insert(0, str(ROOT / "data" / "plugins"))
from bilikards import deck_code, deck_image

cards = json.loads((DATA / "deck_cards.json").read_text(encoding="utf-8"))["cards"]
cache = DATA / "deck_card_cache"
cache.mkdir(parents=True, exist_ok=True)

missing = []
for import_id, info in cards.items():
    card_id = str(info[0] or "").strip()
    if not card_id:
        continue
    if not (cache / f"{card_id.lower()}.webp").exists():
        missing.append(
            deck_code.DeckCard(
                import_id=str(import_id),
                card_id=card_id,
                name_zh=str(info[1] or ""),
                name_en=str(info[2] or ""),
                faction=str(info[3] or ""),
                card_type=str(info[4] or ""),
                rarity=str(info[5] or ""),
                kredits=info[6],
                operation_cost=info[7],
                attack=info[8],
                defense=info[9],
                count=1,
            )
        )

print("total cards:", len(cards), "cached:", len(list(cache.glob("*.webp"))), "missing:", len(missing), flush=True)


async def main():
    started = time.monotonic()
    semaphore = asyncio.Semaphore(5)
    connector = aiohttp.TCPConnector(family=__import__("socket").AF_INET, ssl=True)
    async with aiohttp.ClientSession(connector=connector) as session:
        results = await asyncio.gather(
            *[deck_image._download_card_image(session, semaphore, card) for card in missing],
            return_exceptions=True,
        )
    ok = sum(1 for r in results if hasattr(r, "size"))
    failed = [c.card_id for c, r in zip(missing, results) if not hasattr(r, "size")]
    print("downloaded:", ok, "elapsed:", round(time.monotonic() - started, 2), flush=True)
    print("failed:", failed[:30], flush=True)


asyncio.run(main())
files = list(cache.glob("*.webp"))
print("final cached:", len(files), "bytes:", sum(p.stat().st_size for p in files), flush=True)
