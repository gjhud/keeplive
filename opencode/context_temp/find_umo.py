import sqlite3
from pathlib import Path

db = Path(r"C:\Users\Administrator\Documents\默认项目\data\data_v4.db")
con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
con.text_factory = str
cur = con.cursor()
out = []
for row in cur.execute("SELECT updated_at, user_id FROM conversations ORDER BY updated_at DESC LIMIT 12"):
    out.append(str(row))
out.append("--- history cols ---")
out.append(str([r[1] for r in cur.execute("PRAGMA table_info(platform_message_history)")]))
for row in cur.execute("SELECT * FROM platform_message_history ORDER BY rowid DESC LIMIT 3"):
    out.append(str(row)[:400])
Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\umo_out.txt").write_text("\n".join(out), encoding="utf-8")
con.close()
