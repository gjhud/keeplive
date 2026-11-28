import json
import shutil
from pathlib import Path

PL = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards")
FONT_DIR = PL / "fonts"
FONT_DIR.mkdir(parents=True, exist_ok=True)

pairs = [
    (Path(r"C:\Windows\Fonts\simhei.ttf"), FONT_DIR / "kards_card_font.ttf"),
    (Path(r"C:\Windows\Fonts\bahnschrift.ttf"), FONT_DIR / "kards_card_number.ttf"),
]
for src, dst in pairs:
    shutil.copy2(src, dst)
    print("BUNDLED", dst.name, dst.stat().st_size)

profile_path = FONT_DIR / "font_profile.json"
profile = json.loads(profile_path.read_text(encoding="utf-8"))
profile["bundled_number_font"] = "kards_card_number.ttf"
profile["number_font_source"] = "bahnschrift.ttf"
profile_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
print("PROFILE_UPDATED", profile_path)
