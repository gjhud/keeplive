import asyncio
import sys
import types
from pathlib import Path

PLUGIN = Path(r"C:\Users\Administrator\Documents\默认项目\data\plugins\watchmode\main.py")
RENDER_CALLS = []


def stub(name, **attrs):
    mod = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(mod, key, value)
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
    on_decorating_result = staticmethod(deco)
    on_platform_loaded = staticmethod(deco)


class Plain:
    def __init__(self, text=""):
        self.text = text


class MessageChain:
    def __init__(self, chain=None):
        self.chain = chain or []


class MessageEventResult:
    def __init__(self, chain=None):
        self.chain = chain or []


class Image:
    def __init__(self, path=""):
        self.path = path

    @staticmethod
    def fromFileSystem(path):
        return Image(str(path))


class FakeStar:
    def __init__(self, context, config=None):
        self.context = context
        self.config = config or {}
        self.logger = types.SimpleNamespace(
            info=lambda *a, **k: None,
            debug=lambda *a, **k: None,
            warning=lambda *a, **k: None,
        )


def fake_render(text, output, **kwargs):
    RENDER_CALLS.append((text, kwargs))
    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(b"png")
    return out


stub("astrbot")
stub("astrbot.api", llm_tool=deco, logger=object())
stub(
    "astrbot.api.event",
    AstrMessageEvent=object,
    MessageChain=MessageChain,
    MessageEventResult=MessageEventResult,
    filter=FakeFilter,
)
stub("astrbot.api.message_components", Image=Image, Plain=Plain)
stub("astrbot.api.star", Star=FakeStar, register=deco)
stub("astrbot.core.star")
stub("astrbot.core.star.filter")
stub("astrbot.core.star.filter.command", GreedyStr=lambda s="": s)

source = PLUGIN.read_text(encoding="utf-8").replace(
    "from .render import render_text_image  # 暂时保留，但不会被使用",
    "render_text_image = fake_render",
)
compile(source, str(PLUGIN), "exec")
ns = {
    "__file__": str(PLUGIN),
    "__name__": "watchmode_test",
    "fake_render": fake_render,
}
exec(source, ns)
B = ns["WatchModePlugin"]

assert not hasattr(B, "_bypass_prefixes"), "放行逻辑应已移除"
assert not hasattr(B, "_is_bridge_text"), "放行逻辑应已移除"
print("[OK] 放行逻辑已移除，所有文本都会被 watchmode 拦截")

context = types.SimpleNamespace(
    platform_manager=types.SimpleNamespace(platform_insts=[]),
)
plugin = B(context, {"allow_grow": True})
assert plugin._is_question_text("【需答复】 需要你确认输出目录") is True
assert plugin._is_question_text("【OpenCode】正文") is False
assert plugin._is_question_text("  【需答复】带空格") is True
print("[OK] 问题前缀识别")

calls = []


async def original(session, chain):
    calls.append((session, chain))


async def test_wrapped():
    # 桥接回复必须进入缓冲，而不是被放行成纯文本
    bridge = "【OpenCode】" + "长文本" * 500
    await plugin._wrapped_send("session-1", [Plain(text=bridge)], original)
    assert plugin._pending.get("session-1") == [bridge], plugin._pending
    assert not calls, "桥接回复不应绕过 watchmode"
    print("[OK] 桥接回复被拦截并进入渲染缓冲")

    # 冲刷后渲染成图片，且 allow_grow=True（不截断）
    RENDER_CALLS.clear()
    await plugin._flush_key("session-1")
    assert len(calls) == 1, calls
    chain = calls[-1][1]
    assert len(chain.chain) == 1 and isinstance(chain.chain[0], Image)
    assert RENDER_CALLS[-1][1].get("allow_grow") is True
    assert "session-1" not in plugin._pending
    print("[OK] 桥接回复渲染成图片且不截断")

    # 问题消息：立即合并为单独图片，allow_grow=True
    RENDER_CALLS.clear()
    question = "【需答复】 需要你确认输出目录" + "\n" + "字段" * 300
    await plugin._wrapped_send("session-q", [Plain(text=question)], original)
    assert len(calls) == 2, calls
    chain = calls[-1][1]
    assert len(chain.chain) == 1 and isinstance(chain.chain[0], Image)
    assert RENDER_CALLS[-1][1].get("allow_grow") is True
    assert "session-q" not in plugin._pending
    print("[OK] 问题消息合并为不截断图片")

    # 普通文本仍走同一拦截渲染流程
    await plugin._wrapped_send("session-2", [Plain(text="普通文本")], original)
    assert plugin._pending.get("session-2") == ["普通文本"]
    print("[OK] 普通文本仍走手表模式")


asyncio.run(test_wrapped())

# on_decorating_result 路径：问题也渲染为图片
RENDER_CALLS.clear()
converted = plugin._to_image_chain([Plain(text="【需答复】字段一"), Plain(text="字段二")])
assert isinstance(converted, list) and len(converted) == 1, converted
assert isinstance(converted[0], Image), converted
assert RENDER_CALLS[-1][1].get("allow_grow") is True
print("[OK] _to_image_chain 问题消息合并为图片")

print("ALL TESTS PASSED")
