#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""QQ kards_match bridge to kards_engine. Pure text; no source deletion."""
from __future__ import annotations

from pathlib import Path
import shlex

from kards_engine import KardsEngine, QQKardsAdapter, build_qq_deck
from kards_engine.kards_engine import FRIENDLY_SUPPORT, FRONT, ENEMY_SUPPORT

HELP = """KARDS_ENGINE_QQ 尽量简洁
kardsengine|ke help
kardsengine|ke new [p1nation] [p2nation] [seed]  新建双人局，39张本地牌构筑，先手p1
kardsengine|ke reset                              同 new
kardsengine|ke status
kardsengine|ke draw [count]                       当前玩家抽牌
kardsengine|ke mulligan [0 2 ...]                 仅开局一次，任意数量换牌
kardsengine|ke play <hand_index> [line] [slot|位置] [target_id]  使用/部署；line=friendly_support/front/enemy_support；位置=左/右/XY（如 1-3、13）表示在编号X与Y之间部署；target_id用于specified目标
kardsengine|ke move <编号|unit_id> <line> [位置]      移动单位（唯一合法：己方后线→前线；前线不可主动撤退、不可进敌方后线、同线不可互换；位置=左/右/XY）
kardsengine|ke attack <编号|unit_id> <目标编号|unit_id>  攻击；目标编号按敌方编号序列解析，含 HQ（如 hq/总部）
kardsengine|ke hq <编号|unit_id> [hq_owner]            默认攻击对手总部
kardsengine|ke counter <card_id>                  当前玩家激活反制指令，不算使用
kardsengine|ke end                                结束回合
kardsengine|ke json                               完整 snapshot 不截断
对局模式入口是 ktd（= kardsmatch td）：进入后自动建局（卡组从 bilikards 读），拦截该用户所有消息当短指令(<7字符)
kardsengine|ke save                               保存完整状态
kards_match simplified 仍是 kardsmatch/td/cards；本命令独立使用 kards_engine"""


def engine_state_file(project_root: Path) -> Path:
    return project_root / "data" / "plugin_data" / "kards_match" / "kards_engine_state.json"


def register_per_card_effects(eng: KardsEngine, skipped_config=None) -> KardsEngine:
    """Attach explicit per-card effects and read skipped metadata; no inference."""
    eng.clear_card_effects()
    try:
        from kards_engine.per_card_effects import register_per_card_effects as register_base
        register_base(eng)
    except Exception as exc:
        eng.unapplied.append({"per_card_registry": "base", "error": str(exc)})
    try:
        from kards_engine.per_card_effects_remaining import register_remaining_per_card_effects
        register_remaining_per_card_effects(eng)
    except Exception as exc:
        eng.unapplied.append({"per_card_registry": "remaining", "error": str(exc)})
    try:
        from kards_engine.per_card_effects_backfill import register_backfill_effects
        register_backfill_effects(eng)
    except Exception as exc:
        eng.unapplied.append({"per_card_registry": "backfill", "error": str(exc)})
    try:
        from kards_engine.BATCH_802 import register as register_batch802
        register_batch802(eng)
    except Exception as exc:
        eng.unapplied.append({"per_card_registry": "batch802", "error": str(exc)})
    try:
        from kards_engine.BATCH_803 import register as register_batch803
        register_batch803(eng)
    except Exception as exc:
        eng.unapplied.append({"per_card_registry": "batch803", "error": str(exc)})
    try:
        from kards_engine.BATCH_804 import register as register_batch804
        register_batch804(eng)
    except Exception as exc:
        eng.unapplied.append({"per_card_registry": "batch804", "error": str(exc)})
    try:
        from kards_engine.BATCH_805 import register as register_batch805
        register_batch805(eng)
    except Exception as exc:
        eng.unapplied.append({"per_card_registry": "batch805", "error": str(exc)})
    try:
        from kards_engine.BATCH_806 import register as register_batch806
        register_batch806(eng)
    except Exception as exc:
        eng.unapplied.append({"per_card_registry": "batch806", "error": str(exc)})
    try:
        from kards_engine.BATCH_807 import register as register_batch807
        register_batch807(eng)
    except Exception as exc:
        eng.unapplied.append({"per_card_registry": "batch807", "error": str(exc)})
    try:
        from kards_engine.BATCH_808 import register as register_batch808
        register_batch808(eng)
    except Exception as exc:
        eng.unapplied.append({"per_card_registry": "batch808", "error": str(exc)})
    try:
        from kards_engine.BATCH_809 import register as register_batch809
        register_batch809(eng)
    except Exception as exc:
        eng.unapplied.append({"per_card_registry": "batch809", "error": str(exc)})
    try:
        from kards_engine.BATCH_810 import register as register_batch810
        register_batch810(eng)
    except Exception as exc:
        eng.unapplied.append({"per_card_registry": "batch810", "error": str(exc)})
    try:
        from kards_engine.BATCH_811 import register as register_batch811
        register_batch811(eng)
    except Exception as exc:
        eng.unapplied.append({"per_card_registry": "batch811", "error": str(exc)})
    try:
        from kards_engine.skipped_card_hooks import load_skipped_cards
        load_skipped_cards(eng, skipped_config)
    except Exception as exc:
        eng.unapplied.append({"per_card_registry": "skipped_cards", "error": str(exc)})
    return eng


