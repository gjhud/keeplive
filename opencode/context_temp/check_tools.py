import sys
from pathlib import Path

root = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(root / "data" / "plugins"))

from astrbot.core.provider.register import llm_tools

for name in ("bilikards.main", "watchmode.main", "opencode_bridge.main"):
    __import__(name)

names = sorted(getattr(t, "name", "") for t in llm_tools.func_list)
print("tool_count=", len(names))
print("tools=", ", ".join(names))
