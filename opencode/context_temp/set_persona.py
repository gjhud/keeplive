import base64
import hashlib
import hmac
import json
import sqlite3
import time
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
DATA = ROOT / "data"
DB = DATA / "data_v4.db"
PERSONA_FILE = ROOT / "bot_persona.txt"
BASE = "http://127.0.0.1:6185"

cfg = json.loads((DATA / "cmd_config.json").read_text(encoding="utf-8-sig"))
dash = cfg.get("dashboard", {})


def b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def sign(secret, username):
    header = b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = b64(json.dumps({"username": username, "exp": int(time.time()) + 3600}, separators=(",", ":")).encode())
    sig = b64(hmac.new(secret.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


TOKEN = sign(str(dash.get("jwt_secret") or ""), str(dash.get("username") or "astrbot"))
HEADERS = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}


def request(path, payload=None, method="GET"):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, headers=HEADERS, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8", "replace"))


def backup():
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    desktop = Path.home() / "Desktop"
    dest_dir = desktop / "备份" if desktop.exists() else ROOT / "备份"
    dest_dir.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(str(DB))
    cur = con.cursor()
    cur.execute("SELECT system_prompt FROM personas WHERE persona_id='default'")
    row = cur.fetchone()
    old = row[0] if row else ""
    con.close()

    text_path = dest_dir / f"persona_default_{stamp}.txt"
    text_path.write_text("=== 旧人格 default / system_prompt ===\n" + old + "\n", encoding="utf-8")

    db_path = dest_dir / f"data_v4_{stamp}.db"
    src = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    dst = sqlite3.connect(str(db_path))
    src.backup(dst)
    dst.close()
    src.close()

    print("BACKUP_TEXT", text_path)
    print("BACKUP_DB", db_path)
    print("OLD_LEN", len(old))


backup()
new_prompt = PERSONA_FILE.read_text(encoding="utf-8").strip()
print("NEW_LEN", len(new_prompt))

status, result = request(
    "/api/persona/update",
    {"persona_id": "default", "system_prompt": new_prompt},
    "POST",
)
print("UPDATE", status, json.dumps(result, ensure_ascii=False)[:300])

status, result = request("/api/persona/list")
items = result.get("data") or []
match = next((p for p in items if p.get("persona_id") == "default"), None)
stored = (match or {}).get("system_prompt", "")
print("VERIFY_STATUS", status)
print("VERIFY_EXACT", stored.strip() == new_prompt)
print("VERIFY_LEN", len(stored))
print("VERIFY_HEAD", stored[:60].replace("\n", " "))
print("HAS_KARDS", "bilikards" in stored)
print("HAS_PATH", "data\\plugins\\bilikards" in stored)
print("HAS_OLD", "长期任务助理" in stored)
print("REMOVED_25CHAR", "少于25字" not in stored)
print("REMOVED_SARCASM", "阴阳怪气" not in stored)
print("KEPT_LIVELY", "句尾不带句号" in stored and "简明松快" in stored)
print("KEPT_TOOL_RULE", "调用插件bilikards的工具" in stored)