# kards_engine 子模块 mtime 签名缓存：只有源文件真变了才 reload，
# 否则直接复用上次 reload 的类，避免每次指令都重新加载 5 个大模块（响应慢的根因）。
_ENGINE_MOD_FILES = ("kards_engine.py", "__init__.py", "per_card_effects.py",
                    "per_card_effects_remaining.py", "per_card_effects_backfill.py",
                    "skipped_card_hooks.py", "semantic_rules.py")
_RELOAD_CACHE: dict = {}


def _engine_mod_signature() -> tuple:
    """kards_engine 相关源文件的 mtime 签名；任一变则签名变。

    目录从已导入的 kards_engine 包实际位置取（不能靠 parents 硬算层级，
    曾因此指错到 data/ 导致签名恒为 0、代码更新后永不重载）。
    """
    try:
        import kards_engine as _pkg
        root = Path(_pkg.__file__).resolve().parent
    except Exception:
        root = Path(__file__).resolve().parents[3] / "kards_engine"
    sig = []
    for name in _ENGINE_MOD_FILES:
        f = root / name
        try:
            sig.append((name, f.stat().st_mtime_ns))
        except OSError:
            sig.append((name, 0))
    return tuple(sig)


def _reload_kards_engine():
    """Reload kards_engine submodules when source changed; otherwise reuse cache.

    kards_engine 是项目根独立包，AstrBot 重载 kards_match 插件不会清理其模块缓存，
    导致改动不生效。这里按 mtime 签名判断：仅在源文件变化时 reload，平时零开销。
    返回 reload 后的 KardsEngine 类，调用方用新类构造引擎。
    """
    sig = _engine_mod_signature()
    if _RELOAD_CACHE.get("sig") == sig and _RELOAD_CACHE.get("KE") is not None:
        return _RELOAD_CACHE["KE"]

    import importlib
    import kards_engine.kards_engine as _ke
    import kards_engine.per_card_effects
    import kards_engine.per_card_effects_remaining
    import kards_engine.skipped_card_hooks
    import kards_engine
    # reload 顺序：ke 先（产生新类）→ 包（从新 ke 取新类）→ 子模块（from 包 import 时拿到新类）
    importlib.reload(_ke)
    importlib.reload(kards_engine)
    importlib.reload(kards_engine.per_card_effects)
    importlib.reload(kards_engine.per_card_effects_remaining)
    importlib.reload(kards_engine.skipped_card_hooks)
    importlib.reload(kards_engine)
    # reload 后从子模块取新类，避免顶层 from-import 绑定旧类
    _RELOAD_CACHE["sig"] = sig
    _RELOAD_CACHE["KE"] = _ke.KardsEngine
    _RELOAD_CACHE["QQKardsAdapter"] = _ke.QQKardsAdapter
    return _ke.KardsEngine


def force_reload_kards_engine() -> "KardsEngine":
    """忽略缓存强制 reload（改完代码用；正常指令走 mtime 缓存）。"""
    _RELOAD_CACHE.clear()
    return _reload_kards_engine()


def load_engine(project_root: Path) -> KardsEngine:
    """Load the persisted engine, cached in memory.

    缓存引擎对象，避免每次指令都重新 load_full + 注册几千条 per_card 效果（响应慢的主因）。
    key = (状态文件 mtime, 引擎代码 mtime 签名)；代码或状态变化时重建。
    save_engine 会刷新缓存，保证同一引擎对象被复用。
    """
    # 检查 engine_bridge 本身是否变化，变化则 reload 整个模块（确保顶层逻辑最新）
    try:
        import engine_bridge as _eb
        if not hasattr(load_engine, "_eb_mtime"):
            load_engine._eb_mtime = Path(_eb.__file__).stat().st_mtime_ns
        else:
            _eb_mtime = Path(_eb.__file__).stat().st_mtime_ns
            if _eb_mtime != load_engine._eb_mtime:
                import importlib
                importlib.reload(_eb)
                load_engine._eb_mtime = _eb_mtime
    except Exception:
        pass

    p = engine_state_file(project_root)
    KE = _reload_kards_engine()
    key = (p, p.stat().st_mtime_ns if p.exists() else 0, _engine_mod_signature())
    cached = _ENGINE_CACHE.get("key")
    if cached == key and _ENGINE_CACHE.get("eng") is not None:
        return _ENGINE_CACHE["eng"]
    if p.exists():
        eng = register_per_card_effects(KE.load_full(p))
    else:
        eng = register_per_card_effects(KE(seed=0))
    _ENGINE_CACHE["key"] = key
    _ENGINE_CACHE["eng"] = eng
    return eng


_ENGINE_CACHE: dict = {"key": None, "eng": None}


def new_adapter(eng: KardsEngine):
    """构造使用 reload 后 kards_engine 代码的 QQ 适配器。

    顶层 from-import 的 QQKardsAdapter 是旧绑定；这里从 mtime 缓存
    （未变则复用，变了才 reload）取新类，确保部署显示/槽数规则生效且零开销。
    """
    if _RELOAD_CACHE.get("QQKardsAdapter") is None:
        _reload_kards_engine()
    return _RELOAD_CACHE["QQKardsAdapter"](eng)


