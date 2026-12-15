from __future__ import annotations

import asyncio
import base64
import dataclasses
import enum
import json
import re
import sys
import time
import uuid
from pathlib import Path

from astrbot.api import llm_tool
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Star, register
from astrbot.core.star.filter.command import GreedyStr

from .engine_bridge import handle_kardsengine, kardsengine_images, load_engine, save_engine, _resolve_num

PLUGIN_NAME = "kards_match"
# 对局状态锁：多条指令并发时排队串行处理，避免状态读写竞争
_MATCH_LOCK = asyncio.Lock()
COMMAND = "kardsmatch"
STATUS_WAITING = "waiting"
STATUS_ACTIVE = "active"
STATUS_ENDED = "ended"

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent.parent.parent
ASTRBOT_DATA_DIR = BASE_DIR.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
DATA_DIR = ASTRBOT_DATA_DIR / "plugin_data" / PLUGIN_NAME
STATE_FILE = DATA_DIR / "kards_matches.json"
BILIKARDS_CARDS_FILE = BASE_DIR.parent.parent / "plugin_data" / "bilikards" / "deck_cards.json"
SINGLE_CARD_MARKER = "#若只有一张牌#"
CARDS_SEARCH = "cards search"

HELP_TEXT = """KARDS simplified match
kardsmatch start [seed] 开始双人 match
kardsmatch join 加入当前 session 的等待 match
kardsmatch status [match_id] 查看状态
kardsmatch note <text> 记录一条已结算/待人工复核事实
kardsmatch end-turn 结束当前玩家回合
kardsmatch log 查看完整 log
kardsmatch resign 认输结束
kardsmatch end 结束 match
kardsmatch exit 退出 match，等同 kardsmatch 投降/resign
kardsmatch 投降 退出 match，等同 kardsmatch exit
kardsmatch td 进入匹配模式
td [seed] 独立命令进入匹配模式
cards search [query] 返回命中卡牌完整 JSON；只有一张牌时返回该卡完整 JSON
kardsmatch cards search [query] 同上
匹配模式内 raw exit 或 raw 投降 退出
匹配模式内捕捉所有消息字段到本地 match state，不把原文输出到 QQ
kardsmatch help 帮助
当前 simplified 不自动执行 KARDS 卡牌 effects"""


def _now() -> int:
    return int(time.time())


_ID_FILTER_RE = re.compile(r"^:([^:\s]+):$")


def _cards_search(query: str) -> str:
    if not BILIKARDS_CARDS_FILE.exists():
        raise ValueError(f"CARD_TABLE_NOT_FOUND {BILIKARDS_CARDS_FILE}")
    data = json.loads(BILIKARDS_CARDS_FILE.read_text(encoding="utf-8"))
    raw_cards = data.get("cards", {}) if isinstance(data, dict) else {}
    items = list(raw_cards.items()) if isinstance(raw_cards, dict) else [(str(i), v) for i, v in enumerate(raw_cards)]
    fields = data.get("meta", {}).get("fields", []) if isinstance(data, dict) else []

    id_filters = set()
    rest_tokens = []
    for token in str(query or "").split():
        match = _ID_FILTER_RE.match(token)
        if match:
            id_filters.add(match.group(1).strip())
        else:
            rest_tokens.append(token)
    rest = " ".join(rest_tokens)
    needle = rest.lower()

    hits = []
    for key, raw in items:
        key_text = str(key or "")
        card_id = ""
        if isinstance(raw, list) and raw:
            card_id = str(raw[0] or "")
        elif isinstance(raw, dict):
            card_id = str(raw.get("card_id") or raw.get("id") or "")
        if id_filters and key_text not in id_filters and card_id not in id_filters:
            continue
        haystack = json.dumps(raw, ensure_ascii=False, sort_keys=True).lower()
        if needle and needle not in haystack:
            continue
        hits.append((key_text, raw))

    lines = [
        "CARDS_SEARCH",
        "卡牌搜索结果",
        f"CARD_TABLE_SOURCE {BILIKARDS_CARDS_FILE}",
        f"卡表 {BILIKARDS_CARDS_FILE}",
        f"CARD_TABLE_COUNT {len(items)}",
        f"卡表总数 {len(items)}",
        f"QUERY {query}",
        f"查询 {query}",
        f"ID_FILTER_CASE_SENSITIVE {sorted(id_filters)}",
        f":ID: 区分大小写 {sorted(id_filters)}",
        "ORDINARY_SEARCH_CASE_INSENSITIVE true",
        "普通搜索忽略大小写 true",
        f"CARDS_SEARCH_COUNT {len(hits)}",
        f"命中数量 {len(hits)} / {len(items)}",
        f"FIELDS {json.dumps(fields, ensure_ascii=False)}",
        f"字段 {json.dumps(fields, ensure_ascii=False)}",
        "RAW_CARD_JSON_PRESERVED true",
        "完整卡牌 JSON 原始内容已保留 true",
        "NO_TRUNCATION true",
        "未截断 true",
        "CARD_JSON 为卡表原始 JSON 数组；普通搜索忽略大小写，:ID: 区分大小写。",
    ]
    if len(hits) == 1:
        lines.append("唯一命中卡牌")
    for index, (key, raw) in enumerate(hits, start=1):
        lines.append(f"CARD {index}")
        lines.append(f"KEY {key}")
        card_id = ""
        name_zh = ""
        name_en = ""
        faction = ""
        card_type = ""
        rarity = ""
        kredits = ""
        operation_cost = ""
        attack = ""
        defense = ""
        description = ""
        keywords = []
        tags = []
        if isinstance(raw, list):
            card_id = str(raw[0] or "") if len(raw) > 0 else ""
            name_zh = str(raw[1] or "") if len(raw) > 1 else ""
            name_en = str(raw[2] or "") if len(raw) > 2 else ""
            faction = str(raw[3] or "") if len(raw) > 3 else ""
            card_type = str(raw[4] or "") if len(raw) > 4 else ""
            rarity = str(raw[5] or "") if len(raw) > 5 else ""
            kredits = raw[6] if len(raw) > 6 else ""
            operation_cost = raw[7] if len(raw) > 7 else ""
            attack = raw[8] if len(raw) > 8 else ""
            defense = raw[9] if len(raw) > 9 else ""
            description = str(raw[10] or "") if len(raw) > 10 else ""
            keywords = raw[11] if len(raw) > 11 else []
            tags = raw[12] if len(raw) > 12 else []
        elif isinstance(raw, dict):
            card_id = str(raw.get("card_id") or raw.get("id") or "")
            name_zh = str(raw.get("name_zh") or raw.get("nameZh") or raw.get("name") or "")
            name_en = str(raw.get("name_en") or raw.get("nameEn") or "")
            faction = str(raw.get("faction") or "")
            card_type = str(raw.get("card_type") or raw.get("cardType") or raw.get("type") or "")
            rarity = str(raw.get("rarity") or "")
            kredits = raw.get("kredits", raw.get("cost", ""))
            operation_cost = raw.get("operation_cost", raw.get("operationCost", ""))
            attack = raw.get("attack", "")
            defense = raw.get("defense", "")
            description = str(raw.get("description") or raw.get("effect") or "")
            keywords = raw.get("keywords", [])
            tags = raw.get("tags", [])
        lines.append(f"CARD_ID {card_id}")
        lines.append(f"名称 {name_zh}")
        lines.append(f"英文名 {name_en}")
        lines.append(f"国家 {faction}")
        lines.append(f"类型 {card_type}")
        lines.append(f"稀有度 {rarity}")
        lines.append(f"费用 {kredits}")
        lines.append(f"行动费用 {operation_cost}")
        lines.append(f"攻击 {attack}")
        lines.append(f"防御 {defense}")
        lines.append(f"效果 {description}")
        lines.append("关键词 " + json.dumps(keywords, ensure_ascii=False))
        lines.append("标签 " + json.dumps(tags, ensure_ascii=False))
        lines.append("完整卡牌 JSON 原始数组")
        lines.append("CARD_JSON")
        lines.append(json.dumps(raw, ensure_ascii=False, indent=2, sort_keys=False))
        lines.append("CARD_JSON_END")
    if not hits:
        lines.append("NO_CARDS_FOUND")
        lines.append("未找到卡牌")
    return "\n".join(lines)


