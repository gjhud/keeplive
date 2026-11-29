import asyncio
import base64
import hashlib
import hmac
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

import aiohttp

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
#oc status      查看会话、排队、当前进度与最近结果
#oc stop        中断当前任务并清空排队任务
#oc new         新建会话，清空上下文
#oc 答案 <内容>  答复 OpenCode 提出的阻塞式问题（需开启 question_forward）
#oc help        显示本帮助

交流约定：默认中文；结论先行，再给解释与细节；长任务分多条消息主动汇报进度与下一步，
不要只在最后回复一次；默认零提问，缺信息自行决策并直接推进。
开启 question_forward 后，只有必要的阻塞式问题会以「需答复」发到 QQ，答复后任务继续。
 输出图片配色：进度/完成汇报白底黑字，【需答复】问题红底白字，渲染按前缀自动识别。"""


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
    queued_at: float = field(default_factory=time.monotonic)
    pushed_ids: set = field(default_factory=set)
    final_pushed: bool = False
    progress_at: float = 0.0
    progress_sig: tuple = None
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
    "v1.6.1",
)
class OpenCodeBridge(Star):
    def __init__(self, context, config=None):
        super().__init__(context, config)
        self.config = config or {}
        self.data_dir = Path(__file__).resolve().parents[2] / "plugin_data" / "opencode_bridge"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.state_file = self.data_dir / "state.json"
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

    async def _oc_request(self, method: str, path: str, payload=None, timeout: int = 60):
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
            "普通进度与完成汇报使用白底黑字；以【需答复】开头的阻塞式问题使用红底白字；"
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

    async def _submit(self, text: str) -> tuple[str, str]:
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
        seconds = self._int_config("progress_seconds", 30)
        delay = self._int_config("progress_delay", 20)
        if seconds <= 0 or elapsed < delay:
            return
        now = time.monotonic()
        if getattr(job, "progress_at", 0) and now - job.progress_at < seconds:
            return
        if getattr(job, "progress_sig", None) == signature:
            return

        running, total = self._tool_activity(messages)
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

    async def _wait_for_reply(self, job: Job, sid: str, baseline_id: str):
        timeout = job.timeout
        started = time.monotonic()
        deadline = started + timeout
        final_text = ""
        latest_text = ""
        stream_steps = _as_bool(self.config.get("stream_steps", True), True)

        while time.monotonic() < deadline:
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
                # 每个完成的文本轮次立刻推一条，用户不用等任务结束也能看到多次回复。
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
            await self._progress(job, time.monotonic() - started, signature, messages)
            await asyncio.sleep(POLL_SECONDS)

        if latest_text:
            return latest_text + "\n\n（任务超时，以上为当前进展）"
        raise TimeoutError(f"OpenCode 在 {timeout} 秒内没有返回新回复")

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
            # 逐条推送模式下最终轮次已经发过了，避免重复发同一条。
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

    def _ensure_worker(self) -> None:
        if self._worker_task is None or self._worker_task.done():
            self._worker_task = asyncio.create_task(self._worker_loop())
            self._tasks.add(self._worker_task)

    def _enqueue(self, job: Job) -> int:
        self._ensure_worker()
        self._queue.put_nowait(job)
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
        return count

    async def _worker_loop(self) -> None:
        while True:
            job = await self._queue.get()
            self._active_job = job
            self._active_stage = "准备中"
            try:
                if job.epoch != self._generation:
                    continue
                sid, baseline_id = await self._submit(job.text)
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

    # ---------- commands ----------

    def _enqueue_request(self, event: AstrMessageEvent, text: str, silent: bool = False) -> str:
        timeout = max(30, self._int_config("timeout_seconds", 900))
        job = Job(
            umo=str(event.unified_msg_origin or ""),
            text=text,
            timeout=timeout,
            epoch=self._generation,
        )
        position = self._enqueue(job)
        self.state["last_request"] = text
        self.state["last_request_at"] = int(time.time())
        self._save_state()
        if silent:
            return ""
        sid = str(self.state.get("session_id") or "未建立")[:16]
        if position > 1 and _as_bool(self.config.get("queue_notice", True), True):
            return f"已排队第 {position} 位，前面任务完成后自动执行。可用 #oc status 查看。"
        return f"已交给 OpenCode（会话 {sid}…），完成后自动推送回复；进度可用 #oc status 查看。"

    async def _interject(
        self, event: AstrMessageEvent, text: str, silent: bool = False
    ) -> str:
        """Deliver a mid-task interjection via delivery=steer (no queue wait)."""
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
        return f"已插话到 OpenCode 会话 {sid[:16]}…，会在下一步生效；回复照常推送。"

    @filter.event_message_type(
        filter.EventMessageType.PRIVATE_MESSAGE | filter.EventMessageType.GROUP_MESSAGE
    )
    async def on_interject(self, event: AstrMessageEvent):
        """Handle bare --"..." interjections without needing bridge_all or #oc."""
        if not self._enabled() or not self._allowed(event):
            return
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
            yield event.plain_result("OpenCode 桥接已关闭。")
            return
        if not self._allowed(event):
            yield event.plain_result("你没有权限使用 OpenCode 桥接。")
            return

        raw = (args or "").strip()
        parts = raw.split(None, 1)
        sub = parts[0].lower() if parts else ""
        rest = parts[1].strip() if len(parts) > 1 else ""

        interject = _parse_interject(raw)
        if interject is not None:
            yield event.plain_result(await self._interject(event, interject))
            return

        if not raw or sub in {"help", "帮助", "?"}:
            yield event.plain_result(HELP)
            return

        if sub in {"status", "状态", "progress", "进度"}:
            sid = str(self.state.get("session_id") or "未建立")[:16]
            queued = self._queue.qsize()
            if self._active_job:
                elapsed = time.monotonic() - self._active_job.queued_at
                active = f"当前任务：{self._active_stage}（{_duration(elapsed)}）"
            else:
                active = "当前任务：无"
            last = str(self.state.get("last_result") or "暂无")
            last_at = self.state.get("last_result_at")
            last_time = (
                time.strftime("%H:%M:%S", time.localtime(last_at)) if last_at else "—"
            )
            yield event.plain_result(
                f"OpenCode 会话：{sid}\n{active}\n排队：{queued}\n"
                f"最近结果（{last_time}）：{last}"
            )
            return

        if sub in {"result", "结果", "last"}:
            text = str(self.state.get("last_result") or "").strip()
            if not text:
                yield event.plain_result("暂无最近结果。")
                return
            umo = str(event.unified_msg_origin or "")
            if await self._safe_push(umo, text, prefix="【上次结果】"):
                yield event.plain_result("已重发最近一次结果。")
            else:
                yield event.plain_result(text)
            return

        if sub in {"答案", "answer", "答复"}:
            umo = str(event.unified_msg_origin or "")
            pending = self._pending_questions.get(umo)
            if not pending:
                yield event.plain_result("当前没有待答复的问题。")
                return
            sid = str(pending.get("sid") or "")
            form = pending.get("form") or {}
            form_id = str(form.get("id") or "")
            if not sid or not form_id:
                self._pending_questions.pop(umo, None)
                yield event.plain_result("待答复问题已失效。")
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
                yield event.plain_result("已提交答复，OpenCode 将继续执行。")
            except Exception as exc:
                yield event.plain_result(f"提交答复失败：{exc}")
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
                extra = f"；已清理 {cleared} 个排队任务" if cleared else ""
                yield event.plain_result(f"已新建 OpenCode 会话：{sid}{extra}")
            except Exception as exc:
                yield event.plain_result(f"新建会话失败：{exc}")
            return

        if sub in {"stop", "停止", "interrupt"}:
            sid = str(self.state.get("session_id") or "")
            if not sid:
                yield event.plain_result("当前没有 OpenCode 会话。")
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
            yield event.plain_result(f"已请求中断 OpenCode 当前任务{extra}。")
            return

        message = rest if rest else raw
        yield event.plain_result(self._enqueue_request(event, message))

    # ---------- LLM tools ----------
    # 所有工具复用命令处理器，权限检查与 #oc 完全一致。

    @llm_tool(name="oc_status")
    async def tool_oc_status(self, event: AstrMessageEvent):
        """查看 OpenCode 桥接会话、排队数量、当前进度和最近结果。"""
        async for result in self.oc(event, GreedyStr("status")):
            yield result

    @llm_tool(name="oc_result")
    async def tool_oc_result(self, event: AstrMessageEvent):
        """把最近一次 OpenCode 结果重新推送到当前会话。"""
        async for result in self.oc(event, GreedyStr("result")):
            yield result

    @llm_tool(name="oc_new")
    async def tool_oc_new(self, event: AstrMessageEvent):
        """新建 OpenCode 会话，清空当前上下文与排队任务。"""
        async for result in self.oc(event, GreedyStr("new")):
            yield result

    @llm_tool(name="oc_stop")
    async def tool_oc_stop(self, event: AstrMessageEvent):
        """中断 OpenCode 正在执行的任务并清空排队任务。"""
        async for result in self.oc(event, GreedyStr("stop")):
            yield result

    @llm_tool(name="oc_help")
    async def tool_oc_help(self, event: AstrMessageEvent):
        """查看 OpenCode 桥接命令用法。"""
        async for result in self.oc(event, GreedyStr("help")):
            yield result

    @llm_tool(name="oc_ask")
    async def tool_oc_ask(self, event: AstrMessageEvent, message: str):
        """把一条任务交给本机 OpenCode 编码助手处理。

        Args:
            message(string): 要交给 OpenCode 处理的任务内容。
        """
        async for result in self.oc(event, GreedyStr(message)):
            yield result

    @llm_tool(name="oc_interject")
    async def tool_oc_interject(self, event: AstrMessageEvent, message: str):
        """在当前任务运行时插话，内容会在 OpenCode 下一步立刻生效，无需排队。

        Args:
            message(string): 要插话的内容。
        """
        yield event.plain_result(await self._interject(event, message))

    @filter.event_message_type(filter.EventMessageType.PRIVATE_MESSAGE)
    async def on_private_message(self, event: AstrMessageEvent):
        """可选透明桥接：开启 bridge_all 后，普通私聊消息也进入同一会话队列。"""
        if not self._enabled() or not self._allowed(event):
            return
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