def save_engine(project_root: Path, eng: KardsEngine) -> None:
    p = engine_state_file(project_root)
    p.parent.mkdir(parents=True, exist_ok=True)
    eng.save_full(p)
    # 保存后引擎对象与磁盘一致，直接刷新缓存 key，避免下一次 load_engine 重建（重新注册全部卡牌效果）
    try:
        _ENGINE_CACHE["key"] = (p, p.stat().st_mtime_ns, _engine_mod_signature())
        _ENGINE_CACHE["eng"] = eng
    except OSError:
        pass


def kardsengine_images(project_root: Path) -> list[Path]:
    """Render the battlefield board and the current player's hand strip after an operation.

    Returns [] when rendering is unavailable (no Pillow / render error); the text
    reply is always sent regardless.
    """
    try:
        import importlib

        # kards_engine 是项目根独立包，AstrBot 重载 kards_match 插件不会清理其
        # 模块缓存；按 mtime 判断 board_render 是否变化，变了才 reload（避免每次渲染都重载）。
        from kards_engine import board_render as _board_render

        br_sig = _board_render.__file__
        try:
            br_mtime = Path(br_sig).stat().st_mtime_ns
        except OSError:
            br_mtime = 0
        if _RELOAD_CACHE.get("board_sig") != br_mtime:
            importlib.reload(_board_render)
            _RELOAD_CACHE["board_sig"] = br_mtime
        render_board = _board_render.render_board
        render_hand_strip = _board_render.render_hand_strip
    except Exception:
        return []
    try:
        eng = load_engine(project_root)
        if not eng.players:
            return []
        folder = engine_state_file(project_root).parent
        folder.mkdir(parents=True, exist_ok=True)
        paths: list[Path] = []
        board = render_board(eng, folder / "kardsengine_board.png")
        if board.exists():
            paths.append(board)
        strip = render_hand_strip(eng, folder / "kardsengine_hand.png", eng.current_player)
        if strip.exists():
            paths.append(strip)
        return paths
    except Exception:
        return []


def _board_sequence(eng: KardsEngine, viewer: str) -> list[dict]:
    """全场统一编号序列（敌方与己方共用一套编号）。

    顺序：友方后线（友方 HQ 固定编号1 + 单位）→ 前线双方单位 → 敌方后线（含敌方 HQ）。
    同组内按 slot 升序，slot 相同按 uid。编号全程不间断。返回 [{'num','kind','uid','owner','line'}]。
    viewer 是看图者/指令发起者，其余玩家视为敌方。
    """
    enemy = next((pid for pid in eng.players if pid != viewer), None)
    seq: list[dict] = []

    def _push(pid: str, line: str | None, group: int, with_hq: bool) -> None:
        items: list[tuple[int, str, str]] = []  # (slot, uid, kind)
        if with_hq:
            items.append((int(getattr(eng.players[pid], "hq_slot", 0) or 0), "", "hq"))
        for u in eng.units:
            if getattr(u, "owner", None) != pid:
                continue
            if line is None or getattr(u, "line", None) == line:
                items.append((int(getattr(u, "slot", 0) or 0), u.id, "unit"))
        items.sort(key=lambda t: (t[0], t[1]))
        for slot, uid, kind in items:
            seq.append({"kind": kind, "uid": uid, "owner": pid, "line": line, "group": group})

    _push(viewer, FRIENDLY_SUPPORT, 0, True)
    for u in sorted((x for x in eng.units if getattr(x, "line", None) == FRONT),
                    key=lambda x: (int(getattr(x, "slot", 0) or 0), x.id)):
        seq.append({"kind": "unit", "uid": u.id, "owner": getattr(u, "owner", ""), "line": FRONT, "group": 1})
    if enemy:
        _push(enemy, FRIENDLY_SUPPORT, 2, True)
    for i, e in enumerate(seq):
        e["num"] = i + 1
    return seq


def _line_sequence(eng: KardsEngine, player_id: str) -> list[dict]:
    """兼容旧调用：返回全场统一序列（编号与棋盘一致）。"""
    return _board_sequence(eng, player_id)


def _resolve_num(eng: KardsEngine, player_id: str, arg: str) -> tuple[str, bool]:
    """把编号或单位 id 解析为 (unit_id, is_hq)。

    arg 支持：编号（如 3、#3、u3、HQ）、单位 id（u1）、数字槽位。
    HQ 解析出 ('', True)，调用方据此走 attack_hq 分支。
    """
    a = str(arg or "").strip().lstrip("#").lower()
    # 显式 HQ
    if a in {"hq", "总部", "h"}:
        return "", True
    # 编号解析：优先按后线序列编号匹配
    for e in _line_sequence(eng, player_id):
        if str(e["num"]) == a:
            return (("", True) if e["kind"] == "hq" else (e["uid"], False))
    # u<N> 单位 id
    m = __import__("re").match(r"^u?(\d+)$", a)
    if m:
        u = eng.get_unit("u" + m.group(1))
        if u is not None and u.owner == player_id:
            return (u.id, False)
    # 直接是单位 id（如 u3）；只认当前玩家的单位，防止拿敌方单位当攻击者
    u = eng.get_unit(a) if a else None
    if u is not None and u.owner == player_id:
        return (u.id, False)
    # 解析失败返回空，让调用方提示"找不到目标"而不是拿任意文本当目标
    return ("", False)


def _player_of_unit(eng: KardsEngine, unit_id: str) -> str:
    u = eng.get_unit(unit_id)
    return getattr(u, "owner", "") if u is not None else ""


