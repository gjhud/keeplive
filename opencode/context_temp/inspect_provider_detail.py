import json
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
cfg = json.loads((ROOT / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))


def scrub(value, depth=0):
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            low = str(k).lower()
            if any(s in low for s in ("key", "token", "secret", "password", "auth")):
                out[k] = "<set>" if v else "<empty>"
            elif depth < 3:
                out[k] = scrub(v, depth + 1)
            else:
                out[k] = type(v).__name__
        return out
    if isinstance(value, list):
        return [scrub(v, depth + 1) for v in value[:4]]
    if isinstance(value, str) and len(value) > 80:
        return value[:40] + "..." + value[-10:]
    return value


print("PROVIDERS", json.dumps(scrub(cfg.get("provider")), ensure_ascii=False, indent=2)[:2500])
print("SOURCES", json.dumps(scrub(cfg.get("provider_sources")), ensure_ascii=False, indent=2)[:2500])
