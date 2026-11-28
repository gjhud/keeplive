import json
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.main as mod

cases = [
    "名=闪电部队 阵营=德国 类型=坦克 稀有度=精英 费=3 攻=4 防=2 关键词=闪击,守护",
    "名 ＝ 闪电部队　阵营 ＝ 德国　费 ＝ 3",
    "名＝闪电部队 阵营：德国 类型：坦克 费：3",
    "name: Lightning Forces faction: Germany cost: 3",
    '名=闪电部队 描述="闪击 部署时抽一张牌" 阵营=德国',
    "名=闪电部队 描述=闪击 部署时抽一张牌 阵营=德国",
    '{"name":"测试卡","faction":"USA","cost":2}',
]
lines = []
for case in cases:
    spec, err = mod._diy_parse_fields(case)
    lines.append("CASE " + case)
    lines.append("RESULT " + json.dumps(spec, ensure_ascii=False) + " ERR " + err)
out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\equal_results.txt")
out.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", out, "CASES", len(cases))
