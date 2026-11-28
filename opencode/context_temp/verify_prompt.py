import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(ROOT / "data" / "plugins"))
from opencode_bridge import main

p = main.BiliKards if hasattr(main, "BiliKards") else None
# 直接按类静态方法验证，避免实例化依赖
plugin = object.__new__(next(v for v in vars(main).values() if isinstance(v, type) and hasattr(v, "_full_prompt")))
plugin.config = {"question_forward": True}
full = plugin._full_prompt("测试任务")
print("has_policy", "输出图片配色约定" in full)
print("has_white", "白底黑字" in full)
print("has_red", "红底白字" in full)
print("has_prefix", "按文本前缀自动识别配色" in full)
print("help_has_rule", "输出图片配色：进度/完成汇报白底黑字" in main.HELP)
print("---")
print(full)
