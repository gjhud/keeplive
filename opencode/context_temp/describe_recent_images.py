import base64
import io
import json
import urllib.request
from pathlib import Path

from PIL import Image

cfg = json.loads(
    Path(r"C:\Users\Administrator\Documents\默认项目\data\cmd_config.json").read_text(
        encoding="utf-8-sig"
    )
)
source = cfg["provider_sources"][0]
api_base = source["api_base"].rstrip("/")
key = source["key"][0]

names = [
    "media_image_20261128130231885_31e0.jpg",
    "media_image_20261128143048239_70ad.jpg",
    "media_image_20261128142510628_282b.jpg",
]
for name in names:
    path = Path(r"C:\Users\Administrator\Documents\默认项目\data\temp") / name
    if not path.exists():
        print(name, "missing")
        continue
    with Image.open(path) as im:
        im = im.convert("RGB")
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=92, optimize=True)
    data_url = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    body = json.dumps(
        {
            "model": "deepseek-v4.1-flash-1017",
            "store": False,
            "max_output_tokens": 2048,
            "input": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": (
                                "请用中文简短描述这张图片的内容。它是不是一张完整的 KARDS 卡牌正面？"
                                "如果不是，卡图在图片的大致位置（用上下左右百分比描述），周围有哪些 UI 或背景？"
                            ),
                        },
                        {"type": "input_image", "image_url": data_url},
                    ],
                }
            ],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        api_base + "/responses",
        data=body,
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read().decode("utf-8"))
        texts = []
        for item in result.get("output", []):
            if item.get("type") == "message":
                for part in item.get("content", []):
                    if part.get("type") == "output_text":
                        texts.append(part.get("text", ""))
        print("===", name, im.size, "===")
        print("".join(texts)[:1200])
    except Exception as exc:
        print("===", name, "ERROR", exc)
