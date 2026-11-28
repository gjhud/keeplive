import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.main as mod

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\diag_punct_result.txt")
text = "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。（测试）「闪击」、闪击！"
spec, err = mod._diy_parse_fields("描述=" + text)
lines = [
    "TEXT " + repr(text),
    "ERR " + repr(err),
    "VALUE " + repr(spec.get("description")),
    "FIRST5 " + repr(str(spec.get("description"))[:5]),
    "LAST5 " + repr(str(spec.get("description"))[-5:]),
]
OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT)
