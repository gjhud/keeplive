from pathlib import Path

p = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards\diy_cards.json")
p.write_text("[]", encoding="utf-8")
print("CLEANED", p, "BYTES", p.stat().st_size)
