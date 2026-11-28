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

prompt = (
    "你是一个卡牌检测助手。图片中有一张或多张 KARDS 卡牌。\n"
    "请检测图片中所有完整的 KARDS 卡牌正面，返回它们的边界框坐标。\n"
    "只输出一个 JSON 数组，不要包含其他文字或解释。\n"
    "格式：[[x1, y1, x2, y2], ...]，其中：\n"
    "  - (x1, y1) 是卡牌左上角的坐标\n"
    "  - (x2, y2) 是卡牌右下角的坐标\n"
    "  - 坐标是相对于图片宽度和高度的比例值（0.0-1.0之间）\n"
    "重要：请只检测卡牌本身，不要包含卡牌周围的背景。\n"
    "参考示例：下图是一张标准的 KARDS 卡牌，其坐标范围大约是从左侧 15% 到 85%，从顶部 10% 到 90%。\n"
    "示例输出：[[0.15, 0.10, 0.85, 0.90]]"
)

files = list(
    sorted(
        [
            p
            for p in Path(r"C:\Users\Administrator\Documents\默认项目\data\temp").glob(
                "media_image_*.jpg"
            )
            if p.stat().st_size > 30000
        ],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )[:6]
)

for path in files:
    with Image.open(path) as im:
        im = im.convert("RGB")
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=92, optimize=True)
    data_url = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    body = json.dumps(
        {
            "model": "Sage-S2.1-Flash",
            "store": False,
            "max_output_tokens": 1024,
            "input": [
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": prompt},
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
        print(path.name, im.size, "=>", "".join(texts)[:500].replace("\n", " "))
    except Exception as exc:
        print(path.name, im.size, "=> ERROR", exc)
