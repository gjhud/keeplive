raw = open(r"C:\Users\Administrator\Documents\默认项目\astrbot.log", "rb").read()
for line in raw.splitlines():
    try:
        s = line.decode("gbk", "replace")
    except Exception:
        s = line.decode("utf-8", "replace")
    if any(x in s for x in ("08:57:5", "08:57:6", "08:58:0", "08:58:1", "08:58:2", "08:58:3", "08:58:4", "08:58:5")):
        print(ascii(s))
