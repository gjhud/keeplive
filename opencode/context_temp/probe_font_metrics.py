from pathlib import Path

from PIL import ImageFont

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
CJK = ROOT / "fonts" / "kards_card_font.ttf"
FONT_DIR = ROOT / "assets" / "kards_builder" / "Fonts"
LATIN = FONT_DIR / "Franklin Gothic Medium Cond Regular.ttf"
BLACK = FONT_DIR / "Roboto Black.ttf"

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_font_metrics.txt")
lines = []
for size in (24, 30, 40):
    for label, path, chars in [
        ("CJK", CJK, "动召集"),
        ("Franklin", LATIN, "P40- "),
        ("RobotoBlack", BLACK, "P40"),
    ]:
        font = ImageFont.truetype(str(path), size)
        for ch in chars:
            box = font.getbbox(ch)
            lines.append(
                "size=%d font=%s ch=%s bbox=%s ink_h=%d advance=%.2f"
                % (size, label, ch, box, box[3] - box[1], font.getlength(ch))
            )
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
