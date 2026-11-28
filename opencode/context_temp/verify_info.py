import sys
from pathlib import Path

ROOT = r"C:\Users\Administrator\Documents\默认项目"
sys.path.insert(0, ROOT)

from data.plugins.bilikards import deck_code, deck_image

cards = []
for i in range(6):
    cards.append(
        deck_code.DeckCard(
            import_id=f"{i:02d}",
            card_id=f"test_{i}",
            name_zh=f"测试卡牌{i}",
            name_en=f"Test Card {i}",
            faction="France" if i < 3 else "Britain",
            card_type="unit",
            rarity="Standard",
            kredits=i + 1,
            operation_cost=1,
            attack=2,
            defense=2,
            count=3,
        )
    )

deck = deck_code.DecodedDeck(
    raw="verify-deck-code",
    main_faction="France",
    ally_faction="Britain",
    cards=cards,
    total=sum(c.count for c in cards),
    warnings=[],
)

out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\info_no_decklist.jpg")
deck_image._render_info(deck, out)
from PIL import Image

with Image.open(out) as im:
    print("INFO_SIZE", im.size, "BYTES", out.stat().st_size)
