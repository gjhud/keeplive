import asyncio
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
DATA = ROOT / "data" / "plugin_data" / "bilikards"
sys.path.insert(0, str(ROOT / "data" / "plugins"))

cards = json.loads((DATA / "deck_cards.json").read_text(encoding="utf-8"))["cards"]
card_id = cards[list(cards.keys())[0]][0]
print("testing card_id:", card_id)

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)
urls = [
    f"https://www.kards.com/images/card/v53/zh-Hans/{card_id}.avif",
    f"https://wsrv.nl/?url=www.kards.com%2Fimages%2Fcard%2Fv53%2Fzh-Hans%2F{card_id}.avif&output=webp&w=400",
    f"https://images.weserv.nl/?url=www.kards.com%2Fimages%2Fcard%2Fv53%2Fzh-Hans%2F{card_id}.avif&output=webp&w=400",
    f"https://api.kards.com/cards/{card_id}/image",
]

for url in urls:
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": UA, "Referer": "https://www.kards.com/"}
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            blob = resp.read()
            print(
                "OK",
                resp.status,
                resp.headers.get("Content-Type"),
                len(blob),
                blob[:8].hex(),
                url[:90],
            )
    except urllib.error.HTTPError as exc:
        print("HTTP", exc.code, exc.reason, url[:90])
    except Exception as exc:
        print("FAIL", type(exc).__name__, str(exc)[:160], url[:90])

from bilikards import deck_code, deck_image

card = deck_code.DeckCard(
    import_id="01",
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


async def run_plugin():
    import aiohttp

    semaphore = asyncio.Semaphore(1)
    async with aiohttp.ClientSession() as session:
        image = await deck_image._download_card_image(session, semaphore, card)
    print("plugin result:", image.size if image is not None else None)


asyncio.run(run_plugin())
cache = DATA / "deck_card_cache" / f"{card_id.lower()}.webp"
print("cache exists:", cache.exists(), "size:", cache.stat().st_size if cache.exists() else 0)