async def _capture_message_locked(self, event, sender, session_id):
    try:
        data = _load_state()
        match = _find_match_for_sender(data, session_id, sender)
        if match is None:
            return
        capture = _capture_event(event)
        _append_capture(match, sender, capture)
        try:
            raw_text = event.get_message_str() or ""
        except Exception:
            raw_text = getattr(event, "message_str", "") or ""
        raw_text = str(raw_text).strip()
        _ktd_block(event)
        # 退出对局模式
        if _is_raw_exit_text(raw_text) or raw_text.lower() in KE_MODE_EXIT_ALIASES:
            _exit_match(match, sender, "exit", raw_text)
            match["updated_at"] = _now()
            _save_state(data)
            yield event.plain_result("已退出对局模式")
            return
        match["updated_at"] = _now()
        # 预报交互：引擎有待预报状态时，玩家回复直接走预报流程
        try:
            _eng_fc = load_engine(PROJECT_ROOT)
            _pf = getattr(_eng_fc, "pending_forecast", None)
        except Exception:
            _eng_fc = None
            _pf = None
        if _pf:
            # 预报不能作废：有效选择按选择走，其他回复默认第一张继续
            arg = str(raw_text).strip()
            reply = handle_kardsengine(PROJECT_ROOT, f"forecast {arg}" if arg else "forecast", sender, session_id)
            async for r in _kardsengine_reply(event, reply):
                yield r
            return
        # 抉择交互：引擎有待抉择状态时，玩家回复 1/2/取消直接走抉择流程
        try:
            _eng_ch = load_engine(PROJECT_ROOT)
            _pc = getattr(_eng_ch, "pending_choice", None)
        except Exception:
            _eng_ch = None
            _pc = None
        if _pc:
            arg = str(raw_text).strip()
            reply = handle_kardsengine(PROJECT_ROOT, f"choice {arg}" if arg else "choice", sender, session_id)
            async for r in _kardsengine_reply(event, reply):
                yield r
            return
        # 动员开发交互：引擎有待动员状态时，玩家回复 1/2/3/取消直接走动员流程
        try:
            _eng_mb = load_engine(PROJECT_ROOT)
            _pm = getattr(_eng_mb, "pending_mobilize", None)
        except Exception:
            _eng_mb = None
            _pm = None
        if _pm and str(_pm.get("player") or "") == sender:
            arg = str(raw_text).strip()
            # 动员挂起时放行 1/2/3 和 end（开发无法取消）
            if arg in {"1", "2", "3", "end", "结束回合", "end_turn", "end-turn"}:
                reply = handle_kardsengine(PROJECT_ROOT, "mobilize " + arg, sender, session_id)
                async for r in _kardsengine_reply(event, reply):
                    yield r
                return
            # 其他消息提示动员待选择
            yield event.plain_result("动员开发待选择：回 1/2/3 选择一张卡（开发无法取消），回 end 直接过")
            return
        # 指向性牌待目标：上一条 p 指令要求指定目标，本条消息就是目标
        pending = match.get("pending_target")
        if pending and raw_text.lower() not in {"c", "cancel", "取消"}:
            engine = load_engine(PROJECT_ROOT)
            tid, is_hq = _resolve_num(engine, pending.get("player") or "p1", raw_text)
            if is_hq:
                match.pop("pending_target", None)
                _save_state(data)
                yield event.plain_result("这张牌不能指定总部，换一个目标或回「取消」")
                return
            if not tid:
                match.pop("pending_target", None)
                _save_state(data)
                yield event.plain_result(f"找不到目标「{raw_text}」，重新发指令或回「取消」")
                return
            idx = int(pending.get("hand_index") or 0)
            line = pending.get("line") or "friendly_support"
            pos = pending.get("position")
            cmd = f"play {idx} {line} {pos} {tid}" if pos else f"play {idx} {line} 0 {tid}"
            match.pop("pending_target", None)
            _save_state(data)
            reply = handle_kardsengine(PROJECT_ROOT, cmd, sender, session_id)
            async for r in _kardsengine_reply(event, reply):
                yield r
            return
        if pending and raw_text.lower() in {"c", "cancel", "取消"}:
            match.pop("pending_target", None)
            _save_state(data)
            yield event.plain_result("已取消使用这张牌")
            return
        _save_state(data)
        if not raw_text:
            return
        # 对局模式：识别短指令（<8 字符）并转发给 kards_engine
        if len(raw_text) > KE_MODE_LEN_MAX:
            yield event.plain_result(
                f"指令过长（{len(raw_text)} 字符，需 <8）：{raw_text}\n{KTD_INSTR_TIP}"
            )
            return
        cmd, err = _ke_short_to_text(_ktd_state_from_match(match), raw_text)
        if err == "exit":
            _exit_match(match, sender, "exit", raw_text)
            _save_state(data)
            yield event.plain_result("已退出对局模式")
            return
        if err:
            yield event.plain_result(err + "\n" + KTD_INSTR_TIP)
            return
        if cmd == "help":
            yield event.plain_result(handle_kardsengine(PROJECT_ROOT, "help", sender, session_id))
            return
        if cmd.startswith("__attack__"):
            uid = cmd.split("__attack__", 1)[1]
            target = _ke_first_enemy(uid)
            if not target:
                yield event.plain_result("没有可攻击的敌方单位")
                return
            cmd = f"attack {uid} {target}"
        if cmd.startswith("__attack_with__"):
            # a<N> <目标>：攻击者按己方位置编号解析，目标已显式给出
            rest = cmd.split("__attack_with__", 1)[1]
            atk_num, _, tgt_id = rest.partition(" ")
            try:
                eng = load_engine(PROJECT_ROOT)
                attacker, atk_is_hq = _resolve_num(eng, eng.current_player, atk_num)
            except Exception:
                attacker, atk_is_hq = "", False
            if atk_is_hq or not attacker:
                yield event.plain_result(f"找不到攻击单位「{atk_num}」，编号见棋盘")
                return
            cmd = f"attack {attacker} {tgt_id}"
        # p 指令：指向性牌先询问目标（p0 → 若牌需目标 → 存 pending，等下条消息给目标）
        m_play = re.match(r"^play (\d+) (friendly_support|front)(?: (\S+))?(?: (\S+))?$", cmd or "")
        if m_play and raw_text.lower() not in {"hq", "总部"}:
            idx = int(m_play.group(1))
            line = m_play.group(2)
            pos = m_play.group(3)
            tgt = m_play.group(4)
            if not tgt:
                engine = load_engine(PROJECT_ROOT)
                try:
                    hand = engine.players[engine.current_player].hand
                    card = hand[idx] if idx < len(hand) else None
                except Exception:
                    card = None
                cid = getattr(card, "id", "") or ""
                if card is not None and _engine_card_needs_target(engine, cid):
                    match["pending_target"] = {
                        "hand_index": idx,
                        "line": line,
                        "position": pos,
                        "player": engine.current_player,
                        "card_id": cid,
                    }
                    _save_state(data)
                    yield event.plain_result(f"这张牌需要指定目标，直接回复目标编号，或回「取消」")
                    return
        reply = handle_kardsengine(PROJECT_ROOT, cmd, sender, session_id)
        async for r in _kardsengine_reply(event, reply):
            yield r
    except Exception:
        import traceback
        self.logger.error("[ktd-debug] capture 异常:\n" + traceback.format_exc())
        return


