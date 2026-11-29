"""Offline verification for opencode_bridge mid-task interjection."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, r"C:\Users\Administrator\Documents\默认项目\data\plugins")

from astrbot.api.star import Context  # noqa: E402

from opencode_bridge import main as bridge  # noqa: E402

OUT = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\verify_interject.txt")
lines = []


def check(name, condition, extra=""):
    lines.append(("PASS " if condition else "FAIL ") + name + (" :: " + extra if extra else ""))


check("parse double quote", bridge._parse_interject('--"甲"') == "甲")
check("parse single quote", bridge._parse_interject("--'乙'") == "乙")
check("parse chinese quote", bridge._parse_interject('--「丙」') == "丙")
check("parse bare", bridge._parse_interject("--丁") == "丁")
check("parse padded", bridge._parse_interject('  --  "戊"  ') == "戊")
check("plain text ignored", bridge._parse_interject("普通任务") is None)
check("hash command ignored", bridge._parse_interject('#oc --"己"') is None)
check("bare dashes ignored", bridge._parse_interject("--") is None)

plugin = bridge.OpenCodeBridge.__new__(bridge.OpenCodeBridge)
plugin.config = {"timeout_seconds": 30, "reply_prefix": "【OpenCode】"}
plugin.state = {"session_id": "ses_test", "last_result": ""}
plugin._generation = 1
plugin._tasks = set()
plugin._active_job = None
plugin._active_stage = ""
plugin._interrupt_requested = False
plugin._oc_calls = []
plugin._delivered = []


async def fake_oc_request(method, path, payload=None, timeout=60):
    plugin._oc_calls.append((method, path, payload))


async def fake_latest_assistant_id(sid):
    return "msg_baseline"


async def fake_ensure_session():
    return "ses_test"


def fake_save_state():
    pass


async def fake_deliver(job, sid, baseline_id):
    plugin._delivered.append((job, sid, baseline_id))


async def fake_safe_push(*args, **kwargs):
    return True


plugin._oc_request = fake_oc_request
plugin._latest_assistant_id = fake_latest_assistant_id
plugin._ensure_session = fake_ensure_session
plugin._save_state = fake_save_state
plugin._deliver = fake_deliver
plugin._safe_push = fake_safe_push


class FakeEvent:
    unified_msg_origin = "umo-test"

    def get_sender_id(self):
        return "9409958429924D11CEF91CC938C59FE5"

    def get_message_str(self):
        return '--"插话内容"'

    def plain_result(self, text):
        return ("plain", text)


async def run():
    event = FakeEvent()

    result = await plugin._interject(event, "插话一")
    check("steer delivery used", plugin._oc_calls[-1][2].get("delivery") == "steer")
    check("steer path correct", plugin._oc_calls[-1][1] == "/api/session/ses_test/prompt")
    check("interject marker", "【插话】" in plugin._oc_calls[-1][2]["text"])
    check("full prompt when idle", "沟通红线" in plugin._oc_calls[-1][2]["text"])
    check("ack returned", "已插话" in result, result)
    await asyncio.sleep(0)
    check("idle interject starts deliver", len(plugin._delivered) == 1, str(len(plugin._delivered)))
    check("idle deliver baseline", plugin._delivered[0][2] == "msg_baseline")

    plugin._delivered.clear()
    plugin._oc_calls.clear()
    plugin._active_job = bridge.Job(
        umo="umo-test", text="原任务", timeout=30, epoch=1
    )
    result = await plugin._interject(event, "插话二")
    check("active interject steer", plugin._oc_calls[-1][2].get("delivery") == "steer")
    check("active skips full prompt", "沟通红线" not in plugin._oc_calls[-1][2]["text"])
    await asyncio.sleep(0)
    check("active interject no duplicate deliver", not plugin._delivered)

    plugin._delivered.clear()
    plugin._oc_calls.clear()
    plugin._active_job = None
    gen = plugin.oc(event, bridge.GreedyStr('--"改一下配色"'))
    out = [item async for item in gen]
    check("oc command routes interjection", "已插话" in str(out[0][1]), str(out))
    check("oc interjection uses steer", plugin._oc_calls[-1][2].get("delivery") == "steer")

    plugin._delivered.clear()
    plugin._oc_calls.clear()
    gen = plugin.on_interject(event)
    out = [item async for item in gen]
    check("bare handler fires", "已插话" in str(out[0][1]), str(out))
    check("bare handler uses steer", plugin._oc_calls[-1][2].get("delivery") == "steer")

    plugin._delivered.clear()
    plugin._oc_calls.clear()
    gen = plugin.tool_oc_interject(event, "工具插话")
    out = [item async for item in gen]
    check("llm tool fires", "已插话" in str(out[0][1]), str(out))
    check("llm tool uses steer", plugin._oc_calls[-1][2].get("delivery") == "steer")


asyncio.run(run())
OUT.write_text("\n".join(lines), encoding="utf-8")
print(
    "WROTE",
    OUT,
    "PASS",
    sum(1 for line in lines if line.startswith("PASS")),
    "FAIL",
    sum(1 for line in lines if line.startswith("FAIL")),
)