# 规则错误码 → 中文提示（仅规则类错误转中文；代码/语法类异常保留原样便于排查）
RULE_ERROR_CN = {
    "game_over": "对局已结束",
    "front_controlled_by_enemy": "前线已被敌方占领，无法上前线",
    "attacker_not_found": "找不到攻击单位",
    "unknown_target": "找不到目标",
    "not_current_player": "不是当前回合玩家",
    "not_unit": "目标不是单位",
    "suppressed_or_inhibited": "单位已被压制/抑制",
    "attack_limit": "已达到本次行动的攻击上限",
    "no_action_first_turn": "部署当回合无法行动（除非有闪击）",
    "moved_cannot_attack": "已移动的单位本回合不能再攻击",
    "already_moved": "该单位本回合已移动过",
    "attacked_cannot_move": "该单位本回合已攻击，无法移动（坦克/闪击除外）",
    "cannot_attack_friendly": "不能攻击友方单位",
    "cannot_attack_friendly_hq": "不能攻击友方总部",
    "cannot_attack_hq": "无法攻击总部",
    "target_cannot_be_attacked": "目标无法被攻击",
    "attack_range": "超出攻击射程",
    "guard": "目标被守护，无法攻击",
    "bomber_must_target_fighter_on_line": "轰炸机只能攻击同一线上已就位的战斗机",
    "unknown_line": "未知的阵线",
    "line_full": "目标阵线已满",
    "cannot_enter_enemy_support": "单位不能进入敌方后线，只能移动到前线",
    "cannot_retreat": "单位不能主动撤退回到己方后线（撤退只能由卡牌效果造成）",
    "cannot_swap_same_line": "同阵线单位不可互换位置",
    "invalid_move": "无法移动：单位只能从己方后线前进到前线",
    "unit_not_found": "找不到该单位，请确认棋盘上的单位编号",
    "not_enough_K": "指挥点不足",
    "counterorder_not_in_hand": "该反制指令不在手牌中",
    "not_counterorder": "这不是反制指令",
    "not_weather": "这不是天气卡",
    "normal_weather_once_per_turn": "普通天气卡本回合只能使用一次",
    "veteran_face_missing": "老兵脸面缺失",
    "NO_LOCAL_UNIT_CARDS": "本地没有可用的单位卡",
}

RULE_ERROR_PREFIX_CN = {
    "not_enough_K_operation": "操作指挥点不足",
    "not_enough_K": "指挥点不足",
    "cannot_attack": "无法攻击：",
    "cannot_attack_hq": "无法攻击总部：",
    "unknown_weather_direction": "未知的天气方向",
    "unknown_effect_op": "未知的卡牌效果",
    "NOT_ENOUGH_LOCAL_CARDS": "本地卡牌不足",
    "unsupported raw card": "不支持的卡牌格式",
}

REASON_CN = {
    "game_over": "对局已结束", "front_controlled_by_enemy": "前线已被敌方占领", "attacker_not_found": "找不到攻击单位",
    "not_current_player": "不是当前回合玩家", "not_unit": "目标不是单位",
    "suppressed_or_inhibited": "已被压制/抑制", "attack_limit": "攻击次数已用尽",
    "no_action_first_turn": "部署当回合无法行动（闪击除外）",
    "moved_cannot_attack": "已移动，不能再攻击",
    "cannot_attack_friendly": "不能攻击友军", "target_cannot_be_attacked": "目标无法被攻击",
    "attack_range": "超出射程", "guard": "目标被守护",
    "bomber_must_target_fighter_on_line": "轰炸机只能攻击线上已就位的战斗机",
}


def _translate_rule_error(exc: Exception) -> str:
    """规则类错误码 → 中文；无法识别（代码/语法/其他）时原样返回。"""
    msg = str(exc)
    for code, cn in RULE_ERROR_CN.items():
        if msg.strip().lower() == code.lower():
            return cn
    # 按最长前缀优先匹配，避免 "cannot_attack" 抢先匹配 "cannot_attack_hq"
    matched = None
    for prefix, cn in RULE_ERROR_PREFIX_CN.items():
        if msg.lower().startswith(prefix.lower()):
            if matched is None or len(prefix) > len(matched[0]):
                matched = (prefix, cn)
    if matched:
        prefix, cn = matched
        # 去掉前缀后残留的 ": " / " " 分隔符
        tail = msg[len(prefix):].strip().lstrip(":：").strip()
        tail_cn = REASON_CN.get(tail) or REASON_CN.get(tail.lower())
        if tail_cn:
            return f"{cn}{tail_cn}"
        # 无中文对应时原样保留尾部（如数值信息 2<3）
        return f"{cn}{tail}" if tail else cn
    return msg


def _sender_deck(sender: str, fallback_nation: str = "Britain") -> tuple[list, dict]:
    """读发送者 bilikards 手动卡组转成引擎卡组；空/失败回退 demo 卡组。

    返回 (卡组列表, {"main": 主国, "ally": 盟国})。
    """
    try:
        import sys as _sys
        _plugins_dir = str(Path(__file__).resolve().parent.parent)
        if _plugins_dir not in _sys.path:
            _sys.path.insert(0, _plugins_dir)
        from bilikards.manual_deck import load_deck, chat_user_key, build_decoded
        key = chat_user_key("default_1905724871", sender)
        deck_data = load_deck(key)
        cards = deck_data.get("cards") or {}
        if not cards:
            return build_qq_deck(39), {"main": fallback_nation, "ally": "neutral"}
        decoded = build_decoded(deck_data)
        from kards_engine.kards_engine import load_local_card_pool
        pool = {c.id: c for c in load_local_card_pool()}
        out: list = []
        import copy as _copy
        for dc in decoded.cards:
            base = pool.get(dc.card_id)
            if base is None:
                continue
            for _ in range(dc.count):
                out.append(_copy.deepcopy(base))
        if not out:
            return build_qq_deck(39), {"main": fallback_nation, "ally": "neutral"}
        return out, {"main": decoded.main_faction or fallback_nation,
                     "ally": decoded.ally_faction or "neutral"}
    except Exception:
        return build_qq_deck(39), {"main": fallback_nation, "ally": "neutral"}


