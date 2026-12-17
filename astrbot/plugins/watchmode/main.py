"""手表模式：把机器人/插件发出的纯文本合并渲染成一张横向 1:5 白底图片（高:长 = 1:5）。

开关指令：``#watch``（切换）、``#watch on`` / ``#watch off`` / ``#watch status``。
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
import uuid
from pathlib import Path
from typing import Any

from astrbot.api import llm_tool, logger
from astrbot.api.event import AstrMessageEvent, MessageChain, MessageEventResult, filter
from astrbot.api.message_components import Image, Plain
from astrbot.api.star import Star, register
from astrbot.core.star.filter.command import GreedyStr

from .render import render_text_image  # 暂时保留，但不会被使用

BASE_DIR = Path(__file__).resolve().parents[2]
HELP = (
    "手表模式：纯文本回复会合并为横向 1:5 白底图片（高:长 = 1:5）。\n"
    "#watch          切换开/关\n"
    "#watch on       开启\n"
    "#watch off      关闭\n"
    "#watch status   查看状态"
)


@register("watchmode", "OpenCode", "手表模式：拦截纯文本回复并合并为横向 1:5 白底图片", "1.0.0")
class WatchModePlugin(Star):
    def __init__(self, context, config=None):
        super().__init__(context, config)
        self.config = config or {}
        self.data_dir = BASE_DIR / "plugin_data" / "watchmode"
        self.image_dir = BASE_DIR / "temp" / "watchmode"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.image_dir.mkdir(parents=True, exist_ok=True)
        self.state_file = self.data_dir / "state.json"
        self.state = self._load_state()
        self._on = bool(
            self.state.get("enabled", self.config.get("enabled_by_default", False))
        )

        self._pending: dict[str, list[str]] = {}
        self._pending_sessions: dict[str, Any] = {}
        self._pending_orig: dict[str, Any] = {}
        self._pending_tasks: dict[str, asyncio.Task] = {}

        self._patch_platforms()
        self._patch_event_sends()

    # ---------- state ----------

    def _load_state(self) -> dict:
        try:
            data = json.loads(self.state_file.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save_state(self) -> None:
        try:
            self.state_file.write_text(
                json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except Exception as exc:
            self.logger.warning("保存手表模式状态失败: %s", exc)

    def _is_on(self) -> bool:
        return self._on

    def _session_key(self, event: AstrMessageEvent) -> str:
        """会话标识：优先 unified_msg_origin，取不到则退平台+会话id。"""
        try:
            umo = str(getattr(event, "unified_msg_origin", "") or "")
            if umo:
                return umo
        except Exception:
            pass
        try:
            plat = str(event.get_platform_name() or "")
            sid = str(event.get_session_id() or "")
            if plat and sid:
                return f"{plat}:{sid}"
        except Exception:
            pass
        return ""

    def _sessions_enabled(self) -> set:
        data = self.state.get("enabled_sessions")
        return {str(x) for x in data} if isinstance(data, list) else set()

    def _set_session_enabled(self, key: str, value: bool) -> None:
        sessions = self._sessions_enabled()
        if value:
            sessions.add(key)
        else:
            sessions.discard(key)
        self.state["enabled_sessions"] = sorted(sessions)
        self._save_state()

    def _is_session_on(self, event: AstrMessageEvent) -> bool:
        """拦截只对发过 #watch on 的会话生效：全局开关 + 会话开关双闸。"""
        if not self._on:
            return False
        key = self._session_key(event)
        if not key:
            return False
        return key in self._sessions_enabled()

    def _is_send_on(self, session) -> bool:
        """直接发送路径（platform send_by_session）：按会话 key 查会话开关。"""
        if not self._on:
            return False
        key = str(session)
        return key in self._sessions_enabled()

    def _question_prefixes(self) -> tuple:
        values = self.config.get("question_prefixes")
        if not isinstance(values, list) or not values:
            values = ["【需答复】"]
        return tuple(str(value) for value in values if value)

    def _is_question_text(self, text: str) -> bool:
        """阻塞式问题合并成一张不截断图片，方便集中查看并一次答复。"""
        raw = (text or "").lstrip()
        return bool(raw) and raw.startswith(self._question_prefixes())

    def _set_on(self, value: bool) -> None:
        self._on = bool(value)
        self.state["enabled"] = self._on
        self.state["updated_at"] = int(time.time())
        self._save_state()

    def _allowed(self, event: AstrMessageEvent) -> bool:
        allowed = self.config.get("allowed_senders") or []
        if not isinstance(allowed, list):
            return True
        allowed = {str(item) for item in allowed}
        if not allowed:
            return True
        try:
            return str(event.get_sender_id() or "") in allowed
        except Exception:
            return False

    # ---------- rendering ----------

    def _cfg(self, key: str, default):
        value = self.config.get(key, default)
        return default if value is None else value

    @staticmethod
    def _components(chain) -> list:
        """AstrBot 的 chain_result() 给的是 list，不是 MessageChain。"""
        if isinstance(chain, list):
            return chain
        return list(getattr(chain, "chain", None) or [])

    def _render(self, text: str) -> Path:
        filename = f"watch_{int(time.time() * 1000)}_{uuid.uuid4().hex[:8]}.png"
        path = self.image_dir / filename
        render_text_image(
            text,
            path,
            size=int(self._cfg("image_size", 1080)),
            font_size=int(self._cfg("font_size", 36)),
            min_font_size=int(self._cfg("min_font_size", 16)),
            margin=int(self._cfg("margin", 64)),
            line_spacing=float(self._cfg("line_spacing", 1.4)),
            font_path=str(self._cfg("font_path", "") or ""),
            allow_grow=bool(self._cfg("allow_grow", True)),
        )
        self._prune_images()
        return path

    def _split_text_chunks(self, text: str) -> list[str]:
        """Split long text into page chunks so every image stays legible.

        Splitting happens only on existing line boundaries: no character is
        dropped, reordered or rewritten. ``max_lines_per_image`` controls the
        page length; a value <= 0 disables splitting and keeps the old single
        tall image behaviour.
        """
        try:
            limit = int(self._cfg("max_lines_per_image", 12))
        except (TypeError, ValueError):
            limit = 12
        lines = str(text or "").splitlines() or [""]
        if limit <= 0 or len(lines) <= limit:
            return ["\n".join(lines)]
        return [
            "\n".join(lines[start : start + limit])
            for start in range(0, len(lines), limit)
        ]

    def _render_question(self, text: str) -> Path:
        """问题单独渲染：画布自动增高，尾部绝不截断。"""
        filename = f"watch_q_{int(time.time() * 1000)}_{uuid.uuid4().hex[:8]}.png"
        path = self.image_dir / filename
        render_text_image(
            text,
            path,
            size=int(self._cfg("question_image_size", 720)),
            font_size=int(self._cfg("question_font_size", 32)),
            min_font_size=int(self._cfg("question_min_font_size", 14)),
            margin=int(self._cfg("question_margin", 48)),
            line_spacing=float(self._cfg("question_line_spacing", 1.5)),
            font_path=str(self._cfg("font_path", "") or ""),
            allow_grow=True,
        )
        self._prune_images()
        return path

    def _question_chain(self, texts: list):
        return [Image.fromFileSystem(str(self._render_question("\n".join(texts))))]

    def _prune_images(self, keep: int = 80) -> None:
        try:
            files = sorted(
                self.image_dir.glob("watch_*.png"),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            for old in files[keep:]:
                old.unlink(missing_ok=True)
        except Exception as exc:
            self.logger.debug("清理手表模式图片失败: %s", exc)

    def _to_image_chain(self, chain):
        """纯文本追加白底图片；已有图片或非文本组件则原样发送。"""
        comps = self._components(chain)

        # 含图片或其他组件的消息（如 kards s 的卡图网格）必须原样保留
        if any(not isinstance(comp, Plain) for comp in comps):
            return chain

        texts = [
            comp.text
            for comp in comps
            if isinstance(comp, Plain) and comp.text and comp.text.strip()
        ]
        if not texts:
            return None

        # 阻塞式问题合并为一张不截断图片，只发图片。
        if any(self._is_question_text(item) for item in texts):
            return self._question_chain(texts)

        # 使用固定的本地图片
        # 路径：data/plugins/watchmode/white_image.png
        image_path = BASE_DIR / "plugins" / "watchmode" / "white_image.png"
        
        # 如果图片不存在，尝试使用之前的白底图片
        if not image_path.exists():
            image_path = self.image_dir / "white_image.png"
            image_path.parent.mkdir(parents=True, exist_ok=True)
            # 如果没有图片，就创建一个
            if not image_path.exists():
                # 创建一个简单的白底图片
                from PIL import Image as PILImage
                img = PILImage.new("RGB", (1080, 1080), "white")
                img.save(image_path, format="PNG")

        # 返回包含图片和文本的新链（图片放在最后）
        image = Image.fromFileSystem(str(image_path))
        if isinstance(chain, list):
            return chain + [image]
        return chain.derive(comps + [image])

    # ---------- pipeline hook: LLM / plugin replies ----------

    @filter.on_decorating_result(priority=sys.maxsize)
    async def intercept_result(self, event: AstrMessageEvent) -> None:
        if not self._is_session_on(event):
            return
        result = event.get_result()
        if result is None or not self._components(result):
            return
        # 与框架 t2i 同一判定口径：开头连续 Plain 的总字数。
        # 超过阈值的长文本不接管，留给框架 t2i 渲染；
        # 短文本手表模式合并白图直接发。
        try:
            threshold = int(
                self.context.astrbot_config.get("t2i_word_threshold", 300) or 300
            )
        except BaseException:
            threshold = 300
        head_len = 0
        head_parts = 0
        for comp in self._components(result):
            if isinstance(comp, Plain):
                head_len += len(comp.text)
                head_parts += 1
            else:
                break
        # 框架 t2i 的 plain_str 每段前拼 "\n\n"，字数口径保持一致
        head_len += head_parts * 2
        if head_len >= threshold:
            return
        converted = self._to_image_chain(result)
        if converted is None or converted is result:
            return
        new = MessageEventResult(chain=self._components(converted))
        # 手表模式已接管渲染：关掉 t2i，禁止框架在钩子后再渲染一遍
        new.use_t2i_ = False
        for attr in (
            "use_markdown_",
            "type",
            "result_type",
            "result_content_type",
        ):
            setattr(new, attr, getattr(result, attr, None))
        event.set_result(new)

    # ---------- direct sends: dashboard API / context.send_message ----------

    @filter.on_platform_loaded()
    async def on_platform_loaded(self) -> None:
        self._patch_platforms()
        self._patch_event_sends()

    def _patch_event_sends(self) -> None:
        """Cover plugins that call ``event.send()`` instead of yielding a result."""
        classes = []
        try:
            from astrbot.core.platform.sources.qqofficial.qqofficial_message_event import (
                QQOfficialMessageEvent,
            )

            classes.append(QQOfficialMessageEvent)
        except Exception as exc:
            self.logger.debug("无法加载 QQ 官方事件类: %s", exc)
        for cls in classes:
            if getattr(cls, "_watch_mode_owner", None) is self:
                continue
            original = getattr(cls, "_watch_mode_original_send", None)
            if original is None:
                original = cls.send
                try:
                    cls._watch_mode_original_send = original
                except Exception as exc:
                    self.logger.debug("保存事件发送方法失败: %s", exc)

            async def wrapped(self_event, message, _orig=original):
                if message is not None and self._is_session_on(self_event):
                    converted = self._to_image_chain(message)
                    if converted is not None:
                        message = converted
                return await _orig(self_event, message)

            try:
                cls.send = wrapped
                cls._watch_mode_owner = self
            except Exception as exc:
                self.logger.debug("包装事件发送方法失败: %s", exc)

    def _patch_platforms(self) -> None:
        try:
            instances = list(self.context.platform_manager.platform_insts)
        except Exception as exc:
            self.logger.debug("获取平台实例失败: %s", exc)
            return
        for inst in instances:
            if getattr(inst, "_watch_mode_owner", None) is self:
                continue
            original = getattr(inst, "_watch_mode_original_send", None)
            if original is None:
                original = inst.send_by_session
                try:
                    inst._watch_mode_original_send = original
                except Exception as exc:
                    self.logger.debug("保存原始发送方法失败: %s", exc)

            async def wrapped(session, message_chain, _orig=original):
                return await self._wrapped_send(session, message_chain, _orig)

            try:
                inst.send_by_session = wrapped
                inst._watch_mode_owner = self
            except Exception as exc:
                self.logger.debug("包装平台发送方法失败: %s", exc)

    async def _wrapped_send(self, session, message_chain, original) -> None:
        if not self._is_send_on(session) or message_chain is None:
            return await original(session, message_chain)

        comps = self._components(message_chain)
        key = str(session)

        # 图片/At 等非文本组件原样发送，不能只留下文字去渲染，否则卡图会丢失
        if any(not isinstance(comp, Plain) for comp in comps):
            await self._flush_key(key)
            return await original(session, message_chain)

        texts = [comp.text for comp in comps if comp.text and comp.text.strip()]
        if not texts:
            await self._flush_key(key)
            return await original(session, message_chain)

        # 阻塞式问题单独合并为图片；先冲刷已有文本，避免问题与普通回复混在一起。
        if any(self._is_question_text(item) for item in texts):
            await self._flush_key(key)
            return await original(
                session, MessageChain(chain=self._question_chain(texts))
            )

        self._pending.setdefault(key, []).extend(texts)
        self._pending_sessions[key] = session
        self._pending_orig[key] = original

        task = self._pending_tasks.pop(key, None)
        if task is not None and not task.done():
            task.cancel()
        delay = max(0.2, float(self._cfg("flush_delay_seconds", 1.2)))
        self._pending_tasks[key] = asyncio.create_task(self._flush_after(key, delay))
        return None

    async def _flush_after(self, key: str, delay: float) -> None:
        try:
            await asyncio.sleep(delay)
        except asyncio.CancelledError:
            return
        await self._flush_key(key)

    async def _flush_key(self, key: str) -> None:
        texts = self._pending.pop(key, None)
        session = self._pending_sessions.pop(key, None)
        original = self._pending_orig.pop(key, None)
        task = self._pending_tasks.pop(key, None)
        if task is not None and task is not asyncio.current_task() and not task.done():
            task.cancel()
        if not texts or session is None or original is None:
            return

        # 长文本按行拆成多张图：同一条消息里并列发送，每张保持清晰，绝不截断。
        chunks = self._split_text_chunks("\n".join(texts))
        chain = MessageChain(
            chain=[
                Image.fromFileSystem(str(self._render(chunk))) for chunk in chunks
            ]
        )
        try:
            await original(session, chain)
        except Exception as exc:
            self.logger.warning("手表模式发送图片失败: %s", exc)

    # ---------- command ----------

    @filter.event_message_type(
        filter.EventMessageType.PRIVATE_MESSAGE | filter.EventMessageType.GROUP_MESSAGE
    )
    @filter.command("watch")
    async def watch(self, event: AstrMessageEvent, args: GreedyStr):
        if not self._allowed(event):
            yield event.plain_result("你没有权限使用 #watch 命令。")
            return

        raw = str(args or "").strip()
        parts = raw.split(None, 1)
        sub = parts[0].lower() if parts else ""

        if sub in {"help", "帮助", "?"}:
            yield event.plain_result(HELP)
            return
        if sub in {"status", "状态"}:
            key = self._session_key(event)
            session_on = key in self._sessions_enabled()
            yield event.plain_result(
                f"手表模式：全局{'开启' if self._on else '关闭'}，本会话{'开启' if session_on else '关闭'}（仅对本会话生效）\n{HELP}"
            )
            return
        if sub in {"on", "开", "开启", "1", "true"}:
            self._set_on(True)
            key = self._session_key(event)
            if key:
                self._set_session_enabled(key, True)
            yield event.plain_result("手表模式已在本会话开启：纯文本回复将合并为横向 1:5 白底图片（其他会话不受影响）。")
            return
        if sub in {"off", "关", "关闭", "0", "false"}:
            key = self._session_key(event)
            if key:
                self._set_session_enabled(key, False)
            yield event.plain_result("手表模式已在本会话关闭：回复恢复为纯文本。")
            return
        if raw and sub not in {"toggle", "切换"}:
            yield event.plain_result(f"未知参数：{raw}\n{HELP}")
            return

        # toggle：翻转当前会话的开关（全局保持开启）
        self._set_on(True)
        key = self._session_key(event)
        if not key:
            yield event.plain_result("无法识别当前会话，请明确使用 #watch on 或 #watch off。")
            return
        new_value = key not in self._sessions_enabled()
        self._set_session_enabled(key, new_value)
        yield event.plain_result(f"手表模式已在本会话{'开启' if new_value else '关闭'}。")

    # ---------- LLM tools ----------

    @llm_tool(name="watch_status")
    async def tool_watch_status(self, event: AstrMessageEvent):
        """查看手表模式当前开启还是关闭。"""
        async for result in self.watch(event, GreedyStr("status")):
            yield result

    @llm_tool(name="watch_on")
    async def tool_watch_on(self, event: AstrMessageEvent):
        """开启手表模式，把纯文本回复合并成白底图片。"""
        async for result in self.watch(event, GreedyStr("on")):
            yield result

    @llm_tool(name="watch_off")
    async def tool_watch_off(self, event: AstrMessageEvent):
        """关闭手表模式，恢复纯文本回复。"""
        async for result in self.watch(event, GreedyStr("off")):
            yield result

    @llm_tool(name="watch_toggle")
    async def tool_watch_toggle(self, event: AstrMessageEvent):
        """切换手表模式开关状态。"""
        async for result in self.watch(event, GreedyStr("")):
            yield result

    @llm_tool(name="watch_help")
    async def tool_watch_help(self, event: AstrMessageEvent):
        """查看手表模式命令用法。"""
        async for result in self.watch(event, GreedyStr("help")):
            yield result

    async def stop(self) -> None:
        for task in list(self._pending_tasks.values()):
            if not task.done():
                task.cancel()
        self._pending_tasks.clear()
        self._pending.clear()
        self._pending_sessions.clear()
        self._pending_orig.clear()
