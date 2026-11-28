import asyncio
import base64
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
PLUGINS = ROOT / "data" / "plugins"
sys.path.insert(0, str(PLUGINS))

from bilikards import data_paths, manual_deck, web_api

OUT = []


def log(line=""):
    OUT.append(str(line))


def call(card_id):
    web_api.request = SimpleNamespace(query={"card_id": card_id})
    resp = asyncio.run(web_api.card_image_data())
    for attr in ("text", "body"):
        val = getattr(resp, attr, None)
        if isinstance(val, str):
            return json.loads(val)
        if isinstance(val, bytes):
            return json.loads(val.decode("utf-8", "replace"))
    return json.loads(json.dumps(getattr(resp, "__dict__", {}), default=str))


log("=== 用例 1：deck_card_thumbs 命中 aa_barrage ===")
p = call("aa_barrage")
img = p.get("image") or ""
log(f"card_id={p.get('card_id')}；data URL={img[:40]}；可解码={bool(base64.b64decode(img.split(',', 1)[1])) if ',' in img else False}")

log("")
log("=== 用例 2：deck_card_cache 命中（取一个 webp）===")
cache = sorted(data_paths.CARD_CACHE_DIR.glob("*.webp"))
log(f"deck_card_cache webp 数量={len(cache)}；thumbs 数量={len(sorted(data_paths.THUMB_DIR.glob('*.jpg')))}")
if cache:
    cid = cache[0].stem
    p = call(cid)
    img = p.get("image") or ""
    log(f"card_id={cid}；data URL 前缀={img[:32]}；可解码={bool(base64.b64decode(img.split(',', 1)[1])) if ',' in img else False}")
else:
    log("无 webp，跳过")

log("")
log("=== 用例 3：catalog 首卡 v1_flying_bomb ===")
cid = manual_deck.card_catalog()[0]["card_id"]
p = call(cid)
img = p.get("image") or ""
log(f"card_id={cid}；有图={bool(img)}；MIME={img.split(';', 1)[0] if img else '无'}")

log("")
log("=== 用例 4：不存在的卡返回空 image ===")
p = call("not_a_real_card_xyz")
log(f"image='{p.get('image')}'；card_id={p.get('card_id')}")

log("")
log("=== 用例 5：非法 card_id 返回 error 响应 ===")
web_api.request = SimpleNamespace(query={"card_id": "../etc/passwd"})
resp = asyncio.run(web_api.card_image_data())
log(f"响应类型={type(resp).__name__}；片段={str(getattr(resp, 'text', getattr(resp, 'body', resp)))[:120]}")

log("")
log("=== 用例 6：路由注册 ===")
routes = [r[0] for r in web_api.ROUTES]
log(f"manual/card-image 在 ROUTES: {'manual/card-image' in routes}；总数={len(routes)}")

out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_webdbl_final.txt")
out.write_text("\n".join(OUT), encoding="utf-8")
print("written", out, "lines", len(OUT))
