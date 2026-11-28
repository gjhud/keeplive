import sqlite3
from pathlib import Path

db = Path(r"C:\Users\Administrator\Documents\默认项目\data\data_v4.db")
con = sqlite3.connect(str(db))
cur = con.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
tables = [r[0] for r in cur.fetchall()]
print("TABLES", tables)
for t in tables:
    if "persona" in t.lower():
        cur.execute(f"PRAGMA table_info({t})")
        cols = [(c[1], c[2]) for c in cur.fetchall()]
        print("SCHEMA", t, cols)
        cur.execute(f"SELECT * FROM {t}")
        rows = cur.fetchall()
        print("ROWS", len(rows))
        for row in rows:
            print("ROW", [str(v)[:400] for v in row])
con.close()
