import sqlite3
from pathlib import Path

db = Path(r"C:\Users\Administrator\Documents\默认项目\data\data_v4.db")
con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
con.text_factory = str
cur = con.cursor()
rows = list(
    cur.execute(
        "SELECT created_at, user_id, sender_id, substr(content,1,200) FROM platform_message_history "
        "ORDER BY rowid DESC LIMIT 30"
    )
)
out = [str(r) for r in rows]
Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\push_check_out.txt").write_text(
    "\n".join(out), encoding="utf-8"
)
con.close()