async def _kardsmatch_locked(self, event, args):
    async with _MATCH_LOCK:
        async for r in self._kardsmatch_body(event, args):
            yield r


def _load_state() -> dict:
    try:
        raw = STATE_FILE.read_text(encoding="utf-8")
        data = json.loads(raw) if raw.strip() else {}
    except FileNotFoundError:
        data = {}
    except json.JSONDecodeError:
        raise ValueError(f"STATE_JSON_INVALID {STATE_FILE}")
    if not isinstance(data, dict):
        raise ValueError(f"STATE_JSON_INVALID {STATE_FILE}")
    data.setdefault("matches", {})
    if not isinstance(data["matches"], dict):
        raise ValueError(f"STATE_MATCHES_INVALID {STATE_FILE}")
    return data


def _save_state(data: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STATE_FILE)


def _players(match: dict) -> list[dict]:
    return list(match.get("players") or [])


def _is_player(match: dict, sender: str) -> bool:
    return any(str(p.get("sender") or "") == sender for p in _players(match))


def _player_index(match: dict, sender: str) -> int:
    for index, player in enumerate(_players(match)):
        if str(player.get("sender") or "") == sender:
            return index
    return -1


def _append_log(match: dict, kind: str, sender: str, text: str) -> None:
    logs = match.setdefault("log", [])
    logs.append({
        "time": _now(),
        "kind": kind,
        "sender": sender,
        "text": text,
    })
    # 只保留最近 200 条，防止长期对局把 state 撑爆
    if len(logs) > 200:
        del logs[:-200]


def _safe_serialize(value, seen: set[int] | None = None):
    """Safe serialize with a hard fallback: never raise on exotic objects."""
    try:
        return _safe_serialize_impl(value, seen)
    except Exception as exc:
        return {
            "__serialize_error__": exc.__class__.__name__,
            "text": str(exc),
            "__class__": type(value).__name__,
            "__repr__": repr(value),
        }


def _safe_serialize_impl(value, seen: set[int] | None = None):
    if seen is None:
        seen = set()
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, bytes):
        return {"__bytes_base64__": base64.b64encode(value).decode("ascii")}
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, enum.Enum):
        return {
            "__enum__": type(value).__name__,
            "name": value.name,
            "value": _safe_serialize(value.value, seen),
        }
    if isinstance(value, (list, tuple, set, frozenset)):
        return [_safe_serialize(item, seen) for item in value]
    if isinstance(value, dict):
        return {str(key): _safe_serialize(item, seen) for key, item in value.items()}

    obj_id = id(value)
    if obj_id in seen:
        return {"__cycle__": type(value).__name__}
    seen.add(obj_id)

    for method_name in ("toDict", "to_dict", "model_dump", "dict"):
        method = getattr(value, method_name, None)
        if callable(method):
            try:
                dumped = method()
                if dumped is not value:
                    return _safe_serialize(dumped, seen)
            except Exception:
                pass
    json_method = getattr(value, "json", None)
    if callable(json_method):
        try:
            dumped = json_method()
            if isinstance(dumped, str):
                return _safe_serialize(json.loads(dumped), seen)
            if dumped is not value:
                return _safe_serialize(dumped, seen)
        except Exception:
            pass
    if dataclasses.is_dataclass(value):
        return _safe_serialize(dataclasses.asdict(value), seen)
    import inspect
    if inspect.iscoroutine(value):
        value.close()
        return {"__coroutine__": type(value).__name__}
    if hasattr(value, "__dict__"):
        return {
            "__class__": type(value).__name__,
            "__dict__": _safe_serialize(vars(value), seen),
        }
    return {"__repr__": repr(value), "__class__": type(value).__name__}


