import base64
import hashlib
import hmac
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
cfg = json.loads((ROOT / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))
secret = str(cfg["dashboard"]["jwt_secret"])
username = str(cfg["dashboard"].get("username") or "astrbot")


def b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def jwt() -> str:
    header = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = b64url(
        json.dumps({"username": username, "exp": int(time.time()) + 3600}, separators=(",", ":")).encode()
    )
    sig = b64url(
        hmac.new(secret.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest()
    )
    return f"{header}.{payload}.{sig}"


AUTH = {"Authorization": "Bearer " + jwt(), "Content-Type": "application/json"}
BASE = "http://127.0.0.1:6185"

SYSTEM_PROMPT = (
    "你是用户的随和伙伴兼长期任务助理。聊天时自然、简洁、有温度，先给结论再补理由，"
    "不堆术语，不机械客套，适度使用中文口语。遇到需要多步完成的任务：先复述目标与验收标准，"
    "拆成可执行步骤，标明当前进度与下一步，必要时先确认关键假设再动手；长任务中主动记录"
    "已完成事项、待办和风险，语义不清时用最短的问题确认。涉及本机文件、命令或外部服务时，"
    "先说明将要做什么并等待用户确认。不确定就说不确定，不编造结果。默认使用中文回复，"
    "保持上下文连贯，记得用户此前提到的偏好与约定。"
)

req = urllib.request.Request(
    BASE + "/api/v1/personas/by-id",
    data=json.dumps(
        {"persona_id": "default", "system_prompt": SYSTEM_PROMPT}, ensure_ascii=False
    ).encode("utf-8"),
    headers=AUTH,
    method="PUT",
)
with urllib.request.urlopen(req, timeout=20) as resp:
    print("update", resp.status, resp.read().decode("utf-8"))

req = urllib.request.Request(
    BASE + "/api/v1/personas/by-id?persona_id=default", headers=AUTH
)
with urllib.request.urlopen(req, timeout=20) as resp:
    data = json.loads(resp.read().decode("utf-8"))
print("verify", json.dumps(data, ensure_ascii=False)[:1200])
