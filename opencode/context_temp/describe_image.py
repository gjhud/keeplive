import base64
import json
import urllib.request

cfg = json.load(open(r"C:\Users\Administrator\Documents\默认项目\data\cmd_config.json", encoding="utf-8-sig"))
src = cfg["provider_sources"][0]
key = src["key"][0]
base = src["api_base"].rstrip("/")
path = r"C:\Users\Administrator\Documents\默认项目\data\temp\media_image_20261127085339441_fb88.jpg"
data = base64.b64encode(open(path, "rb").read()).decode("ascii")
body = {
    "model": "Sage-S2.1-Flash",
    "messages": [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "请详细描述这张图片的内容，包括所有可见文字。"},
                {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + data}},
            ],
        }
    ],
    "max_tokens": 500,
}
req = urllib.request.Request(
    base + "/chat/completions",
    data=json.dumps(body).encode("utf-8"),
    headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
)
with urllib.request.urlopen(req, timeout=90) as resp:
    result = json.load(resp)
print(json.dumps(result, ensure_ascii=False)[:3000])