def _call0(obj, name: str):
    try:
        method = getattr(obj, name, None)
        if callable(method):
            result = method()
            # 协程不能当数据序列化，也不该留着不 await（会报 never awaited）
            import inspect
            if inspect.iscoroutine(result):
                result.close()
                return {"__coroutine__": name}
            return _safe_serialize(result)
    except Exception as exc:
        return {"__error__": exc.__class__.__name__, "text": str(exc)}
    return None


def _message_count(event) -> int:
    try:
        chain = getattr(getattr(event, "message_obj", None), "message_chain", None)
        return len(chain) if isinstance(chain, list) else 0
    except Exception:
        return 0


def _capture_event(event) -> dict:
    try:
        message_str = event.get_message_str()
    except Exception:
        message_str = getattr(event, "message_str", None)
    try:
        message_outline = event.get_message_outline()
    except Exception:
        message_outline = None

    return {
        "capture_time": _now(),
        "event_class": type(event).__name__,
        "message_str": message_str,
        "message_outline": message_outline,
        "message_count": _message_count(event),
        "message_type": _call0(event, "get_message_type"),
        "session_id": str(event.get_session_id() or ""),
        "unified_msg_origin": _safe_serialize(getattr(event, "unified_msg_origin", None)),
        "sender_id": _call0(event, "get_sender_id"),
        "sender_name": _call0(event, "get_sender_name"),
        "group_id": _call0(event, "get_group_id"),
        "platform_id": _call0(event, "get_platform_id"),
        "platform_name": _call0(event, "get_platform_name"),
        "is_admin": _call0(event, "is_admin"),
        "is_private_chat": _call0(event, "is_private_chat"),
        "is_wake_up": _call0(event, "is_wake_up"),
    }
    # 已移除 event/message_obj 全量序列化（_safe_serialize(event) 等）：
    # 单条曾达 2.3MB，24 局累积 261MB，每条指令全量读写把事件循环卡死 20 秒。


def _append_capture(match: dict, sender: str, capture: dict) -> None:
    # captures 只保留最近 50 条：曾无限追加导致 state 文件膨胀到 261MB，
    # 每条指令全量读写把事件循环卡死 20 秒。这里做硬上限。
    captures = match.setdefault("captures", [])
    captures.append(capture)
    if len(captures) > 50:
        del captures[:-50]
    match["capture_count"] = len(captures)
    fields = sorted(capture.keys())
    _append_log(match, "capture", sender, "captured_fields=" + ",".join(fields))


def _find_match(data: dict, session_id: str, match_id: str = "", sender: str = "") -> dict | None:
    matches = data.get("matches", {})
    if match_id:
        match = matches.get(match_id)
        if isinstance(match, dict) and str(match.get("session_id") or "") == session_id:
            return match
        return None

    def _hit(m: dict) -> bool:
        if not isinstance(m, dict) or m.get("status") not in {STATUS_WAITING, STATUS_ACTIVE}:
            return False
        sid = str(m.get("session_id") or "")
        # 同 _find_match_for_sender：兼容完整 session_id 与裸 sender 两种口径
        return sid == session_id or (sender and sid == sender)

    candidates = [m for m in matches.values() if _hit(m)]
    candidates.sort(key=lambda m: int(m.get("updated_at") or 0), reverse=True)
    return candidates[0] if candidates else None


def _find_match_for_sender(data: dict, session_id: str, sender: str) -> dict | None:
    matches = data.get("matches", {})

    def _hit(m: dict) -> bool:
        if not isinstance(m, dict) or m.get("status") not in {STATUS_WAITING, STATUS_ACTIVE}:
            return False
        if not _is_player(m, sender):
            return False
        # session_id 可能是完整 unified id，也可能是裸 sender（历史 match）；
        # 两者都接受，避免 ktd 建局与 capture 拦截口径不一致导致短指令漏接
        sid = str(m.get("session_id") or "")
        return sid == session_id or sid == sender

    candidates = [m for m in matches.values() if _hit(m)]
    candidates.sort(key=lambda m: int(m.get("updated_at") or 0), reverse=True)
    return candidates[0] if candidates else None


def _exit_match(match: dict, sender: str, kind: str, text: str = "") -> None:
    match["status"] = STATUS_ENDED
    match["updated_at"] = _now()
    _append_log(match, kind, sender, text)


def _is_raw_exit_text(text: str) -> bool:
    return text.strip().lower() in {"exit", "投降", "退出"}


def _ktd_result_text(result) -> str:
    chain = getattr(result, "chain", None) or []
    texts = []
    for comp in chain:
        text = getattr(comp, "text", None)
        texts.append(text if isinstance(text, str) else str(comp))
    if not texts:
        return str(result)
    return "\n".join(texts)


def _ktd_block(event) -> None:
    try:
        event.should_call_llm(False)
    except Exception:
        pass
    try:
        event.call_llm = False
    except Exception:
        pass


# ---------- kardsengine 对局模式（ktd 入口） ----------
# `ktd` 直接进对局：创建 kards_match 对局后自动 `new` 一局 kards_engine（卡组从
# bilikards 读），并出棋盘+手牌图。进入对局后 `capture_message` 拦截该用户所有消息
# 并识别为短指令（每条 <7 字符）；退出用 exit/投降/退出。短指令实现参照 bilikards
# 的 diy 模式（session 隔离 + event_message_type 拦截 + should_call_llm(False) 不进 LLM）。

