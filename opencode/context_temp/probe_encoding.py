from pathlib import Path

samples = [
    "鍙戠幇涓や釜鍏抽敭闂",
    "鎴戝厛缁欑粨璁猴細鎴戜細鍏堝畾浣嶅苟璇绘噦鐜版湁鐨",
    "OpenCode 浠藉姟澶辫触",
]
out = []
for s in samples:
    out.append("IN : " + s)
    for enc in ("gbk", "cp936", "gb18030"):
        try:
            out.append(f"{enc} -> utf8: " + s.encode(enc).decode("utf-8"))
        except Exception as e:
            out.append(f"{enc} -> utf8: FAIL {type(e).__name__}")
    out.append("")
Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\probe_enc_out.txt").write_text("\n".join(out), encoding="utf-8")
