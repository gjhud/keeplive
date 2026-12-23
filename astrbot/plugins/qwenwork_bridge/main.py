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

# 工具调用标记：True 时 _reply 直接返回纯文本给 LLM，不再返回 MessageEventResult
# （后者会被 AstrBot 直接发到聊天，导致工具返回值恒为空）。

from astrbot.api import llm_tool, logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Star, register
from astrbot.core.star.filter.command import GreedyStr

# 同目录的按需子代理模块。用文件路径直接加载，不依赖包上下文或 sys.path，
# 这样无论是 AstrBot 以顶层模块方式拉起，还是按包导入，都能拿到。
import importlib.util as _ilu
import os as _os

_qw_mod_path = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "qwen_subagent.py")
_spec = _ilu.spec_from_file_location("qwenwork_qwen_subagent", _qw_mod_path)
qwen_subagent = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(qwen_subagent)
del _ilu, _os, _spec

import contextvars

# 工具模式标记。星命令签名里的非 event 参数都会被框架当命令行参数解析，
# bool 型 tool_mode 收到字符串会报"参数类型错误"，因此从签名中移除，
# 改用 ContextVar 区分"llm_tool 调用"与"用户发指令"。做法同 opencode_bridge。
_QW_TOOL_MODE = contextvars.ContextVar("qw_tool_mode", default=False)

DEFAULT_SERVICE_URL = "http://127.0.0.1:4096"

DEFAULT_LOCATION = r"C:\Users\Administrator\Documents\默认项目"
DEFAULT_ALLOWED = ["9409958429924D11CEF91CC938C59FE5"]
DEFAULT_TITLE = "AstrBot ↔ 千问"
DEFAULT_AGENT = "qwenwork"
PUSH_LIMIT = 0
QUESTION_MARKER = "【需答复】"
PERMISSION_MARKER = "【需授权】"
MESSAGE_LOOKBACK = 100
POLL_SECONDS = 2

# 千问办公桌面端为每个工作区生成 launch-config；插件把它同步成引擎可读取的 XDG 配置，
# 这样通过 HTTP 新建的会话才能解析出千问的模型与 Agent（zai/glm、openai-compatible/flash 等）。
#
# 工作区 ID 不写死：桌面端每换一个工作区/会话就会换一个新的随机 ID
# （形如 mxwjuqdtll67rl8y / mxwoggawn5113z3l），写死会在换会话后立刻失效。
# 这里只写到 flash-cli/config 这一层，具体哪个子目录由 _latest_launch_config()
# 递归扫描并按 mtime 取最新，等价于"永远用桌面端最近一次生成的配置"。
LAUNCH_CONFIG_ROOT = (
    Path.home()
    / ".qwenworkcn"
    / ".harness"
    / "flash-cli"
    / "config"
)
# 引擎 XDG 配置路径不能钉死在某个工作区下：桌面端换会话就换目录。
# 所以它由 _engine_config_file() 在运行时按最新的工作区目录算出来。
ENGINE_CONFIG_RELPATH = Path("xdg-config") / "qwenwork" / "opencode.json"
ENGINE_PROCESS_NAME = "qwenworkcn.exe"
# 这些采样参数由桌面端按模型托管，HTTP 直传会被推理服务拒绝（protocol-owned field）。
STRIP_MODEL_OPTIONS = ("temperature", "topP", "topK")
# 同步后的配置摘要保存在这里，源文件没变就不重复写盘。
SYNC_MARK = "engine_config_sha"

HELP = """千问桥接（我 = 本机千问办公 QwenWork）
#qw <内容>      把内容交给我处理，完成后自动推送回复
--"内容"        插话：不等当前任务结束，立刻把内容插到我的下一步（私聊直发或 #qw --"内容"）
#qw result      重发最近一次结果
#qw status      查看各对话队列（每个对话单独计数）、当前进度与最近结果
#qw list        列出会话（序号 + 标题），当前会话用 ● 标记
#qw switch <序号|标题>  只切换后续消息的会话，不停止当前任务
#qw stop        中断当前任务并清空排队任务
#qw new         新建会话，清空上下文
#qw 答案 <内容>  答复我提出的阻塞式问题（需开启 question_forward）
#qw 允许 [once|always]  放行当前等待授权的操作（默认 once）
#qw 拒绝        拒绝当前等待授权的操作
#qw help        显示本帮助

交流约定：默认中文；结论先行，再给解释与细节；长任务分多条消息主动汇报进度与下一步，
不要只在最后回复一次；默认零提问，缺信息自行决策并直接推进。
开启 question_forward 后，只有必要的阻塞式问题会以「需答复」发到 QQ，答复后任务继续。
 输出图片配色：进度/完成汇报白底黑字，【需答复】问题白底黑字+红色边框提醒，渲染按前缀自动识别。"""


class StaleSessionError(Exception):
    """任务所属会话已被 #qw new 取代。"""


class InterruptedError(Exception):
    """任务被 #qw stop 中断。"""


class EngineUnavailableError(Exception):
    """千问引擎未运行或模型配置未就绪，需要给出可操作的提示。"""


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
    pushed_permissions: set = field(default_factory=set)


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


def _location_dir(item: dict) -> str:
    return str(((item or {}).get("location") or {}).get("directory") or "")


