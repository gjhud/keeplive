raw = open(r"C:\Users\Administrator\Documents\默认项目\astrbot.log", "rb").read().splitlines()
for line in raw[-40:]:
    if b"09:11:5" in line or b"09:10:1" in line:
        for enc in ("gbk", "utf-8"):
            s = line.decode(enc, "replace")
            try:
                fixed = s.encode("gbk", "ignore").decode("utf-8", "replace")
            except Exception:
                fixed = s
            print("ENC", enc, ascii(fixed))
