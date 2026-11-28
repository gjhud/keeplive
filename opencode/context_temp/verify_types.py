import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins")
sys.path.insert(0, str(ROOT))
import bilikards.card_template as ct
import bilikards.main as mod
import bilikards.deck_code as dc

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\types_report.txt")

LABELS = [
    # canonical English
    "infantry", "tank", "artillery", "fighter", "bomber", "order", "countermeasure",
    # canonical Chinese
    "步兵", "坦克", "火炮", "战斗机", "轰炸机", "指令", "反制",
    # chat aliases added for artillery
    "炮兵", "炮", "火箭炮", "自行火炮", "反坦克炮", "榴弹炮",
    # chat aliases for air / order / counter
    "歼击机", "战斗机", "战机", "轰炸", "反制牌", "指令牌",
    # unsupported / fallback probes
    "骑兵", "补给", "炮兵营", "炮兵连", "未知类型", "artilleryman", "tank destroyer",
]

orig = ct._template_path
captured = []


def spy(card_type, cost):
    path = orig(card_type, cost)
    captured.append((card_type, path.name))
    return path


ct._template_path = spy

lines = []
lines.append("=== CARD TYPE RECOGNITION (end-to-end: chat field parse -> template render) ===")
lines.append("")
lines.append("INPUT | PARSED | NORMALIZED | TEMPLATE")
lines.append("-" * 70)

for label in LABELS:
    captured.clear()
    delta, error = mod._diy_parse_fields("类型=" + label)
    parsed = delta.get("card_type", "") if not error else "PARSE_ERR"
    card = {
        "name": "测试", "faction": "Germany", "card_type": parsed,
        "rarity": "Standard", "cost": 2, "attack": 2, "defense": 3,
        "description": "测试",
    }
    try:
        ct.render_template(card, None)
        normalized, template = captured[-1] if captured else ("?", "?")
    except Exception as exc:
        normalized, template = "RENDER_ERR", repr(exc)
    lines.append("%s | %s | %s | %s" % (label, parsed, normalized, template))

lines.append("")
lines.append("=== deck_code.TYPE_CN (canonical keys -> labels) ===")
for key, cn in dc.TYPE_CN.items():
    lines.append("  %-16s -> %s" % (key, cn))

lines.append("")
lines.append("=== main.py _TYPE_VALUE_ALIASES (chat extra aliases) ===")
for alias, key in mod._TYPE_VALUE_ALIASES.items():
    lines.append("  %-10s -> %s" % (alias, key))

lines.append("")
lines.append("=== card_template.py CARD_TYPE_ALIASES (renderer fallback) ===")
for alias, key in ct.CARD_TYPE_ALIASES.items():
    lines.append("  %-10s -> %s" % (alias, key))

lines.append("")
lines.append("=== web editor dropdown values (views/diy_editor/index.html) ===")
html = (ROOT / "bilikards" / "views" / "diy_editor" / "index.html").read_text(encoding="utf-8")
block = html[html.index('<select id="card_type">'):html.index("</select>", html.index('<select id="card_type">'))]
import re
for value, label in re.findall(r'<option value="([^"]+)"[^>]*>([^<]+)</option>', block):
    lines.append("  %-16s -> %s" % (value, label))

OUT.write_text("\n".join(lines), encoding="utf-8")
print("WROTE", OUT, "LINES", len(lines))