@register(
    "qwenwork_bridge",
    "千问桥接",
    "让 AstrBot 的 QQ 消息进入本机千问办公（QwenWork）助手的独立会话，并把回复与进度推回 QQ",
    "v1.0.2",
)
class QwenWorkBridge(Star):
    def _id_probe(self, tag):
        import time as _t, os as _o
        try:
            with open('C:\\Users\\Administrator\\Documents\\默认项目\\data\\temp\\qw_id_probe.log', "a", encoding="utf-8") as _f:
                _f.write("%s [%s] id(self)=%d id(cls)=%d cls=%s pid=%d\n" % (
                    _t.strftime("%H:%M:%S"), tag, id(self),
                    id(type(self)), type(self).__name__, _o.getpid()))
        except Exception:
            pass
    def __init__(self, context, config=None):
        super().__init__(context, config)
        self.config = config or {}
        self.data_dir = Path(__file__).resolve().parents[2] / "plugin_data" / "qwenwork_bridge"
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
        self._pending_permissions: dict[str, dict] = {}
        self._session = None
        self._tasks = set()
        self._service_url_cache = None
        self._restore_queue()
        self._id_probe("init")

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
            self.logger.warning("保存千问桥接状态失败: %s", exc)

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

    def _int_config(self, key: str, default: int) -> int:
        try:
            return int(self.config.get(key, default))
        except (TypeError, ValueError):
            return default

    # ---------- service discovery ----------

    async def _resolve_service_url(self) -> str:
        self._id_probe("resolve")
        """按可靠性从高到低：固定配置 → launch-config 自带的 baseURL → 扫描进程端口。

        健康探针见 _probe_health：401 也算"活着"（路径存在只是要认证），
        只有连不上或 404 才算不可用。
        """
        configured = str(self.config.get("service_url") or "").strip()
        candidates = []
        if configured:
            candidates.append(configured.rstrip("/"))
        # 桌面端在 launch-config 里写死了它自己用的引擎地址，这是最可靠的一级。
        for url in self._base_urls_from_launch_config():
            candidates.append(url.rstrip("/"))
        candidates.append(DEFAULT_SERVICE_URL)
        for url in candidates:
            try:
                if await self._probe_health(url):
                    self._service_url_cache = url
                    return url
            except Exception:
                continue
        discovered = await asyncio.to_thread(self._discover_service_url)
        if discovered:
            self._service_url_cache = discovered
            return discovered
        raise EngineUnavailableError(
            "连不上千问引擎：请确认千问办公桌面端已打开（插件会自动发现其端口），"
            "或在配置里把 service_url 固定为引擎监听地址。"
        )

    def _base_urls_from_launch_config(self) -> list[str]:
        """收集所有工作区 launch-config 里声明的 baseURL，去重后按新到旧返回。

        桌面端给每个 provider 都写了 options.baseURL，例如
        http://127.0.0.1:56322/v1。这些端口是桌面端自己起的，比盲扫更准。
        注意它是 /v1 结尾的模型代理地址，去掉 /v1 后才是服务根。
        """
        found: list[str] = []
        try:
            sources = sorted(
                LAUNCH_CONFIG_ROOT.glob("*/launch-config/*.json"),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
        except Exception as exc:
            self.logger.debug("读取千问 launch-config 失败: %s", exc)
            return found
        for source in sources:
            try:
                config = json.loads(source.read_text(encoding="utf-8-sig"))
            except Exception:
                continue
            for provider in (config.get("provider") or {}).values():
                if not isinstance(provider, dict):
                    continue
                base = str(((provider.get("options") or {}).get("baseURL") or "")).strip()
                if not base:
                    continue
                base = base.rstrip("/")
                if base.endswith("/v1"):
                    base = base[: -len("/v1")]
                if base not in found:
                    found.append(base)
        return found

    def _discover_service_url(self) -> str | None:
        """在工作线程里找 opencode 服务层地址。

        两级：先试 launch-config 里声明的端口，再扫 qwenworkcn.exe 进程
        实际监听的端口。判定用 _probe_alive（状态码分类），不依赖 /global/health。
        """
        import urllib.request

        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        # 一级：launch-config 声明的 baseURL（最准，桌面端自己写的）
        for base in self._base_urls_from_launch_config():
            for url in (base, base + "/v1"):
                if self._probe_alive(opener, url):
                    self.logger.info("千问引擎地址自动发现: %s", url)
                    return url

        # 二级：扫描 qwenworkcn.exe 监听的回环端口
        ports: list[int] = []
        try:
            import psutil  # AstrBot 自带
            for proc in psutil.process_iter(["pid", "name"]):
                if str((proc.info or {}).get("name") or "").lower() != ENGINE_PROCESS_NAME:
                    continue
                try:
                    for conn in proc.net_connections(kind="tcp"):
                        if conn.status != psutil.CONN_LISTEN or not conn.laddr:
                            continue
                        if str(conn.laddr.ip) not in ("127.0.0.1", "::1"):
                            continue
                        if conn.laddr.port not in ports:
                            ports.append(conn.laddr.port)
                except Exception:
                    continue
        except Exception as exc:
            self.logger.debug("扫描千问引擎端口失败: %s", exc)
            return None

        for port in ports:
            url = f"http://127.0.0.1:{port}"
            if self._probe_alive(opener, url):
                self.logger.info("千问引擎地址自动发现: %s", url)
                return url
        return None

    @staticmethod
    def _probe_alive(opener, url: str) -> bool:
        """同步版健康探针：路径存在且服务在跑即算活着（401/403 也算）。"""
        import urllib.error

        try:
            with opener.open(urllib.request.Request(url + PROBE_PATH), timeout=2) as resp:
                return resp.status in ALIVE_STATUS
        except urllib.error.HTTPError as exc:
            # 401/403 也算活着，urllib 会把它们当异常抛出来
            return exc.code in ALIVE_STATUS
        except Exception:
            return False

    def _http(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(trust_env=False)
        return self._session

    # opencode 服务层的探测路径。/global/health 在千问办公实际起的服务上并不存在
    # （实测各端口一律 404），用它做探针会让"发现"永远失败。
    # 换成 /api/session：opencode 服务层一定注册了这个路由。
    PROBE_PATH = "/api/session"
    # 未认证请求返回 401/403 说明路径存在、服务在跑，只是要鉴权 —— 同样算"活着"。
    # 只有 404（路由不存在，说明打到了模型代理或前端这类非服务层）才算不可用。
    ALIVE_STATUS = (200, 401, 403)

    async def _probe_health(self, url: str) -> bool:
        """探测 url 是不是活着的 opencode 服务层。

        判定依据是状态码分类，而不是"必须 200 且 healthy=true"：
        千问办公没有对外暴露 /global/health，但 /api/session 路由一定存在，
        未带凭据时它返回 401。所以 200/401/403 都算活着。
        """
        try:
            async with self._http().get(
                url + PROBE_PATH, timeout=aiohttp.ClientTimeout(total=3)
            ) as resp:
                await resp.read()
                return resp.status in ALIVE_STATUS
        except Exception:
            return False

    async def stop(self):
        if self._session and not self._session.closed:
            await self._session.close()
        for task in list(self._tasks):
            task.cancel()

    async def terminate(self):
        """AstrBot 卸载/重载插件时调用，避免遗留未关闭的会话与后台任务。"""
        await self.stop()

    # ---------- engine config sync ----------

    def _latest_launch_config(self) -> Path | None:
        """按 mtime 取桌面端最近一次生成的 launch-config。

        跨工作区扫描：launch-config 挂在"工作区 ID/launch-config/"下，
        工作区 ID 是随机的且会随会话更换，所以用 */launch-config/*.json
        递归匹配，永远取最新的那一份。
        """
        try:
            sources = sorted(
                LAUNCH_CONFIG_ROOT.glob("*/launch-config/*.json"),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
        except Exception as exc:
            self.logger.debug("读取千问 launch-config 失败: %s", exc)
            return None
        return sources[0] if sources else None

    def _engine_config_file(self) -> Path:
        """引擎 XDG 配置路径，跟随最新工作区目录（不能钉死在固定 ID 下）。"""
        latest = self._latest_launch_config()
        base = latest.parent.parent if latest else LAUNCH_CONFIG_ROOT
        return base / ENGINE_CONFIG_RELPATH

    def _sync_engine_config(self) -> None:
        """把桌面端生成的 launch-config 同步到引擎 XDG 配置，让新建会话能解析千问模型。

        桌面端会在自己的运行结束后清理该文件，所以每次建会话前都按最新源文件重写；
        模型采样参数会被剔除，避免被推理服务拒绝。
        """
        source = self._latest_launch_config()
        if not source:
            self.logger.debug("未找到千问 launch-config，跳过引擎配置同步")
            return
        # 目标路径随最新工作区走；桌面端会清理自己的临时目录，
        # 所以每次都用最新的源文件重算目标，不缓存成固定常量。
        target = self._engine_config_file()
        try:
            raw = source.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            if (
                target.exists()
                and self.state.get(SYNC_MARK) == digest
            ):
                return
            config = json.loads(raw.decode("utf-8-sig"))
            self._strip_sampling_options(config)
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_name(target.name + ".tmp")
            tmp.write_text(
                json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            tmp.replace(target)
            self.state[SYNC_MARK] = digest
            self._save_state()
            self.logger.info("已同步千问引擎配置: %s", target)
        except Exception as exc:
            self.logger.warning("同步千问引擎配置失败: %s", exc)

    @staticmethod
    def _strip_sampling_options(config: dict) -> None:
        for provider in (config.get("provider") or {}).values():
            if not isinstance(provider, dict):
                continue
            for model in (provider.get("models") or {}).values():
                if isinstance(model, dict) and isinstance(model.get("options"), dict):
                    for key in STRIP_MODEL_OPTIONS:
                        model["options"].pop(key, None)

    def _model_from_config(self) -> dict | None:
        """从 launch-config 读取默认模型（provider/model），可被插件配置覆盖。"""
        override = str(self.config.get("model") or "").strip()
        if override:
            provider_id, _, model_id = override.partition("/")
            if model_id:
                return {"providerID": provider_id, "id": model_id}
        source = self._latest_launch_config()
        if not source:
            return None
        try:
            config = json.loads(source.read_text(encoding="utf-8-sig"))
            value = str(config.get("model") or "")
            provider_id, _, model_id = value.partition("/")
            if provider_id and model_id:
                return {"providerID": provider_id, "id": model_id}
        except Exception as exc:
            self.logger.debug("读取千问默认模型失败: %s", exc)
        return None

    # ---------- engine API ----------

    async def _api(
        self,
        method: str,
        path: str,
        payload=None,
        timeout: int = 60,
    ):
        base = await self._resolve_service_url()
        try:
            async with self._http().request(
                method,
                base + path,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=aiohttp.ClientTimeout(total=timeout),
            ) as resp:
                text = await resp.text()
                if resp.status >= 400:
                    raise RuntimeError(f"千问引擎 {resp.status}: {text[:300]}")
                return json.loads(text) if text else None
        except aiohttp.ClientError as exc:
            raise EngineUnavailableError(
                f"无法连接千问引擎（{base}）：{exc}。请确认千问办公桌面端已打开。"
            ) from exc

    async def _ensure_session(self) -> str:
        self._sync_engine_config()
        sid = str(self.state.get("session_id") or "")
        if sid:
            try:
                await self._api("GET", f"/api/session/{sid}", timeout=15)
                return sid
            except Exception as exc:
                self.logger.info("千问旧会话不可用，准备新建: %s", exc)

        payload = {"title": str(self.config.get("title") or DEFAULT_TITLE)}
        agent = str(self.config.get("agent") or DEFAULT_AGENT).strip()
        if agent:
            payload["agent"] = agent
        model = self._model_from_config()
        if model:
            payload["model"] = model
        location = str(self.config.get("location") or "").strip()
        if location:
            payload["location"] = {"directory": location}
        try:
            result = await self._api("POST", "/api/session", payload, timeout=30)
        except RuntimeError as exc:
            if "403" in str(exc):
                raise EngineUnavailableError(
                    "千问引擎拒绝了新建会话（403），请确认插件指向的是千问办公桌面端的引擎地址。"
                ) from exc
            raise
        data = (result or {}).get("data") or {}
        sid = str(data.get("id") or "")
        if not sid:
            raise RuntimeError("千问没有返回会话 ID")
        if not str(data.get("agent") or ""):
            self.logger.warning("千问会话未绑定 Agent，请在配置里检查 agent 项")
        self.state["session_id"] = sid
        self._save_state()
        self.logger.info("千问会话已建立: %s", sid)
        return sid

    async def _assistant_messages(self, sid: str, limit: int = MESSAGE_LOOKBACK) -> list:
        result = await self._api(
            "GET",
            f"/api/session/{sid}/message?limit={limit}&order=desc",
            timeout=20,
        )
        data = (result or {}).get("data")
        return [m for m in data if isinstance(m, dict) and m.get("type") == "assistant"]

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
        self._id_probe("list_sessions")
        """拉取顶层会话（排除子代理），按最近更新排序并缓存为序号列表。"""
        result = await self._api("GET", "/api/session", timeout=20)
        data = (result or {}).get("data")
        sessions = []
        if isinstance(data, list):
            for item in data:
                if not isinstance(item, dict) or not str(item.get("id") or ""):
                    continue
                if item.get("parentID"):
                    continue
                sessions.append(item)
        location = str(self.config.get("location") or "").strip().lower()
        if location:
            same = [
                item
                for item in sessions
                if _location_dir(item).strip().lower().rstrip("\\/")
                == location.rstrip("\\/")
            ]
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
                    "directory": _location_dir(item),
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
        lines.append("发送 #qw switch 序号 或 #qw switch 标题关键字 切换；● 为当前会话。")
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
                f"{choices.index(item) + 1}.{item.get('title')}" for item in partial[:6]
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
            try:
                choices = await self._list_sessions()
            except Exception as exc:
                return f"读取会话列表失败：{exc}"
            chosen, error = self._match_session(choices, raw)
        if chosen is None:
            return f"{error}。可发送 #qw list 查看最新列表。"

        sid = str(chosen.get("id") or "")
        try:
            result = await self._api("GET", f"/api/session/{sid}", timeout=15)
        except Exception as exc:
            return f"该会话不可用（可能已删除）：{exc}。可发送 #qw list 刷新。"
        data = (result or {}).get("data") or {}
        title = self._clean_title(data.get("title") or chosen.get("title"))
        current = str(self.state.get("session_id") or "")
        if sid == current:
            return f"当前已经是：{title}（{self._short_sid(sid)}）"

        self.state["session_id"] = sid
        try:
            await self._list_sessions()
        except Exception as exc:
            self.logger.debug("切换会话后刷新列表失败: %s", exc)
        self._save_state()
        return f"已切换到会话：{title}（{self._short_sid(sid)}）。\n后续 #qw 消息都会发到这里。"

    # ---------- prompt ----------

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
                await self._api("GET", f"/api/session/{sid}", timeout=15)
            except Exception as exc:
                self.logger.info("任务指定的千问会话不可用，改用当前会话: %s", exc)
                sid = ""
        if not sid:
            sid = await self._ensure_session()
        baseline_id = await self._latest_assistant_id(sid)
        try:
            await self._api(
                "POST",
                f"/api/session/{sid}/prompt",
                {"prompt": {"text": self._full_prompt(text)}, "delivery": "queue"},
                timeout=30,
            )
        except RuntimeError as exc:
            message = str(exc)
            if "Model unavailable" in message:
                raise EngineUnavailableError(
                    "千问引擎还没有加载千问的模型配置（该工作目录的实例可能早于插件启动）。"
                    "请重启千问办公桌面端后重试；或把 location 换成一个新建的目录。"
                ) from exc
            raise
        return sid, baseline_id


    # ---------- blocking questions & permissions (engine -> QQ) ----------

    async def _session_questions(self, sid: str) -> list:
        try:
            result = await self._api("GET", f"/api/session/{sid}/question", timeout=10)
        except Exception as exc:
            self.logger.debug("查询千问待答问题失败: %s", exc)
            return []
        data = (result or {}).get("data")
        return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []

    async def _session_permissions(self, sid: str) -> list:
        try:
            result = await self._api("GET", f"/api/session/{sid}/permission", timeout=10)
        except Exception as exc:
            self.logger.debug("查询千问待授权请求失败: %s", exc)
            return []
        data = (result or {}).get("data")
        return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []

    @staticmethod
    def _format_question(question: dict) -> str:
        """把千问的 question 转成便于在 QQ 直接回答的消息。"""
        question = question or {}
        qid = str(question.get("id") or question.get("requestID") or "")
        title = str(question.get("title") or question.get("header") or "需要你答复")
        lines = [f"{QUESTION_MARKER} {title}"]
        text = str(question.get("text") or question.get("question") or "").strip()
        if text:
            lines.append(text)
        fields = question.get("fields") or question.get("questions") or []
        for field_info in fields:
            if not isinstance(field_info, dict):
                continue
            key = str(field_info.get("key") or field_info.get("id") or "")
            label = str(field_info.get("title") or field_info.get("label") or key or "问题")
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
                    else:
                        rendered.append(str(option))
                if rendered:
                    line += "\n  选项：" + "、".join(rendered)
            default = field_info.get("default")
            if default not in (None, "", []):
                line += f"\n  默认：{default}"
            lines.append(line)
        if not fields and not text:
            lines.append(json.dumps(question, ensure_ascii=False)[:800])
        lines.append(
            "直接回复即可：#qw 答案 <内容>；多字段用 字段名=值，@ 隔开；也可直接发 JSON。"
        )
        if qid:
            lines[-1] += f"（问题ID {qid[-6:]}）"
        return "\n".join(lines)

    @staticmethod
    def _parse_answer(text: str, question: dict) -> dict:
        """把 QQ 答复解析成千问 question 的 answer 对象。"""
        raw = (text or "").strip()
        fields = [
            item
            for item in (question.get("fields") or question.get("questions") or [])
            if isinstance(item, dict)
        ]
        keys = [str(item.get("key") or item.get("id") or "") for item in fields if item.get("key") or item.get("id")]
        by_key = {str(item.get("key") or item.get("id") or ""): item for item in fields}
        by_title = {
            str(item.get("title") or item.get("label") or ""): item
            for item in fields
            if item.get("title") or item.get("label")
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
                        key = str(matched.get("key") or matched.get("id") or key)
                    data[key] = value
            elif len(fields) == 1:
                data = {keys[0] if keys else "answer": raw}
            elif keys:
                pieces = [item.strip() for item in re.split(r"[@,，;；]+", raw) if item.strip()]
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
                    value = [item.strip() for item in re.split(r"[,，]+", str(value)) if item.strip()]
            elif ftype in ("number", "integer"):
                try:
                    value = float(value) if ftype == "number" else int(float(value))
                except (TypeError, ValueError):
                    pass
            elif ftype == "boolean":
                value = str(value).strip().lower() in ("true", "1", "yes", "y", "是", "对", "确认")
            answer[str(key)] = value
        return answer

    @staticmethod
    def _format_permission(request: dict) -> str:
        request = request or {}
        permission = str(request.get("permission") or "操作")
        patterns = request.get("patterns") or []
        if isinstance(patterns, str):
            patterns = [patterns]
        lines = [f"{PERMISSION_MARKER} 千问请求执行 {permission}"]
        for pattern in [str(p) for p in patterns][:8]:
            lines.append(f"• {pattern[:300]}")
        metadata = request.get("metadata") or {}
        if isinstance(metadata, dict):
            for key in ("command", "path", "file", "description"):
                value = metadata.get(key)
                if value:
                    lines.append(f"{key}: {str(value)[:300]}")
        lines.append("回复 #qw 允许 [once|always] 放行，或 #qw 拒绝。")
        return "\n".join(lines)

    async def _handle_engine_requests(self, job: Job, sid: str) -> None:
        """待答问题（需开启 question_forward）与待授权请求推到 QQ，并登记等待答复。"""
        if self._question_forward_enabled():
            for question in await self._session_questions(sid):
                qid = str(question.get("id") or question.get("requestID") or "")
                if not qid or qid in job.pushed_forms:
                    continue
                if await self._safe_push(job.umo, self._format_question(question), prefix=""):
                    job.pushed_forms.add(qid)
                    self._pending_questions[job.umo] = {"sid": sid, "question": question}
                    self._active_stage = f"等待 QQ 答复（{qid[-6:]}）"
        if self._permission_mode() != "qq":
            await self._auto_reply_permissions(job, sid)
            return
        for request in await self._session_permissions(sid):
            rid = str(request.get("id") or "")
            if not rid or rid in job.pushed_permissions:
                continue
            if await self._safe_push(job.umo, self._format_permission(request), prefix=""):
                job.pushed_permissions.add(rid)
                self._pending_permissions[job.umo] = {"sid": sid, "request": request}
                self._active_stage = f"等待 QQ 授权（{rid[-6:]}）"

    def _permission_mode(self) -> str:
        mode = str(self.config.get("permission_mode") or "qq").strip().lower()
        return mode if mode in ("qq", "once", "always", "reject") else "qq"

    async def _auto_reply_permissions(self, job: Job, sid: str) -> None:
        mode = self._permission_mode()
        for request in await self._session_permissions(sid):
            rid = str(request.get("id") or "")
            if not rid or rid in job.pushed_permissions:
                continue
            job.pushed_permissions.add(rid)
            try:
                await self._reply_permission(sid, rid, mode)
                self.logger.info("已按 permission_mode=%s 自动处理授权: %s", mode, rid)
            except Exception as exc:
                self.logger.warning("自动处理授权失败: %s", exc)

    async def _reply_permission(self, sid: str, rid: str, reply: str) -> None:
        await self._api(
            "POST",
            f"/api/session/{sid}/permissions/{rid}",
            {"reply": reply},
            timeout=15,
        )

    # ---------- reply polling ----------

    @staticmethod
    def _new_messages(messages: list, baseline_id: str) -> list:
        """把倒序列表切成「本次任务新增」的消息，并按时间正序返回。"""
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
        no_progress_timeout = job.timeout
        started = time.monotonic()
        final_text = ""
        latest_text = ""
        job.progress_at = started
        last_activity = None

        while True:
            elapsed = time.monotonic() - started
            if elapsed > 86400:
                if latest_text:
                    return latest_text + "\n\n（任务超时，以上为当前进展）"
                raise TimeoutError("千问运行时间过长")
            if (time.monotonic() - job.progress_at) > no_progress_timeout:
                if latest_text:
                    return latest_text + "\n\n（任务超时，以上为当前进展）"
                raise TimeoutError(f"千问在 {no_progress_timeout} 秒内没有返回新回复")

            if job.epoch != self._generation:
                raise StaleSessionError()
            if self._interrupt_requested:
                raise InterruptedError()

            try:
                await self._api("POST", f"/api/session/{sid}/wait", {}, timeout=10)
            except Exception as exc:
                self.logger.debug("千问 wait 返回: %s", exc)

            messages = self._new_messages(await self._assistant_messages(sid), baseline_id)
            running, total = self._tool_activity(messages)
            self._active_stage = f"第 {total} 步" + (
                f"（{'、'.join(running[:2])}）" if running else ""
            )
            await self._handle_engine_requests(job, sid)

            for message in messages:
                error = message.get("error")
                if isinstance(error, dict) and str(error.get("message") or ""):
                    detail = str(error.get("message"))
                    if "Model unavailable" in detail:
                        raise EngineUnavailableError(
                            "千问引擎还没有加载千问的模型配置（该工作目录的实例可能早于插件启动）。"
                            "请重启千问办公桌面端后重试，或把 location 换成一个新目录。"
                        )
                    raise RuntimeError(f"千问执行出错：{detail[:400]}")
                text = self._extract_text(message)
                if not text:
                    continue
                latest_text = text
                completed = bool((message.get("time") or {}).get("completed"))
                finish = str(message.get("finish") or "")
                is_final = completed and finish != "tool-calls"
                if is_final:
                    final_text = text

            if final_text:
                return final_text

            signature = (
                tuple(str(message.get("id") or "") for message in messages),
                tuple(running),
                latest_text,
            )
            # 有新消息/新工具步骤/新文本才算「有进度」，重置无进度计时。
            if signature != last_activity:
                last_activity = signature
                job.progress_at = time.monotonic()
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
            prefix = str(self.config.get("reply_prefix") or "【千问】")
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
            if not job.final_pushed:
                await self._safe_push(job.umo, text)
        except asyncio.CancelledError:
            raise
        except StaleSessionError:
            await self._safe_push(job.umo, "会话已重建，这个旧任务已取消。")
        except InterruptedError:
            await self._safe_push(job.umo, "任务已中断。")
        except Exception as exc:
            self.logger.warning("千问回复推送失败: %s", exc)
            await self._safe_push(job.umo, f"千问任务失败：{exc}")


    # ---------- background queue ----------

    @staticmethod
    def _jsonable(value):
        if isinstance(value, (set, frozenset, tuple)):
            return [QwenWorkBridge._jsonable(v) for v in value]
        if isinstance(value, list):
            return [QwenWorkBridge._jsonable(v) for v in value]
        if isinstance(value, dict):
            return {str(k): QwenWorkBridge._jsonable(v) for k, v in value.items()}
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
            "pushed_permissions": sorted(str(x) for x in job.pushed_permissions),
        }

    @classmethod
    def _job_from_json(cls, data: dict) -> Job:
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
            pushed_permissions=set(str(x) for x in data.get("pushed_permissions") or []),
        )

    def _save_queue(self) -> None:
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
            self.logger.warning("保存千问排队列表失败: %s", exc)

    def _restore_queue(self) -> None:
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
            self.logger.warning("读取千问排队列表失败: %s", exc)
            return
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
            self._save_queue()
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
                self.logger.warning("千问后台任务异常: %s", exc)
                await self._safe_push(job.umo, f"千问任务失败：{exc}")
            finally:
                self._active_job = None
                self._active_stage = ""
                self._interrupt_requested = False
                self._queue.task_done()
                self._save_queue()

    # ---------- commands ----------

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
            return f"已排队第 {position} 位，前面任务完成后自动执行。可用 #qw status 查看。"
        return f"已交给千问（{label}），完成后自动推送回复；进度可用 #qw status 查看。"

    async def _interject(self, event: AstrMessageEvent, text: str, silent: bool = False) -> str:
        """Deliver a mid-task interjection via delivery=steer (no queue wait)."""
        active = self._active_job
        sid = str(getattr(active, "sid", "") or "") if active else ""
        if not sid:
            sid = str(self.state.get("session_id") or "")
        if not sid:
            sid = await self._ensure_session()
        baseline_id = await self._latest_assistant_id(sid)
        payload = f"【插话】{text}"
        if self._active_job is None:
            payload = self._full_prompt(payload)
        await self._api(
            "POST",
            f"/api/session/{sid}/prompt",
            {"prompt": {"text": payload}, "delivery": "steer"},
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
        return f"已插话到千问 {self._session_label(sid)}，会在下一步生效；回复照常推送。"

    @filter.event_message_type(
        filter.EventMessageType.PRIVATE_MESSAGE | filter.EventMessageType.GROUP_MESSAGE
    )
    async def on_interject(self, event: AstrMessageEvent):
        """Handle bare --"..." interjections without needing bridge_all or #qw."""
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

    async def _reply(self, event: AstrMessageEvent, text, tool_mode: bool = False):
        """统一出口。工具模式返回纯文本给 LLM；命令模式返回结果对象供 yield 回发。

        注意 qw() 必须保持普通协程（用 return），不能是 async generator：
        llm_tool 层只接受返回值，yield 会报 async_generator can't be used in 'await'。
        """
        if tool_mode:
            return str(text or "")
        return event.plain_result(text)

    @filter.event_message_type(
        filter.EventMessageType.PRIVATE_MESSAGE | filter.EventMessageType.GROUP_MESSAGE
    )
    @filter.command("qw")
    async def qw(self, event: AstrMessageEvent, args: GreedyStr = GreedyStr("")):
        self._id_probe("qw_enter")
        tool_mode = _QW_TOOL_MODE.get()
        if not self._enabled():
            return await self._reply(event, "千问桥接已关闭。", tool_mode=tool_mode)
            return
        if not self._allowed(event):
            return await self._reply(event, "你没有权限使用千问桥接。", tool_mode=tool_mode)
            return

        raw = (args or "").strip()
        parts = raw.split(None, 1)
        sub = parts[0].lower() if parts else ""
        rest = parts[1].strip() if len(parts) > 1 else ""

        interject = _parse_interject(raw)
        if interject is not None:
            try:
                return await self._reply(event, await self._interject(event, interject), tool_mode=tool_mode)
            except Exception as exc:
                return await self._reply(event, f"插话失败：{exc}", tool_mode=tool_mode)
            return

        if not raw or sub in {"help", "帮助", "?"}:
            return await self._reply(event, HELP, tool_mode=tool_mode)
            return

        if sub in {"status", "状态", "progress", "进度"}:
            sid = str(self.state.get("session_id") or "")
            groups = self._queue_groups()
            lines = [f"千问会话：{self._session_label(sid)}"]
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
            last_time = time.strftime("%H:%M:%S", time.localtime(last_at)) if last_at else "—"
            lines.append(f"最近结果（{last_time}）：{last}")
            return await self._reply(event, "\n".join(lines), tool_mode=tool_mode)
            return

        if sub in {"list", "列表", "sessions", "会话"}:
            return await self._reply(event, await self._switch_session(rest), tool_mode=tool_mode)
            return

        if sub in {"switch", "切换", "use", "使用", "选择", "select"}:
            return await self._reply(event, await self._switch_session(rest), tool_mode=tool_mode)
            return

        if sub in {"result", "结果", "last"}:
            text = str(self.state.get("last_result") or "").strip()
            if not text:
                return await self._reply(event, "暂无最近结果。", tool_mode=tool_mode)
                return
            umo = str(event.unified_msg_origin or "")
            if await self._safe_push(umo, text, prefix="【上次结果】"):
                return await self._reply(event, "已重发最近一次结果。", tool_mode=tool_mode)
            else:
                return await self._reply(event, text, tool_mode=tool_mode)
            return

        if sub in {"答案", "answer", "答复"}:
            umo = str(event.unified_msg_origin or "")
            pending = self._pending_questions.get(umo)
            if not pending:
                return await self._reply(event, "当前没有待答复的问题。", tool_mode=tool_mode)
                return
            sid = str(pending.get("sid") or "")
            question = pending.get("question") or {}
            qid = str(question.get("id") or question.get("requestID") or "")
            if not sid or not qid:
                self._pending_questions.pop(umo, None)
                return await self._reply(event, "待答复问题已失效。", tool_mode=tool_mode)
                return
            answer = self._parse_answer(rest, question)
            try:
                await self._api(
                    "POST",
                    f"/api/session/{sid}/question",
                    {"requestID": qid, "answer": answer},
                    timeout=15,
                )
                self._pending_questions.pop(umo, None)
                return await self._reply(event, "已提交答复，千问将继续执行。", tool_mode=tool_mode)
            except Exception as exc:
                return await self._reply(event, f"提交答复失败：{exc}", tool_mode=tool_mode)
            return

        if sub in {"允许", "放行", "allow", "yes"}:
            return await self._reply(event, await self._reply_pending_permission(event, rest), tool_mode=tool_mode)
            return

        if sub in {"拒绝", "deny", "reject", "no"}:
            return await self._reply(event, await self._reply_pending_permission(event, "reject"), tool_mode=tool_mode)
            return

        if sub in {"new", "新建", "reset"}:
            old = str(self.state.get("session_id") or "")
            self._generation += 1
            self.state["session_epoch"] = self._generation
            cleared = self._clear_queue()
            self._pending_questions.clear()
            self._pending_permissions.clear()
            if self._active_job is not None:
                self._interrupt_requested = True
            if old:
                try:
                    await self._api("DELETE", f"/api/session/{old}", timeout=15)
                except Exception as exc:
                    self.logger.info("删除旧千问会话失败: %s", exc)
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
                return await self._reply(event, f"已新建千问会话：{self._session_label(sid)}{extra}", tool_mode=tool_mode)
            except Exception as exc:
                return await self._reply(event, f"新建会话失败：{exc}", tool_mode=tool_mode)
            return

        if sub in {"stop", "停止", "interrupt"}:
            sid = str(getattr(self._active_job, "sid", "") or "") if self._active_job else ""
            if not sid:
                sid = str(self.state.get("session_id") or "")
            if not sid:
                return await self._reply(event, "当前没有千问会话。", tool_mode=tool_mode)
                return
            try:
                await self._api("POST", f"/api/session/{sid}/interrupt", {}, timeout=15)
            except Exception as exc:
                self.logger.info("请求千问中断失败: %s", exc)
            cleared = self._clear_queue()
            self._pending_questions.clear()
            self._pending_permissions.clear()
            if self._active_job is not None:
                self._interrupt_requested = True
            extra = f"，并清空 {cleared} 个排队任务" if cleared else ""
            return await self._reply(event, f"已请求中断千问当前任务{extra}。", tool_mode=tool_mode)
            return

        message = rest if rest else raw
        return await self._reply(event, self._enqueue_request(event, message), tool_mode=tool_mode)

    async def _reply_pending_permission(self, event: AstrMessageEvent, raw: str) -> str:
        umo = str(event.unified_msg_origin or "")
        pending = self._pending_permissions.get(umo)
        if not pending:
            return "当前没有待授权的操作。"
        sid = str(pending.get("sid") or "")
        rid = str((pending.get("request") or {}).get("id") or "")
        if not sid or not rid:
            self._pending_permissions.pop(umo, None)
            return "待授权请求已失效。"
        mode = (raw or "").strip().lower()
        reply = "always" if mode in {"always", "总是", "永久"} else "once"
        if mode == "reject":
            reply = "reject"
        try:
            await self._reply_permission(sid, rid, reply)
        except Exception as exc:
            return f"提交授权失败：{exc}"
        self._pending_permissions.pop(umo, None)
        return {"once": "已放行这一次操作。", "always": "已永久放行该类操作。", "reject": "已拒绝该操作。"}[reply]

    # ---------- LLM tools ----------

    @llm_tool(name="qw_status")
    async def tool_qw_status(self, event: AstrMessageEvent):
        """查看千问桥接会话、排队数量、当前进度和最近结果。"""
        token = _QW_TOOL_MODE.set(True)
        try:
            return await self.qw(event, args=GreedyStr("status"))
        finally:
            _QW_TOOL_MODE.reset(token)

    @llm_tool(name="qw_sessions")
    async def tool_qw_sessions(self, event: AstrMessageEvent):
        """列出可切换的千问会话（序号、标题、最近更新时间）。"""
        self._id_probe("tool_sessions")
        token = _QW_TOOL_MODE.set(True)
        try:
            return await self.qw(event, args=GreedyStr("list"))
        finally:
            _QW_TOOL_MODE.reset(token)

    @llm_tool(name="qw_switch")
    async def tool_qw_switch(self, event: AstrMessageEvent, target: str):
        """按序号或标题关键字切换后续消息使用的千问会话，不停止当前任务。

        Args:
            target(string): 会话序号（如 2）或标题关键字。
        """
        token = _QW_TOOL_MODE.set(True)
        try:
            return await self.qw(event, args=GreedyStr(f"switch {target}"))
        finally:
            _QW_TOOL_MODE.reset(token)

    @llm_tool(name="qw_result")
    async def tool_qw_result(self, event: AstrMessageEvent):
        """把最近一次千问结果重新推送到当前会话。"""
        token = _QW_TOOL_MODE.set(True)
        try:
            return await self.qw(event, args=GreedyStr("result"))
        finally:
            _QW_TOOL_MODE.reset(token)

    @llm_tool(name="qw_new")
    async def tool_qw_new(self, event: AstrMessageEvent):
        """新建千问会话，清空当前上下文与排队任务。"""
        token = _QW_TOOL_MODE.set(True)
        try:
            return await self.qw(event, args=GreedyStr("new"))
        finally:
            _QW_TOOL_MODE.reset(token)

    @llm_tool(name="qw_stop")
    async def tool_qw_stop(self, event: AstrMessageEvent):
        """中断千问正在执行的任务并清空排队任务。"""
        token = _QW_TOOL_MODE.set(True)
        try:
            return await self.qw(event, args=GreedyStr("stop"))
        finally:
            _QW_TOOL_MODE.reset(token)

    @llm_tool(name="qw_help")
    async def tool_qw_help(self, event: AstrMessageEvent):
        """查看千问桥接命令用法。"""
        token = _QW_TOOL_MODE.set(True)
        try:
            return await self.qw(event, args=GreedyStr("help"))
        finally:
            _QW_TOOL_MODE.reset(token)

    @llm_tool(name="qw_ask")
    async def tool_qw_ask(self, event: AstrMessageEvent, message: str):
        """把一条任务交给本机千问办公（QwenWork）助手处理。

        Args:
            message(string): 要交给千问处理的任务内容。
        """
        token = _QW_TOOL_MODE.set(True)
        try:
            return await self.qw(event, args=GreedyStr(message))
        finally:
            _QW_TOOL_MODE.reset(token)

    @llm_tool(name="qw_interject")
    async def tool_qw_interject(self, event: AstrMessageEvent, message: str):
        """在当前任务运行时插话，内容会在千问下一步立刻生效，无需排队。

        Args:
            message(string): 要插话的内容。
        """
        return await self._interject(event, message)

    @llm_tool(name="qw_subagent")
    async def tool_qw_subagent(
        self, event: AstrMessageEvent, task: str, model: str = "lite"
    ):
        """按需调用千问办公的模型作为子代理，问一句答一句，不占会话队列。

        与 #qw 的区别：不经过 opencode 引擎的会话机制，直接打到模型代理端点。
        只有千问办公桌面端当前有活跃会话时才能用；没有活跃会话会返回明确错误。

        Args:
            task(string): 交给子代理的问题或任务。
            model(string): 模型名，默认 lite。
        """
        import asyncio as _aio

        if not self._allowed(event):
            return "当前账号未授权使用该桥接。"

        def _call():
            return qwen_subagent.chat(
                [{"role": "user", "content": task}],
                model=model,
                max_tokens=4096,
            )

        try:
            result = await _aio.to_thread(_call)
        except qwen_subagent.QwenUpstreamError as exc:
            return f"子代理调用失败（{exc.code}）：{exc.detail}"
        except Exception as exc:  # noqa: BLE001
            self.logger.warning("千问子代理调用异常: %s", exc)
            return f"子代理调用异常：{exc}"

        text = (result.get("content") or "").strip()
        if not text:
            return "子代理返回了空内容。"
        return text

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
            return
        try:
            self._enqueue_request(event, text, silent=True)
        except Exception as exc:
            self.logger.warning("透明桥接入队失败: %s", exc)
