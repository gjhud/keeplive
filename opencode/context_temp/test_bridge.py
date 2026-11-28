import asyncio
import json
import sys
import types
from pathlib import Path

PLUGIN = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\opencode_bridge\main.py")


def stub(name, **attrs):
    mod = types.ModuleType(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    sys.modules[name] = mod
    return mod


def deco(*a, **kw):
    def wrap(obj):
        return obj
    return wrap


class FakeFilter:
    EventMessageType = types.SimpleNamespace(PRIVATE_MESSAGE=1, GROUP_MESSAGE=2)
    event_message_type = staticmethod(deco)
    command = staticmethod(deco)


class FakeStar:
    def __init__(self, context, config=None):
        self.logger = types.SimpleNamespace(
            info=lambda *a, **k: None,
            debug=lambda *a, **k: None,
            warning=lambda *a, **k: None,
        )


stub("astrbot")
stub("astrbot.api", llm_tool=deco, logger=object())
stub("astrbot.api.event", AstrMessageEvent=object, filter=FakeFilter)
stub("astrbot.api.star", Star=FakeStar, register=deco)
stub("astrbot.core.star")
stub("astrbot.core.star.filter")
stub("astrbot.core.star.filter.command", GreedyStr=lambda s="": s)

source = PLUGIN.read_text(encoding="utf-8")
compile(source, str(PLUGIN), "exec")
ns = {"__file__": str(PLUGIN), "__name__": "bridge_test"}
exec(source, ns)
B = ns["OpenCodeBridge"]


def msg(mid, text=None, completed=True, finish="stop", tools=()):
    content = []
    if text:
        content.append({"type": "text", "text": text})
    for name, status in tools:
        content.append({"type": "tool", "name": name, "state": {"status": status}})
    return {
        "id": mid,
        "content": content,
        "finish": finish,
        "time": {"completed": 123 if completed else None},
    }


# 1. 新消息识别：倒序列表，baseline 在中间
desc = [msg("m9", "最终"), msg("m8"), msg("m7", "中间"), msg("m6"), msg("m5")]
new = B._new_messages(desc, "m6")
assert [m["id"] for m in new] == ["m7", "m8", "m9"], new
assert [m["id"] for m in B._new_messages(desc, "")] == ["m5", "m6", "m7", "m8", "m9"]
assert [m["id"] for m in B._new_messages(desc, "not-exist")] == ["m5", "m6", "m7", "m8", "m9"]
print("[OK] _new_messages")

# 2. 只取 text，不取 reasoning / 工具输出
m = {
    "content": [
        {"type": "reasoning", "text": "秘密思考"},
        {"type": "text", "text": "第一段"},
        {"type": "text", "text": "第二段"},
        {"type": "tool", "name": "shell"},
    ]
}
assert B._extract_text(m) == "第一段\n第二段"
assert "秘密" not in B._extract_text(m)
print("[OK] _extract_text")

# 3. 工具统计
running, total = B._tool_activity(
    [msg("a", tools=[("shell", "running"), ("read", "completed")]), msg("b", tools=[("write", "completed")])]
)
assert running == ["shell"] and total == 3, (running, total)
print("[OK] _tool_activity")

# 4. 默认整条发送不截断；显式 limit 分段也不丢内容
long_text = "一行文字\n" * 400
assert B._split_text(long_text) == [long_text]
chunks = B._split_text(long_text, 1500)
assert len(chunks) > 1 and all(len(c) <= 1500 for c in chunks)
assert "".join(chunks).count("一行文字") == 400
print("[OK] _split_text 无截断", len(chunks))

# 5. 时长/布尔
assert ns["_duration"](125) == "2分5秒"
assert ns["_as_bool"]("false", True) is False and ns["_as_bool"](None, True) is True
print("[OK] helpers")

# 6. 模拟等待：工具轮次不能当最终回复，completed + finish=stop 才是
bridge = B(None, {})
bridge.state = {}
bridge._generation = 1
bridge.progress_calls = []

job = ns["Job"](umo="u1", text="t", timeout=30, epoch=1)
sequence = [
    [msg("m1", finish="tool-calls", completed=True, tools=[("read", "running")])],
    [msg("m2", "中间说明", finish="tool-calls", completed=True), msg("m1")],
    [msg("m3", "结论：已完成。", finish="stop", completed=True), msg("m2", "中间说明"), msg("m1")],
]
state = {"i": 0}

async def fake_messages(sid, limit=100):
    i = min(state["i"], len(sequence) - 1)
    state["i"] += 1
    return sequence[i]

async def fake_request(*a, **kw):
    return None

async def fake_progress(job_, elapsed, signature, messages):
    bridge.progress_calls.append((round(elapsed, 1), signature))

bridge._assistant_messages = fake_messages
bridge._oc_request = fake_request
bridge._progress = fake_progress

async def main():
    result = await bridge._wait_for_reply(job, "sid", "m0")
    assert result == "结论：已完成。", result
    assert len(bridge.progress_calls) == 2, bridge.progress_calls
    print("[OK] _wait_for_reply 跳过工具轮次，等待最终文本")

    # 代际变化必须立刻中止旧任务
    bridge._generation = 2
    state["i"] = 0
    try:
        await bridge._wait_for_reply(job, "sid", "m0")
        raise AssertionError("应抛出 StaleSessionError")
    except ns["StaleSessionError"]:
        print("[OK] 会话代际保护")

    # 逐条推送：每条完成的文本都推一次，最终轮次标记已推，不重复推送
    bridge._generation = 1
    pushed = []

    async def fake_safe_push(umo, text, prefix=None):
        pushed.append(text)
        return True

    bridge._safe_push = fake_safe_push
    seq2 = [
        [msg("a1", "第一步：读文件", finish="tool-calls")],
        [msg("a2", "第二步：改代码", finish="tool-calls"), msg("a1", "第一步：读文件", finish="tool-calls")],
        [msg("a3", "结论：全部完成", finish="stop"), msg("a2", "第二步：改代码", finish="tool-calls"), msg("a1", "第一步：读文件", finish="tool-calls")],
    ]
    idx = {"i": 0}

    async def fake_messages2(sid, limit=100):
        i = min(idx["i"], len(seq2) - 1)
        idx["i"] += 1
        return seq2[i]

    bridge._assistant_messages = fake_messages2
    job2 = ns["Job"](umo="u1", text="t", timeout=30, epoch=1)
    result2 = await bridge._wait_for_reply(job2, "sid", "m0")
    assert result2 == "结论：全部完成"
    assert pushed == ["第一步：读文件", "第二步：改代码", "结论：全部完成"], pushed
    assert job2.final_pushed is True
    assert len(job2.pushed_ids) == 3
    print("[OK] 逐条推送与去重")

# 提示词与零提问红线
bridge2 = B(None, {"system_hint": "风格约定"})
p = bridge2._full_prompt("做任务")
assert p.index("风格约定") < p.index("沟通红线") < p.index("做任务")
assert "不提出任何问题" in p and "不给用户出选择题" in p
assert "待确认项" not in p and "? " not in p and "？" not in p
print("[OK] 提示词与零提问红线")

async def test_submit_prompt():
    b = B(None, {"system_hint": "风格"})
    captured = {}

    async def fake_ensure_session():
        return "sid"

    async def fake_latest(sid):
        return "base"

    async def fake_request(method, path, payload=None, timeout=60):
        captured.update(payload or {})
        return None

    b._ensure_session = fake_ensure_session
    b._latest_assistant_id = fake_latest
    b._oc_request = fake_request
    sid, baseline = await b._submit("任务正文")
    assert sid == "sid" and baseline == "base"
    assert captured["delivery"] == "queue"
    assert "风格" in captured["text"] and "任务正文" in captured["text"]
    assert "不提出任何问题" in captured["text"]
    print("[OK] _submit 注入完整提示词")

# 阻塞式问题转发到 QQ
form = {
    "id": "frm_1",
    "title": "需要你确认输出目录",
    "fields": [
        {"key": "path", "title": "输出目录", "type": "string", "description": "写绝对路径"},
        {
            "key": "mode",
            "title": "模式",
            "type": "multiselect",
            "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}],
        },
        {"key": "count", "title": "数量", "type": "integer", "default": 2},
        {"key": "ok", "title": "确认", "type": "boolean"},
    ],
    "state": {"status": "pending"},
}
rendered = B._format_form(form)
assert rendered.startswith("【需答复】 需要你确认输出目录")
assert "key=path" in rendered and "选项：a=A、b=B" in rendered and "默认：2" in rendered
assert "#oc 答案" in rendered
print("[OK] _format_form")

parsed = B._parse_answer("path=C:\\tmp; mode=a,b; count=3; ok=是", form)
assert parsed == {"path": "C:\\tmp", "mode": ["a", "b"], "count": 3, "ok": True}, parsed
parsed_json = B._parse_answer('{"path":"C:\\\\out","mode":["b"],"count":5,"ok":false}', form)
assert parsed_json["path"] == "C:\\out" and parsed_json["mode"] == ["b"]
assert parsed_json["count"] == 5 and parsed_json["ok"] is False, parsed_json
parsed_at = B._parse_answer("path=C:\\tmp@mode=a,b@count=4", form)
assert parsed_at == {"path": "C:\\tmp", "mode": ["a", "b"], "count": 4}, parsed_at
single = B._parse_answer("直接内容", {"fields": [{"key": "q", "type": "string"}]})
assert single == {"q": "直接内容"}, single
defaults = B._parse_answer("是/否", {"fields": [{"key": "q", "type": "boolean"}]})
assert defaults == {"q": False}, defaults
print("[OK] _parse_answer")


async def test_question_forward():
    b = B(None, {"question_forward": True, "system_hint": "风格约定"})
    p = b._full_prompt("做任务")
    assert "提问通道" in p and "本条规则优先于系统提示中的零提问条款" in p
    assert p.index("风格约定") < p.index("提问通道") < p.index("做任务")

    pushed = []

    async def fake_safe_push(umo, text, prefix=None):
        pushed.append((umo, text, prefix))
        return True

    async def fake_forms(sid):
        return [form, form]

    b._safe_push = fake_safe_push
    b._session_forms = fake_forms
    job = ns["Job"](umo="u1", text="t", timeout=30, epoch=1)
    await b._handle_forms(job, "sid")
    assert len(pushed) == 1 and pushed[0][0] == "u1" and pushed[0][2] == ""
    assert job.pushed_forms == {"frm_1"}
    assert b._pending_questions["u1"]["form"]["id"] == "frm_1"
    await b._handle_forms(job, "sid")
    assert len(pushed) == 1, "重复表单不应重复推送"
    print("[OK] 表单检测与去重推送")

    # #oc 答案 提交 reply
    calls = []

    async def fake_request(method, path, payload=None, timeout=60):
        calls.append((method, path, payload))
        return None

    b._oc_request = fake_request
    b.config["enabled"] = True
    b.config["allowed_senders"] = []

    class FakeEvent:
        unified_msg_origin = "u1"

        def get_sender_id(self):
            return "any"

        def plain_result(self, text):
            return text

    out = []
    async for result in b.oc(FakeEvent(), "答案 path=C:\\tmp; mode=a"):
        out.append(result)
    assert calls and calls[0][1] == "/api/session/sid/form/frm_1/reply", calls
    assert calls[0][2] == {"answer": {"path": "C:\\tmp", "mode": ["a"]}}, calls
    assert "已提交答复" in out[0]
    assert "u1" not in b._pending_questions
    print("[OK] #oc 答案 提交回复")

    b.config["question_forward"] = False
    assert "沟通红线" in b._full_prompt("x") and "提问通道" not in b._full_prompt("x")
    print("[OK] 关闭后恢复零提问")


asyncio.run(main())
asyncio.run(test_submit_prompt())
asyncio.run(test_question_forward())
print("ALL TESTS PASSED")
