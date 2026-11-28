import base64
import hashlib
import hmac
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
HTML = ROOT / "data" / "plugins" / "bilikards" / "views" / "manual_deck" / "index.html"
WEBAPI = ROOT / "data" / "plugins" / "bilikards" / "web_api.py"
THUMBS = ROOT / "data" / "plugin_data" / "bilikards" / "deck_card_thumbs"

OUT = []


def log(line=""):
    OUT.append(str(line))


log("=== 静态检查：index.html ===")
html = HTML.read_text(encoding="utf-8")
checks = {
    '预览容器 id="card-preview"': 'id="card-preview"' in html,
    '图片 id="card-preview-img"': 'id="card-preview-img"' in html,
    '关闭按钮 id="btn-close-card-preview"': 'id="btn-close-card-preview"' in html,
    'showCardPreview 函数': "async function showCardPreview(id)" in html,
    '双击绑定': 'row.addEventListener("dblclick"' in html,
    '新端点调用': 'get("manual/card-image"' in html,
    '说明文案': "双击卡牌查看卡图" in html,
}
for name, ok in checks.items():
    log(f"{name}: {ok}")
log(f"静态检查全部通过：{all(checks.values())}")

log("")
log("=== 静态检查：web_api.py ===")
api = WEBAPI.read_text(encoding="utf-8")
log(f"card_image_data 定义：{'async def card_image_data' in api}")
log(f"manual/card-image 路由：{'manual/card-image' in api}")

log("")
log("=== 选一个本地缩略图 ===")
thumbs = sorted(THUMBS.glob("*.jpg"))
log(f"缩略图数量：{len(thumbs)}")
if not thumbs:
    log("无缩略图，跳过 HTTP 验证")
else:
    card_id = thumbs[0].stem
    log(f"使用 card_id={card_id}")

    def b64(raw: bytes) -> str:
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

    cfg = json.loads((ROOT / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))
    dash = cfg.get("dashboard", {})
    header = b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = b64(
        json.dumps(
            {"username": str(dash.get("username") or "astrbot"), "exp": int(time.time()) + 3600},
            separators=(",", ":"),
        ).encode()
    )
    sig = b64(
        hmac.new(
            str(dash.get("jwt_secret") or "").encode("utf-8"),
            f"{header}.{payload}".encode(),
            hashlib.sha256,
        ).digest()
    )
    token = f"{header}.{payload}.{sig}"
    url = f"http://127.0.0.1:6185/api/plugin/bilikards/manual/card-image?card_id={card_id}"
    try:
        req = urllib.request.Request(
            url, headers={"Authorization": f"Bearer {token}"}, method="GET"
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        image = body.get("image") or ""
        log(f"HTTP {resp.status}；card_id={body.get('card_id')}")
        log(f"image 是 data URL：{image.startswith('data:image/jpeg;base64,')}")
        log(f"base64 长度：{len(image)}")
    except urllib.error.HTTPError as exc:
        log(f"HTTP 错误：{exc.code}")
    except Exception as exc:
        log(f"请求失败：{type(exc).__name__}: {exc}")

out = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_webdbl.txt")
out.write_text("\n".join(OUT), encoding="utf-8")
print("written", out, "lines", len(OUT))
