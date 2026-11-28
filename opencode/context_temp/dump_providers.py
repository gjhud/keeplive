import json
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
cfg = json.loads((ROOT / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))
providers = cfg.get("provider") or []
for p in providers:
    if not isinstance(p, dict):
        continue
    print("ID", p.get("id"), "TYPE", p.get("type"), "MODEL", p.get("model"),
          "ENABLED", p.get("enable"), "KEY", bool(p.get("key") or p.get("api_key")))
