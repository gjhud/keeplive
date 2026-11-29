import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
spec = importlib.util.spec_from_file_location("ct_fl", ROOT / "card_template.py")
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)

text = "召集一个“P-40 战鹰”，使其获得动员。若有友方轰炸机，改为召集2个。"
probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
draw = ImageDraw.Draw(probe)
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_tune5_firstline.txt")
lines = []
card_w = ct.CARD_BOX[2] - ct.CARD_BOX[0]
size = 26
factor = ct.LATIN_BODY_FACTOR
items = ct._text_items(text, size, False, factor)


def wrap_two(first_margin, rest_margin):
    first_w = card_w - 2 * first_margin / ct.OUT_PER_TEMPLATE_X
    rest_w = card_w - 2 * rest_margin / ct.OUT_PER_TEMPLATE_X
    wrapped, cur, w = [], [], 0.0
    limit = first_w
    for ch, font in items:
        cw = draw.textlength(ch, font=font)
        if cur and w + cw > limit:
            wrapped.append(cur)
            cur, w = [], 0.0
            limit = rest_w
        cur.append((ch, font))
        w += cw
    if cur:
        wrapped.append(cur)
    return first_w, rest_w, ["".join(ch for ch, _ in line) for line in wrapped]


for fm in (10, 11, 12, 13, 14, 15, 16):
    for rm in range(14, 22):
        fw, rw, joined = wrap_two(fm, rm)
        if joined[0].endswith("动") and len(joined) > 2 and "2个" in joined[2]:
            widest = max(sum(draw.textlength(ch, font=f) for ch, f in line)
                         for line in wrapped) if False else None
            lines.append("first_margin=%d rest_margin=%d first_w=%.2f rest_w=%.2f L1=%s L2=%s L3=%s" % (
                fm, rm, fw, rw, joined[0], joined[1], joined[2]))
            break

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "hits", len(lines))
