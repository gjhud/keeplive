raw = open(r"C:\Users\Administrator\Documents\默认项目\astrbot.log", "rb").read().splitlines()
targets = [l for l in raw if b"09:11:52.358" in l or b"09:10:12.866" in l]
for line in targets:
    print("RAW", ascii(line[:200]))
    variants = []
    for enc in ("utf-8", "gbk", "cp1252", "latin-1"):
        s = line.decode(enc, "replace")
        variants.append((enc, s))
    for enc, s in list(variants):
        for src in ("gbk", "cp1252", "latin-1", "utf-8"):
            try:
                fixed = s.encode(src, "ignore").decode("utf-8", "replace")
                if "oc" in fixed or "#" in fixed:
                    print("FIX", enc, src, ascii(fixed))
            except Exception:
                pass