KE_MODE_EXIT_ALIASES = {"exit", "quit", "退出", "结束", "bye", "q", "x", "投降"}
KE_MODE_LEN_MAX = 8  # 支持 pN 左/右/XY、upN XY 等带位置参数的指令（最长 8 字符）


def _engine_card_needs_target(engine, card_id: str) -> bool:
    """卡牌是否指向性（注册效果里 target == specified）。"""
    try:
        effs = engine.card_effects.get(str(card_id)) or []
    except Exception:
        return False
    return any(getattr(e, "target", "") == "specified" for e in effs)


def _engine_target_prompt(engine, card_id: str, hand_index: int) -> str:
    """指向性牌打出后的目标询问文案（含可选目标列表）。"""
    card = None
    try:
        card = engine.players[engine.current_player].hand[hand_index]
    except Exception:
        pass
    name = getattr(card, "name", card_id) if card is not None else card_id
    lines = [f"「{name}」需要指定目标，直接回复目标编号（如 2、u3、hq）", "可选目标："]
    cur = engine.current_player
    opts = []
    for u in engine.units:
        side = "友方" if u.owner == cur else "敌方"
        opts.append(f"{side} {u.id} {getattr(u, 'name', '')}({getattr(u, 'attack', 0)}/{getattr(u, 'defense', 0)})")
    lines += opts if opts else ["（场上没有单位）"]
    lines.append("取消=放弃使用这张牌")
    return "\n".join(lines)


def _ke_short_to_text(state: dict, short: str) -> tuple[str | None, str | None]:
    """Map a short instruction to a kardsengine subcommand text.

    Returns (text, None) to run it, (None, "exit") to leave the mode, or
    (None, error_message) when the instruction is unknown.
    """
    s = short.strip().lower()
    if s in KE_MODE_EXIT_ALIASES:
        return None, "exit"
    p1 = str(state.get("p1") or "Britain")
    p2 = str(state.get("p2") or "Germany")
    seed = int(state.get("seed") or 0)
    if s == "n":
        return f"new {p1} {p2} {seed}", None
    if s == "s":
        return "status", None
    if s == "d":
        return "draw 1", None
    if s == "e":
        return "end", None
    if s == "j":
        return "json", None
    if s == "h":
        return "help", None
    if len(s) == 2 and s[0] in "pam" and s[1].isdigit():
        idx = int(s[1])
        if s[0] == "p":
            return f"play {idx} friendly_support 0", None
        if s[0] == "m":
            # m<N> 与 up<N> 同义：把己方位置编号 N 的单位移到前线
            return f"move {idx} front 右", None
        if s[0] == "a":
            return f"__attack__{idx}", None  # 运行时按当前战场找目标
    # up<N> [位置]: 把后线编号 N 的单位移到前线，位置=左/右/XY（如 1-3、13）
    m_up = __import__("re").match(r"^up(\d+)\s*(.*)$", s)
    if m_up:
        idx = m_up.group(1)
        pos = m_up.group(2).strip()
        if pos in {"", "左", "右", "left", "right", "l", "r"}:
            return f"move {idx} front {pos or '右'}", None
        if pos.replace("-", "").isdigit():
            return f"move {idx} front {pos}", None
    # a<N> <目标编号>: 攻击己方编号 N 的单位 → 敌方编号目标（目标编号按渲染序列解析，含 HQ）
    # 攻击者 N 按己方位置编号解析（含 HQ 锚点），目标支持 2、u1、hq、总部
    m_a = __import__("re").match(r"^a\s*(u?\d+)\s*(u?\d+|hq|总部)$", s)
    if m_a:
        tgt = m_a.group(2)
        tgt_id = tgt if (tgt.startswith("u") or not tgt.isdigit()) else f"u{tgt}"
        return f"__attack_with__{m_a.group(1)} {tgt_id}", None
    # p<N> + 位置参数：p0 左 / p0 右 / p0 1-3 / p0 13
    # 单位只能部署到后线，位置决定其在后线编号序列中的插入点
    if len(s) > 2 and s[0] == "p" and s[1].isdigit():
        idx = s[1]
        rest_pos = s[2:].strip()
        if rest_pos in {"左", "右", "left", "right", "l", "r"}:
            return f"play {idx} friendly_support {rest_pos}", None
        if rest_pos.replace("-", "").isdigit() and rest_pos:
            return f"play {idx} friendly_support {rest_pos}", None
    return None, f"未知指令「{short}」，h 查看"


def _ke_first_enemy(attacker_num: str) -> str:
    """First enemy unit the given attacker can attack, else ''.

    attacker_num 优先按 己方位置编号（棋盘左上角编号，含 HQ）解析，
    解析失败再按 unit id（u<N>）兜底。
    """
    try:
        eng = load_engine(PROJECT_ROOT)
        if not eng.players:
            return ""
        attacker = None
        try:
            attacker, _is_hq = _resolve_num(eng, eng.current_player, attacker_num)
        except Exception:
            attacker = None
        if attacker is None:
            attacker = eng.get_unit(attacker_num)
        if attacker is None:
            return ""
        pid = attacker.owner
    except Exception:
        return ""
    enemies = sorted(
        (u for u in eng.units if u.owner != pid),
        key=lambda u: (u.line, u.slot, u.id),
    )
    for u in enemies:
        try:
            ok, _ = eng.can_attack(attacker.id, "unit", u.id)
        except Exception:
            ok = False
        if ok:
            return u.id
    return ""


