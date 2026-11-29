import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
PATH = ROOT / "card_template.py"
spec = importlib.util.spec_from_file_location("ct_scan", PATH)
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_tune5_scan.txt")
lines = []
size = 26
factor = ct.LATIN_BODY_FACTOR
card_w = ct.CARD_BOX[2] - ct.CARD_BOX[0]

variants = [("MEDIUM", None)]
for name in ["Franklin Gothic Book Regular.ttf", "Franklin Gothic Condensed.ttf"]:
    variants.append((name, ct.FONT_DIR / name))

for label, font_path in variants:
    if font_path is None:
        font_fn = ct._font
    else:
        orig = ct._font

        def font_fn(size_, cjk=False, bold=False, _path=font_path):
            if not cjk and not bold:
                key = (str(_path), size_)
                if key not in ct._FONT_CACHE:
                    ct._FONT_CACHE[key] = ImageFont.truetype(str(_path), size_)
                return ct._FONT_CACHE[key]
            return orig(size_, cjk=cjk, bold=bold)

    lines.append("=== %s ===" % label)
    for margin in range(10, 25):
        width = card_w - 2 * margin / ct.OUT_PER_TEMPLATE_X
        items = []
        for ch in text:
            cjk = ord(ch) > 0x2E80
            glyph = size if cjk else int(round(size * factor))
            items.append((ch, font_fn(glyph, cjk=cjk, bold=False)))
        wrapped, cur, w = [], [], 0.0
        for ch, font in items:
            cw = draw.textlength(ch, font=font)
            if cur and w + cw > width:
                wrapped.append(cur)
                cur, w = [], 0.0
            cur.append((ch, font))
            w += cw
        if cur:
            wrapped.append(cur)
        joined = ["".join(ch for ch, _ in line) for line in wrapped]
        ok = joined[0].endswith("动") and len(joined) > 2 and "2个" in joined[2]
        if 10 <= margin <= 22:
            lines.append("margin=%2d width=%.2f L1=%s | L2=%s | L3=%s %s" % (
                margin, width, joined[0], joined[1] if len(joined) > 1 else "",
                joined[2] if len(joined) > 2 else "", "<== OK" if ok else ""))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
