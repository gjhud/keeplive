import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
from card_crop import refine_box  # noqa: E402

random.seed(7)
W, H = 1000, 1200
img = Image.new("RGB", (W, H), (18, 34, 28))
draw = ImageDraw.Draw(img)
true_box = (80, 60, 796, 1062)  # ratio 0.715
# Distinct outer border plus noisy interior.
draw.rectangle(true_box, fill=(205, 178, 95), outline=(245, 225, 150), width=8)
for _ in range(200):
    x = random.randint(true_box[0] + 12, true_box[2] - 12)
    y = random.randint(true_box[1] + 12, true_box[3] - 12)
    r = random.randint(20, 120)
    g = random.randint(20, 120)
    b = random.randint(20, 120)
    draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(r, g, b))

rough_boxes = [
    (50, 100, 850, 1000),
    (20, 30, 950, 1100),
    (120, 40, 820, 1080),
]
for rough in rough_boxes:
    refined = refine_box(img, rough)
    tx0, ty0, tx1, ty1 = true_box
    rx0, ry0, rx1, ry1 = refined
    iw = min(tx1, rx1) - max(tx0, rx0)
    ih = min(ty1, ry1) - max(ty0, ry0)
    area = max(1, (tx1 - tx0) * (ty1 - ty0))
    iou = max(0, iw) * max(0, ih) / area
    ratio = (rx1 - rx0) / max(1, ry1 - ry0)
    print("rough", rough, "->", refined, "IoU=%.3f ratio=%.3f" % (iou, ratio))
    assert iou > 0.85, "refinement too far from true box"
    assert 0.66 < ratio < 0.78, "ratio correction failed"
print("OK")