async def _kardsengine_reply(event, reply: str):
    """Yield board/hand images; state text is dropped (no 游戏状态 print).

    只发棋盘/手牌图；游戏状态文字被过滤掉。渲染失败时回退纯文本（仅错误信息）。
    """
    from astrbot.api.message_components import Image

    # 只保留给玩家看的文字：丢掉 状态行 / KARDS_ENGINE_XXX 的 JSON 行。
    # 棋盘图已包含全部状态；文字只留规则错误等人类可读提示。
    kept = []
    for ln in str(reply or "").splitlines():
        t = ln.strip()
        if not t:
            continue
        if "游戏状态" in t:
            continue
        if t.startswith("KARDS_ENGINE_"):
            # 形如 "KARDS_ENGINE_ERROR 中文提示" 的错误行：剥掉前缀保留中文。
            # "KARDS_ENGINE_QQ ..." 是给机器的提示，整行丢弃。
            if t.startswith("KARDS_ENGINE_QQ"):
                continue
            body = t.split(" ", 1)[1].strip() if " " in t else ""
            if body and not body.startswith(("{", "[", '{"')):
                kept.append(body)
            continue
        if t.startswith("kardsengine|") or t.startswith("kardsmatch|"):
            continue  # help 行在输入提示时才显示
        kept.append(t)
    cleaned = "\n".join(kept).strip()
    if cleaned:
        yield event.plain_result(cleaned)
    try:
        imgs = kardsengine_images(PROJECT_ROOT)
    except Exception as exc:
        # 渲染失败也只输出过滤后的文字 + 失败原因，不把 JSON 带出去
        yield event.plain_result((cleaned + f"\nKARDS_ENGINE_IMAGE_FAILED {exc.__class__.__name__} {exc}").strip())
        return
    if imgs:
        yield event.chain_result([Image.fromFileSystem(str(p)) for p in imgs])


# ---------- ktd 对局模式 ----------
_NATIONS = {
    "Britain", "Germany", "Japan", "Soviet", "USA", "France",
    "Italy", "Poland", "Finland", "Anzac", "Neutral",
}
KTD_INSTR_TIP = (
    "已进入对局模式（已自动建局，卡组从 bilikards 读）\n"
    "短指令（每条 <8 字符，编号见棋盘）：\n"
    "n=重开\n"
    "s=状态\n"
    "d=抽1张\n"
    "e=结束回合\n"
    "p<N>=打出手牌N号\n"
    "p<N>左 / p<N>右=部署到编号序列左/右\n"
    "a<N>=攻击前线首个可攻击敌人\n"
    "a<N> <编号>=攻击敌方编号（含总部）\n"
    "m<N>=单位N号移到前线\n"
    "j=JSON快照\n"
    "h=帮助\n"
    "exit/投降/退出=退出对局"
)


def _player_nation(match: dict, index: int, default: str = "Britain") -> str:
    players = match.get("players") or []
    if index < len(players):
        return str(players[index].get("nation") or default)
    return default


def _ktd_state_from_match(match: dict) -> dict:
    seed = str(match.get("seed") or "0")
    try:
        seed_int = int(seed) if seed.isdigit() else 0
    except Exception:
        seed_int = 0
    # `ktd Soviet Germany 7` 解析后存 match["p1_nation"]/["p2_nation"]，
    # 优先读取；没有预设时回退到 players[index]["nation"]，再回退默认。
    p1 = str(match.get("p1_nation") or _player_nation(match, 0, "Britain"))
    p2 = str(match.get("p2_nation") or _player_nation(match, 1, "Germany"))
    return {"p1": p1, "p2": p2, "seed": seed_int}


def _parse_td_kw(kw: str) -> dict | None:
    """Parse `td/ktd <p1国家> <p2国家> <seed>` into match fields, else None."""
    parts = str(kw or "").split()
    if (
        len(parts) == 3
        and parts[0] in _NATIONS
        and parts[1] in _NATIONS
        and parts[2].isdigit()
    ):
        return {"p1_nation": parts[0], "p2_nation": parts[1], "seed": int(parts[2])}
    return None
    try:
        event._has_send_oper = True
    except Exception:
        pass
    try:
        event.set_extra("provider_request", None)
    except Exception:
        pass
    try:
        event.set_extra("activated_handlers", [])
    except Exception:
        pass
    try:
        event.stop_event()
    except Exception:
        pass


def _ktd_clean(text: str) -> str:
    text = text.replace("KARDS_MATCH_STARTED\n", "已进入对局模式\n")
    text = text.replace("KARDS_MATCH_ALREADY_ACTIVE\n", "已有对局，不能重复开局\n")
    text = text.replace("KARDS_MATCH_UNKNOWN_SUBCOMMAND ", "未知命令 ")
    text = text.replace("KARDS_MATCH_ERROR ", "错误 ")
    text = text.replace("KARDS_MATCH_NOT_FOUND", "未找到对局")
    text = text.replace("KARDS_MATCH_STATUS", "状态")
    text = text.replace("match_id", "对局ID")
    text = text.replace("session_id", "会话ID")
    text = text.replace("current_player", "当前玩家")
    text = text.replace("player_count", "玩家数")
    text = text.replace("capture_count", "捕捉数")
    text = text.replace("matching_mode true", "对局模式")
    text = text.replace("matching_mode false", "未在对局")
    text = text.replace("rules simplified", "规则 simplified")
    text = text.replace("auto_kards_effects false", "自动完整KARDS效果 false")
    text = text.replace("no players", "暂无玩家")
    text = re.sub(r"KARDS_MATCH_[A-Z_]+", "", text)
    text = re.sub(r"player_", "玩家", text)
    return text.strip()


def _format_status(match: dict) -> str:
    players = _players(match)
    player_lines = "\n".join(
        f"player_{i + 1} sender={p.get('sender') or ''}"
        for i, p in enumerate(players)
    ) or "no players"
    current = match.get("current_player") or ""
    return "\n".join([
        "KARDS_MATCH_STATUS",
        f"match_id {match.get('match_id') or ''}",
        f"status {match.get('status') or ''}",
        f"session_id {match.get('session_id') or ''}",
        f"seed {match.get('seed') or ''}",
        f"turn {match.get('turn') or 1}",
        f"current_player {current}",
        f"player_count {len(players)}",
        f"capture_count {int(match.get('capture_count') or 0)}",
        "matching_mode true" if match.get("status") in {STATUS_WAITING, STATUS_ACTIVE} else "matching_mode false",
        player_lines,
        "rules simplified",
        "auto_kards_effects false",
    ])


def _format_log(match: dict) -> str:
    logs = list(match.get("log") or [])
    if not logs:
        return "KARDS_MATCH_LOG empty"
    lines = [f"KARDS_MATCH_LOG count={len(logs)}"]
    for i, item in enumerate(logs, start=1):
        lines.append(
            f"log_{i} time={item.get('time') or 0} kind={item.get('kind') or ''} sender={item.get('sender') or ''} text={item.get('text') or ''}"
        )
    lines.append(f"capture_count {int(match.get('capture_count') or 0)}")
    lines.append("captured_raw_message_output false")
    return "\n".join(lines)


