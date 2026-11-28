import json
import urllib.request

BASE = "http://127.0.0.1:8765"


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=10) as r:
        return r.status, r.read()


def post(path, payload):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.status, json.loads(r.read().decode("utf-8"))


status, body = get("/")
print("GET_INDEX", status, "HTML", b"<title>" in body)

spec = {"name": "接口测试", "faction": "USA", "card_type": "order",
        "rarity": "Elite", "cost": 2, "description": "抽 2 张牌"}
status, data = post("/api/render", {"spec": spec})
print("POST_RENDER", status, data.get("ok"), str(data.get("image"))[:30], data.get("size"))

status, data = post("/api/save", {"spec": spec})
print("POST_SAVE", status, data)

status, body = get("/api/list")
print("GET_LIST", status, json.loads(body.decode("utf-8")).get("cards"))
