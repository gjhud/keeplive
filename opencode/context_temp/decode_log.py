raw = open(r"C:\Users\Administrator\Documents\默认项目\astrbot.log", "rb").read()
for line in raw.splitlines():
    if b"watch" in line.lower() and b"event_bus" in line:
        for enc in ("utf-8", "gbk"):
            try:
                s = line.decode(enc, "replace")
            except Exception:
                continue
            print("ENC", enc, ascii(s))
            # try mojibake repair
            for src in ("gbk", "cp1252", "latin-1"):
                try:
                    fixed = s.encode(src, "ignore").decode("utf-8", "replace")
                    print("  via", src, ascii(fixed))
                except Exception:
                    pass