def _sender_deck_note(sender: str) -> str:
    """ktd 建局前的卡组提示：有本地卡组则报告主国/盟国/张数，否则提示用默认。"""
    try:
        import sys as _sys
        _plugins_dir = str(Path(__file__).resolve().parent.parent)
        if _plugins_dir not in _sys.path:
            _sys.path.insert(0, _plugins_dir)
        from bilikards.manual_deck import load_deck, chat_user_key
        key = chat_user_key("default_1905724871", sender)
        deck = load_deck(key)
        cards = deck.get("cards") or {}
        if not cards:
            return ("你还没建本地卡组，这局先用默认卡组\n"
                    "发「卡组」可查看/编辑，建好后再 ktd 就用你的卡组")
        total = sum(cards.values())
        main = deck.get("main") or "?"
        ally = deck.get("ally")
        nations = main + (f"+{ally}" if ally and ally != "neutral" else "")
        return f"检测到你的本地卡组：{nations} 共{total}张，本局使用中"
    except Exception:
        return ""

@register(PLUGIN_NAME, "OpenCode", "QQ simplified KARDS match", "0.1.0")
class KardsMatch(Star):
    def __init__(self, context, config=None):
        super().__init__(context, config)
        self.config = config or {}
        DATA_DIR.mkdir(parents=True, exist_ok=True)

    @filter.event_message_type(
        filter.EventMessageType.PRIVATE_MESSAGE | filter.EventMessageType.GROUP_MESSAGE
    )
    @filter.command(COMMAND)
    async def kardsmatch(self, event: AstrMessageEvent, args: GreedyStr):
        # 加锁只在一处：_kardsmatch_locked 内部获取 _MATCH_LOCK
        # 这里不能再包一层，asyncio.Lock 不可重入，ktd 转发到这里会死锁
        try:
            async for r in _kardsmatch_locked(self, event, args):
                yield r
        except Exception:
            import traceback
            self.logger.error("[kardsmatch] 异常:\n" + traceback.format_exc())
            yield event.plain_result("指令处理异常，详见日志")

    async def _kardsmatch_body(self, event: AstrMessageEvent, args: GreedyStr):
        try:
            sender = str(event.get_sender_id() or "")
            session_id = str(event.get_session_id() or "")
            text = (args or "").strip()
            parts = text.split(None, 1)
            sub = parts[0].lower() if parts else "help"
            kw = parts[1].strip() if len(parts) > 1 else ""

            if sub in {"help", "帮助", ""}:
                yield event.plain_result(HELP_TEXT)
                return

            if sub == "cards":
                card_parts = kw.split(None, 1)
                if card_parts and card_parts[0].lower() == "search":
                    query = card_parts[1].strip() if len(card_parts) > 1 else ""
                    yield event.plain_result(_cards_search(query))
                    return
                yield event.plain_result("KARDS_MATCH_CARDS_UNKNOWN_SUBCOMMAND use cards search [query]")
                return

            data = _load_state()
            matches = data.setdefault("matches", {})

            if sub in {"start", "new", "开始", "td"}:
                existing = _find_match(data, session_id)
                if existing is not None:
                    yield event.plain_result(
                        "KARDS_MATCH_ALREADY_ACTIVE\n" + _format_status(existing)
                    )
                    return
                match_id = uuid.uuid4().hex[:8]
                now = _now()
                parsed = _parse_td_kw(kw)
                match = {
                    "match_id": match_id,
                    "session_id": session_id,
                    "status": STATUS_WAITING,
                    "seed": (parsed or {}).get("seed", kw or uuid.uuid4().hex[:8]),
                    "turn": 1,
                    "current_player": sender,
                    "created_at": now,
                    "updated_at": now,
                    "players": [{"sender": sender, "joined_at": now}],
                    "log": [],
                    "captures": [],
                    "capture_count": 0,
                }
                if parsed:
                    match["p1_nation"] = parsed["p1_nation"]
                    match["p2_nation"] = parsed["p2_nation"]
                _append_log(match, "start", sender, match["seed"])
                matches[match_id] = match
                _save_state(data)
                yield event.plain_result("KARDS_MATCH_STARTED\n" + _format_status(match))
                return

            if sub in {"status", "状态"}:
                match_id = kw.split(None, 1)[0] if kw else ""
                match = _find_match(data, session_id, match_id)
                if match is None:
                    yield event.plain_result("KARDS_MATCH_NOT_FOUND" + (f" {match_id}" if match_id else ""))
                    return
                yield event.plain_result(_format_status(match))
                return

            if sub in {"join", "加入"}:
                match = _find_match(data, session_id)
                if match is None:
                    yield event.plain_result("KARDS_MATCH_NOT_FOUND waiting match in this session")
                    return
                if match.get("status") != STATUS_WAITING:
                    yield event.plain_result("KARDS_MATCH_NOT_WAITING\n" + _format_status(match))
                    return
                if _is_player(match, sender):
                    yield event.plain_result("KARDS_MATCH_ALREADY_JOINED sender=" + sender)
                    return
                if len(_players(match)) >= 2:
                    yield event.plain_result("KARDS_MATCH_FULL")
                    return
                match.setdefault("players", []).append({"sender": sender, "joined_at": _now()})
                match["status"] = STATUS_ACTIVE
                first = str(_players(match)[0].get("sender") or "")
                match["current_player"] = first
                match["updated_at"] = _now()
                _append_log(match, "join", sender, "player_2")
                _save_state(data)
                yield event.plain_result("KARDS_MATCH_JOINED\n" + _format_status(match))
                return

            match = _find_match(data, session_id)
            if match is None:
                yield event.plain_result("KARDS_MATCH_NOT_FOUND in this session")
                return
            match_id = str(match.get("match_id") or "")

            if not _is_player(match, sender):
                yield event.plain_result("KARDS_MATCH_NOT_PLAYER sender=" + sender)
                return

            if sub in {"note", "记录"}:
                if match.get("status") != STATUS_ACTIVE:
                    yield event.plain_result("KARDS_MATCH_NOT_ACTIVE\n" + _format_status(match))
                    return
                if not kw:
                    yield event.plain_result("KARDS_MATCH_NOTE_EMPTY")
                    return
                _append_log(match, "note", sender, kw)
                match["updated_at"] = _now()
                _save_state(data)
                yield event.plain_result("KARDS_MATCH_NOTE_SAVED match_id=" + match_id + "\n" + kw)
                return

            if sub in {"end-turn", "endturn", "end_turn", "结束回合"}:
                if match.get("status") != STATUS_ACTIVE:
                    yield event.plain_result("KARDS_MATCH_NOT_ACTIVE\n" + _format_status(match))
                    return
                if str(match.get("current_player") or "") != sender:
                    yield event.plain_result(
                        "KARDS_MATCH_NOT_CURRENT_PLAYER current_player=" + str(match.get("current_player") or "")
                    )
                    return
                players = _players(match)
                index = _player_index(match, sender)
                next_index = (index + 1) % len(players)
                match["current_player"] = str(players[next_index].get("sender") or "")
                if next_index == 0:
                    match["turn"] = int(match.get("turn") or 1) + 1
                match["updated_at"] = _now()
                _append_log(match, "end-turn", sender, "next=" + match["current_player"])
                _save_state(data)
                yield event.plain_result("KARDS_MATCH_TURN_ENDED\n" + _format_status(match))
                return

            if sub in {"log", "日志"}:
                yield event.plain_result(_format_log(match))
                return

            if sub in {"resign", "认输", "投降", "exit", "退出"}:
                _exit_match(match, sender, "resign", kw)
                _save_state(data)
                yield event.plain_result("KARDS_MATCH_RESIGNED\n" + _format_status(match))
                return

            if sub in {"end", "结束"}:
                match["status"] = STATUS_ENDED
                match["updated_at"] = _now()
                _append_log(match, "end", sender, kw)
                _save_state(data)
                yield event.plain_result("KARDS_MATCH_ENDED\n" + _format_status(match))
                return

            yield event.plain_result("KARDS_MATCH_UNKNOWN_SUBCOMMAND " + sub + "\n" + HELP_TEXT)
        except Exception as exc:
            yield event.plain_result("KARDS_MATCH_ERROR " + exc.__class__.__name__ + " " + str(exc))
    @filter.event_message_type(
        filter.EventMessageType.PRIVATE_MESSAGE | filter.EventMessageType.GROUP_MESSAGE
    )
    async def capture_message(self, event: AstrMessageEvent):
        sender = str(event.get_sender_id() or "")
        session_id = str(event.get_session_id() or "")
        try:
            async with _MATCH_LOCK:
                async for r in _capture_message_locked(self, event, sender, session_id):
                    yield r
        except Exception:
            import traceback
            self.logger.error("[ktd-debug] capture 异常:\n" + traceback.format_exc())
            return


    async def kardsengine(self, event: AstrMessageEvent, args: GreedyStr):
        async with _MATCH_LOCK:
            sender = str(event.get_sender_id() or "")
            session_id = str(event.get_session_id() or "")
            text = (args or "").strip()
        parts = text.split()
        sub = (parts[0].lower() if parts else "")
        reply = handle_kardsengine(PROJECT_ROOT, text, sender, session_id)
        if sub in {"help", "帮助", "?"}:
            yield event.plain_result(reply)
            return
        # 每次操作后：先战场棋盘图，再接一张手牌拼接宽图
        async for r in _kardsengine_reply(event, reply):
            yield r

    @filter.event_message_type(
        filter.EventMessageType.PRIVATE_MESSAGE | filter.EventMessageType.GROUP_MESSAGE
    )
    @filter.command("ktd")
    async def ktd(self, event: AstrMessageEvent, args: GreedyStr):
        sender = str(event.get_sender_id() or "")
        session_id = str(event.get_session_id() or "")
        created = False
        async for result in self.kardsmatch(event, "td " + (args or "")):
            raw = _ktd_result_text(result)
            if str(raw).startswith("KARDS_MATCH_STARTED"):
                created = True
            yield event.plain_result(_ktd_clean(raw))
        async with _MATCH_LOCK:
            if created:
                # 直接进对局：优先用发送者 bilikards 手动卡组建 kards_engine 局，并出图
                parsed = _parse_td_kw(args or "")
                p1 = (parsed or {}).get("p1_nation", "Britain")
                p2 = (parsed or {}).get("p2_nation", "Germany")
                seed = (parsed or {}).get("seed", 0)
                deck_note = _sender_deck_note(sender)
                reply = handle_kardsengine(PROJECT_ROOT, f"new {p1} {p2} {seed}", sender, session_id)
                if deck_note:
                    yield event.plain_result(deck_note)
                async for r in _kardsengine_reply(event, reply):
                    yield r
                yield event.plain_result(KTD_INSTR_TIP)
        _ktd_block(event)

    @filter.event_message_type(
        filter.EventMessageType.PRIVATE_MESSAGE | filter.EventMessageType.GROUP_MESSAGE
    )
    @filter.command("td")
    async def td(self, event: AstrMessageEvent, args: GreedyStr):
        async for result in self.kardsmatch(event, "td " + (args or "")):
            yield result

    @filter.event_message_type(
        filter.EventMessageType.PRIVATE_MESSAGE | filter.EventMessageType.GROUP_MESSAGE
    )
    @filter.command("cards")
    async def cards(self, event: AstrMessageEvent, args: GreedyStr):
        text = (args or "").strip()
        parts = text.split(None, 1)
        if parts and parts[0].lower() == "search":
            query = parts[1].strip() if len(parts) > 1 else ""
            yield event.plain_result(_cards_search(query))
            return
        yield event.plain_result("CARDS_UNKNOWN_SUBCOMMAND use cards search [query]")

    @llm_tool(name="kards_card_search")
    async def tool_kards_card_search(self, event: AstrMessageEvent, query: str):
        """Search local KARDS cards and return complete raw card JSON.

        Args:
            query(string): search query, keyword, ordinary case-insensitive text, or :ID: case-sensitive card id filter.
        """
        # 搜索结果只返回给模型，不再直接发到聊天
        return _cards_search(query)