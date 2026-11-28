import json
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
cfg = json.loads((ROOT / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))
print("TOP_KEYS", sorted(cfg.keys()))
for key in ("llm", "providers", "provider", "dashboards", "dashboard"):
    val = cfg.get(key)
    if isinstance(val, dict):
        print("==", key, "KEYS", sorted(val.keys())[:40])
    elif isinstance(val, list):
        print("==", key, "LIST_LEN", len(val))
