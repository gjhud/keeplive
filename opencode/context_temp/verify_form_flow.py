import base64
import json
import pathlib
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:28894"
PW = str(
    json.loads(
        (pathlib.Path.home() / ".config" / "opencode" / "service.json").read_text(encoding="utf-8")
    ).get("password")
    or ""
)
TOK = base64.b64encode(("opencode:" + PW).encode()).decode()
OUT = []
SID = ""


def call(method, path, payload=None, expect=()):
    body = None
    headers = {"Authorization": "Basic " + TOK, "Content-Type": "application/json"}
    if payload is not None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(BASE + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8", "replace")
            status = resp.status
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        status = exc.code
    if status not in (200, 201, 204) and expect and status not in expect:
        OUT.append(f"FAIL {method} {path} -> {status} {raw[:300]}")
    else:
        OUT.append(f"OK {method} {path} -> {status} {raw[:600]}")
    return status, raw


# 1. 隔离测试会话
status, raw = call(
    "POST",
    "/api/session",
    {
        "title": "bridge-form-flow-test",
        "location": {"directory": r"C:\Users\Administrator\Documents\默认项目"},
    },
)
SID = str((json.loads(raw).get("data") or {}).get("id") or "") if status == 200 else ""
OUT.append("测试会话：" + SID)

if SID:
    # 2. 创建表单，字段覆盖 string / multiselect / boolean / integer
    payload = {
        "title": "需要你确认输出目录",
        "fields": [
            {
                "key": "path",
                "type": "string",
                "title": "输出目录",
                "description": "写绝对路径",
            },
            {
                "key": "mode",
                "type": "multiselect",
                "title": "模式",
                "options": [
                    {"value": "a", "label": "A"},
                    {"value": "b", "label": "B"},
                ],
            },
            {"key": "count", "type": "integer", "title": "数量", "default": 2},
            {"key": "ok", "type": "boolean", "title": "确认"},
        ],
    }
    status, raw = call("POST", f"/api/session/{SID}/form", payload)
    form_id = str((json.loads(raw).get("data") or {}).get("id") or "") if status == 200 else ""
    OUT.append("表单 ID：" + form_id)

    # 3. 列表与详情（桥接实际调用的是列表接口）
    call("GET", f"/api/session/{SID}/form")
    if form_id:
        call("GET", f"/api/session/{SID}/form/{form_id}")

        # 4. 提交答复并复核状态
        call(
            "POST",
            f"/api/session/{SID}/form/{form_id}/reply",
            {"answer": {"path": "C:\\tmp", "mode": ["a"], "count": 3, "ok": True}},
        )
        call("GET", f"/api/session/{SID}/form/{form_id}")

    # 5. 清理
    call("DELETE", f"/api/session/{SID}")

pathlib.Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_form_flow.txt").write_text(
    "\n".join(OUT), encoding="utf-8"
)
print("lines", len(OUT))
