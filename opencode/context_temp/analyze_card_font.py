import base64
import io
import json
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode")
cfg = json.loads((ROOT / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))
src = cfg["provider_sources"][0]
key = src["key"][0]
base = src["api_base"].rstrip("/")

candidates = [
    ROOT / "data" / "plugin_data" / "bilikards" / "deck_card_cache" / "155_c_modle_1917.webp",
    ROOT / "data" / "plugin_data" / "bilikards" / "deck_card_thumbs" / "aa_barrage.jpg",
    ROOT / "data" / "plugin_data" / "bilikards" / "deck_card_cache" / "101_infantry_regiment.webp",
]
images = [p for p in candidates if p.exists()]
print("IMAGES", [p.name for p in images])

prompt = (
    "你是字体分析专家。这些图片是 KARDS 卡牌正面。请分析卡面上使用的字体风格，"
    "只输出一个 JSON 对象，不要解释，不要 markdown。字段：\n"
    '{"title_font": "卡名标题字体风格描述（英文）", '
    '"body_font": "描述文字字体风格描述（英文）", '
    '"number_font": "费用/攻防数字字体风格描述（英文）", '
    '"guess_fonts": ["最接近的 Windows 系统字体文件名，按相似度排序，最多 5 个"], '
    '"characteristics": ["关键字形特征，短词"]}\n'
    "重点判断：是否无衬线、是否粗体、是否窄体/压缩体、字重、字怀、笔画末端形状、数字形态。"
)

content = [{"type": "input_text", "text": prompt}]
for p in images:
    im = Image.open(p).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=90)
    data_url = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    content.append({"type": "input_image", "image_url": data_url})

body = {
    "model": "Sage-S2.1-Flash",
    "store": False,
    "max_output_tokens": 1200,
    "input": [{"role": "user", "content": content}],
}
req = urllib.request.Request(
    base + "/responses",
    data=json.dumps(body).encode("utf-8"),
    headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=180) as resp:
    result = json.loads(resp.read().decode("utf-8"))
texts = []
for item in result.get("output", []):
    if item.get("type") == "message":
        for part in item.get("content", []):
            if part.get("type") == "output_text":
                texts.append(part.get("text", ""))
text = "".join(texts).strip()
print("MODEL_TEXT", text)
(OUT / "font_analysis.txt").write_text(text, encoding="utf-8")
