import json
import sqlite3
from pathlib import Path

root = Path(r"C:\Users\Administrator\Documents\默认项目")
cfg = json.loads((root / "data" / "cmd_config.json").read_text("utf-8-sig"))
print("CMD_CONFIG_KEYS", list(cfg.keys()))
for k, v in cfg.items():
    if "persona" in k.lower():
        print("PERSONA_CFG", k, str(v)[:500])

con = sqlite3.connect(str(root / "data" / "data_v4.db"))
cur = con.cursor()
cur.execute("PRAGMA table_info(conversations)")
print("CONV_SCHEMA", [c[1] for c in cur.fetchall()])
cur.execute("SELECT * FROM conversations LIMIT 5")
cols = [d[0] for d in cur.description]
for row in cur.fetchall():
    d = dict(zip(cols, row))
    print("CONV", {k: str(v)[:120] for k, v in d.items() if "persona" in k.lower() or k in ("id", "session_id")})
cur.execute("PRAGMA table_info(preferences)")
print("PREF_SCHEMA", [c[1] for c in cur.fetchall()])
cur.execute("SELECT * FROM preferences")
cols = [d[0] for d in cur.description]
for row in cur.fetchall():
    d = dict(zip(cols, row))
    blob = str(d)
    if "persona" in blob.lower():
        print("PREF", {k: str(v)[:200] for k, v in d.items()})
con.close()
