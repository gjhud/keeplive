from pathlib import Path

import numpy as np
from PIL import Image

d = Path(r"C:\Users\Administrator\Documents\默认项目\data\temp")
files = sorted(
    [p for p in d.glob("*.*") if p.suffix.lower() in {".jpg", ".png", ".jpeg", ".webp"}],
    key=lambda p: p.stat().st_mtime,
    reverse=True,
)[:15]
for p in files:
    try:
        im = Image.open(p).convert("RGB")
        arr = np.asarray(im)
        flat = arr.reshape(-1, 3)
        non_white = float((flat.min(axis=1) < 240).mean())
        print(
            p.name,
            im.size,
            p.stat().st_size,
            "nonwhite=" + format(non_white, ".4f"),
            "colors=" + str(len(np.unique(flat, axis=0))),
        )
    except Exception as exc:
        print(p.name, "ERROR", repr(exc))
