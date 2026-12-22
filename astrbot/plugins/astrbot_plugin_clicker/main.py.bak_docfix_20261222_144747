"""点击插件。/clicker <子命令>，同时暴露为 LLM 工具 clicker。"""

from __future__ import annotations

from astrbot.api import llm_tool, logger
from astrbot.api.event import AstrMessageEvent, MessageChain, filter
from astrbot.api.star import Star, register
from astrbot.core.star.filter.command import GreedyStr

from . import winui

HELP = (
    "点击插件用法：\n"
    "/clicker pos                  当前鼠标位置\n"
    "/clicker size                 屏幕分辨率\n"
    "/clicker move <x> <y>         移动鼠标\n"
    "/clicker click [x y] [left|right|middle]\n"
    "                              点击，不传坐标点当前位置\n"
    "/clicker dbl [x y]            双击\n"
    "/clicker type <文本>          输入文本\n"
    "/clicker key <键>             按键，如 enter / tab / a\n"
    "/clicker hotkey <组合>        组合键，如 ctrl+s\n"
    "/clicker wheel <up|down> [圈数]\n"
    "/clicker windows              列出可见窗口\n"
    "/clicker find <标题片段>      按标题找窗口\n"
    "/clicker front                当前前台窗口\n"
    "/clicker focus <标题片段>      激活窗口并带到前台\n"
    "/clicker proc <进程名>        把某进程的窗口带到前台"
)


@register("astrbot_plugin_clicker", "AstrBot",
         "本机鼠标键盘与窗口控制，供 LLM 调用", "1.0.0")
class ClickerPlugin(Star):
    def __init__(self, context, config=None):
        super().__init__(context, config)
        self.config = config or {}

    # ---------- 解析工具 ----------

    @staticmethod
    def _nums(s):
        out = []
        for t in (s or "").split():
            try:
                out.append(float(t))
            except ValueError:
                pass
        return out

    @staticmethod
    def _ok(flag, detail):
        return "[ok] %s" % detail if flag else "[fail] %s" % detail

    def _reply(self, event, text):
        yield event.plain_result(text)

    # ---------- 命令入口 ----------

    @filter.command("clicker")
    async def clicker_cmd(self, event: AstrMessageEvent, arg: GreedyStr = ""):
        """用法: /clicker <子命令> [参数]"""
        parts = (arg or "").split()
        if not parts or parts[0].lower() in ("help", "帮助"):
            async for r in self._reply(event, HELP):
                yield r
            return

        sub = parts[0].lower()
        rest = parts[1:]

        if sub == "pos":
            p = winui.cursor_pos()
            async for r in self._reply(event, "鼠标位置 %s" % (p or "?")):
                yield r

        elif sub == "size":
            w, h = winui.screen_size()
            async for r in self._reply(event, "分辨率 %d x %d" % (w, h)):
                yield r

        elif sub == "move":
            n = self._nums(" ".join(rest))
            if len(n) < 2:
                async for r in self._reply(event, "需要 x y 两个坐标"):
                    yield r
            else:
                ok, d = winui.move_to(n[0], n[1])
                async for r in self._reply(event, self._ok(ok, "移动到 %s" % d)):
                    yield r

        elif sub == "click":
            n = self._nums(" ".join(rest))
            btn = "left"
            for t in rest:
                if t.lower() in ("left", "right", "middle"):
                    btn = t.lower()
            if len(n) >= 2:
                ok, d = winui.click(n[0], n[1], btn)
            else:
                ok, d = winui.click(None, None, btn)
            async for r in self._reply(event, self._ok(ok, d)):
                yield r

        elif sub == "dbl":
            n = self._nums(" ".join(rest))
            if len(n) < 2:
                async for r in self._reply(event, "需要 x y"):
                    yield r
            else:
                winui.click(n[0], n[1], "left")
                winui.click(n[0], n[1], "left")
                async for r in self._reply(event, "[ok] 双击 (%g, %g)" % (n[0], n[1])):
                    yield r

        elif sub == "type":
            text = " ".join(rest)
            if not text:
                async for r in self._reply(event, "没有要输入的文本"):
                    yield r
            else:
                ok, d = winui.type_text(text)
                async for r in self._reply(event, self._ok(ok, d)):
                    yield r

        elif sub == "key":
            if not rest:
                async for r in self._reply(event, "要按哪个键？"):
                    yield r
            else:
                ok, d = winui.press(rest[0])
                async for r in self._reply(event, self._ok(ok, d)):
                    yield r

        elif sub == "hotkey":
            combo = "+".join(rest)
            ok, d = winui.hotkey(combo)
            async for r in self._reply(event, self._ok(ok, d)):
                yield r

        elif sub == "wheel":
            d = rest[0] if rest else "up"
            amt = int(self._nums(" ".join(rest))[0]) if self._nums(" ".join(rest)) else 3
            ok, x = winui.wheel(d, amt)
            async for r in self._reply(event, self._ok(ok, x)):
                yield r

        elif sub in ("windows", "win"):
            rows = winui.list_windows(30)
            if not rows:
                async for r in self._reply(event, "没有可见窗口"):
                    yield r
            else:
                lines = ["可见窗口 %d 个（最多列 30）：" % len(rows)]
                for i, (hwnd, t) in enumerate(rows, 1):
                    lines.append("  %d. hwnd=%d  %s" % (i, hwnd, t[:40]))
                async for r in self._reply(event, "\n".join(lines)):
                    yield r

        elif sub == "find":
            kw = " ".join(rest)
            if not kw:
                async for r in self._reply(event, "要找哪个标题？"):
                    yield r
            else:
                hits = winui.find_window(title=kw)
                if not hits:
                    async for r in self._reply(event, "没找到标题含 %r 的窗口" % kw):
                        yield r
                else:
                    lines = ["命中 %d 个：" % len(hits)]
                    for hwnd, t in hits[:20]:
                        lines.append("  hwnd=%d  %s" % (hwnd, t[:40]))
                    async for r in self._reply(event, "\n".join(lines)):
                        yield r

        elif sub == "front":
            async for r in self._reply(event, "前台窗口: %s"
                                       % (winui.foreground_title() or "(空)")):
                yield r

        elif sub == "focus":
            kw = " ".join(rest)
            if not kw:
                async for r in self._reply(event, "要激活哪个窗口？"):
                    yield r
            else:
                hits = winui.find_window(title=kw)
                if not hits:
                    async for r in self._reply(event, "没找到 %r" % kw):
                        yield r
                else:
                    ok, d = winui.activate(hits[0][0])
                    async for r in self._reply(event,
                                              self._ok(ok, "已激活 " + hits[0][1][:40])):
                        yield r

        elif sub == "proc":
            if not rest:
                async for r in self._reply(event, "进程名？"):
                    yield r
            else:
                ok, d = winui.bring_process_front(rest[0])
                async for r in self._reply(event, self._ok(ok, d)):
                    yield r

        else:
            async for r in self._reply(event, "未知子命令 %r，用 /clicker help" % sub):
                yield r

    # ---------- LLM 工具 ----------

    @llm_tool(name="clicker")
    async def tool_clicker(self, event: AstrMessageEvent, action: str, arg: str = ""):
        """控制本机鼠标键盘与窗口。

        Args:
            action: pos/size/move/click/dbl/type/key/hotkey/wheel/windows/find/front/focus/proc
            arg: 该子命令的参数，如 click 传 "100 200 left"，focus 传窗口标题
        """
        async for r in self.clicker_cmd(event, arg="%s %s" % (action, arg)):
            yield r