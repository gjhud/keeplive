import asyncio
import base64
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
PLUGINS = ROOT / "data" / "plugins"
sys.path.insert(0, str(PLUGINS))

from bilikards import web_api

OUT = []


def log(line=""):
    OUT.append(str(line))


# --- 用例 1：直接调用 handler，命中已知缩略图 ---
log("=== 用例 1：card_image_data 命中 aa_barrage ===")
web_api.request = SimpleNamespace(query={"card_id": "aa_barrage"})
resp = asyncio.run(web_api.card_image_data())
log(f"响应类型: {type(resp).__name__}")
# json_response 在 AstrBot 里返回 aiohttp 风格响应；用 .text / .body 兼容取文本
text = ""
for attr in ("text", "body"):
    val = getattr(resp, attr, None)
    if isinstance(val, str):
        text = val
        break
    if isinstance(val, bytes):
        text = val.decode("utf-8", "replace")
        break
if not text:
    # 可能是 dict 或自定义对象，尝试 __dict__
    d = getattr(resp, "__dict__", {})
    log(f"响应 __dict__ 键: {list(d.keys())}")
    text = json.dumps(d, ensure_ascii=False, default=str)
log(f"响应片段: {text[:300]}")
try:
    payload = json.loads(text)
except Exception:
    # 若 text 是含 JSON 的包裹串，提取大括号
    start, end = text.find("{"), text.rfind("}")
    payload = json.loads(text[start : end + 1]) if start >= 0 and end > start else {}
img = payload.get("image") or ""
log(f"card_id={payload.get('card_id')}")
log(f"image 是 data URL: {img.startswith('data:image/jpeg;base64,')}")
log(f"base64 可解码: {bool(base64.b64decode(img.split(',', 1)[1])) if ',' in img else False}")

# --- 用例 2：_vet 回退与不存在卡 ---
log("")
log("=== 用例 2：不存在的卡只返回空 image（不报错）===")
web_api.request = SimpleNamespace(query={"card_id": "not_a_real_card_xyz"})
resp = asyncio.run(web_api.card_image_data())
if getattr(resp, "status", None):
    log(f"status={resp.status}")
text = ""
for attr in ("text", "body"):
    val = getattr(resp, attr, None)
    if isinstance(val, str):
        text = val
        break
    if isinstance(val, bytes):
        text = val.decode("utf-8", "replace")
        break
log(f"响应片段: {text[:200]}")

# --- 用例 3：非法 card_id ---
log("")
log("=== 用例 3：非法 card_id 返回 400 ===")
web_api.request = SimpleNamespace(query={"card_id": "../etc/passwd"})
resp = asyncio.run(web_api.card_image_data())
log(f"status={getattr(resp, 'status', '无 status 属性')}")

# --- 用例 4：ROUTES 含新端点 ---
log("")
log("=== 用例 4：ROUTES 注册确认 ===")
routes = [r[0] for r in web_api.ROUTES]
log(f"manual/card-image 在 ROUTES: {'manual/card-image' in routes}")
log(f"ROUTES 总数: {len(routes)}")

out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_webdbl_direct.txt")
out.write_text("\n".join(OUT), encoding="utf-8")
print("written", out, "lines", len(OUT))
