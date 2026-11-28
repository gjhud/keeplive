import sqlite3

DB = r"C:\Users\Administrator\Documents\默认项目\data\data_v4.db"
conn = sqlite3.connect(DB)
print("tables:", [r[0] for r in conn.execute("select name from sqlite_master where type='table' order by name")])
for name in [r[0] for r in conn.execute("select name from sqlite_master where type='table' order by name")]:
    cols = [r[1] for r in conn.execute(f"pragma table_info({name})")]
    print(name, cols)
