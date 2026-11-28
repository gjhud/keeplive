import sqlite3
from pathlib import Path

db = Path(r"C:\Users\Administrator\Documents\默认项目\data\data_v4.db")
out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\persona_original.txt")
con = sqlite3.connect(str(db))
cur = con.cursor()
cur.execute("SELECT persona_id, system_prompt, begin_dialogs, tools, skills FROM personas")
rows = cur.fetchall()
con.close()
with out.open("w", encoding="utf-8") as f:
    for pid, prompt, begin, tools, skills in rows:
        f.write(f"=== persona_id: {pid} ===\n")
        f.write("--- system_prompt ---\n")
        f.write((prompt or "") + "\n")
        f.write(f"--- begin_dialogs: {begin} ---\n")
        f.write(f"--- tools: {tools} ---\n")
        f.write(f"--- skills: {skills} ---\n")
print("WROTE", out, "ROWS", len(rows))
