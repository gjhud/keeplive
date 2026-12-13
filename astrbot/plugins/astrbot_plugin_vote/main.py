"""群聊投票插件。

指令（LLM 工具同名可用）：
  /vote new <标题>            创建投票（未开始状态）
  /vote add <选项文本>        给当前未开始的投票添加选项（最多 10 个）
  /vote start                 开始投票
  /vote <序号或选项文本>      投票（每人一票，可改票）
  /vote status                查看当前投票与各选项票数
  /vote result                同 status，查看实时结果
  /vote end                   发起人提前结束并公布最终结果
  /vote close                 发起人删除投票
  /vote list                  查看本会话所有进行中的投票
  /vote deadline <文本>       设置截止时间说明
  /vote note <文本>           设置附加说明

定时广播：每天 08:30 / 16:30 / 21:30 向配置的会话广播进行中的投票
（配置项 broadcast_sessions，逗号分隔 unified_msg_origin；broadcast_hours，逗号分隔小时.分钟）。
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from pathlib import Path

from astrbot.api import llm_tool, logger
from astrbot.api.event import AstrMessageEvent, MessageChain, filter
from astrbot.api.message_components import Plain
from astrbot.api.star import Star, register
from astrbot.core.star.filter.command import GreedyStr

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "plugin_data" / "astrbot_plugin_vote"
DATA_FILE = DATA_DIR / "votes.json"

MAX_OPTIONS = 10
MAX_VOTES_PER_SESSION = 3

HELP = (
    "投票插件用法：\n"
    "/vote new <标题>        创建投票\n"
    "/vote add <选项文本>    添加选项（最多 10 个）\n"
    "/vote start             开始投票\n"
    "/vote <序号或选项>      投票（可改票，以最后一票为准）\n"
    "/vote status            查看实时结果\n"
    "/vote list              查看本群进行中的投票\n"
    "/vote end               发起人结束投票并公布结果\n"
    "/vote close             发起人删除投票"
)


@register("astrbot_plugin_vote", "AstrBot", "群聊投票插件，支持发起/投票/结束/查看结果", "1.0.0")
class VotePlugin(Star):
    def __init__(self, context, config=None):
        super().__init__(context, config)
        self.config = config or {}
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        # votes[session_id] = [vote_dict, ...]
        self.votes = self._load()
        self._broadcast_task = None
        self._broadcast_state = {}   # "HH:MM" -> "YYYY-MM-DD" 已广播日期
        self._load_broadcast_state()
        self._start_broadcast_loop()

    # ---------- 定时广播 ----------

    def _broadcast_sessions(self) -> list:
        raw = self.config.get("broadcast_sessions", "") or ""
        return [s.strip() for s in str(raw).split(",") if s.strip()]

    def _broadcast_times(self) -> list:
        raw = self.config.get("broadcast_hours", "8.5,16.5,21.5") or "8.5,16.5,21.5"
        times = []
        for part in str(raw).split(","):
            part = part.strip()
            try:
                h, m = part.split(".")
                times.append(f"{int(h):02d}:{int(m):02d}")
            except Exception:
                continue
        return sorted(set(times))

    def _broadcast_state_file(self) -> Path:
        return DATA_DIR / "broadcast_state.json"

    def _load_broadcast_state(self):
        try:
            with open(self._broadcast_state_file(), encoding="utf-8") as fh:
                self._broadcast_state = json.load(fh)
        except Exception:
            self._broadcast_state = {}

    def _save_broadcast_state(self):
        try:
            with open(self._broadcast_state_file(), "w", encoding="utf-8") as fh:
                json.dump(self._broadcast_state, fh, ensure_ascii=False, indent=2)
        except Exception as exc:
            logger.warning(f"[vote] 广播状态保存失败: {exc}")

    def _start_broadcast_loop(self):
        self._broadcast_task = asyncio.create_task(self._broadcast_loop())

    async def _broadcast_loop(self):
        """每 30 秒检查一次，到点向配置会话广播进行中的投票，每天每个时间点只发一次。"""
        logger.info(
            "[vote] 定时广播已启动：sessions=%s times=%s",
            self._broadcast_sessions(), self._broadcast_times(),
        )
        while True:
            try:
                await self._broadcast_tick()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning(f"[vote] 广播轮询异常: {exc}")
            await asyncio.sleep(30)

    async def _broadcast_tick(self):
        times = self._broadcast_times()
        if not times:
            return
        sessions = self._broadcast_sessions()
        if not sessions:
            return
        now = time.localtime()
        today = time.strftime("%Y-%m-%d", now)
        hm = f"{now.tm_hour:02d}:{now.tm_min:02d}"
        if hm not in times:
            return
        # 每个时间点每天只广播一次（跨天重置）
        last = self._broadcast_state.get(hm)
        if last == today:
            return
        self._broadcast_state[hm] = today
        self._save_broadcast_state()
        text = self._build_broadcast_text()
        if not text:
            return
        for session in sessions:
            try:
                await self.context.send_message(session, MessageChain(chain=[Plain(text)]))
                logger.info("[vote] 已广播投票到 %s", session)
            except Exception as exc:
                logger.warning(f"[vote] 广播到 {session} 失败: {exc}")

    def _build_broadcast_text(self) -> str:
        """汇总所有 open 状态投票的广播文本，没有则返回空串。"""
        blocks = []
        for session_votes in self.votes.values():
            for vote in session_votes:
                if vote.get("status") != "open":
                    continue
                blocks.append(self._render(vote))
        if not blocks:
            return ""
        return "📢 定时投票提醒\n" + "\n\n".join(blocks)

    @filter.command("votebroadcast")
    async def vote_broadcast_cmd(self, event: AstrMessageEvent, action: str = "", arg: GreedyStr = ""):
        """投票广播管理。用法: /votebroadcast <now|test|times|sessions|off|on> [参数]"""
        if not event.is_admin():
            yield event.plain_result("仅管理员可管理广播")
            return
        action = (action or "").strip().lower()
        if action in ("now", "test", "手动"):
            text = self._build_broadcast_text()
            if not text:
                yield event.plain_result("当前没有进行中的投票可广播")
                return
            yield event.plain_result(text)
            return
        if action in ("times", "时间"):
            if arg:
                self.config["broadcast_hours"] = arg
                yield event.plain_result(f"广播时间已设为 {arg}（重载后生效）")
                return
            yield event.plain_result("当前广播时间: " + ", ".join(self._broadcast_times()))
            return
        if action in ("sessions", "会话"):
            if arg:
                self.config["broadcast_sessions"] = arg
                yield event.plain_result(f"广播会话已设为 {arg}（重载后生效）")
                return
            yield event.plain_result("当前广播会话: " + (", ".join(self._broadcast_sessions()) or "未配置"))
            return
        yield event.plain_result(
            "用法：/votebroadcast now 手动广播一次\n"
            "/votebroadcast times 查看广播时间\n"
            "/votebroadcast sessions 查看广播会话"
        )

    # ---------- 持久化 ----------

    def _load(self) -> dict:
        try:
            with open(DATA_FILE, encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return {}

    def _save(self):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as fh:
                json.dump(self.votes, fh, ensure_ascii=False, indent=2)
        except Exception as exc:
            logger.warning(f"[vote] 保存失败: {exc}")

    # ---------- 数据结构 ----------

    def _new_vote(self, title: str, owner_id: str, owner_name: str) -> dict:
        return {
            "id": uuid.uuid4().hex[:8],
            "title": title,
            "owner_id": owner_id,
            "owner_name": owner_name,
            "options": [],            # [{index, text, detail}]
            "votes": {},              # user_id -> option_index
            "names": {},              # user_id -> display_name
            "status": "draft",        # draft / open / closed
            "created": int(time.time()),
            "started": None,
            "ended": None,
            "deadline": "",           # 截止时间文本
            "note": "",               # 附加说明（如仅限一群、单选）
        }

    def _open_votes(self, session_id: str) -> list:
        return [v for v in self.votes.get(session_id, []) if v["status"] == "open"]

    def _latest_active(self, session_id: str):
        """最近的进行中（draft 或 open）投票，没有则 None。"""
        items = [v for v in self.votes.get(session_id, []) if v["status"] in ("draft", "open")]
        return items[-1] if items else None

    @staticmethod
    def _fmt_bar(count: int, total: int, width: int = 10) -> str:
        if total <= 0:
            return "░" * width
        filled = round(count / total * width)
        return "█" * filled + "░" * (width - filled)

    def _render(self, vote: dict, final: bool = False) -> str:
        total = len(vote["votes"])
        head = "投票已结束" if final else ("投票进行中" if vote["status"] == "open" else "投票草稿")
        lines = [f"📊 {vote['title']}", f"【{head}】发起人：{vote['owner_name']}"]
        deadline = vote.get("deadline")
        if deadline:
            lines.append(f"⏰ 截止：{deadline}")
        if vote.get("note"):
            lines.append(f"📝 {vote['note']}")
        if vote["status"] == "draft" and not vote["options"]:
            lines.append("（还没有选项，用 /vote add <选项文本> 添加）")
        for opt in vote["options"]:
            idx = opt["index"]
            cnt = sum(1 for v in vote["votes"].values() if v == idx)
            pct = f"{cnt / total * 100:.0f}%" if total else "0%"
            lines.append(f"{idx}. {opt['text']}  {self._fmt_bar(cnt, total)} {cnt}票 {pct}")
            if opt.get("detail"):
                lines.append(f"    └ {opt['detail']}")
        if vote["status"] == "open":
            lines.append(f"共 {total} 人参与 · 发送 /vote <序号> 投票")
        if final:
            top = 0
            if vote["options"]:
                counts = [sum(1 for v in vote["votes"].values() if v == o["index"]) for o in vote["options"]]
                top = max(counts) if counts else 0
                winners = [o["text"] for o, c in zip(vote["options"], counts) if c == top and top > 0]
                if winners:
                    lines.append(f"🏆 领先：{'、'.join(winners)}（{top}票）")
        return "\n".join(lines)

    # ---------- 指令入口 ----------

    @filter.command("vote")
    async def vote_cmd(self, event: AstrMessageEvent, sub: str = "", arg: GreedyStr = ""):
        """投票插件。用法: /vote <new|add|start|status|result|list|end|close|序号|选项>"""
        session_id = event.unified_msg_origin
        sender_id = str(event.get_sender_id())
        sender_name = str(event.get_sender_name() or sender_id)
        sub = (sub or "").strip().lower()
        arg = str(arg or "").strip()

        if sub in ("help", "帮助", ""):
            yield event.plain_result(HELP)
            return

        self.votes.setdefault(session_id, [])

        # ---- 创建 ----
        if sub in ("new", "创建", "发起"):
            active = [v for v in self.votes[session_id] if v["status"] in ("draft", "open")]
            if len(active) >= MAX_VOTES_PER_SESSION:
                yield event.plain_result(f"本群已有 {len(active)} 个进行中的投票，先用 /vote end 或 /vote close 清理")
                return
            if not arg:
                yield event.plain_result("用法：/vote new <标题>")
                return
            vote = self._new_vote(arg, sender_id, sender_name)
            self.votes[session_id].append(vote)
            self._save()
            yield event.plain_result(f"投票已创建（{vote['id']}）\n用 /vote add <选项文本> 添加选项，/vote start 开始")
            return

        # ---- 找当前投票 ----
        if sub in ("add", "选项"):
            vote = self._latest_active(session_id)
            if vote is None:
                yield event.plain_result("当前没有进行中的投票，先用 /vote new <标题> 创建")
                return
            if vote["status"] != "draft":
                yield event.plain_result("投票已开始，不能再加选项")
                return
            if vote["owner_id"] != sender_id:
                yield event.plain_result("只有发起人能添加选项")
                return
            if not arg:
                yield event.plain_result("用法：/vote add <选项文本>")
                return
            if len(vote["options"]) >= MAX_OPTIONS:
                yield event.plain_result(f"最多 {MAX_OPTIONS} 个选项")
                return
            idx = len(vote["options"]) + 1
            vote["options"].append({"index": idx, "text": arg})
            self._save()
            yield event.plain_result(f"已添加选项 {idx}. {arg}\n当前 {len(vote['options'])} 个选项，/vote start 开始")
            return

        # ---- 设置截止时间 ----
        if sub in ("deadline", "截止"):
            vote = self._latest_active(session_id)
            if vote is None:
                yield event.plain_result("当前没有进行中的投票")
                return
            if vote["owner_id"] != sender_id and not event.is_admin():
                yield event.plain_result("只有发起人能设置截止时间")
                return
            if not arg:
                yield event.plain_result("用法：/vote deadline <截止时间文本>")
                return
            vote["deadline"] = arg
            self._save()
            yield event.plain_result(f"截止时间已设为：{arg}")
            return

        # ---- 设置附加说明 ----
        if sub in ("note", "说明"):
            vote = self._latest_active(session_id)
            if vote is None:
                yield event.plain_result("当前没有进行中的投票")
                return
            if vote["owner_id"] != sender_id and not event.is_admin():
                yield event.plain_result("只有发起人能设置说明")
                return
            if not arg:
                yield event.plain_result("用法：/vote note <说明文本>")
                return
            vote["note"] = arg
            self._save()
            yield event.plain_result(f"说明已设为：{arg}")
            return

        if sub in ("start", "开始"):
            vote = self._latest_active(session_id)
            if vote is None:
                yield event.plain_result("当前没有待开始的投票")
                return
            if vote["status"] != "draft":
                yield event.plain_result("投票已经在进行中")
                return
            if vote["owner_id"] != sender_id:
                yield event.plain_result("只有发起人能开始投票")
                return
            if len(vote["options"]) < 2:
                yield event.plain_result("至少需要 2 个选项才能开始")
                return
            vote["status"] = "open"
            vote["started"] = int(time.time())
            self._save()
            yield event.plain_result("投票开始！\n" + self._render(vote))
            return

        if sub in ("status", "result", "结果", "查看"):
            vote = self._latest_active(session_id)
            if vote is None:
                yield event.plain_result("当前没有投票")
                return
            yield event.plain_result(self._render(vote))
            return

        if sub in ("list", "列表"):
            items = self._open_votes(session_id)
            drafts = [v for v in self.votes[session_id] if v["status"] == "draft"]
            if not items and not drafts:
                yield event.plain_result("本群没有进行中的投票")
                return
            lines = ["本群投票："]
            for v in drafts:
                lines.append(f"· [草稿] {v['title']}（发起人 {v['owner_name']}，{len(v['options'])} 个选项）")
            for v in items:
                lines.append(f"· [进行中] {v['title']}（{len(v['votes'])} 票）")
            yield event.plain_result("\n".join(lines))
            return

        if sub in ("end", "结束"):
            vote = self._latest_active(session_id)
            if vote is None:
                yield event.plain_result("当前没有投票")
                return
            if vote["owner_id"] != sender_id and not event.is_admin():
                yield event.plain_result("只有发起人或管理员能结束投票")
                return
            if vote["status"] == "draft":
                yield event.plain_result("投票还没开始，用 /vote start 先开始或 /vote close 删除")
                return
            if vote["status"] == "closed":
                yield event.plain_result("投票已结束")
                return
            vote["status"] = "closed"
            vote["ended"] = int(time.time())
            self._save()
            yield event.plain_result(self._render(vote, final=True))
            return

        if sub in ("close", "删除"):
            vote = self._latest_active(session_id)
            if vote is None:
                yield event.plain_result("当前没有投票")
                return
            if vote["owner_id"] != sender_id and not event.is_admin():
                yield event.plain_result("只有发起人或管理员能删除投票")
                return
            self.votes[session_id].remove(vote)
            self._save()
            yield event.plain_result(f"已删除投票「{vote['title']}」")
            return

        # ---- 投票：/vote <序号> 或 /vote <选项文本> ----
        vote = self._latest_active(session_id)
        if vote is None or vote["status"] != "open":
            yield event.plain_result("当前没有进行中的投票，/vote new <标题> 创建")
            return

        idx = 0
        if sub.isdigit():
            idx = int(sub)
        else:
            text = (sub + (" " + arg if arg else "")).strip()
            for opt in vote["options"]:
                if opt["text"] == text:
                    idx = opt["index"]
                    break
            if not idx and text.isdigit():
                idx = int(text)
        if not 1 <= idx <= len(vote["options"]):
            yield event.plain_result(
                "没找到这个选项。当前选项：\n"
                + "\n".join(f"{o['index']}. {o['text']}" for o in vote["options"])
            )
            return

        changed = sender_id in vote["votes"]
        vote["votes"][sender_id] = idx
        vote["names"][sender_id] = sender_name
        self._save()
        opt_text = vote["options"][idx - 1]["text"]
        prefix = "改票成功" if changed else "投票成功"
        yield event.plain_result(f"{prefix}：{sender_name} → {idx}. {opt_text}\n" + self._render(vote))

    # ---------- LLM 工具 ----------

    @llm_tool(name="vote_new")
    async def tool_vote_new(self, event: AstrMessageEvent, title: str):
        """创建一个投票。

        Args:
            title(string): 投票标题。
        """
        async for r in self.vote_cmd(event, "new", title):
            yield r

    @llm_tool(name="vote_add_option")
    async def tool_vote_add(self, event: AstrMessageEvent, text: str):
        """给当前投票添加一个选项。

        Args:
            text(string): 选项文本。
        """
        async for r in self.vote_cmd(event, "add", text):
            yield r

    @llm_tool(name="vote_start")
    async def tool_vote_start(self, event: AstrMessageEvent):
        """开始当前投票。"""
        async for r in self.vote_cmd(event, "start", ""):
            yield r

    @llm_tool(name="vote_cast")
    async def tool_vote_cast(self, event: AstrMessageEvent, choice: str):
        """给当前投票投一票。

        Args:
            choice(string): 选项序号或选项文本。
        """
        async for r in self.vote_cmd(event, choice, ""):
            yield r

    @llm_tool(name="vote_status")
    async def tool_vote_status(self, event: AstrMessageEvent):
        """查看当前投票的实时结果。"""
        async for r in self.vote_cmd(event, "status", ""):
            yield r

    @llm_tool(name="vote_end")
    async def tool_vote_end(self, event: AstrMessageEvent):
        """结束当前投票并公布最终结果。"""
        async for r in self.vote_cmd(event, "end", ""):
            yield r

    @llm_tool(name="vote_close")
    async def tool_vote_close(self, event: AstrMessageEvent):
        """删除当前投票。"""
        async for r in self.vote_cmd(event, "close", ""):
            yield r

    @llm_tool(name="vote_list")
    async def tool_vote_list(self, event: AstrMessageEvent):
        """查看本群所有进行中的投票。"""
        async for r in self.vote_cmd(event, "list", ""):
            yield r

    async def terminate(self):
        self._save()
        if self._broadcast_task:
            self._broadcast_task.cancel()
            try:
                await self._broadcast_task
            except (asyncio.CancelledError, Exception):
                pass
