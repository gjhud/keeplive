import asyncio
import base64
import contextvars
import hashlib
import hmac
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

import aiohttp

# 工具调用标记：True 时 _reply 直接返回纯文本给 LLM，不再返回 MessageEventResult
# （后者会被 AstrBot 直接发到聊天，导致工具返回值恒为空）。
_OC_TOOL_MODE = contextvars.ContextVar("oc_tool_mode", default=False)

from astrbot.api import llm_tool, logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Star, register
from astrbot.core.star.filter.command import GreedyStr

DEFAULT_SERVICE_URL = "http://127.0.0.1:28894"
DEFAULT_LOCATION = r"C:\Users\Administrator\Documents\默认项目"
DEFAULT_ALLOWED = ["9409958429924D11CEF91CC938C59FE5"]
DEFAULT_TITLE = "AstrBot ↔ OpenCode"
PUSH_LIMIT = 0
QUESTION_MARKER = "【需答复】"
MESSAGE_LOOKBACK = 100
POLL_SECONDS = 2

HELP = """OpenCode 桥接（我 = 本机编码助手）
#oc <内容>      把内容交给我处理，完成后自动推送回复
--"内容"        插话：不等当前任务结束，立刻把内容插到我的下一步（私聊直发或 #oc --"内容"）
#oc result      重发最近一次结果
#oc status      查看各对话队列（每个对话单独计数）、当前进度与最近结果
#oc list        列出会话（序号 + 标题），当前会话用 ● 标记
#oc switch <序号|标题>  只切换后续消息的会话，不停止当前任务
#oc stop        中断当前任务并清空排队任务
#oc new         新建会话，清空上下文
#oc 答案 <内容>  答复 OpenCode 提出的阻塞式问题（需开启 question_forward）
#oc help        显示本帮助

交流约定：默认中文；结论先行，再给解释与细节；长任务分多条消息主动汇报进度与下一步，
不要只在最后回复一次；默认零提问，缺信息自行决策并直接推进。
开启 question_forward 后，只有必要的阻塞式问题会以「需答复」发到 QQ，答复后任务继续。
 输出图片配色：进度/完成汇报白底黑字，【需答复】问题白底黑字+红色边框提醒，渲染按前缀自动识别。"""


class StaleSessionError(Exception):
    """任务所属会话已被 #oc new 取代。"""


class InterruptedError(Exception):
    """任务被 #oc stop 中断。"""


@dataclass
class Job:
    umo: str
    text: str
    timeout: int
    epoch: int
    sid: str = ""
    queued_at: float = field(default_factory=time.monotonic)
    pushed_ids: set = field(default_factory=set)
    final_pushed: bool = False
    progress_at: float = 0.0
    progress_sig: tuple = None
    progress_total: int = 0
    pushed_forms: set = field(default_factory=set)


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _sign_jwt(secret: str, username: str, ttl: int = 3600) -> str:
    header = _b64url(
        json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode()
    )
    payload = _b64url(
        json.dumps(
            {"username": username, "exp": int(time.time()) + ttl},
            separators=(",", ":"),
        ).encode()
    )
    signing_input = f"{header}.{payload}".encode("ascii")
    signature = _b64url(
        hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    )
    return f"{header}.{payload}.{signature}"


def _duration(seconds: float) -> str:
    seconds = max(0, int(seconds))
    minutes, sec = divmod(seconds, 60)
    return f"{minutes}分{sec}秒" if minutes else f"{sec}秒"


def _as_bool(value, default=False) -> bool:
    if value is None:
        return default
    return value not in (False, 0, "false", "False", "0", "")


# 形如 --"内容" / --'内容' / --「内容」 / --内容，表示插话而非新任务。
INTERJECT_RE = re.compile(
    r"^\s*--\s*(?:\"([^\"]*)\"|'([^']*)'|「([^」]*)」|(.*))\s*$", re.S
)


def _parse_interject(text: str) -> str | None:
    """Extract an interjection payload from --"..." style messages."""
    match = INTERJECT_RE.match(text or "")
    if not match:
        return None
    for group in match.groups():
        if group is not None and group.strip():
            return group.strip()
    return None


