import difflib
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
OLD = ROOT / "plugin_backups" / "watchmode_20261127_1107"
NEW = ROOT / "data" / "plugins" / "watchmode"
OUT = []

for name in ("main.py", "render.py", "_conf_schema.json"):
    old = (OLD / name).read_text(encoding="utf-8").splitlines()
    new = (NEW / name).read_text(encoding="utf-8").splitlines()
    diff = list(
        difflib.unified_diff(
            old,
            new,
            fromfile=f"备份/{name}",
            tofile=f"当前/{name}",
            lineterm="",
            n=2,
        )
    )
    OUT.append(f"===== {name}：差异 {len(diff)} 行 =====")
    OUT.extend(diff if diff else ["（无差异）"])
    OUT.append("")

OUT.append("===== 当前配置 data/config/watchmode_config.json =====")
OUT.append((ROOT / "data" / "config" / "watchmode_config.json").read_text(encoding="utf-8-sig"))

path = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\watchmode_diff.txt")
path.write_text("\n".join(OUT), encoding="utf-8")
print("lines", len(OUT))
