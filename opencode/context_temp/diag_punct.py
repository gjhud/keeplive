import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct
import bilikards.main as mod

text = "部署：每有 1 个友方动员单位，获得一次 +2 攻击力。（测试）「闪击」、闪击！"
spec, err = mod._diy_parse_fields("描述=" + text)
print("PARSE_ERR", repr(err))
print("PARSE_SPEC", {k: repr(v) for k, v in spec.items()})

from fontTools.ttLib import TTFont
font = TTFont(str(ct.CJK_FONT))
cmap = font.getBestCmap()
for ch in "，。：、！？（）「」“”‘’\"'":
    cp = ord(ch)
    glyph = cmap.get(cp)
    print("CHAR", repr(ch), "U+%04X" % cp, "GLYPH", glyph, "SAME_AS_APOSTROPHE", glyph == cmap.get(0x27))