@register(
    "opencode_bridge",
    "OpenCode",
    "把 QQ 消息转交本机 OpenCode 助手（我）并推送回复与进度",
    "v1.7.1",
)
class OpenCodeBridge(Star):
    def __init__(self, context, config=None):
        super().__init__(context, config)
        self.config = config or {}
        self.data_dir = Path(__file__).resolve().parents[2] / "plugin_data" / "opencode_bridge"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.state_file = self.data_dir / "state.json"
        self.queue_file = self.data_dir / "queue.json"
        self.state = self._load_state()
        self._generation = int(self.state.get("session_epoch") or 0)
        self._queue: asyncio.Queue = asyncio.Queue()
        self._worker_task = None
        self._active_job = None
        self._active_stage = ""
        self._interrupt_requested = False
        self._pending_questions: dict[str, tuple] = {}
        self._session = None
        self._tasks = set()
        self._restore_queue()

    # ---------- config / state ----------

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
            self.logger.warning("保存 OpenCode 桥接状态失败: %s", exc)

    def _enabled(self) -> bool:
        return _as_bool(self.config.get("enabled", True), True)

    def _allowed(self, event: AstrMessageEvent) -> bool:
        try:
            sender = str(event.get_sender_id() or "")
        except Exception:
            sender = ""
        allowed = self.config.get("allowed_senders", DEFAULT_ALLOWED)
        if not isinstance(allowed, list):
            allowed = DEFAULT_ALLOWED
        allowed = {str(item) for item in allowed}
        return not allowed or sender in allowed

    def _service_url(self) -> str:
        return str(self.config.get("service_url") or DEFAULT_SERVICE_URL).rstrip("/")

    def _password(self) -> str:
        explicit = str(self.config.get("password") or "").strip()
        if explicit:
            return explicit
        try:
            service = Path.home() / ".config" / "opencode" / "service.json"
            return str(json.loads(service.read_text(encoding="utf-8")).get("password") or "")
        except Exception as exc:
            self.logger.warning("读取 OpenCode service.json 失败: %s", exc)
            return ""

    def _int_config(self, key: str, default: int) -> int:
        try:
            return int(self.config.get(key, default))
        except (TypeError, ValueError):
            return default

    def _http(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    async def stop(self):
        if self._session and not self._session.closed:
            await self._session.close()
        for task in list(self._tasks):
            task.cancel()

    async def terminate(self):
        """AstrBot 卸载/重载插件时调用，避免遗留未关闭的会话与后台任务。"""
        await self.stop()

    # ---------- OpenCode API ----------

    def _oc_headers(self) -> dict:
        password = self._password()
        token = base64.b64encode(f"opencode:{password}".encode("utf-8")).decode("ascii")
        return {"Authorization": f"Basic {token}", "Content-Type": "application/json"}

    def _normalize_model_name(self, model_name: str) -> str:
        """规范化模型名称：处理大小写、符号，分离提供商和模型名"""
        if not model_name:
            return model_name
        
        # 标准化：转为小写，替换空格为下划线，移除特殊符号
        model_name = model_name.lower().strip()
        model_name = model_name.replace(" ", "_")
        model_name = model_name.replace("-", "_")
        model_name = model_name.replace(".", "_")
        model_name = model_name.replace(" ", "_")
        
        # 如果包含斜杠，分割为提供商和模型名
        if "/" in model_name:
            parts = model_name.split("/", 1)
            provider = parts[0].strip()
            model = parts[1].strip() if len(parts) > 1 else ""
            
            # 映射常见提供商名称
            provider_mapping = {
                "sensenova": "sensenova",
                "sensenovaai": "sensenova",
                "sensenova_ai": "sensenova",
                "opencode": "opencode",
                "opencodeai": "opencode",
                "opencode_ai": "opencode",
                "duanyan": "duanyan",
                "duanyan_ai": "duanyan",
                "intern": "duanyan",
                "intern_ai": "duanyan",
                "deepseek": "deepseek",
                "glm": "glm",
                "kimi": "kimi",
                "qwen": "qwen",
                "agents": "agents",
            }
            
            provider = provider_mapping.get(provider, provider)
            return f"{provider}/{model}" if model else provider
        
        return model_name

    async def _oc_request(self, method: str, path: str, payload=None, timeout: int = 60, force_model=None, use_fallback=True, check_per_sentence=False):
        url = self._service_url() + path
        try:
            async with self._http().request(
                method,
                url,
                headers=self._oc_headers(),
                json=payload,
                timeout=aiohttp.ClientTimeout(total=timeout),
            ) as resp:
                text = await resp.text()
                if resp.status >= 400:
                    # 检测 429 限流错误 - 每句话都检测
                    if resp.status == 429:
                        if use_fallback and force_model != "fallback":
                            # 添加模型参数尝试备用模型 - sensenova/6.7-flash-lite
                            fallback_payload = payload.copy() if payload else {}
                            fallback_model = self._normalize_model_name("sensenova/6.7-flash-lite")
                            fallback_payload["model"] = fallback_model
                            try:
                                return await self._oc_request(method, path, fallback_payload, timeout, force_model="fallback", use_fallback=False, check_per_sentence=check_per_sentence)
                            except Exception as fallback_exc:
                                # 备用模型也失败（常见：同样 429），不抛异常，
                                # 回退为「本次无新输出」，让上层按无结果继续，避免整条流程被限流卡死
                                self.logger.warning(
                                    "OpenCode 服务限流（429），备用模型同样失败，回退跳过本次请求: %s",
                                    fallback_exc,
                                )
                                return None
                        # 已经在备用模型上仍是 429：同样回退，不抛
                        self.logger.warning(
                            "OpenCode 服务限流（429），备用模型仍限流，回退跳过本次请求"
                        )
                        return None
                    raise RuntimeError(f"OpenCode {resp.status}: {text[:300]}")
                return json.loads(text) if text else None
        except aiohttp.ClientError as exc:
            raise RuntimeError(f"无法连接 OpenCode 服务: {exc}") from exc

    async def _ensure_session(self) -> str:
        sid = str(self.state.get("session_id") or "")
        if sid:
            try:
                await self._oc_request("GET", f"/api/session/{sid}", timeout=15)
                return sid
            except Exception as exc:
                self.logger.info("OpenCode 旧会话不可用，准备新建: %s", exc)

        payload = {"title": str(self.config.get("title") or DEFAULT_TITLE)}
        location = str(self.config.get("location") or "").strip()
        if location:
            payload["location"] = {"directory": location}
        result = await self._oc_request("POST", "/api/session", payload, timeout=30)
        sid = str((result or {}).get("data", {}).get("id") or "")
        if not sid:
            raise RuntimeError("OpenCode 没有返回会话 ID")
        self.state["session_id"] = sid
        self._save_state()
        self.logger.info("OpenCode 会话已建立: %s", sid)
        return sid

    async def _assistant_messages(self, sid: str, limit: int = MESSAGE_LOOKBACK) -> list:
        result = await self._oc_request(
            "GET",
            f"/api/session/{sid}/message?type=assistant&limit={limit}&order=desc",
            timeout=20,
        )
        data = (result or {}).get("data")
        return data if isinstance(data, list) else []

    async def _latest_assistant_id(self, sid: str) -> str:
        messages = await self._assistant_messages(sid, limit=1)
        return str(messages[0].get("id") or "") if messages else ""

    # ---------- session list / switch ----------

    @staticmethod
    def _short_sid(sid: str) -> str:
        sid = str(sid or "")
        return f"…{sid[-5:]}" if sid else "…"

    @staticmethod
    def _clean_title(value) -> str:
        title = re.sub(r"\s+", " ", str(value or "")).strip()
        title = title.replace("\ufffd", "?")
        return title[:40] or "未命名会话"

    def _session_label(self, sid: str) -> str:
        sid = str(sid or "")
        if not sid:
            return "未建立"
        for item in self.state.get("session_choices") or []:
            if isinstance(item, dict) and str(item.get("id") or "") == sid:
                return f"{self._clean_title(item.get('title'))}（{self._short_sid(sid)}）"
        return f"会话（{self._short_sid(sid)}）"

    def _queue_groups(self) -> dict[str, int]:
        """按目标会话统计待执行任务数，保证每个对话单独成行。"""
        groups: dict[str, int] = {}
        for job in list(getattr(self._queue, "_queue", [])):
            sid = str(getattr(job, "sid", "") or "")
            groups[sid] = groups.get(sid, 0) + 1
        return groups

    async def _list_sessions(self) -> list:
        """拉取顶层会话（排除子代理），按最近更新排序并缓存为序号列表。"""
        result = await self._oc_request("GET", "/api/session", timeout=20)
        data = (result or {}).get("data")
        sessions = []
        if isinstance(data, list):
            for item in data:
                if not isinstance(item, dict):
                    continue
                if not str(item.get("id") or ""):
                    continue
                if item.get("parentID"):
                    continue
                sessions.append(item)
        location = str(self.config.get("location") or "").strip().lower()
        if location:
            same = []
            for item in sessions:
                directory = str((item.get("location") or {}).get("directory") or "")
                if directory.strip().lower().rstrip("\\/") == location.rstrip("\\/"):
                    same.append(item)
            if same:
                sessions = same
        sessions.sort(
            key=lambda item: int((item.get("time") or {}).get("updated") or 0),
            reverse=True,
        )
        cap = max(1, self._int_config("session_list_limit", 20))
        total = len(sessions)
        choices = []
        for item in sessions[:cap]:
            choices.append(
                {
                    "id": str(item.get("id") or ""),
                    "title": self._clean_title(item.get("title")),
                    "updated": int((item.get("time") or {}).get("updated") or 0),
                    "directory": str((item.get("location") or {}).get("directory") or ""),
                }
            )
        self.state["session_choices"] = choices
        self.state["session_choices_total"] = total
        self.state["session_choices_at"] = int(time.time())
        self._save_state()
        return choices

    @staticmethod
    def _relative_time(ms: int) -> str:
        if not ms:
            return "时间未知"
        seconds = max(0, int(time.time() - ms / 1000))
        if seconds < 60:
            return "刚刚"
        if seconds < 3600:
            return f"{seconds // 60} 分钟前"
        if seconds < 86400:
            return f"{seconds // 3600} 小时前"
        return f"{seconds // 86400} 天前"

    def _format_session_list(self, choices: list) -> str:
        current = str(self.state.get("session_id") or "")
        total = int(self.state.get("session_choices_total") or len(choices))
        groups = self._queue_groups()
        lines = [f"当前会话：{self._session_label(current)}"]
        if not choices:
            lines.append("没有找到可用会话（已排除子代理会话）。")
            return "\n".join(lines)
        for index, item in enumerate(choices, 1):
            mark = "●" if item.get("id") == current else " "
            pending = groups.get(str(item.get("id") or ""), 0)
            suffix = f"  [排队 {pending}]" if pending else ""
            lines.append(
                f"{index:>2}. {mark} {item.get('title') or '未命名会话'}"
                f"  [{self._relative_time(int(item.get('updated') or 0))}]{suffix}"
            )
        if total > len(choices):
            lines.append(f"……共 {total} 个，仅显示最近 {len(choices)} 个")
        lines.append("发送 #oc switch 序号 或 #oc switch 标题关键字 切换；● 为当前会话。")
        return "\n".join(lines)

    @staticmethod
    def _match_session(choices: list, raw: str):
        target = (raw or "").strip()
        if not target:
            return None, "请提供序号或标题关键字"
        if target.isdigit():
            index = int(target)
            if 1 <= index <= len(choices):
                return choices[index - 1], ""
            return None, f"序号超出范围（1-{len(choices)}）"
        lowered = target.lower()
        exact = [item for item in choices if str(item.get("title") or "").lower() == lowered]
        if len(exact) == 1:
            return exact[0], ""
        partial = [
            item for item in choices if lowered in str(item.get("title") or "").lower()
        ]
        if len(partial) == 1:
            return partial[0], ""
        if len(partial) > 1:
            preview = "、".join(
                f"{choices.index(item) + 1}.{item.get('title')}"
                for item in partial[:6]
            )
            return None, f"匹配到多个会话，请改用序号：{preview}"
        return None, "没有匹配的会话"

    async def _switch_session(self, raw: str) -> str:
        choices = [
            item
            for item in (self.state.get("session_choices") or [])
            if isinstance(item, dict)
        ]
        if not (raw or "").strip():
            try:
                choices = await self._list_sessions()
            except Exception as exc:
                return f"读取会话列表失败：{exc}"
            return self._format_session_list(choices)

        chosen, error = self._match_session(choices, raw)
        if chosen is None:
            # 缓存可能为空或过期，刷新后重试一次。
            try:
                choices = await self._list_sessions()
            except Exception as exc:
                return f"读取会话列表失败：{exc}"
            chosen, error = self._match_session(choices, raw)
        if chosen is None:
            return f"{error}。可发送 #oc list 查看最新列表。"

        sid = str(chosen.get("id") or "")
        try:
            result = await self._oc_request("GET", f"/api/session/{sid}", timeout=15)
        except Exception as exc:
            return f"该会话不可用（可能已删除）：{exc}。可发送 #oc list 刷新。"
        data = (result or {}).get("data") or {}
        title = self._clean_title(data.get("title") or chosen.get("title"))
        current = str(self.state.get("session_id") or "")
        if sid == current:
            return f"当前已经是：{title}（{self._short_sid(sid)}）"

        # 切换会话只改变消息发送目标，不影响当前任务
        self.state["session_id"] = sid
        try:
            await self._list_sessions()
        except Exception as exc:
            self.logger.debug("切换会话后刷新列表失败: %s", exc)
        self._save_state()
        return f"已切换到会话：{title}（{self._short_sid(sid)}）。\n后续 #oc 消息都会发到这里。"

    def _question_forward_enabled(self) -> bool:
        return _as_bool(self.config.get("question_forward", False), False)

    def _question_policy(self) -> str:
        if self._question_forward_enabled():
            return (
                "提问通道：本任务已开启 QQ 转发，本条规则优先于系统提示中的零提问条款。"
                "仅当缺少该信息会导致结果错误、且无法自行读取或验证时，才使用 question 工具提出必要的阻塞式问题；"
                "一次问清并给出推荐默认值。问题会以「需答复」推送到 QQ，我会等你答复后继续；"
                "普通不确定事项仍按最合理假设直接推进，不提问。"
            )
        return (
            "沟通红线：不提出任何问题，不要求确认，不给用户出选择题，不把决策抛回给用户。"
            "信息不足、存在多种方案或遇到不确定时，直接按最合理假设推进并给出结果；"
            "只有不可逆或可能造成数据丢失的操作，先说明风险再采用可逆路径继续执行。"
        )

    def _image_policy(self) -> str:
        return (
            "输出图片配色约定：回复经 watchmode 拦截渲染成图片发送。"
            "普通进度与完成汇报使用白底黑字；以【需答复】开头的阻塞式问题使用白底黑字+红色边框提醒；"
            "渲染时按文本前缀自动识别配色，无需手动指定颜色。"
        )

    def _full_prompt(self, text: str) -> str:
        blocks = []
        hint = str(self.config.get("system_hint") or "").strip()
        if hint:
            blocks.append(hint)
        blocks.append(self._question_policy())
        blocks.append(self._image_policy())
        blocks.append(text)
        return "\n\n".join(blocks)

    async def _submit(self, text: str, preferred_sid: str = "") -> tuple[str, str]:
        sid = str(preferred_sid or "")
        if sid:
            try:
                await self._oc_request("GET", f"/api/session/{sid}", timeout=15)
            except Exception as exc:
                self.logger.info("任务指定的 OpenCode 会话不可用，改用当前会话: %s", exc)
                sid = ""
        if not sid:
            sid = await self._ensure_session()
        baseline_id = await self._latest_assistant_id(sid)
        await self._oc_request(
            "POST",
            f"/api/session/{sid}/prompt",
            {"text": self._full_prompt(text), "delivery": "queue"},
            timeout=30,
        )
        return sid, baseline_id

    # ---------- blocking questions (OpenCode form -> QQ) ----------

    async def _session_forms(self, sid: str) -> list:
        try:
            result = await self._oc_request("GET", f"/api/session/{sid}/form", timeout=10)
        except Exception as exc:
            self.logger.debug("查询 OpenCode 待答表单失败: %s", exc)
            return []
        data = (result or {}).get("data")
        return data if isinstance(data, list) else []

    @staticmethod
    def _format_form(form: dict) -> str:
        """把 OpenCode 的 question/form 转成便于在 QQ 直接回答的消息。"""
        form = form or {}
        title = str(form.get("title") or "需要你答复")
        lines = [f"{QUESTION_MARKER} {title}"]
        for field_info in form.get("fields") or []:
            if not isinstance(field_info, dict):
                continue
            key = str(field_info.get("key") or "")
            label = str(field_info.get("title") or key or "问题")
            ftype = str(field_info.get("type") or "string")
            line = f"• {label}（key={key}，类型={ftype}"
            if ftype == "multiselect":
                line += "，可多选"
            line += "）"
            description = str(field_info.get("description") or "").strip()
            if description:
                line += f"\n  {description}"
            options = field_info.get("options") or []
            if options:
                rendered = []
                for option in options:
                    if isinstance(option, dict):
                        value = str(option.get("value") or "")
                        label_text = str(option.get("label") or value)
                        rendered.append(f"{value}={label_text}")
                if rendered:
                    line += "\n  选项：" + "、".join(rendered)
            default = field_info.get("default")
            if default not in (None, "", []):
                line += f"\n  默认：{default}"
            lines.append(line)
        lines.append(
            "直接回复即可：#oc 答案 <内容>；多字段用 字段名=值，@ 隔开；也可直接发 JSON。"
        )
        return "\n".join(lines)

    @staticmethod
    def _parse_answer(text: str, form: dict) -> dict:
        """把 QQ 答复解析成 OpenCode form 的 answer 对象。"""
        raw = (text or "").strip()
        fields = [item for item in (form or {}).get("fields") or [] if isinstance(item, dict)]
        keys = [str(item.get("key") or "") for item in fields if item.get("key")]
        by_key = {str(item.get("key") or ""): item for item in fields if item.get("key")}
        by_title = {
            str(item.get("title") or ""): item for item in fields if item.get("title")
        }

        data = None
        if raw.startswith("{"):
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    data = parsed
            except (ValueError, TypeError):
                data = None
        if data is None:
            if "=" in raw:
                data = {}
                for part in re.split(r"[@;；\n]+", raw):
                    part = part.strip()
                    if not part or "=" not in part:
                        continue
                    key, value = part.split("=", 1)
                    key, value = key.strip(), value.strip()
                    matched = by_key.get(key) or by_title.get(key)
                    if matched:
                        key = str(matched.get("key") or key)
                    data[key] = value
            elif len(fields) == 1:
                data = {keys[0] if keys else "answer": raw}
            elif keys:
                pieces = [
                    item.strip()
                    for item in re.split(r"[@,，;；]+", raw)
                    if item.strip()
                ]
                data = dict(zip(keys, pieces))
            else:
                data = {"answer": raw}

        answer = {}
        for key, value in (data or {}).items():
            field_info = by_key.get(str(key)) or {}
            ftype = str(field_info.get("type") or "")
            if ftype == "multiselect" or isinstance(value, list):
                if isinstance(value, list):
                    value = [str(item) for item in value]
                else:
                    value = [
                        item.strip()
                        for item in re.split(r"[,，]+", str(value))
                        if item.strip()
                    ]
            elif ftype in ("number", "integer"):
                try:
                    value = float(value) if ftype == "number" else int(float(value))
                except (TypeError, ValueError):
                    pass
            elif ftype == "boolean":
                value = str(value).strip().lower() in (
                    "true",
                    "1",
                    "yes",
                    "y",
                    "是",
                    "对",
                    "确认",
                )
            answer[str(key)] = value
        return answer

    async def _handle_forms(self, job: Job, sid: str) -> None:
        """发现待答表单就推到 QQ，并登记等待答复。"""
        if not self._question_forward_enabled():
            return
        forms = await self._session_forms(sid)
        for form in forms:
            form_id = str(form.get("id") or "")
            if not form_id or form_id in job.pushed_forms:
                continue
            state = str((form.get("state") or {}).get("status") or "pending")
            if state != "pending":
                continue
            if await self._safe_push(job.umo, self._format_form(form), prefix=""):
                job.pushed_forms.add(form_id)
                self._pending_questions[job.umo] = {"sid": sid, "form": form}
                self._active_stage = f"等待 QQ 答复（{form_id}）"

    @staticmethod
    def _new_messages(messages: list, baseline_id: str) -> list:
        """把倒序列表切成「本次任务新增」的消息，并按时间正序返回。

        用消息 ID 做基准，避免旧实现用条数（limit=100）导致长会话永远等不到新消息。
        """
        if baseline_id:
            for index, message in enumerate(messages):
                if str(message.get("id") or "") == baseline_id:
                    return list(reversed(messages[:index]))
        return list(reversed(messages))

    @staticmethod
    def _extract_text(message: dict) -> str:
        """只取 text 片段，不把 reasoning（思考过程）推给用户。"""
        parts = (message or {}).get("content") or []
        texts = []
        for part in parts:
            if isinstance(part, dict) and part.get("type") == "text":
                value = str(part.get("text") or "").strip()
                if value:
                    texts.append(value)
        return "\n".join(texts)

    @staticmethod
    def _tool_activity(messages: list) -> tuple[list, int]:
        running = []
        total = 0
        for message in messages:
            for part in (message or {}).get("content") or []:
                if isinstance(part, dict) and part.get("type") == "tool":
                    total += 1
                    if (part.get("state") or {}).get("status") == "running":
                        name = str(part.get("name") or "工具")
                        if name not in running:
                            running.append(name)
        return running, total

    async def _progress(self, job: Job, elapsed: float, signature, messages: list) -> None:
        seconds = self._int_config("progress_seconds", 20)
        delay = self._int_config("progress_delay", 20)
        progress_steps = max(1, self._int_config("progress_steps", 10))
        now = time.monotonic()

        running, total = self._tool_activity(messages)
        # 不逐条推完成文本；只在每进行 progress_steps 步（默认 10 步）时推一条进度，
        # 或在 progress_delay 秒后且 progress_seconds 安静期/进度心跳满足且内容有变化时推进度。
        # stream_steps 永远保持关闭；最终结果、阻塞式问题和错误单独推送。
        step_reached = total - job.progress_total >= progress_steps
        progress_changed = job.progress_sig != signature
        time_reached = (
            seconds > 0
            and elapsed >= delay
            and (not job.progress_at or now - job.progress_at >= seconds)
            and progress_changed
        )
        if not (step_reached or time_reached):
            return

        latest_text = ""
        for message in messages:
            value = self._extract_text(message)
            if value:
                latest_text = value
        next_step = f"继续{'、'.join(running[:1])}" if running else "等待模型汇总"
        body = f"⏳ 已运行 {_duration(elapsed)}｜第 {total} 步｜下一步：{next_step}"
        if latest_text:
            body += f"｜{latest_text}"
        prefix = str(self.config.get("progress_prefix") or "【进度】")
        await self._safe_push(job.umo, body, prefix=prefix)
        job.progress_at = now
        job.progress_sig = signature
        job.progress_total = total

    async def _wait_for_reply(self, job: Job, sid: str, baseline_id: str):
        # timeout 现在表示"无进度超时时间"（秒）
        no_progress_timeout = job.timeout
        started = time.monotonic()
        final_text = ""
        latest_text = ""
        # 初始化进度时间
        job.progress_at = started
        # 兼容保留 stream_steps 配置键，但永远关闭，不逐条推完成文本；
        # QQ 只收每 progress_steps=10 步/有进度时的进度、最终结果和阻塞式问题。
        stream_steps = False

        while True:
            elapsed = time.monotonic() - started
            
            # 检查总时间是否过长（防止无限循环，比如24小时）
            if elapsed > 86400:  # 24小时
                if latest_text:
                    return latest_text + "\n\n（任务超时，以上为当前进展）"
                raise TimeoutError(f"OpenCode 运行时间过长")
            
            # 检查无进度超时：15分钟内没有任何进度产生
            if (time.monotonic() - job.progress_at) > no_progress_timeout:
                if latest_text:
                    return latest_text + "\n\n（任务超时，以上为当前进展）"
                raise TimeoutError(f"OpenCode 在 {no_progress_timeout} 秒内没有返回新回复")

            if job.epoch != self._generation:
                raise StaleSessionError()
            if self._interrupt_requested:
                raise InterruptedError()

            try:
                await self._oc_request(
                    "POST",
                    f"/api/experimental/session/{sid}/wait",
                    timeout=10,
                )
            except Exception as exc:
                self.logger.debug("OpenCode wait 返回: %s", exc)

            messages = self._new_messages(
                await self._assistant_messages(sid), baseline_id
            )
            running, total = self._tool_activity(messages)
            self._active_stage = f"第 {total} 步" + (
                f"（{'、'.join(running[:2])}）" if running else ""
            )
            await self._handle_forms(job, sid)

            for message in messages:
                text = self._extract_text(message)
                if not text:
                    continue
                latest_text = text
                completed = bool((message.get("time") or {}).get("completed"))
                finish = str(message.get("finish") or "")
                is_final = completed and finish != "tool-calls"
                if is_final:
                    final_text = text
                mid = str(message.get("id") or "")
                # 不在这里逐条推完成文本；进度由 _progress 统一节流，最终结果由 _deliver 单独推送。
                if stream_steps and completed and mid not in job.pushed_ids:
                    if await self._safe_push(job.umo, text):
                        job.pushed_ids.add(mid)
                        if is_final:
                            job.final_pushed = True

            if final_text:
                return final_text

            signature = (
                tuple(str(message.get("id") or "") for message in messages),
                tuple(running),
                latest_text,
            )
            await self._progress(job, elapsed, signature, messages)
            await asyncio.sleep(POLL_SECONDS)

    # ---------- dashboard push ----------

    def _dashboard_token(self) -> str:
        config_file = Path(__file__).resolve().parents[2] / "cmd_config.json"
        data = json.loads(config_file.read_text(encoding="utf-8-sig"))
        secret = str(data.get("dashboard", {}).get("jwt_secret") or "")
        if not secret:
            raise RuntimeError("cmd_config.json 缺少 dashboard.jwt_secret")
        return _sign_jwt(secret, str(data.get("dashboard", {}).get("username") or "astrbot"))

    @staticmethod
    def _split_text(text: str, limit: int = PUSH_LIMIT) -> list:
        """默认整条发送，不截断；只有显式配置 push_limit 才分段，且内容不丢失。"""
        if limit <= 0:
            return [text]
        chunks = []
        while text:
            if len(text) <= limit:
                chunks.append(text)
                break
            cut = text.rfind("\n", 0, limit)
            if cut < limit // 2:
                cut = limit
            chunks.append(text[:cut])
            text = text[cut:].lstrip("\n")
        return chunks or [""]

    async def _push(self, umo: str, text: str, prefix: str = None) -> None:
        token = self._dashboard_token()
        url = "http://127.0.0.1:6185/api/v1/im/messages"
        if prefix is None:
            prefix = str(self.config.get("reply_prefix") or "【OpenCode】")
        chunks = self._split_text(text, self._int_config("push_limit", PUSH_LIMIT))
        for index, chunk in enumerate(chunks):
            body = prefix + chunk if index == 0 else chunk
            async with self._http().post(
                url,
                headers={"Authorization": f"Bearer {token}"},
                json={"umo": umo, "message": [{"type": "plain", "text": body}]},
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                result = await resp.text()
                if resp.status >= 400:
                    raise RuntimeError(f"QQ 推送失败 {resp.status}: {result[:300]}")

    async def _safe_push(self, umo: str, text: str, prefix: str = None) -> bool:
        try:
            await self._push(umo, text, prefix=prefix)
            return True
        except Exception as exc:
            self.logger.warning("QQ 推送失败: %s", exc)
            return False

    async def _deliver(self, job: Job, sid: str, baseline_id: str) -> None:
        try:
            text = await self._wait_for_reply(job, sid, baseline_id)
            self.state["last_result"] = text
            self.state["last_result_at"] = int(time.time())
            self._save_state()
            # 最终结果始终推送；仅在 final_pushed 已置位时避免重复发同一条。
            if not job.final_pushed:
                await self._safe_push(job.umo, text)
        except asyncio.CancelledError:
            raise
        except StaleSessionError:
            await self._safe_push(job.umo, "会话已重建，这个旧任务已取消。")
        except InterruptedError:
            await self._safe_push(job.umo, "任务已中断。")
        except Exception as exc:
            self.logger.warning("OpenCode 回复推送失败: %s", exc)
            await self._safe_push(job.umo, f"OpenCode 任务失败：{exc}")

    # ---------- background queue ----------

    @staticmethod
    def _jsonable(value):
        """Convert queue metadata (sets/tuples) into JSON-safe values."""
        if isinstance(value, (set, frozenset, tuple)):
            return [OpenCodeBridge._jsonable(v) for v in value]
        if isinstance(value, list):
            return [OpenCodeBridge._jsonable(v) for v in value]
        if isinstance(value, dict):
            return {str(k): OpenCodeBridge._jsonable(v) for k, v in value.items()}
        if isinstance(value, (str, int, float, bool)) or value is None:
            return value
        return str(value)

    @classmethod
    def _job_to_json(cls, job: Job) -> dict:
        return {
            "umo": job.umo,
            "text": job.text,
            "timeout": job.timeout,
            "epoch": job.epoch,
            "sid": job.sid,
            "queued_at": job.queued_at,
            "pushed_ids": sorted(str(x) for x in job.pushed_ids),
            "final_pushed": job.final_pushed,
            "progress_at": job.progress_at,
            "progress_sig": cls._jsonable(job.progress_sig),
            "progress_total": job.progress_total,
            "pushed_forms": sorted(str(x) for x in job.pushed_forms),
        }

    @classmethod
    def _job_from_json(cls, data: dict) -> Job:
        # monotonic timestamps are process-local; restored pending jobs start a fresh queue age.
        return Job(
            umo=str(data.get("umo") or ""),
            text=str(data.get("text") or ""),
            timeout=max(30, int(data.get("timeout") or 900)),
            epoch=int(data.get("epoch") or 0),
            sid=str(data.get("sid") or ""),
            queued_at=time.monotonic(),
            pushed_ids=set(str(x) for x in data.get("pushed_ids") or []),
            final_pushed=bool(data.get("final_pushed", False)),
            progress_at=float(data.get("progress_at") or 0.0),
            progress_sig=data.get("progress_sig"),
            progress_total=int(data.get("progress_total") or 0),
            pushed_forms=set(str(x) for x in data.get("pushed_forms") or []),
        )

    def _save_queue(self) -> None:
        """Atomically persist only pending queue, not `_active_job`, to one local file."""
        try:
            self.queue_file.parent.mkdir(parents=True, exist_ok=True)
            pending = [self._job_to_json(job) for job in list(getattr(self._queue, "_queue", []))]
            payload = {
                "version": 1,
                "saved_at": int(time.time()),
                "pending_count": len(pending),
                "pending": pending,
            }
            tmp = self.queue_file.with_name(self.queue_file.name + ".tmp")
            tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self.queue_file)
        except Exception as exc:
            self.logger.warning("保存 OpenCode 排队列表失败: %s", exc)

    def _restore_queue(self) -> None:
        """Restore pending jobs from queue.json; invalid data is ignored safely."""
        try:
            data = json.loads(self.queue_file.read_text(encoding="utf-8"))
            pending = data.get("pending") if isinstance(data, dict) else []
            if not isinstance(pending, list):
                pending = []
            for item in pending:
                if isinstance(item, dict):
                    self._queue.put_nowait(self._job_from_json(item))
        except FileNotFoundError:
            return
        except Exception as exc:
            self.logger.warning("读取 OpenCode 排队列表失败: %s", exc)
            return
        # Start processing restored jobs if AstrBot is already in an event loop.
        try:
            self._ensure_worker()
        except RuntimeError:
            pass

    def _ensure_worker(self) -> None:
        if self._worker_task is None or self._worker_task.done():
            self._worker_task = asyncio.create_task(self._worker_loop())
            self._tasks.add(self._worker_task)

    def _enqueue(self, job: Job) -> int:
        self._ensure_worker()
        self._queue.put_nowait(job)
        self._save_queue()
        return self._queue.qsize()

    def _clear_queue(self) -> int:
        count = 0
        while True:
            try:
                self._queue.get_nowait()
            except asyncio.QueueEmpty:
                break
            self._queue.task_done()
            count += 1
        self._save_queue()
        return count

    async def _worker_loop(self) -> None:
        while True:
            job = await self._queue.get()
            self._save_queue()  # persist pending list after removing active job
            self._active_job = job
            self._active_stage = "准备中"
            try:
                if job.epoch != self._generation:
                    continue
                sid, baseline_id = await self._submit(job.text, job.sid)
                job.sid = sid
                if job.epoch != self._generation or self._interrupt_requested:
                    continue
                await self._deliver(job, sid, baseline_id)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self.logger.warning("OpenCode 后台任务异常: %s", exc)
                await self._safe_push(job.umo, f"OpenCode 任务失败：{exc}")
            finally:
                self._active_job = None
                self._active_stage = ""
                self._interrupt_requested = False
                self._queue.task_done()
                self._save_queue()

    # ---------- commands ----------

    async def _reply(self, event: AstrMessageEvent, text) -> str:
        """统一出口。工具模式直接返回文本给 LLM；命令模式返回用于 yield 的结果对象。

        注意：oc() 必须是普通协程（return），不能是 async generator —— llm_tool
        层只接受返回值，yield 会报 async_generator can't be used in 'await'。
        """
        if _OC_TOOL_MODE.get():
            return str(text or "")
        return event.plain_result(text)

    def _enqueue_request(self, event: AstrMessageEvent, text: str, silent: bool = False) -> str:
        timeout = max(30, self._int_config("timeout_seconds", 900))
        sid = str(self.state.get("session_id") or "")
        job = Job(
            umo=str(event.unified_msg_origin or ""),
            text=text,
            timeout=timeout,
            epoch=self._generation,
            sid=sid,
        )
        position = self._enqueue(job)
        self.state["last_request"] = text
        self.state["last_request_at"] = int(time.time())
        self._save_state()
        if silent:
            return ""
        label = self._session_label(sid) if sid else "自动新建会话"
        if position > 1 and _as_bool(self.config.get("queue_notice", True), True):
            return f"已排队第 {position} 位，前面任务完成后自动执行。可用 #oc status 查看。"
        return f"已交给 OpenCode（{label}），完成后自动推送回复；进度可用 #oc status 查看。"

    async def _interject(
        self, event: AstrMessageEvent, text: str, silent: bool = False
    ) -> str:
        """Deliver a mid-task interjection via delivery=steer (no queue wait)."""
        active = self._active_job
        sid = str(getattr(active, "sid", "") or "") if active else ""
        if not sid:
            sid = str(self.state.get("session_id") or "")
        if not sid:
            sid = await self._ensure_session()
        baseline_id = await self._latest_assistant_id(sid)
        if self._active_job is not None:
            # 当前任务还在运行，steer 会在模型下一次调用前送达，
            # 现有 _wait_for_reply 会以更早的 baseline 抓到新回复并推送。
            payload = f"【插话】{text}"
        else:
            payload = self._full_prompt(f"【插话】{text}")
        await self._oc_request(
            "POST",
            f"/api/session/{sid}/prompt",
            {"text": payload, "delivery": "steer"},
            timeout=30,
        )
        self.state["last_request"] = text
        self.state["last_request_at"] = int(time.time())
        self._save_state()
        if self._active_job is None:
            job = Job(
                umo=str(event.unified_msg_origin or ""),
                text=text,
                timeout=max(30, self._int_config("timeout_seconds", 900)),
                epoch=self._generation,
                sid=sid,
            )
            self._active_job = job
            self._active_stage = "插话处理中"

            async def _run_interject():
                try:
                    await self._deliver(job, sid, baseline_id)
                finally:
                    if self._active_job is job:
                        self._active_job = None
                        self._active_stage = ""

            task = asyncio.create_task(_run_interject())
            self._tasks.add(task)
            task.add_done_callback(self._tasks.discard)
        if silent:
            return ""
        return f"已插话到 OpenCode {self._session_label(sid)}，会在下一步生效；回复照常推送。"

    @filter.event_message_type(
        filter.EventMessageType.PRIVATE_MESSAGE | filter.EventMessageType.GROUP_MESSAGE
    )
    async def on_interject(self, event: AstrMessageEvent):
        """Handle bare --"..." interjections without needing bridge_all or #oc."""
        if not self._enabled() or not self._allowed(event):
            return
        try:
            if event.is_stopped():
                return
        except Exception:
            pass
        text = (event.get_message_str() or "").strip()
        payload = _parse_interject(text)
        if payload is None:
            return
        try:
            result = await self._interject(event, payload, silent=False)
            if result:
                yield event.plain_result(result)
        except Exception as exc:
            yield event.plain_result(f"插话失败：{exc}")

    @filter.event_message_type(
        filter.EventMessageType.PRIVATE_MESSAGE | filter.EventMessageType.GROUP_MESSAGE
    )
    @filter.command("oc")
    async def oc(self, event: AstrMessageEvent, args: GreedyStr):
        if not self._enabled():
            return await self._reply(event, "OpenCode 桥接已关闭。")
            return
        if not self._allowed(event):
            return await self._reply(event, "你没有权限使用 OpenCode 桥接。")
            return

        raw = (args or "").strip()
        parts = raw.split(None, 1)
        sub = parts[0].lower() if parts else ""
        rest = parts[1].strip() if len(parts) > 1 else ""

        interject = _parse_interject(raw)
        if interject is not None:
            return await self._reply(event, await self._interject(event, interject))
            return

        if not raw or sub in {"help", "帮助", "?"}:
            return await self._reply(event, HELP)
            return

        if sub in {"status", "状态", "progress", "进度"}:
            sid = str(self.state.get("session_id") or "")
            groups = self._queue_groups()
            lines = [f"OpenCode 会话：{self._session_label(sid)}"]
            if self._active_job:
                elapsed = time.monotonic() - self._active_job.queued_at
                active = f"当前任务：{self._active_stage}（{_duration(elapsed)}）"
                active_sid = str(getattr(self._active_job, "sid", "") or "")
                if active_sid:
                    active += f"\n任务所在会话：{self._session_label(active_sid)}"
                lines.append(active)
            else:
                lines.append("当前任务：无")
            if groups:
                lines.append("排队（每个对话单独计数）：")
                for jsid, count in groups.items():
                    if jsid:
                        label = self._session_label(jsid)
                        marker = "（当前）" if jsid == sid else ""
                    else:
                        label = "未绑定会话（发送时并入当前会话）"
                        marker = ""
                    lines.append(f"  {label}{marker}：{count} 个")
            else:
                lines.append("排队：0 个")
            last = str(self.state.get("last_result") or "暂无")
            last_at = self.state.get("last_result_at")
            last_time = (
                time.strftime("%H:%M:%S", time.localtime(last_at)) if last_at else "—"
            )
            lines.append(f"最近结果（{last_time}）：{last}")
            return await self._reply(event, "\n".join(lines))
            return

        if sub in {"list", "列表", "sessions", "会话"}:
            return await self._reply(event, await self._switch_session(rest))
            return

        if sub in {"switch", "切换", "use", "使用", "选择", "select"}:
            return await self._reply(event, await self._switch_session(rest))
            return

        if sub in {"result", "结果", "last"}:
            text = str(self.state.get("last_result") or "").strip()
            if not text:
                return await self._reply(event, "暂无最近结果。")
                return
            umo = str(event.unified_msg_origin or "")
            if await self._safe_push(umo, text, prefix="【上次结果】"):
                return await self._reply(event, "已重发最近一次结果。")
            else:
                return await self._reply(event, text)
            return

        if sub in {"答案", "answer", "答复"}:
            umo = str(event.unified_msg_origin or "")
            pending = self._pending_questions.get(umo)
            if not pending:
                return await self._reply(event, "当前没有待答复的问题。")
                return
            sid = str(pending.get("sid") or "")
            form = pending.get("form") or {}
            form_id = str(form.get("id") or "")
            if not sid or not form_id:
                self._pending_questions.pop(umo, None)
                return await self._reply(event, "待答复问题已失效。")
                return
            answer = self._parse_answer(rest, form)
            try:
                await self._oc_request(
                    "POST",
                    f"/api/session/{sid}/form/{form_id}/reply",
                    {"answer": answer},
                    timeout=15,
                )
                self._pending_questions.pop(umo, None)
                return await self._reply(event, "已提交答复，OpenCode 将继续执行。")
            except Exception as exc:
                return await self._reply(event, f"提交答复失败：{exc}")
            return

        if sub in {"new", "新建", "reset"}:
            old = str(self.state.get("session_id") or "")
            self._generation += 1
            self.state["session_epoch"] = self._generation
            cleared = self._clear_queue()
            self._pending_questions.clear()
            if self._active_job is not None:
                self._interrupt_requested = True
            if old:
                try:
                    await self._oc_request("DELETE", f"/api/session/{old}", timeout=15)
                except Exception as exc:
                    self.logger.info("删除旧 OpenCode 会话失败: %s", exc)
            self.state.pop("session_id", None)
            self.state.pop("last_result", None)
            self._save_state()
            try:
                sid = await self._ensure_session()
                try:
                    await self._list_sessions()
                except Exception as exc:
                    self.logger.debug("新建会话后刷新列表失败: %s", exc)
                extra = f"；已清理 {cleared} 个排队任务" if cleared else ""
                return await self._reply(event, 
                    f"已新建 OpenCode 会话：{self._session_label(sid)}{extra}"
                )
            except Exception as exc:
                return await self._reply(event, f"新建会话失败：{exc}")
            return

        if sub in {"stop", "停止", "interrupt"}:
            sid = str(getattr(self._active_job, "sid", "") or "") if self._active_job else ""
            if not sid:
                sid = str(self.state.get("session_id") or "")
            if not sid:
                return await self._reply(event, "当前没有 OpenCode 会话。")
                return
            try:
                await self._oc_request("POST", f"/api/session/{sid}/interrupt", timeout=15)
            except Exception as exc:
                self.logger.info("请求 OpenCode 中断失败: %s", exc)
            cleared = self._clear_queue()
            self._pending_questions.clear()
            if self._active_job is not None:
                self._interrupt_requested = True
            extra = f"，并清空 {cleared} 个排队任务" if cleared else ""
            return await self._reply(event, f"已请求中断 OpenCode 当前任务{extra}。")
            return

        if sub in {"test", "检测", "check", "检查"}:
            # 手动触发模型检测，尝试创建临时会话
            try:
                # 先尝试默认模型（opencode/BIG PICKLE）
                test_payload = {"title": "OpenCode 检测"}
                try:
                    result = await self._oc_request("POST", "/api/session", test_payload, timeout=15)
                    if result:
                        return await self._reply(event, "✅ 默认模型（opencode/BIG PICKLE）可用。")
                        # 清理临时会话
                        sid = str((result or {}).get("data", {}).get("id") or "")
                        if sid:
                            await self._oc_request("DELETE", f"/api/session/{sid}", timeout=5)
                except Exception as default_exc:
                    # 默认模型失败，尝试备用模型
                    return await self._reply(event, f"❌ 默认模型不可用：{str(default_exc)[:100]}")
                    try:
                        fallback_payload = test_payload.copy()
                        fallback_model = self._normalize_model_name("sensenova/6.7-flash-lite")
                        fallback_payload["model"] = fallback_model
                        result = await self._oc_request("POST", "/api/session", fallback_payload, timeout=15)
                        if result:
                            return await self._reply(event, f"✅ 备用模型（{fallback_model}）可用。")
                            # 清理临时会话
                            sid = str((result or {}).get("data", {}).get("id") or "")
                            if sid:
                                await self._oc_request("DELETE", f"/api/session/{sid}", timeout=5)
                        else:
                            return await self._reply(event, "❌ 备用模型也失败。")
                    except Exception as fallback_exc:
                        return await self._reply(event, f"❌ 备用模型也不可用：{str(fallback_exc)[:100]}")
            except Exception as exc:
                return await self._reply(event, f"检测失败：{exc}")
            return

        message = rest if rest else raw
        return await self._reply(event, self._enqueue_request(event, message))

    # ---------- LLM tools ----------
    # 所有工具复用命令处理器，权限检查与 #oc 完全一致。

    @llm_tool(name="oc_status")
    async def tool_oc_status(self, event: AstrMessageEvent):
        """查看 OpenCode 桥接会话、排队数量、当前进度和最近结果。"""
        token = _OC_TOOL_MODE.set(True)
        try:
            return await self.oc(event, GreedyStr("status"))
        finally:
            _OC_TOOL_MODE.reset(token)

    @llm_tool(name="oc_sessions")
    async def tool_oc_sessions(self, event: AstrMessageEvent):
        """列出可切换的 OpenCode 会话（序号、标题、最近更新时间）。"""
        token = _OC_TOOL_MODE.set(True)
        try:
            return await self.oc(event, GreedyStr("list"))
        finally:
            _OC_TOOL_MODE.reset(token)

    @llm_tool(name="oc_switch")
    async def tool_oc_switch(self, event: AstrMessageEvent, target: str):
        """按序号或标题关键字切换后续消息使用的 OpenCode 会话，不停止当前任务。

        Args:
            target(string): 会话序号（如 2）或标题关键字（如 AstrBot）。
        """
        token = _OC_TOOL_MODE.set(True)
        try:
            return await self.oc(event, GreedyStr(f"switch {target}"))
        finally:
            _OC_TOOL_MODE.reset(token)

    @llm_tool(name="oc_result")
    async def tool_oc_result(self, event: AstrMessageEvent):
        """把最近一次 OpenCode 结果重新推送到当前会话。"""
        token = _OC_TOOL_MODE.set(True)
        try:
            return await self.oc(event, GreedyStr("result"))
        finally:
            _OC_TOOL_MODE.reset(token)

    @llm_tool(name="oc_new")
    async def tool_oc_new(self, event: AstrMessageEvent):
        """新建 OpenCode 会话，清空当前上下文与排队任务。"""
        token = _OC_TOOL_MODE.set(True)
        try:
            return await self.oc(event, GreedyStr("new"))
        finally:
            _OC_TOOL_MODE.reset(token)

    @llm_tool(name="oc_stop")
    async def tool_oc_stop(self, event: AstrMessageEvent):
        """中断 OpenCode 正在执行的任务并清空排队任务。"""
        token = _OC_TOOL_MODE.set(True)
        try:
            return await self.oc(event, GreedyStr("stop"))
        finally:
            _OC_TOOL_MODE.reset(token)

    @llm_tool(name="oc_help")
    async def tool_oc_help(self, event: AstrMessageEvent):
        """查看 OpenCode 桥接命令用法。"""
        token = _OC_TOOL_MODE.set(True)
        try:
            return await self.oc(event, GreedyStr("help"))
        finally:
            _OC_TOOL_MODE.reset(token)

    @llm_tool(name="oc_ask")
    async def tool_oc_ask(self, event: AstrMessageEvent, message: str):
        """把一条任务交给本机 OpenCode 编码助手处理。

        Args:
            message(string): 要交给 OpenCode 处理的任务内容。
        """
        token = _OC_TOOL_MODE.set(True)
        try:
            return await self.oc(event, GreedyStr(message))
        finally:
            _OC_TOOL_MODE.reset(token)

    @llm_tool(name="oc_interject")
    async def tool_oc_interject(self, event: AstrMessageEvent, message: str):
        """在当前任务运行时插话，内容会在 OpenCode 下一步立刻生效，无需排队。

        Args:
            message(string): 要插话的内容。
        """
        # 插话结果只返回给模型，不再直接发到聊天
        return await self._interject(event, message)

    @filter.event_message_type(filter.EventMessageType.PRIVATE_MESSAGE)
    async def on_private_message(self, event: AstrMessageEvent):
        """可选透明桥接：开启 bridge_all 后，普通私聊消息也进入同一会话队列。"""
        if not self._enabled() or not self._allowed(event):
            return
        try:
            if event.is_stopped():
                return
        except Exception:
            pass
        if not _as_bool(self.config.get("bridge_all", False), False):
            return
        text = (event.get_message_str() or "").strip()
        if not text or text.startswith(("/", "#")):
            return
        if _parse_interject(text) is not None:
            return  # 插话由 on_interject 处理，避免重复入队
        try:
            self._enqueue_request(event, text, silent=True)
        except Exception as exc:
            yield event.plain_result(f"提交给 OpenCode 失败：{exc}")
