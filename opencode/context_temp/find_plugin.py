import json

data = json.load(open(r"C:\Users\Administrator\Documents\默认项目\data\plugins.json", encoding="utf-8"))
for key in data:
    if "watch_reply" in key or "watch" in key.lower() and "reply" in key.lower():
        print(key)
        print(json.dumps(data[key], ensure_ascii=False, indent=2)[:3000])
