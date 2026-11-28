import datetime
import json
import urllib.request

import jwt

BASE = "http://127.0.0.1:6185"
UMO = "default_1905724871:FriendMessage:9409958429924D11CEF91CC938C59FE5"
CONFIG = r"C:\Users\Administrator\Documents\默认项目\data\cmd_config.json"

TEXT = (
    "日志检查与修复已完成：\n"
    "1. 移除了重复加载的 bilikards_backup 插件，避免同一条图片消息被处理两次、重复调用视觉模型。\n"
    "2. 卡图识别模型改为 openai-responses/Sage-S2.1-Flash，并排除在当前网关下报 400 的 Agents-A1。\n"
    "3. 设置默认聊天模型，消除启动时的模型未指定警告。\n"
    "4. 确认 Windows 中文字体 SimHei 可正常加载，卡组图中文不会变成方块。\n"
    "5. B站动态接口目前返回 HTTP 412（IP 风控，换新 buvid 仍被拦截）；已补充日志，失败原因会写入 astrbot.log。\n"
    "已重启验证：WebUI 正常，插件仅加载一次，QQ 适配器在线。"
)

cfg = json.load(open(CONFIG, encoding="utf-8-sig"))["dashboard"]
token = jwt.encode(
    {
        "username": cfg["username"],
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1),
    },
    cfg["jwt_secret"],
    algorithm="HS256",
)

data = json.dumps({"umo": UMO, "message": [{"type": "plain", "text": TEXT}]}).encode("utf-8")
req = urllib.request.Request(
    BASE + "/api/v1/im/messages",
    data=data,
    headers={"Content-Type": "application/json", "Authorization": "Bearer " + token},
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=20) as resp:
        print("status:", resp.status)
        print("body:", resp.read().decode("utf-8")[:500])
except Exception as exc:
    print("error:", type(exc).__name__, exc)
