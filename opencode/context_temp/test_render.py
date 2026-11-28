import asyncio
import sys
import time
from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(ROOT / "data" / "plugins"))

from bilikards import deck_code, deck_image

SAMPLE = "%%21|at;4g5h;;112b"
keys = list(deck_code.CARDS.keys())
FULL = "%%21|" + "".join(keys[:39]) + ";;;"
print("sample keys:", keys[:5], "count:", len(keys))


async def render(label, code):
    deck = deck_code.decode_deck_code(code)
    started = time.monotonic()
    cards_path, info_path = await deck_image.render_deck_images(deck)
    elapsed = time.monotonic() - started
    with Image.open(cards_path) as im:
        cards_size = im.size
    with Image.open(info_path) as im:
        info_size = im.size
    print(
        label,
        "cards:", cards_path.name,
        cards_path.stat().st_size,
        cards_size,
        "info:", info_path.name,
        info_path.stat().st_size,
        info_size,
        "elapsed:", round(elapsed, 2),
        "s",
        "deck total:", deck.total,
        "unique:", len(deck.cards),
        flush=True,
    )


async def main():
    await render("SAMPLE", SAMPLE)
    await render("FULL39", FULL)


asyncio.run(main())
