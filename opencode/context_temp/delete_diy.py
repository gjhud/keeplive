import json
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
PD = ROOT / "data" / "plugin_data" / "bilikards"
PL = ROOT / "data" / "plugins" / "bilikards"
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
BACKUP = Path.home() / "Desktop" / "备份" / f"diy_cleanup_{STAMP}"
BACKUP.mkdir(parents=True, exist_ok=True)
report = []


def atomic_write(path, text):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


# 1. 卡表
removed_all = []
for label, path in (("RUNTIME", PD / "deck_cards.json"), ("SEED", PL / "deck_cards.json")):
    shutil.copy2(path, BACKUP / f"{label}_deck_cards.json")
    data = json.loads(path.read_text("utf-8"))
    cards = data.get("cards", {})
    removed = {k: v for k, v in cards.items() if str(k).upper().startswith("DIY")}
    for k in removed:
        cards.pop(k)
    data["meta"]["count"] = len(cards)
    atomic_write(path, json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    for k, v in removed.items():
        report.append(f"{label}\t{k}\t{v[1]}")
    removed_all.append((label, list(removed), [v[0] for v in removed.values()]))
    print(label, "REMOVED", len(removed), "REMAIN", len(cards), "META", data["meta"]["count"])

# 2. 别名
alias_path = PD / "card_aliases.json"
shutil.copy2(alias_path, BACKUP / alias_path.name)
aliases = json.loads(alias_path.read_text("utf-8"))
rm_alias = [k for k in aliases.get("aliases", {}) if str(k).upper().startswith("DIY")]
for k in rm_alias:
    aliases["aliases"].pop(k)
atomic_write(alias_path, json.dumps(aliases, ensure_ascii=False, indent=2) + "\n")
print("ALIASES_REMOVED", rm_alias)
report.append(f"ALIAS\t" + ",".join(rm_alias))

# 3. 待导入
pending_path = PD / "pending_imports.json"
shutil.copy2(pending_path, BACKUP / pending_path.name)
pending = json.loads(pending_path.read_text("utf-8"))
rm_pending = [
    k for k, v in pending.items()
    if str(k).upper().startswith("DIY") or (isinstance(v, list) and str(v[0]).upper().startswith("DIY"))
]
for k in rm_pending:
    pending.pop(k)
atomic_write(pending_path, json.dumps(pending, ensure_ascii=False, indent=2) + "\n")
print("PENDING_REMOVED", rm_pending)
report.append("PENDING\t" + ",".join(rm_pending))

# 4. 对应缩略图（按被删卡的内部 id）
thumb_dir = PD / "deck_card_thumbs"
internal_ids = set()
for _, _, ids in removed_all:
    internal_ids.update(ids)
rm_images = []
for f in thumb_dir.iterdir():
    if any(i and i.lower() == f.stem.lower() for i in internal_ids):
        shutil.copy2(f, BACKUP / ("thumb_" + f.name))
        f.unlink()
        rm_images.append(f.name)
print("THUMBS_REMOVED", rm_images)
report.append("THUMB\t" + ",".join(rm_images))

out = ROOT / "diy_cleanup_report.txt"
out.write_text(
    "DIY 测试卡删除清单\n"
    "================================================================\n"
    "备份目录：" + str(BACKUP) + "\n\n"
    + "\n".join(report) + "\n",
    encoding="utf-8",
)
print("REPORT", out)