def _card_choice_needs_target(eng: KardsEngine, card_id: str, choice: int) -> bool:
    """该卡指定分支是否指向性（注册效果里 target == specified）。"""
    try:
        effs = eng.card_effects.get(str(card_id)) or []
    except Exception:
        return False
    return any(getattr(e, "target", "") == "specified" and getattr(e, "condition", {}).get("choice") == choice for e in effs)


def _morale_notices(eng: KardsEngine) -> str:
    """把未生效记录里的士气触发/爆牌弃置拼成提示行，只报一次（报过即清除）。"""
    lines = []
    keep = []
    for n in getattr(eng, "unapplied", []):
        if n.get("error") == "morale_triggered":
            owner = n.get("source_owner") or ""
            lines.append(f"KARDS_ENGINE_ERROR [{owner}] {n.get('reason', '士气触发')}，士气+{n.get('morale', '?')}（HQ 降至 {n.get('hq_defense', '?')}）")
        elif n.get("error") == "hand_full_discard":
            owner = n.get("source_owner") or ""
            lines.append(f"KARDS_ENGINE_ERROR [{owner}] {n.get('reason', '手牌已满')}（爆牌）")
        else:
            keep.append(n)
    if lines:
        eng.unapplied = keep
    return "\n".join(lines)


def handle_kardsengine(project_root: Path, text: str, sender: str = "", session_id: str = "") -> str:
    argv = shlex.split(text or "")
    sub = (argv[0].lower() if argv else "help")
    rest = argv[1:]
    if sub in {"help", "帮助", "?"}:
        return HELP
    eng = load_engine(project_root)
    current = eng.current_player or "p1"
    adapter = new_adapter(eng)
    try:
        # 优先处理动员交互：回合开始时若设置 pending_mobilize，玩家回复 1/2/3 选择
        pm = getattr(eng, "pending_mobilize", None)
        if pm and pm.get("player") == current and pm.get("stage") == "pick":
            arg = (rest[0] if rest else "").strip().lower()
            # 开发不能取消：必须吃下一张中立单位
            ch = {"1": 0, "2": 1, "3": 2}.get(arg)
            if ch is None:
                if sub in {"end", "end_turn", "结束回合", "end-turn"}:
                    # 直接过：自动选第1张（中立卫兵），先结算动员再结束回合
                    chosen = eng.process_pending_mobilize(current, 0)
                    save_engine(project_root, eng)
                    notice = _morale_notices(eng)
                    # 注意：此时回合开始的其余触发效果已随 start_turn 执行完，直接走 end_turn
                    result = eng.end_turn()
                    save_engine(project_root, eng)
                    return (f"KARDS_ENGINE_MOBILIZE_AUTO {chosen.name}\n"
                            + f"未选择，自动获得「{chosen.name}」\n"
                            + "KARDS_ENGINE_END " + adapter.status(eng.current_player)
                            + ("\n" + notice if notice else ""))
                return "KARDS_ENGINE_MOBILIZE_WAIT 动员中，你在做什么?\n回答规则：回 1/2/3 选择一张卡（开发无法取消），回 end 直接过"
            try:
                chosen = eng.process_pending_mobilize(current, ch)
                save_engine(project_root, eng)
                return (f"KARDS_ENGINE_MOBILIZE_DONE {chosen.name}\n"
                        + f"「{chosen.name}」已加入手牌\n"
                        + adapter.status(current))
            except ValueError as exc:
                return f"KARDS_ENGINE_MOBILIZE_WAIT 无效选择（{exc}），回 1/2/3"
        if sub in {"new", "reset", "start", "开始"}:
            p1nation = rest[0] if len(rest) > 0 else "Britain"
            p2nation = rest[1] if len(rest) > 1 else "Germany"
            # 未指定 seed 时每次用随机值，避免每次 new 手牌/卡组顺序完全相同
            seed = int(rest[2]) if len(rest) > 2 else __import__("random").randint(1, 999999)
            KE = _reload_kards_engine()
            eng = KE(seed=seed)
            register_per_card_effects(eng)
            p1deck, p1info = _sender_deck(sender, p1nation)
            from kards_engine.kards_engine import build_nation_deck
            p2deck = build_nation_deck(p2nation, 40)
            eng.add_player("p1", nation=p1info.get("main") or p1nation,
                           ally_nation=p1info.get("ally") or "neutral", deck=p1deck, hq_defense=20)
            eng.add_player("p2", nation=p2nation, deck=p2deck, hq_defense=20)
            eng.start_game(first_player="p1", shuffle=True, initial_draw=True)
            save_engine(project_root, eng)
            current = eng.current_player or "p1"
            adapter = new_adapter(eng)
            return "KARDS_ENGINE_NEW\n" + adapter.status("p1") + "\n" + adapter.status("p2")
        if not eng.players:
            return "KARDS_ENGINE_NOT_STARTED use kardsengine new"
        current = eng.current_player or "p1"
        if sub in {"status", "状态", "progress"}:
            return adapter.status(current)
        if sub in {"draw", "抽牌"}:
            count = int(rest[0]) if rest else 1
            drawn = eng.draw(current, count=count, trigger_morale=True)
            save_engine(project_root, eng)
            notice = _morale_notices(eng)
            return f"KARDS_ENGINE_DRAW {len(drawn)} " + adapter.status(current) + ("\n" + notice if notice else "")
        if sub in {"forecast", "预报", "f"}:
            # 预报交互：无参=出方向选择图；参数=方向(1/2/3/蓝天/薄雾/狂风)或天气牌(1/2/3/2K/4K/6K)
            folder = engine_state_file(project_root).parent
            folder.mkdir(parents=True, exist_ok=True)
            pf = getattr(eng, "pending_forecast", None)
            arg = rest[0] if rest else ""
            from kards_engine.board_render import render_forecast_options
            from kards_engine.kards_engine import WEATHER_DIRECTIONS, WEATHER_DIRECTION_CN, Card as _Card
            if pf and pf.get("stage") == "card":
                # 第二步：选天气牌（无效回复提示规则，等玩家重选；超时才默认第一张）
                a = str(arg).strip().lower()
                idx = {"1": 0, "2": 1, "3": 2, "2k": 0, "4k": 1, "6k": 2}.get(a)
                if idx is None:
                    return "KARDS_ENGINE_FORECAST_WAIT 预报中，你在做什么?\n回答规则：回 1/2/3 或 2K/4K/6K 选牌，回「1」选第 1 张"
                chosen = eng.forecast_pick(current, idx)
                save_engine(project_root, eng)
                return (f"KARDS_ENGINE_FORECAST_DONE {chosen.name}\n"
                        + f"「{chosen.name}」将在下个友方回合正常抽牌后加入手牌\n"
                        + adapter.status(current))
            if pf and pf.get("stage") == "direction":
                if not arg:
                    # 出三方向图
                    dirs = [_Card(id=f"dir_{d}", name=WEATHER_DIRECTION_CN[d], type="weather", nation="neutral", token=True, weather_direction=d) for d in WEATHER_DIRECTIONS]
                    img = render_forecast_options(eng, folder / "forecast_dirs.png", dirs, "预报：回 1/2/3 选择方向（1 蓝天 2 薄雾 3 狂风）")
                    return f"KARDS_ENGINE_FORECAST_DIRS {img}"
                # 选方向 → 出三张天气牌图（无效回复提示规则，等玩家重选）
                try:
                    opts = eng.forecast_direction(current, arg)
                except ValueError:
                    return "KARDS_ENGINE_FORECAST_WAIT 预报中，你在做什么?\n回答规则：回 1/2/3 选方向（1 蓝天 2 薄雾 3 狂风）"
                dname = WEATHER_DIRECTION_CN.get(pf.get("direction") or "blue_sky", arg)
                img = render_forecast_options(eng, folder / "forecast_cards.png", opts, f"预报·{dname}：回 1/2/3 或 2K/4K/6K 选牌")
                save_engine(project_root, eng)
                return f"KARDS_ENGINE_FORECAST_CARDS {img}"
            return "KARDS_ENGINE_FORECAST_NONE 当前没有待预报的卡（预报在包含预报的效果触发时进行）"
        if sub in {"choice", "抉择", "选"}:
            # 抉择交互：回 1/2 → resolve_choice → 带 choice 重放；取消 → 清挂起
            pc = getattr(eng, "pending_choice", None)
            if not pc:
                return "KARDS_ENGINE_CHOICE_NONE 当前没有待抉择的卡"
            # 第二步：分支已选，本条消息是目标编号
            if pc.get("stage") == "target":
                arg_t = (rest[0] if rest else "").strip()
                if arg_t.lower() in {"c", "cancel", "取消"}:
                    eng.pending_choice = None
                    save_engine(project_root, eng)
                    return f"KARDS_ENGINE_CHOICE_CANCEL 已收回「{pc.get('card_name', '')}」，不扣费"
                tid, _is_hq = _resolve_num(eng, current, arg_t)
                if not tid:
                    eng.pending_choice = None
                    save_engine(project_root, eng)
                    return f"KARDS_ENGINE_CHOICE_WAIT 找不到目标「{arg_t}」，重新发指令或回「取消」"
                ch = int(pc.get("chosen") or 0)
                idx = int(pc.get("hand_index") or 0)
                eng.pending_choice = None
                target = eng.get_unit(tid)
                result = eng.play_card(current, hand_index=idx, line=FRIENDLY_SUPPORT, choice=ch, target=target)
                save_engine(project_root, eng)
                notice = _morale_notices(eng)
                return ("KARDS_ENGINE_PLAY " + str(result) + "\n" + adapter.status(current) + ("\n" + notice if notice else ""))
            arg = (rest[0] if rest else "").strip().lower()
        if sub in {"mobilize", "动员", "开发"}:
            # 动员交互：回 1/2/3 选择一张中立token加入手牌，然后移除动员
            pm = getattr(eng, "pending_mobilize", None)
            if not pm:
                return "KARDS_ENGINE_MOBILIZE_NONE 当前没有待动员开发的卡"
            if pm.get("player") != current:
                return f"KARDS_ENGINE_MOBILIZE_NOT_YOURS 这不是你的动员（当前玩家={current}）"
            if pm.get("stage") != "pick":
                return "KARDS_ENGINE_MOBILIZE_WAIT 动员交互中，请在正确时机回复"
            arg = (rest[0] if rest else "").strip().lower()
            if arg in {"c", "cancel", "取消"}:
                eng.pending_mobilize = None
                save_engine(project_root, eng)
                return "KARDS_ENGINE_MOBILIZE_CANCEL 已收回动员，不生效"
            ch = {"1": 0, "2": 1, "3": 2}.get(arg)
            if ch is None:
                return "KARDS_ENGINE_MOBILIZE_WAIT 动员中，你在做什么?\n回答规则：回 1/2/3 选择一张卡，回「取消」收回动员"
            try:
                chosen = eng.process_pending_mobilize(current, ch)
                save_engine(project_root, eng)
                return (f"KARDS_ENGINE_MOBILIZE_DONE {chosen.name}\n"
                        + f"「{chosen.name}」已加入手牌\n"
                        + adapter.status(current))
            except ValueError as exc:
                return f"KARDS_ENGINE_MOBILIZE_WAIT 无效选择（{exc}），回 1/2/3"
            if arg in {"c", "cancel", "取消"}:
                eng.pending_choice = None
                save_engine(project_root, eng)
                return f"KARDS_ENGINE_CHOICE_CANCEL 已收回「{pc.get('card_name', '')}」，不扣费"
            ch = {"1": 0, "2": 1, "3": 2}.get(arg)
            if ch is None:
                return "KARDS_ENGINE_CHOICE_WAIT 抉择中，你在做什么?\n回答规则：回 1 或 2 选择分支，回「取消」收回这张牌"
            try:
                idx = eng.resolve_choice(current, ch)
            except ValueError as exc:
                return f"KARDS_ENGINE_CHOICE_WAIT 无效选择（{exc}），回 1 或 2"
            # 该分支需要目标 → 暂存 choice，等玩家回目标编号再重放
            cid = pc.get("card_id") or ""
            if _card_choice_needs_target(eng, cid, ch):
                eng.pending_choice = {"player": current, "card_id": cid, "card_name": pc.get("card_name", ""),
                                      "choices": pc.get("choices") or [], "chosen": ch, "hand_index": idx, "stage": "target"}
                save_engine(project_root, eng)
                return (f"KARDS_ENGINE_CHOICE_TARGET 「{pc.get('card_name', '')}」的分支 {ch + 1} 需要指定目标\n"
                        + "直接回复目标编号，或回「取消」收回这张牌")
            result = eng.play_card(current, hand_index=idx, line=FRIENDLY_SUPPORT, choice=ch)
            save_engine(project_root, eng)
            notice = _morale_notices(eng)
            return ("KARDS_ENGINE_PLAY " + str(result) + "\n" + adapter.status(current) + ("\n" + notice if notice else ""))
        if sub in {"mulligan", "重新调度", "换牌"}:
            indices = [int(x) for x in rest if x.isdigit()]
            eng.mulligan(current, indices)
            save_engine(project_root, eng)
            return "KARDS_ENGINE_MULLIGAN " + adapter.status(current)
        if sub in {"play", "use", "deploy", "使用", "部署"}:
            if not rest:
                return "KARDS_ENGINE_PLAY_NEED hand_index"
            idx = int(rest[0])
            line = rest[1] if len(rest) > 1 else FRIENDLY_SUPPORT
            # 部署位置参数：rest[2] 可以是 左/右/XY（如 1-3、13），否则视为数字槽位
            position_arg = rest[2] if len(rest) > 2 else None
            pos_lower = str(position_arg or "").strip().lower()
            if position_arg is not None and (pos_lower in {"左", "右", "left", "right", "l", "r"} or "--" in pos_lower or ("-" in pos_lower and pos_lower.replace("-", "").isdigit()) or (pos_lower.isdigit() and len(pos_lower) >= 2 and not pos_lower.startswith("0"))):
                position = position_arg
                slot = 0
            else:
                position = None
                slot = int(position_arg) if position_arg is not None else 0
            target = eng.get_unit(rest[3]) if len(rest) > 3 else None
            # 抉择牌重放：rest 里带 choice=0/1/2 时直接带 choice 打出（resolve_choice 后的第二次调用）
            choice_kw = None
            for tok in rest[4:]:
                if tok.lower().startswith("choice="):
                    try:
                        choice_kw = int(tok.split("=", 1)[1])
                    except Exception:
                        choice_kw = None
            result = eng.play_card(current, hand_index=idx, line=line, slot=slot, target=target, position=position, choice=choice_kw)
            save_engine(project_root, eng)
            if result.get("choice_pending"):
                # 抉择挂起：不扣费不动卡，询问 1/2
                pc = getattr(eng, "pending_choice", None) or {}
                opts = pc.get("choices") or result.get("applied", [{}])[0].get("choices") or ["?", "?"]
                return ("KARDS_ENGINE_CHOICE_PENDING\n"
                        + f"「{pc.get('card_name', '')}」抉择：1. {opts[0] if len(opts) > 0 else '?'}\n2. {opts[1] if len(opts) > 1 else '?'}\n"
                        + "回 1 或 2 选择，回「取消」收回这张牌")
            notice = _morale_notices(eng)
            return ("KARDS_ENGINE_PLAY " + str(result) + "\n" + adapter.status(current) + ("\n" + notice if notice else ""))
        if sub in {"move", "移动", "up", "up"}:
            if len(rest) < 2:
                return "KARDS_ENGINE_MOVE_NEED unit_id line [位置|slot]"
            # 单位编号或 id；HQ 不可移动
            unit_uid, unit_is_hq = _resolve_num(eng, current, rest[0])
            if unit_is_hq or not unit_uid:
                return "KARDS_ENGINE_MOVE 总部不能移动，请选择单位编号"
            line_arg = rest[1]
            # 位置参数：rest[2] 可以是 左/右/XY（如 1-3、13），否则视为数字槽位
            position_arg = rest[2] if len(rest) > 2 else None
            pos_lower = str(position_arg or "").strip().lower()
            slot = None
            position = None
            if position_arg is not None and (
                pos_lower in {"左", "右", "left", "right", "l", "r"}
                or ("-" in pos_lower and pos_lower.replace("-", "").isdigit())
                or (pos_lower.isdigit() and len(pos_lower) >= 2)
            ):
                position = position_arg
            else:
                slot = int(position_arg) if position_arg is not None else None
            try:
                eng.move_unit(unit_uid, line_arg, slot=slot, position=position)
            except KeyError:
                raise ValueError("unit_not_found")
            except ValueError as exc:
                if str(exc) in {"unit_not_found", "cannot_retreat", "cannot_enter_enemy_support",
                                "cannot_swap_same_line", "invalid_move", "line_full",
                                "already_moved", "attacked_cannot_move", "not_enough_K"}:
                    raise
                raise ValueError("unit_not_found") from exc
            save_engine(project_root, eng)
            return "KARDS_ENGINE_MOVE " + adapter.status(current)
        if sub in {"attack", "攻击"}:
            if len(rest) < 2:
                return "KARDS_ENGINE_ATTACK_NEED unit_id target_id"
            # 攻击者：当前玩家的编号或单位 id
            attacker_uid = _resolve_num(eng, current, rest[0])[0]
            # 目标：对手编号序列中的编号（含 HQ）或单位 id
            enemy_id = next((pid for pid in eng.players if pid != current), None)
            target_uid, target_is_hq = _resolve_num(eng, enemy_id or "", rest[1])
            if not target_is_hq and not target_uid:
                return f"KARDS_ENGINE_ERROR 找不到目标「{rest[1]}」，重新发指令或回「取消」"
            if target_is_hq:
                result = eng.attack_hq(attacker_uid, hq_owner=enemy_id)
            else:
                result = eng.attack_unit(attacker_uid, target_uid)
            save_engine(project_root, eng)
            return "KARDS_ENGINE_ATTACK " + str(result) + "\n" + adapter.status(current)
        if sub in {"hq", "总部", "attack_hq"}:
            if not rest:
                return "KARDS_ENGINE_HQ_NEED unit_id [hq_owner]"
            owner = rest[1] if len(rest) > 1 else None
            result = eng.attack_hq(rest[0], hq_owner=owner)
            save_engine(project_root, eng)
            return "KARDS_ENGINE_HQ " + str(result) + "\n" + adapter.status(current)
        if sub in {"counter", "反制", "activate"}:
            if not rest:
                return "KARDS_ENGINE_COUNTER_NEED card_id"
            state = eng.activate_counterorder(current, rest[0])
            save_engine(project_root, eng)
            return f"KARDS_ENGINE_COUNTER activated={state.card.id} order={state.activation_order}"
        if sub in {"deployed", "units", "部署", "单位", "场上"}:
            who = rest[0] if rest else "p1"
            return "KARDS_ENGINE_DEPLOYED\n" + adapter.display_deployed_units(who)
        if sub in {"end", "end_turn", "结束回合", "end-turn"}:
            result = eng.end_turn()
            # 处理动员自动选择
            if result and result.get("type") == "mobilize_auto":
                card = result.get("card")
                return (f"KARDS_ENGINE_MOBILIZE_AUTO {card.name}\n"
                        + f"未选择，自动获得「{card.name}」\n"
                        + adapter.status(eng.current_player))
            # 如果返回 pending_mobilize，暂停回合
            if result and isinstance(result, dict) and "player" in result:
                return "KARDS_ENGINE_MOBILIZE_PENDING 动员待选择，请回复 1/2/3 选择，或回「取消」收回动员"
            save_engine(project_root, eng)
            notice = _morale_notices(eng)
            return ("KARDS_ENGINE_END " + adapter.status(eng.current_player) + ("\n" + notice if notice else ""))
        if sub in {"json", "snapshot"}:
            return eng.to_json()
        if sub in {"save", "保存"}:
            save_engine(project_root, eng)
            return f"KARDS_ENGINE_SAVED {engine_state_file(project_root)}"
        return "KARDS_ENGINE_UNKNOWN " + sub + "\n" + HELP
    except ValueError as exc:
        # 规则类错误转中文输出
        return "KARDS_ENGINE_RULE " + _translate_rule_error(exc)
    except Exception as exc:
        # 代码/语法等其他异常保留原样，便于定位
        return f"KARDS_ENGINE_ERROR {exc.__class__.__name__} {exc}"
