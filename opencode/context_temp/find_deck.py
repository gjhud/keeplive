import sqlite3

path = r"C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards\manual_decks.sqlite3"
con = sqlite3.connect(path)
tables = [row[0] for row in con.execute("select name from sqlite_master where type='table'")]
print("TABLES", tables)
for table in tables:
    cols = [row[1] for row in con.execute(f"pragma table_info({table})")]
    rows = con.execute(f"select * from {table} limit 5").fetchall()
    print("TABLE", table, cols)
    for row in rows:
        print(" ", [str(v)[:120] for v in row])
