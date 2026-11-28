import json
from pathlib import Path

from fontTools.ttLib import TTFont

FONT_DIR = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\fonts")
profile = json.loads((FONT_DIR / "font_profile.json").read_text(encoding="utf-8"))

for filename, family in profile["generated_names"].items():
    path = FONT_DIR / filename
    font = TTFont(str(path))
    name = font["name"]
    changed = []
    for record in name.names:
        if record.nameID in (1, 4, 6, 16):
            old = record.toUnicode()
            record.string = family.encode(record.getEncoding() or "utf-16-be")
            changed.append((record.nameID, old, family))
        elif record.nameID == 2:
            record.string = "Regular".encode(record.getEncoding() or "utf-16-be")
    # Add typographic family/subfamily if missing
    for name_id, text in ((16, family), (17, "Regular")):
        if not any(r.nameID == name_id for r in name.names):
            name.setName(text, name_id, 3, 1, 0x409)
    font.save(str(path))
    print("RENAMED", filename, "->", family, "records=", len(changed))
