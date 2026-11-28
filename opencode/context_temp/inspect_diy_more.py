import sqlite3
from pathlib import Path

PD = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards")
db = PD / "manual_decks.sqlite3"
con = sqlite3.connect(str(db))
cur = con.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cur.fetchall()]
print("TABLES", tables)
for t in tables:
    cur.execute(f"SELECT * FROM {t} LIMIT 3")
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    print("TABLE", t, "COLS", cols, "SAMPLE", [str(r)[:200] for r in rows])
    cur.execute(f"SELECT COUNT(*) FROM {t}")
    print("COUNT", cur.fetchone()[0])
con.close()

for dname in ("deck_card_cache", "deck_card_thumbs", "deck_images"):
    d = PD / dname
    names = sorted(f.name for f in d.iterdir())[:12] if d.exists() else []
    print("SAMPLE_IMAGES", dname, names)
