from pathlib import Path

p = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\README.md")
text = p.read_text(encoding="utf-8")
anchor = "   指令/反制卡名再上移 10 px（最终出图像素口径）；效果描述字号按文字量自适应，\n"
if anchor not in text:
    print("ANCHOR_NOT_FOUND")
    print(repr(text[text.index("指令/反制卡名"):text.index("指令/反制卡名") + 160]))
else:
    addition = (
        "   描述绘制使用默认基线，中文标点 `，。：、！？` 留在行底，不再被 `anchor=\"lt\"` 顶到字上方\n"
        "   而看起来像单引号。\n"
    )
    text = text.replace(anchor, anchor + addition, 1)
    p.write_text(text, encoding="utf-8")
    print("PATCHED", p)
