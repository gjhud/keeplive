# -*- coding: utf-8 -*-
"""重建对抗检索用的高清插画缓存。

只做两件事：
1. 用本地原图集（桌面/独立 KD原图集 Mk.II）替换缓存卡里低清有损的插画区，
   只保留能匹配上原图的卡。
2. 同一幅插画的副本卡（老兵/新兵、惩戒家族十几张、天气家族三个季风雨）
   按插画内容指纹去重，只留一张。

输出目录由环境变量 KARDS_ART_CACHE 指定，缺省 data/temp/_cache_art。
不动插件真缓存 deck_card_cache。
"""
import os
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
sys.path.insert(0,
    'C:\\Users\\Administrator\\AppData\\Roaming\\uv\\tools\\astrbot\\Lib\\site-packages')
os.chdir(BASE)

from PIL import Image  # noqa: E402

import card_adversarial_search as cas  # noqa: E402
import card_art_source as art_source  # noqa: E402


def main() -> None:
    out_dir = os.environ.get("KARDS_ART_CACHE", "").strip() or os.path.join(
        "C:\\Users\\Administrator\\Documents\\默认项目",
        "data", "temp", "_cache_art",
    )
    cache_dir = os.path.join(
        "C:\\Users\\Administrator\\Documents\\默认项目",
        "data", "plugin_data", "bilikards", "deck_card_cache",
    )
    os.makedirs(out_dir, exist_ok=True)

    idx = art_source.ArtIndex()
    names = cas._load_card_names()
    print("原图集: %s  (%d 张)" % (idx.root, len(idx)))
    print("卡名映射: %d 条" % len(names))
    print()

    kept = 0
    skipped_no_art = 0
    skipped_dup = 0
    failed = 0
    seen_finger = {}
    rows = []
    t0 = time.time()

    files = sorted(f for f in os.listdir(cache_dir)
                   if f.lower().endswith((".webp", ".png", ".jpg", ".jpeg"))
                   and not f.startswith("_"))

    for f in files:
        cid = os.path.splitext(f)[0]
        name = names.get(cid.lower(), "")
        src = idx.get(name) if name else None
        if src is None:
            skipped_no_art += 1
            continue
        base_path = os.path.join(cache_dir, f)
        try:
            with Image.open(base_path) as raw:
                raw.load()
                base = raw.convert("RGB")
        except Exception:
            failed += 1
            continue
        if base.size != (400, 562):
            base = base.resize((400, 562), Image.LANCZOS)
        art_card = cas._apply_local_art(base, src)
        if art_card is None:
            failed += 1
            continue
        fp = cas._art_fingerprint(art_card)
        if not fp:
            failed += 1
            continue
        first = seen_finger.get(fp)
        if first is not None:
            skipped_dup += 1
            rows.append((cid, "DUP -> " + first, name))
            continue
        seen_finger[fp] = cid
        art_card.save(os.path.join(out_dir, cid + ".webp"), "WEBP",
                       quality=95, method=6)
        kept += 1
        rows.append((cid, "OK", name))

    print("保留 %d 张" % kept)
    print("无原图跳过 %d" % skipped_no_art)
    print("同插画去重 %d" % skipped_dup)
    print("失败 %d" % failed)
    print("耗时 %.1fs" % (time.time() - t0))
    print("输出: %s" % out_dir)

    with open(os.path.join(os.path.dirname(out_dir), "_art_cache_report.txt"),
              "w", encoding="utf-8") as fp:
        fp.write("kept=%d dup=%d noart=%d failed=%d sec=%.1f\n"
                 % (kept, skipped_dup, skipped_no_art, failed,
                    time.time() - t0))
        for cid, tag, nm in rows:
            fp.write("%s\t%s\t%s\n" % (cid, tag, nm))


if __name__ == "__main__":
    main()