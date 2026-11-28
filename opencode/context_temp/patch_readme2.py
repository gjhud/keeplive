from pathlib import Path

p = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\README.md")
lines = p.read_text(encoding="utf-8").splitlines()
target = None
for i, line in enumerate(lines):
    if "短文本最大" in line and "长文本最小" in line:
        target = i
        break
if target is None:
    print("TARGET_NOT_FOUND")
else:
    lines.insert(target + 1, "   描述绘制使用默认基线，中文标点 `，。：、！？` 留在行底，不再被 `anchor=\"lt\"` 顶到字上方")
    lines.insert(target + 2, "   而看起来像单引号。")
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("PATCHED_LINE", target + 1)
