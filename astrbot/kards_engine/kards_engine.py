#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
KARDS 规则引擎核心。

基于桌面 C:\Users\Administrator\Desktop\规则参考.txt。
不包含完整官方卡池，不伪造每张卡的卡面效果。
具体卡牌效果用 Effect 数据表达；未知 Effect 不静默成功，记录 unapplied。
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Iterable
import json
import random
import re

# ---------- 常量 ----------

UNIT_TYPES = {"infantry", "tank", "artillery", "fighter", "bomber"}
CARD_TYPES = UNIT_TYPES | {"order", "counterorder", "countermeasure", "weather"}
CARD_TYPE_ALIASES = {"countermeasure": "counterorder", "counter": "counterorder", "countermeasure_card": "counterorder", "unit": "infantry"}

# bilikards / KARDS 本地卡池
LOCAL_CARD_POOL = r"C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards\deck_cards.json"
LOCAL_CARD_POOL_FALLBACK = r"C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\deck_cards.json"
MAX_COPIES = {"Standard": 4, "Limited": 3, "Special": 2, "Elite": 1}
DECK_SIZE_INCLUDING_HQ = 40
HQ_COUNT = 1
MAIN_MIN = 28
ALLY_MAX = 12
QQ_KARDS_MATCH_STORED_MAIN_CARDS = 39
FRIENDLY_SUPPORT = "friendly_support"
FRONT = "front"
ENEMY_SUPPORT = "enemy_support"
LINES = (FRIENDLY_SUPPORT, FRONT, ENEMY_SUPPORT)

MAX_HAND = 9
STANDARD_DECK_SIZE = 40
MAX_COMMAND_SLOTS = 24
MAX_NATURAL_SLOTS = 12
HQ_INITIAL_DEFENSE = 20
HQ_MAX_DEFENSE = 99
MAX_HEAVY_ARMOR = 3

SPECIAL_WEATHER_NAMES = {"蓝天", "薄雾", "狂风", "晴天", "降雨", "风暴"}
WEATHER_DIRECTIONS = ("blue_sky", "mist", "gale")
WEATHER_DIRECTION_CN = {
    "blue_sky": "蓝天",
    "mist": "薄雾",
    "gale": "狂风",
}
# 本地规则参考明确特殊天气不限次；社区搜索未验证官网。保留冲突。
WEATHER_RULE_CONFLICT = (
    "规则参考冲突：`天气牌总数：27张`/每个大方向9张/特殊3张，"
    "后文又称`普通天气牌（27张）`。引擎按本地规则：普通天气每回合1张，"
    "特殊天气蓝天/薄雾/狂风不限次；websearch 未验证官网。"
)

# 反制顺序特例
INTERCEPT_NAMES = {"拦截", "intercept"}
MORALE_PRIORITY_BEFORE = {"误伤"}
MORALE_PRIORITY_AFTER = {"西苏精神"}

# 隐蔽被任何指令/反制影响的例外
CONCEALED_EXCEPTIONS = {"矛尖", "袭击落点", "Spearhead", "RaidLanding", "raid_landing"}

# 条件闪击卡：card_id -> {"attack_ge": N}（攻≥N 时具有闪击，持续检测）
CARD_COND_BLITZ = {
    "m2a4": {"attack_ge": 3},
}

# 事件结算顺序
ORDER_DEPLOY = 0
ORDER_COUNTER = 1
ORDER_ACTIVE = 2
ORDER_ORDER = 3

# ---------- Effect ----------

class EffectOp(str, Enum):
    DAMAGE = "damage"
    HEAL = "heal"
    REPAIR = "repair"
    BUFF = "buff"
    SET_ATTACK = "set_attack"
    SET_DEFENSE = "set_defense"
    DOUBLE = "double"
    ADD_OPERATION_COST = "add_operation_cost"
    SET_OPERATION_COST = "set_operation_cost"
    ADD_TEMPORARY_ATTACK = "add_temporary_attack"
    ADD_TEMPORARY_BUFF = "add_temporary_buff"
    DOUBLE_DAMAGE_VS_TANK = "double_damage_vs_tank"
    ATTACK_BONUS_VS = "attack_bonus_vs"
    DAMAGE_REDUCTION_VS = "damage_reduction_vs"
    MARK_CARD_DEPLOY_BUFF = "mark_card_deploy_buff"
    CANCEL_ORDER = "cancel_order"
    CHOOSE_RANDOM_CARD_TO_HAND = "choose_random_card_to_hand"
    DESTROY = "destroy"
    DRAW = "draw"
    DISCARD = "discard"
    DISCARD_NON_UNITS = "discard_non_units"
    ADD_TO_HAND = "add_to_hand"
    ADD_TOKEN = "add_token"
    ADD_EXTRA_SLOTS = "add_extra_slots"
    LOSE_SLOTS = "lose_slots"
    ADD_K = "add_k"
    SET_K = "set_k"
    DAMAGE_HQ = "damage_hq"
    HEAL_HQ = "heal_hq"
    SET_HQ_DEFENSE = "set_hq_defense"
    HQ_GAIN_BONUS = "hq_gain_bonus"
    DRAW_HQ_BONUS = "draw_hq_bonus"
    RANDOM_HAND_TO_DECK_TOP = "random_hand_to_deck_top"
    ADD_CARD_TO_DECK = "add_card_to_deck"
    RANDOM_DISCARD = "random_discard"
    MORALE = "morale"
    SUPPRESS = "suppress"
    UNPIN = "unpin"
    INHIBIT = "inhibit"
    GRANT = "grant"
    REMOVE_ABILITY = "remove_ability"
    RETREAT = "retreat"
    RETURN_TO_HAND = "return_to_hand"
    TRANSFORM = "transform"
    REVEAL = "reveal"
    CONCEAL = "conceal"
    VETERAN = "veteran"
    FORECAST = "forecast"
    WEATHER = "weather"
    COPY = "copy"
    SALVAGE = "salvage"
    ADD_TO_DECK_TOP = "add_to_deck_top"
    MOUNTAIN = "mountain"
    MOBILIZE = "mobilize"
    SAME_NAME_BUFF = "same_name_buff"
    MOVE_TO_LINE = "move_to_line"
    REMOVE_ABILITIES = "remove_abilities"
    IMMUNE_THIS_TURN = "immune_this_turn"
    DRAW_FILTERED = "draw_filtered"
    DESTROY_COST_PARITY = "destroy_cost_parity"
    BOTH_PLAYERS_TWICE = "both_players_twice"
    CHOICE_BOTH_IF_CONDITION = "choice_both_if_condition"
    DRAW_GRANT = "draw_grant"
    HAND_COST_MOD = "hand_cost_mod"
    COPY_DESTROYED_TO_HAND = "copy_destroyed_to_hand"
    WITHDRAW_REPAIR = "withdraw_repair"
    UNKNOWN = "unknown"

@dataclass
class Effect:
    op: str
    target: str = "self"          # self/owner/opponent/unit/own_hq/enemy_hq/all/enemy_hand
    params: dict[str, Any] = field(default_factory=dict)
    trigger: str = ""             # on_deploy/on_death/on_use/on_trigger/passive/on_forecast/on_retreat/on_transform
    priority: int = ORDER_ACTIVE
    order: int = 0
    explicit_order: int | None = None
    condition: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """按触发类型推断默认结算优先级（规则：部署 < 反制 < 单位主动效果 < 指令）。

        仅当调用方未显式指定 priority（即仍为默认 ORDER_ACTIVE）时自动推断，
        显式指定过的保持原值。
        """
        if self.priority != ORDER_ACTIVE:
            return
        t = str(self.trigger or "").lower()
        if t in ("deploy", "on_deploy"):
            self.priority = ORDER_DEPLOY
        elif t in ("counter", "on_counter"):
            self.priority = ORDER_COUNTER
        elif t in ("order", "on_use", "use", "friendly_order", "enemy_order"):
            self.priority = ORDER_ORDER

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "Effect":
        if isinstance(d, Effect):
            return d
        return Effect(
            op=str(d.get("op", d.get("effect", "unknown"))),
            target=str(d.get("target", "self")),
            params=dict(d.get("params", d.get("args", {}))),
            trigger=str(d.get("trigger", "")),
            priority=int(d.get("priority", ORDER_ACTIVE)),
            order=int(d.get("order", 0)),
            explicit_order=d.get("explicit_order"),
            condition=dict(d.get("condition", {})),
        )

# ---------- Card ----------

@dataclass
class Card:
    id: str
    name: str
    type: str = "order"              # infantry/tank/artillery/fighter/bomber/order/counterorder/weather
    nation: str = "neutral"
    rarity: str | None = None        # None => token/衍生牌
    token: bool | None = None
    cost: int = 0
    attack: int = 0
    defense: int = 0
    max_attack: int | None = None
    max_defense: int | None = None
    abilities: list[str] = field(default_factory=list)
    effects: list[Effect] = field(default_factory=list)
    max_copies: int | None = None    # 本地规则只说看稀有度，未给表；不伪造
    allowed_nations: list[str] = field(default_factory=list)
    exile_nation: str | None = None  # 流亡：可在包含 exile_nation 的卡组中携带
    out_of_deck: bool = False        # 构筑外卡牌
    weather_direction: str | None = None  # blue_sky/mist/gale
    weather_special: bool | None = None
    weather_normal: bool | None = None
    forecast: bool = False
    counter_condition: dict[str, Any] = field(default_factory=dict)  # 反制触发条件
    counter_effects: list[Effect] = field(default_factory=list)
    counter_priority: int = 0
    intercept: bool = False
    settlement_priority: int = 0
    settlement_name: str = ""
    salvaged: bool = False
    veteran_condition: str | None = None
    veteran_face: dict[str, Any] | None = None
    raw: dict[str, Any] = field(default_factory=dict)
    subtypes: list[str] = field(default_factory=list)  # 子兵种标签：步兵/轻步兵/山地/海军陆战队/伞兵/摩托化/工兵/近卫/坦克/装甲列车/重型坦克/战斗机/轰炸机/炮兵/指令/反制/总部

    def __post_init__(self) -> None:
        self.type = CARD_TYPE_ALIASES.get(self.type.lower(), self.type.lower())
        if self.type not in CARD_TYPES:
            self.type = "order"
        if self.rarity is not None and str(self.rarity).strip() == "":
            self.rarity = None
        # 限制攻防最大为99
        self.attack = min(self.attack, 99)
        self.defense = min(self.defense, 99)
        if self.max_attack is None:
            self.max_attack = self.attack
        else:
            self.max_attack = min(self.max_attack, 99)
        if self.max_defense is None:
            self.max_defense = self.defense
        else:
            self.max_defense = min(self.max_defense, 99)
        if self.token is None:
            self.token = self.rarity is None
        if self.weather_special is None:
            self.weather_special = self.type == "weather" and (self.name in SPECIAL_WEATHER_NAMES or self.weather_direction in WEATHER_DIRECTIONS and self.cost == 0)
        if self.weather_normal is None:
            self.weather_normal = self.type == "weather" and not self.weather_special
        if self.type == "weather":
            self.token = True
            self.rarity = None
        if self.max_copies is None and self.rarity in MAX_COPIES:
            self.max_copies = MAX_COPIES[self.rarity]

    @property
    def is_token(self) -> bool:
        rarity = (self.rarity or "").strip().lower()
        return bool(self.token or self.rarity is None or rarity == "token")

    @property
    def is_unit(self) -> bool:
        return self.type in UNIT_TYPES

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "Card":
        effects = [Effect.from_dict(x) for x in d.get("effects", []) if isinstance(x, dict)]
        counter_effects = [Effect.from_dict(x) for x in d.get("counter_effects", []) if isinstance(x, dict)]
        return Card(
            id=str(d.get("id", d.get("card_id", d.get("name", "")))),
            name=str(d.get("name", d.get("id", ""))),
            type=str(d.get("type", d.get("card_type", "order"))).lower(),
            nation=str(d.get("nation", d.get("faction", "neutral"))),
            rarity=d.get("rarity") or None,
            token=d.get("token"),
            cost=int(d.get("cost", d.get("k", 0)) or 0),
            attack=int(d.get("attack", d.get("atk", 0)) or 0),
            defense=int(d.get("defense", d.get("def", d.get("hp", 0))) or 0),
            max_attack=d.get("max_attack"),
            max_defense=d.get("max_defense"),
            abilities=[str(x) for x in d.get("abilities", [])],
            effects=effects,
            max_copies=d.get("max_copies"),
            allowed_nations=[str(x) for x in d.get("allowed_nations", [])],
            exile_nation=d.get("exile_nation"),
            out_of_deck=bool(d.get("out_of_deck", False)),
            weather_direction=d.get("weather_direction"),
            weather_special=d.get("weather_special"),
            weather_normal=d.get("weather_normal"),
            forecast=bool(d.get("forecast", "预报" in d.get("abilities", []))),
            counter_condition=dict(d.get("counter_condition", {})),
            counter_effects=counter_effects,
            counter_priority=int(d.get("counter_priority", 0)),
            intercept=bool(d.get("intercept", d.get("name") in INTERCEPT_NAMES or "拦截" in d.get("name", ""))),
            settlement_priority=int(d.get("settlement_priority", 0)),
            settlement_name=str(d.get("settlement_name", d.get("name", ""))),
            salvaged=bool(d.get("salvaged", False)),
            veteran_condition=d.get("veteran_condition"),
            veteran_face=d.get("veteran_face"),
            raw=d,
            subtypes=[str(x) for x in d.get("subtypes", [])],
        )

# ---------- Unit ----------

@dataclass
class Unit:
    id: str
    card_id: str
    name: str
    owner: str
    nation: str
    type: str
    attack: int
    defense: int
    max_attack: int
    max_defense: int
    operation_cost: int = 1
    kredits: int = 0
    abilities: list[str] = field(default_factory=list)
    effects: list[Effect] = field(default_factory=list)
    line: str = FRIENDLY_SUPPORT
    slot: int = 0
    deployed_turn: int = 0
    attacked: bool = False
    moved: bool = False
    attacks_this_turn: int = 0
    ambush_used: bool = False
    suppressed: bool = False
    inhibited: bool = False
    concealed: bool = False
    revealed: bool = False
    salvaged: bool = False
    out_of_deck: bool = False
    extra: dict[str, Any] = field(default_factory=dict)
    rarity: str | None = None
    aura_atk: int = 0
    aura_def: int = 0
    token: bool = False
    subtypes: list[str] = field(default_factory=list)  # 子兵种标签（继承自卡牌）

    @staticmethod
    def from_card(card: Card, owner: str, uid: str, line: str, slot: int, turn: int) -> "Unit":
        return Unit(
            id=uid,
            card_id=card.id,
            name=card.name,
            owner=owner,
            nation=card.nation,
            type=card.type,
            rarity=card.rarity,
            attack=card.attack,
            defense=card.defense,
            max_attack=card.max_attack or card.attack,
            max_defense=card.max_defense or card.defense,

            operation_cost=int(card.raw.get("operation_cost", 1) or 0),
            kredits=int(card.cost or 0),
            abilities=list(card.abilities),
            effects=list(card.effects),
            line=line,
            slot=slot,
            deployed_turn=turn,
            concealed="隐蔽" in card.abilities or "concealed" in card.abilities or "covert" in card.abilities,
            salvaged=card.salvaged,
            out_of_deck=card.out_of_deck,
            extra={"cost": int(card.cost or 0), "_base_stats": {"attack": card.attack, "defense": card.defense}, **({"veteran_face": card.veteran_face} if card.veteran_face else {})},
            subtypes=list(card.subtypes),
        )

    # 战斗词条
    def has(self, ability: str) -> bool:
        if self.inhibited:
            return False
        names = {str(a).lower() for a in self.abilities}
        q = ability.lower()
        if q in names or ability in self.abilities:
            return True
        aliases = {
            "frenzy": {"fury"},
            "fury": {"frenzy"},
            "charge": {"shock"},
            "shock": {"charge"},
            "smoke": {"smokescreen"},
            "smokescreen": {"smoke"},
            "concealed": {"covert"},
            "covert": {"concealed"},
            "mountain": {"alpine"},
            "alpine": {"mountain"},
            "aid": {"bond"},
            "bond": {"aid"},
            "salvage": {"收缴"},
            "收缴": {"salvage"},
            "山地": {"alpine", "mountain"},
            "alpine": {"alpine", "mountain", "山地"},
            "mountain": {"alpine", "mountain", "山地"},
            "动员": {"mobilize"},
            "mobilize": {"mobilize", "动员"},
        }
        return bool(names & aliases.get(q, set()))

    @property
    def blitz(self) -> bool:
        if self.has("闪击") or self.has("blitz"):
            return True
        # 条件闪击（M2A4：攻≥3 时具有闪击，持续检测，攻掉下去就失去）
        cond = self.extra.get("cond_blitz") if isinstance(self.extra, dict) else None
        if isinstance(cond, dict):
            need = int(cond.get("attack_ge", 0))
            return self.attack >= need
        return False

    @property
    def frenzy(self) -> bool:
        return self.has("奋战") or self.has("frenzy") or self.has("fury")

    @property
    def guard(self) -> bool:
        return self.has("守护") or self.has("guard")

    @property
    def smoke(self) -> bool:
        return self.has("烟幕") or self.has("smoke") or self.has("smokescreen")

    @property
    def charge(self) -> bool:
        return self.has("冲击") or self.has("charge") or self.has("shock")

    @property
    def heavy_armor(self) -> int:
        if self.inhibited:
            return 0
        value = 0
        for raw_a in self.abilities:
            a = str(raw_a)
            lower = a.lower()
            if a.startswith("重甲"):
                tail = a[2:].strip()
                if tail.isdigit():
                    value = max(value, int(tail))
            elif lower.startswith("heavy_armor"):
                tail = a.split("_", 1)[1].strip() if "_" in a else a[len("heavy_armor"):].strip()
                tail = tail.lstrip(":= ").strip()
                if tail.isdigit():
                    value = max(value, int(tail))
            elif lower.startswith("heavyarmor"):
                tail = a[len("heavyArmor"):].strip().lstrip(":= ").strip()
                if tail.isdigit():
                    value = max(value, int(tail))
        return min(MAX_HEAVY_ARMOR, value)

    @property
    def ambush(self) -> bool:
        return self.has("伏击") or self.has("ambush")

    @property
    def deals_counter(self) -> bool:
        if self.inhibited or self.type == "bomber":
            return False
        return self.type in {"infantry", "tank", "fighter", "artillery"}

    @property
    def takes_counter(self) -> bool:
        if self.inhibited or self.type == "artillery":
            return False
        return True

    @property
    def can_be_attacked(self) -> bool:
        if self.smoke:
            return False
        return not self.inhibited or True   # 抑制移除效果，不额外阻止被攻击

    def can_be_affected_by_order_or_counter(self, source_name: str = "") -> bool:
        if self.concealed and not self.revealed:
            return source_name in CONCEALED_EXCEPTIONS or self.name in CONCEALED_EXCEPTIONS
        return True

    def max_attacks_per_turn(self) -> int:
        if self.suppressed or self.inhibited:
            return 0
        return 2 if self.frenzy else 1

    def apply_damage(self, amount: int) -> int:
        amount = max(0, int(amount))
        # 本回合免疫：受到的战斗伤害为 0（保留护甲逻辑不动）
        until = int(self.extra.get("_immune_until_turn", -1))
        if until >= 0 and self.game_turn_ref() <= until:
            return 0
        reduction = self.heavy_armor
        final = max(0, amount - reduction)
        self.defense -= final
        return final

    def game_turn_ref(self) -> int:
        """免疫到期判定用的回合数；由引擎在 start_turn 时刷新 extra["_turn_ref"]。"""
        return int(self.extra.get("_turn_ref", 0))

    def heal(self, amount: int) -> int:
        before = self.defense
        self.defense = min(self.max_defense, self.defense + max(0, int(amount)))
        return self.defense - before

    def clear_all_effects_for_inhibit(self) -> None:
        self.inhibited = True
        self.abilities = []
        self.effects = []
        # 抑制：重置为卡面原始攻防（不是归 0）
        base = dict(self.extra.get("_base_stats") or {})
        self.attack = int(base.get("attack", self.max_attack))
        self.defense = int(base.get("defense", self.max_defense))
        self.max_attack = self.attack
        self.max_defense = self.defense
        self.suppressed = False
        self.concealed = False
        # 仅 t70_b-1 / t34_1942_b-1：被抑制失去效果后，不再被其自身效果消灭
        if str(self.card_id) in ("t70_b-1", "t34_1942_b-1"):
            self.extra["destroy_lost_to_inhibit"] = True

# ---------- Player ----------

@dataclass
class Player:
    id: str
    nation: str = "neutral"  # 主国
    ally_nation: str = "neutral"  # 盟国
    hq_defense: int = HQ_INITIAL_DEFENSE
    max_hq_defense: int = HQ_MAX_DEFENSE
    deck: list[Card] = field(default_factory=list)
    hand: list[Card] = field(default_factory=list)
    discard: list[Card] = field(default_factory=list)
    k: int = 0
    natural_slots: int = 0
    extra_slots: int = 0
    slots_lost: int = 0  # 本局对战中失去的指挥点槽数（炸槽体系）
    morale: int = 0
    mulligan_used: bool = False
    turns_started: int = 0
    first_order_used: bool = False
    deployed_this_turn: int = 0  # 本回合已部署单位数（13e_dragons 部署限制用）
    normal_weather_used: int = 0
    hq_damage_cap_this_turn: int | None = None  # 本回合 HQ 单次受伤上限（national_fire_service）
    hand_cost_mod_this_turn: int = 0          # 本回合手牌花费修正（raid：敌方手牌 +2）
    hq_damaged_this_turn: bool = False         # 本回合友方 HQ 是否受过伤害（qf_40mm）
    turn_start_own_nations: set[str] = field(default_factory=set)
    activated_counterorders: list["CounterorderState"] = field(default_factory=list)
    pending_weather: list[Card] = field(default_factory=list)
    # 总部持久效果（front_formation：友方回合开始伤害+召集 T-34，回合结束消灭）
    hq_effects: list[Effect] = field(default_factory=list)
    hq_extra: dict[str, Any] = field(default_factory=dict)
    # card_id -> pending deploy buffs granted to that card while it is in hand
    # (e.g. 407 zhukov / 835 promotion: draw a card, it gains these stats on deploy)
    card_marks: dict[str, list[dict]] = field(default_factory=dict)
    # HQ 在后线编号序列中的位置（0 起）；单位部署后重排，HQ 编号随插入变化。
    hq_slot: int = 0
    cards_used_this_turn: list[str] = field(default_factory=list)  # 本回合使用过的卡 id（order 回合结束触发）

    @property
    def slots(self) -> int:
        return min(MAX_COMMAND_SLOTS, self.natural_slots + self.extra_slots)

    def reset_turn_resources(self, is_first: bool = False) -> None:
        if not is_first:
            self.natural_slots = min(MAX_NATURAL_SLOTS, self.natural_slots + 1)
        self.k = self.slots
        self.first_order_used = False
        self.normal_weather_used = 0
        self.deployed_this_turn = 0
        self.hq_damage_cap_this_turn = None
        self.hand_cost_mod_this_turn = 0
        self.hq_damaged_this_turn = False
        self.cards_used_this_turn = []

# ---------- Counterorder ----------

@dataclass
class CounterorderState:
    owner: str
    card: Card
    activated: bool = False
    activation_order: int = 0
    settled: bool = False
    source_name: str = ""

    @property
    def intercept(self) -> bool:
        return self.card.intercept or self.source_name in INTERCEPT_NAMES or self.card.name in INTERCEPT_NAMES

# ---------- Event ----------

@dataclass
class Event:
    kind: str
    phase: int = ORDER_ACTIVE
    source_owner: str = ""
    source_id: str = ""
    source_name: str = ""
    targets: list[str] = field(default_factory=list)
    effects: list[Effect] = field(default_factory=list)
    data: dict[str, Any] = field(default_factory=dict)
    settled: bool = False

@dataclass
class SettlementRecord:
    event: Event
    applied: list[dict[str, Any]]
    unapplied: list[dict[str, Any]]

# ---------- Engine ----------

class KardsEngine:
    def __init__(self, seed: int | None = None) -> None:
        self.players: dict[str, Player] = {}
        self.units: list[Unit] = []
        self.current_player: str = ""
        self.first_player: str = ""
        self.turn: int = 0
        self.game_over: bool = False
        self.winner: str | None = None
        self.loss_reason: str | None = None
        self.rng = random.Random(seed)
        self.next_unit_seq: int = 1
        self.activation_seq: int = 1
        self.event_seq: int = 1
        self.history: list[SettlementRecord] = []
        self.unapplied: list[dict[str, Any]] = []
        # 预报交互状态：{"player": pid, "unit": unit_id, "stage": "direction"|"card", "direction": str}
        # counterorder 注册表：card_id -> {"condition": dict, "effects": [Effect]}，start_game 时回填到卡上
        self.counterorder_registry: dict[str, dict[str, Any]] = {}
        # 全局状态（mud 等跨回合效果）：mud_lock_until_turn / mud_lock_victim
        self.global_state: dict[str, Any] = {}
        # 反制拦截优先级覆盖：card_id -> True
        self.intercept_overrides: set[str] = set()
        # 指令花费修正 hook：card_id -> callable(player_id, card) -> delta（precision_bombing）
        self.order_cost_hooks: dict[str, Any] = {}
        self.pending_forecast: dict | None = None
        # 抉择交互状态：{"player": pid, "hand_index": int, "card_id": str, "choices": [str, str]}
        # 打出「抉择：A 或 B」的牌时置位，玩家回 1/2 后用 choice 重放
        self.pending_choice: dict | None = None
        # 动员开发交互状态：{"player": pid, "stage": "pick", "options": [Card...]}
        # 回合开始时有动员单位时置位，玩家回 1/2/3 选一张中立token加入手牌，然后移除动员
        self.pending_mobilize: dict | None = None
        # Per-card effects are explicit; semantic text is never auto-inferred.
        self.card_effects: dict[str, list[Effect]] = {}
        # Explicit skipped-card metadata; unknown effects are not inferred from raw text.
        self.skipped_cards: list[dict[str, Any]] = []
        self.record_skipped_unapplied = True
        self.trigger_hooks: list[Callable[..., Any]] = []
        self.trigger_extensions: list[dict[str, Any]] = []

        self.replacement_hooks: list[Callable[..., Any]] = []
        self.conditions: dict[str, Callable[..., bool]] = {}
        self.register_condition("deck_top_navy", self._cond_deck_top_navy)
        self.register_condition("own_hq_damaged_this_turn", self._cond_own_hq_damaged)
        self.register_condition("enemy_hq_damaged_this_turn", self._cond_enemy_hq_damaged)
        self.line_capacity: int | None = 5   # 前线最多5（且只能由一方占领）；支援线最多4 + HQ
        self.front_controller: str | None = None  # 当前占领前线的玩家 id；None 表示前线未被占领
        self.weather_rule_conflict = WEATHER_RULE_CONFLICT
        self.show_grid = False  # 坐标系开关

    def register_trigger_extension(self, trigger: str, hook: Callable[..., Any]) -> None:
        """注册强制触发扩展：当 emit_trigger(trigger) 生效判定时调用 hook 返回 Effect 列表。
        hook(source, source_owner, target, event, context) -> Effect | list[Effect] | dict | list[dict] | None
        """
        self.trigger_extensions.append({"trigger": trigger, "hook": hook})

    # ---------- setup ----------

    def add_player(self, player_id: str, nation: str = "neutral", ally_nation: str = "neutral", deck: list[Card] | None = None, hq_defense: int = HQ_INITIAL_DEFENSE) -> Player:
        p = Player(id=player_id, nation=nation, ally_nation=ally_nation, hq_defense=hq_defense, deck=list(deck or []))
        self.players[player_id] = p
        return p

    def add_card_to_deck(self, player_id: str, card: Card) -> None:
        self.players[player_id].deck.append(card)

    def validate_deck(self, player_id: str, nation: str | None = None, standard_size: int = STANDARD_DECK_SIZE) -> list[str]:
        p = self.players[player_id]
        nation = nation or p.nation
        ally_nation = getattr(p, 'ally_nation', 'neutral')
        errors: list[str] = []
        if len(p.deck) != standard_size:
            errors.append(f"标准卡组必须{standard_size}张，当前{len(p.deck)}张")
        counts: dict[str, int] = {}
        for c in p.deck:
            if c.is_token:
                errors.append(f"衍生牌不能加入卡组构筑: {c.id} {c.name}")
                continue
            if c.out_of_deck:
                errors.append(f"构筑外卡牌不能放入初始卡组: {c.id} {c.name}")
                continue
            # 老兵卡不可进构筑（新兵原版满足条件后升为老兵；_vet 版只能由升级产生）
            if str(c.id).endswith("_vet"):
                errors.append(f"老兵卡不可加入卡组构筑（只能由新兵升级获得）: {c.id} {c.name}")
                continue
            # 检查国家规则：主国或中立，或盟国（但主国不能带盟国牌）
            if c.nation not in ("neutral", nation, ally_nation):
                errors.append(f"国家不符: {c.id} {c.name} nation={c.nation} deck_nation={nation}/{ally_nation}")
                continue
            # 检查精英牌只能由主国携带
            if c.rarity == "Elite" and c.nation != nation:
                errors.append(f"精英牌必须由主国携带: {c.id} {c.name} rarity=Elite nation={c.nation}")
            counts[c.id] = counts.get(c.id, 0) + 1
            max_copies = c.max_copies
            if max_copies is not None and counts[c.id] > max_copies:
                errors.append(f"同名卡牌超过稀有度上限: {c.id} count={counts[c.id]} max_copies={max_copies}")
        return errors

    def card_allowed_in_nation(self, card: Card, nation: str) -> bool:
        if card.nation in ("neutral", nation, ""):
            return True
        if nation in card.allowed_nations:
            return True
        # 流亡：该卡也可在包含其所流亡到的国家的卡组中携带
        if card.exile_nation and card.exile_nation == nation:
            return True
        if "流亡" in card.abilities or "exile" in [a.lower() for a in card.abilities]:
            return True
        return False

    def start_game(self, first_player: str | None = None, shuffle: bool = True, initial_draw: bool = True) -> None:
        if len(self.players) < 2:
            raise ValueError("至少需要两个玩家")
        ids = list(self.players)
        self.first_player = first_player or ids[0]
        self.current_player = self.first_player
        self.turn = 1
        self.game_over = False
        self.winner = None
        self.loss_reason = None
        for pid in ids:
            p = self.players[pid]
            if shuffle:
                self.rng.shuffle(p.deck)
            p.hand = []
            p.discard = []
            p.extra_slots = 0
            p.morale = 0
            p.mulligan_used = False
            p.turns_started = 0
            p.normal_weather_used = 0
            p.activated_counterorders = []
            p.pending_weather = []
            # 只有先手在第一回合开始前拿 1 槽 1 指挥点；后手在自己回合开始时由 start_turn 正常累积，
            # 避免后手在尚未回合前被显示成 1 槽 1 点。
            is_first = pid == self.first_player
            p.natural_slots = 1 if is_first else 0
            p.k = p.natural_slots
        self.units = []
        # 回填反制指令注册（counter_condition / counter_effects）
        if self.counterorder_registry:
            for pid in ids:
                for c in self.players[pid].deck:
                    reg = self.counterorder_registry.get(c.id)
                    if reg:
                        c.counter_condition = dict(reg["condition"])
                        c.counter_effects = list(reg["effects"])
        # 初始手牌：先手4，后手5
        if initial_draw:
            for pid in ids:
                p = self.players[pid]
                initial = 4 if pid == self.first_player else 5
                for _ in range(initial):
                    self.draw(pid, trigger_morale=False)
        # 先手第一回合不抽；后手第一回合初始5+抽1=6
        self.start_turn(self.current_player, first_turn=True)

    def mulligan(self, player_id: str, replace_indices: Iterable[int]) -> list[Card]:
        p = self.players[player_id]
        if p.mulligan_used:
            raise ValueError("重新调度仅在对局刚开始时可进行一次")
        indices = sorted(set(int(i) for i in replace_indices if 0 <= int(i) < len(p.hand)))
        put_back = [p.hand[i] for i in indices]
        keep = [c for i, c in enumerate(p.hand) if i not in indices]
        p.deck.extend(put_back)
        self.rng.shuffle(p.deck)
        p.hand = keep
        for _ in range(len(put_back)):
            self.draw(player_id, trigger_morale=False)
        p.mulligan_used = True
        return list(p.hand)

    # ---------- turn ----------

    def recalc_passive_auras(self) -> None:
        """重算所有被动光环（trigger=static/passive 的 buff/grant）。

        光环加成记录在 unit.aura_atk / unit.aura_def，重算时先扣除旧值再加新值，
        避免与临时 buff、伤害扣减混淆。
        """
        for u in self.units:
            if getattr(u, "aura_atk", 0) or getattr(u, "aura_def", 0):
                u.attack -= u.aura_atk
                u.defense -= u.aura_def
                u.max_attack -= u.aura_atk
                u.max_defense -= u.aura_def
            u.aura_atk = 0
            u.aura_def = 0
        for src in self.units:
            for eff in self.card_effects.get(src.card_id, []):
                if eff.trigger not in ("static", "passive"):
                    continue
                if eff.op not in ("buff", EffectOp.BUFF.value, "grant", EffectOp.GRANT.value):
                    continue
                # 静态光环条件按目标逐个判定（usaaf_spitfire_mk_v：防御<=3 的友方飞机），无目标类条件仍按整体判定
                _per_target_cond = bool(eff.condition) and any(
                    k.startswith("target_") for k in (eff.condition or {})
                )
                if eff.condition and not _per_target_cond and not self.condition_matches(eff.condition, src, src.owner, None, None, {}):
                    continue
                targets = self.resolve_targets(eff, src, src.owner, None)
                if _per_target_cond:
                    targets = [t for t in targets if isinstance(t, Unit) and self.condition_matches(eff.condition, src, src.owner, t, None, {})]
                if eff.op in ("grant", EffectOp.GRANT.value):
                    ability = str(eff.params.get("ability", eff.params.get("name", "")))
                    for t in targets:
                        if isinstance(t, Unit) and ability and not t.has(ability):
                            t.abilities = list(t.abilities) + [ability]
                    continue
                a = int(eff.params.get("attack", 0))
                d = int(eff.params.get("defense", 0))
                for t in targets:
                    if not isinstance(t, Unit) or t.id == src.id and eff.target in ("friendly_others", "own_other_units"):
                        continue
                    t.attack += a
                    t.defense += d
                    t.max_attack += a
                    t.max_defense += d
                    t.aura_atk = getattr(t, "aura_atk", 0) + a
                    t.aura_def = getattr(t, "aura_def", 0) + d

    def start_turn(self, player_id: str, first_turn: bool = False) -> dict | None:
        p = self.players[player_id]
        self.current_player = player_id
        p.turns_started += 1
        p.turn_start_own_nations = {u.nation for u in self.units if u.owner == player_id}
        # 免疫到期判定：刷新所有单位的回合参照
        for u in self.units:
            u.extra["_turn_ref"] = self.turn
        # 压制：其所有者的下个回合结束时移除（不再在回合开始解除）
            if u.owner == player_id:
                u.ambush_used = False
                u.attacked = False
                u.moved = False
                u.attacks_this_turn = 0
        # 命令点：每回合开始 = 当前槽数；自然槽数每回合+1，首回合为1
        # 只有先手在对局第一个回合算首回合（槽位由 start_game 直接给 1，不累加）；
        # 后手自己的第一回合发生在 turn==1 但要正常 +1，否则后手会被显示成 0 槽 0 点。
        is_first_turn = p.turns_started == 1 and self.turn == 1 and player_id == self.first_player
        p.reset_turn_resources(is_first=is_first_turn)
        # 双方回合开始抽一张；先手第一回合不抽
        if not (first_turn and player_id == self.first_player and p.turns_started == 1):
            self.draw(player_id, trigger_morale=True)
        # 预报：下个友方回合，正常抽牌后加入手牌
        self.process_pending_weather(player_id)
        # 动员效果：具有动员的单位其所有者回合开始时，从"中立卫兵""中立部队""中立营"中开发一张加入手牌
        # 不阻塞回合：只挂起 pending_mobilize 状态，玩家在之后任意时刻回复 1/2/3 选择
        mobilize_units = [u for u in self.units if u.owner == player_id and (u.has("mobilize") or u.has("动员"))]
        if mobilize_units:
            try:
                candidates = self._mobilize_pool_cards()
                if candidates:
                    self.pending_mobilize = {
                        "player": player_id,
                        "stage": "pick",
                        "options": candidates,
                        "unit_ids": [u.id for u in mobilize_units],  # 存 id 而非对象，便于序列化
                    }
                else:
                    # 没有候选卡牌，直接移除动员
                    for u in mobilize_units:
                        if "mobilize" in u.abilities:
                            u.abilities.remove("mobilize")
                        if "动员" in u.abilities:
                            u.abilities.remove("动员")
            except Exception as e:
                self.unapplied.append({
                    "card_id": "mobilize_effect",
                    "trigger": "turn_start",
                    "source_owner": player_id,
                    "error": "mobilize_token_load_error",
                    "reason": f"读取动员token卡失败: {e}",
                    "raw_effect": "动员开发中立token",
                })
        # Global trigger retained for existing hooks; per-unit triggers carry card_id.
        # 全局广播已按 card_id 应用场上单位的 turn_start 效果；按单位循环会重发导致同一效果结算两次，已移除。
        event = Event(kind="turn_start", source_owner=player_id)
        self.emit_trigger("turn_start", source_owner=player_id, event=event)
        self.recalc_passive_auras()
        self.check_victory()

    def end_turn(self) -> dict | None:
        if self.game_over:
            return None
        ids = list(self.players)
        cur = self.current_player
        # 自动处理动员：如果当前玩家有待选择的动员，回合结束时自动选第1个
        pm = self.pending_mobilize
        if pm and pm.get("player") == cur and pm.get("stage") == "pick":
            try:
                # 自动选第1个（中立卫兵）
                options = pm.get("options", [])
                if options:
                    chosen = self.process_pending_mobilize(cur, 0)  # 0 对应第1个
                    # 返回提示
                    return {
                        "type": "mobilize_auto",
                        "card": chosen,
                        "player": cur,
                    }
            except Exception as e:
                self.unapplied.append({
                    "card_id": "mobilize_auto",
                    "trigger": "turn_end",
                    "source_owner": cur,
                    "error": "mobilize_auto_error",
                    "reason": f"自动选择动员失败: {e}",
                    "raw_effect": "动员开发中立token",
                })
        # 反制未触发不保留到下回合；下个友方回合需再次花费激活
        for c in self.players[cur].activated_counterorders:
            c.activated = False
            c.settled = False
        # 压制：被压制单位在其控制者的下个回合结束时解除（不含压制发生的当前回合）
        for u in self.units:
            if u.owner == cur and u.suppressed:
                since = int(u.extra.get("suppressed_since", -1))
                if since >= 0 and self.turn <= since:
                    continue  # 当前回合内被压制的，不在这回合结束解除
                u.suppressed = False
                u.extra.pop("suppressed_since", None)
        turn_end_event = Event(kind="turn_end", source_owner=cur)
        # 全局广播一次（scan 块会按 card_id 应用场上单位的 turn_end 效果）。
        # 原先这里之后还有按单位循环重发 turn_end，同一效果会结算两次（panfilovs_division 掉 2 点的根因），已移除。
        self.emit_trigger("turn_end", source_owner=cur, event=turn_end_event)
        # 召集单位自带的回合结束消灭（destroy_at_turns == 本回合数）
        _turns = self.players[cur].turns_started
        for u in [x for x in self.units if x.owner == cur and int(x.extra.get("destroy_at_turns", -1)) == _turns]:
            if u.id in [x.id for x in self.units]:
                self.destroy_unit(u, cause="turn_end_token")
        # 返回手牌的召集衍生牌（t70_b-1/t34_1942_b-1）：下个友方回合结束弃置，必发（不受芬兰男孩拦截）
        _p = self.players[cur]
        for c in list(_p.hand):
            mark = (getattr(c, "extra", {}) or {}).get("token_returned_discard")
            if mark and mark.get("owner") == cur:
                _p.hand.remove(c)
                _p.discard.append(c)
                c.extra.pop("token_returned_discard", None)
                self.unapplied.append({
                    "card_id": c.id,
                    "trigger": "turn_end",
                    "source_owner": cur,
                    "error": "token_returned_discard",
                    "reason": "衍生牌返回手牌后于友方回合结束弃置（必发）",
                    "card_name": c.name,
                })
        self.clear_temporary_buffs()
        nxt = ids[(ids.index(cur) + 1) % len(ids)]
        if nxt == self.first_player:
            self.turn += 1
        self.current_player = nxt
        # 调用 start_turn，如果返回 pending_mobilize 则暂停回合
        pending = self.start_turn(nxt)
        if pending is not None:
            return pending  # 返回 pending_mobilize 状态，暂停回合
        return None

    def clear_temporary_buffs(self) -> None:
        for u in self.units:
            buffs = u.extra.pop("_temp_buffs", [])
            for b in buffs:
                u.attack -= int(b.get("attack", 0))
                u.defense -= int(b.get("defense", 0))
                # 加 buff 时 max 被抬高过，清除时同步降回（负 buff 不低于 0）
                if b.get("attack", 0) > 0:
                    u.max_attack = max(0, u.max_attack - int(b["attack"]))
                if b.get("defense", 0) > 0:
                    u.max_defense = max(0, u.max_defense - int(b["defense"]))
                if b.get("operation_cost"):
                    u.operation_cost = max(0, u.operation_cost - int(b["operation_cost"]))
                for ab in (b.get("abilities") or []):
                    if ab in u.abilities:
                        u.abilities.remove(ab)

    def order_operation_cost(self, player_id: str, card: Card, first_order: bool | None = None) -> int:
        """Order cost with explicit first_order effects; no raw/semantic inference."""
        if card.is_unit:
            p0 = self.players[player_id]
            cost = max(0, int(card.cost) + int(getattr(p0, "hand_cost_mod_this_turn", 0) or 0))
            # 静态费用光环（a20b：每有 1 个友方美国单位 -1 费用）
            for u in self.own_units(player_id):
                for eff in self.card_effects.get(u.card_id, []):
                    if eff.trigger in ("static", "passive") and eff.op in ("cost_mod_aura",):
                        per_early = str(eff.params.get("per", ""))
                        if per_early != "self_on_front" and eff.target in ("source", "self") and u.card_id == card.id:
                            continue
                        per = per_early
                        amount = int(eff.params.get("amount", 0))
                        if per == "friendly_usa_unit":
                            n = sum(1 for x in self.own_units(player_id) if str(x.nation).lower() == "usa")
                            cost += amount * n
                        # 13e_dble：所有友方中立单位 -1 行动花费
                        elif per == "neutral_units" and str(card.nation).lower() == "neutral":
                            cost += amount
                        # sampaio_regiment：本单位在前线时 -3 行动花费
                        elif per == "self_on_front" and u.line == FRONT and u.card_id == card.id:
                            cost += amount
            return max(0, cost)
        p = self.players[player_id]
        if first_order is None:
            first_order = not p.first_order_used
        amount = self.first_order_cost_modification(player_id, card) if first_order else 0
        hook = self.order_cost_hooks.get(card.id)
        if hook is not None:
            try:
                amount += int(hook(player_id, card) or 0)
            except Exception:
                pass
        # 手牌花费修正（raid：下个敌方回合敌方手牌 +2）
        p = self.players[player_id]
        amount += int(getattr(p, "hand_cost_mod_this_turn", 0) or 0)
        # 敌方场上单位的静态手牌花费光环（black_watch：敌方指令具有 +2 花费）
        # 由对方玩家场上的 static hand_cost_mod 效果施加到本方手牌
        enemy_pid = self.other_player(player_id)
        for eu in self.own_units(enemy_pid):
            for eff in self.card_effects.get(eu.card_id, []):
                if eff.trigger not in ("static", "passive"):
                    continue
                if eff.op not in ("hand_cost_mod",):
                    continue
                if str(eff.target) not in ("enemy_hand_cards", "opponent_hand_cards"):
                    continue
                params = eff.params or {}
                # 类型过滤：card_type=order 只影响指令；counterorders=True 只影响反制
                if params.get("counterorders") and card.type != "counterorder":
                    continue
                want_type = str(params.get("card_type", "") or "")
                if want_type and card.type != want_type:
                    continue
                if card.is_unit and want_type == "order":
                    continue
                amount += int(params.get("amount", 0) or 0)
        return max(0, int(card.cost) + int(amount))

    def first_order_cost_modification(self, player_id: str, card: Card) -> int:
        """Sum explicit add_operation_cost effects for first_order on friendly units."""
        total = 0
        ctx = {"first_order": True, "order_card": card, "card": card, "card_id": card.id}
        for u in self.own_units(player_id):
            for eff in self.card_effects.get(u.card_id, []):
                if eff.trigger != "first_order":
                    continue
                if eff.target != "order":
                    continue
                if eff.op not in (EffectOp.ADD_OPERATION_COST.value, "add_operation_cost", "add_op", "增加行动花费"):
                    continue
                if not self.condition_matches(eff.condition, u, player_id, None, None, ctx):
                    continue
                total += int(eff.params.get("amount", eff.params.get("value", -1)))
        return total

    def effective_operation_cost(self, unit: "Unit") -> int:
        """单位行动花费（油费）：应用 -行动花费 光环（13e_dble：友方中立单位 -1 油费）"""
        cost = int(unit.operation_cost or 0)
        for src in self.units:
            for eff in self.card_effects.get(src.card_id, []):
                if eff.trigger not in ("static", "passive") or eff.op not in ("cost_mod_aura",):
                    continue
                if str(eff.params.get("per", "")) != "neutral_ops":
                    continue
                # 光环来源必须是友方（同一玩家）
                if src.owner != unit.owner:
                    continue
                if str(getattr(unit, "nation", "")).lower() == "neutral":
                    cost += int(eff.params.get("amount", 0))
        return max(0, cost)

    def pay_operation(self, player_id: str, amount: int) -> None:
        cost = max(0, int(amount or 0))
        p = self.players[player_id]
        if p.k < cost:
            raise ValueError(f"not_enough_K_operation {p.k}<{cost}")
        p.k -= cost
        self.emit_trigger("k_change", source_owner=player_id, context={"amount": -cost, "reason": "operation", "k": p.k})

    def other_player(self, player_id: str) -> str:
        ids = list(self.players)
        return ids[(ids.index(player_id) + 1) % len(ids)]

    # ---------- hand / deck / morale ----------

    def draw(self, player_id: str, count: int = 1, trigger_morale: bool = True, only_units: bool = False) -> list[Card]:
        p = self.players[player_id]
        drawn: list[Card] = []
        remaining = max(0, int(count))
        while remaining > 0:
            if not p.deck:
                # 卡组为空时抽牌触发士气伤害；正常空抽不算异常，不记 unapplied
                self.trigger_morale(player_id, trigger_morale=False)
                break
            card = p.deck.pop(0)
            if only_units and not getattr(card, "is_unit", False):
                p.discard.append(card)
                continue
            drawn.append(card)
            before = len(p.hand)
            ok = self.add_to_hand(player_id, card)
            if not ok:
                # 手牌已满：抽到的牌直接弃置（爆牌），记录提示供插件读出
                self.unapplied.append({
                    "card_id": card.id,
                    "trigger": "draw",
                    "source_owner": player_id,
                    "error": "hand_full_discard",
                    "reason": f"手牌已满，{card.name} 被弃置",
                    "card_name": card.name,
                    "not_a_discard": True,
                })
            remaining -= 1
            # Explicit friendly-draw trigger (e.g. m3a3_honey): friendly units on board may heal HQ per draw.
            bonus = 0
            for u in self.own_units(player_id):
                for eff in self.card_effects.get(u.card_id, []):
                    if eff.trigger in ("draw", "on_draw") and eff.op in (EffectOp.DRAW_HQ_BONUS.value, "draw_hq_bonus"):
                        bonus += int(eff.params.get("amount", 1))
            if bonus:
                self.players[player_id].hq_defense = min(self.players[player_id].max_hq_defense, self.players[player_id].hq_defense + bonus)
            # 敌方抽牌广播（kv1_1941、bt7_1937_vet：敌方每抽 1 张牌，对其总部造成 2 点伤害）
            enemy_pid = self.other_player(player_id)
            for watcher in list(self.own_units(enemy_pid)):
                if any(eff.trigger == "enemy_draw" for eff in self.card_effects.get(watcher.card_id, [])):
                    self.emit_trigger("enemy_draw", source=watcher, source_owner=enemy_pid, target=watcher, event=Event(kind="enemy_draw", source_owner=player_id), context={"drawn_by": player_id, "card": card, "count": 1})
        return drawn

    def add_to_hand(self, player_id: str, card: Card) -> bool:
        p = self.players[player_id]
        if len(p.hand) >= MAX_HAND:
            # 手牌已满时加入手牌的牌改为弃置
            p.discard.append(card)
            return False
        p.hand.append(card)
        return True

    def discard_from_hand(self, player_id: str, index: int) -> Card:
        p = self.players[player_id]
        card = p.hand.pop(index)
        p.discard.append(card)
        # 弃牌广播（b5n_kate「友方弃 1 张牌时…」）；手牌满爆牌不走这里
        # p1y_ginga / ki21_sally 的「被弃掉时」需要 source 是被弃的那张：场上同名单位作为 source
        # 「被弃掉时」效果：source 传被弃的 Card（emit_trigger 已兼容 Card.id 作为 key）
        self.emit_trigger("friendly_discard", source=card, source_owner=player_id, target=None, event=Event(kind="friendly_discard", source_owner=player_id), context={"discarded": card.id, "player": player_id})
        return card

    def trigger_morale(self, player_id: str, reason: str = "", trigger_morale: bool = True) -> int:
        p = self.players[player_id]
        p.morale += 1
        n = p.morale
        cap = getattr(p, "hq_damage_cap_this_turn", None)
        p.hq_defense = max(0, p.hq_defense - (min(n, cap) if cap else n))
        if p.hq_defense >= 0 and n > 0:
            p.hq_damaged_this_turn = True
        # 士气触发记录：供插件读出提示（协力/aid 未满足等）；空抽不记录（正常机制非异常）
        if trigger_morale:
            self.unapplied.append({
                "card_id": "",
                "trigger": "morale",
                "source_owner": player_id,
                "error": "morale_triggered",
                "reason": reason or "士气触发",
                "morale": n,
                "hq_defense": p.hq_defense,
            })
        self.check_victory()
        return n

    def trigger_aid(self, player_id: str, nation: str) -> None:
        p = self.players[player_id]
        # 那一回合的开始场上没有友方相同国家单位
        if nation not in p.turn_start_own_nations:
            self.trigger_morale(player_id, reason=f"协力未满足：回合开始时场上没有友方 {nation} 单位")

    # ---------- line / targeting ----------

    def line_abs(self, owner: str, line: str) -> int:
        pids = list(self.players)
        own_index = pids.index(owner)
        if line in (FRIENDLY_SUPPORT, "own_support", "support"):
            return own_index
        if line == ENEMY_SUPPORT:
            return (own_index + 1) % len(pids)
        return 1 if len(pids) == 2 else len(pids) // 2

    def is_adjacent_line(self, a_line: str, b_line: str, owner_a: str = "", owner_b: str = "") -> bool:
        # 相邻阵线。支援阵线相邻前线；前线两侧相邻；不同所有者同前线算前线相邻目标判断由 can_attack 处理。
        if owner_a and owner_b and len(self.players) == 2:
            a_abs = self.line_abs(owner_a, a_line)
            b_abs = self.line_abs(owner_b, b_line)
            # 两玩家 0/1 support + front: 转 global 0,1,2
            a_global = self.global_line(owner_a, a_line)
            b_global = self.global_line(owner_b, b_line)
            return abs(a_global - b_global) == 1
        return abs(self.line_rank(a_line) - self.line_rank(b_line)) == 1

    def global_line(self, owner: str, line: str) -> int:
        pids = list(self.players)
        own_index = pids.index(owner)
        if line in (FRIENDLY_SUPPORT, "own_support", "support"):
            return 0 if own_index == 0 else 2
        if line == ENEMY_SUPPORT:
            return 2 if own_index == 0 else 0
        return 1

    def line_rank(self, line: str) -> int:
        return LINES.index(line) if line in LINES else 1

    def get_unit(self, unit_id: str) -> Unit:
        for u in self.units:
            if u.id == unit_id:
                return u
        raise KeyError(unit_id)

    def remove_unit(self, unit: Unit) -> None:
        if unit in self.units:
            self.units.remove(unit)
        self._refresh_front_controller()
        # 亡计：从战场移除即触发（destroy_unit 也会调 remove_unit，此处统一处理避免漏触发）。
        # 用 _death_triggered 标记防止 destroy_unit 的 emit_trigger("death") 双重触发；
        # unit.effects 与 card_effects 内容一致（注册时回填），按 (op, trigger) 去重。
        if not unit.extra.get("_death_triggered"):
            unit.extra["_death_triggered"] = True
            seen = set()
            _death_ctx = {"cause": "removed", "destroyed_card": self.card_for_unit(unit)}
            for eff in unit.effects:
                if eff.trigger in ("on_death", "death", "亡计"):
                    seen.add((str(eff.op), str(eff.trigger)))
                    if not self.condition_matches(eff.condition, unit, unit.owner, unit, None, _death_ctx):
                        continue
                    self.apply_effect(eff, source=unit, source_owner=unit.owner, target=unit, context=_death_ctx)
            for eff in self.card_effects.get(str(unit.card_id), []):
                if eff.trigger in ("on_death", "death", "亡计") and (str(eff.op), str(eff.trigger)) not in seen:
                    if not self.condition_matches(eff.condition, unit, unit.owner, unit, None, _death_ctx):
                        continue
                    self.apply_effect(eff, source=unit, source_owner=unit.owner, target=unit, context=_death_ctx)
        # 放逐返还：来源单位离开战场时，归还它放逐的单位（sendai_regiment）
        exiled = getattr(unit, "_exiled_units", None)
        if exiled:
            for ex in list(exiled):
                if isinstance(ex, Unit) and ex not in self.units:
                    # 被放逐的单位返回战场时刷新：用原始面板重建，抑制/伤害/ buff 全部清空
                    # 被收缴标记保留
                    fresh = self.fresh_card_for(ex.card_id)
                    if fresh is not None:
                        replacement = Unit.from_card(fresh, ex.owner, ex.id, ex.line, ex.slot, ex.deployed_turn)
                        if ex.salvaged:
                            replacement.salvaged = True
                        self.units.append(replacement)
                    else:
                        ex.suppressed = False
                        ex.inhibited = False
                        self.units.append(ex)
            unit._exiled_units = []
            self._refresh_front_controller()

    def destroy_unit(self, unit: Unit, cause: str = "") -> None:
        self.remove_unit(unit)
        death_event = Event(kind="destroy", source_owner=unit.owner, source_id=unit.id, source_name=unit.name, targets=[unit.id])
        self.emit_trigger("unit_destroyed", source=unit, source_owner=unit.owner, target=unit, event=death_event, context={"cause": cause, "destroyed_card": self.card_for_unit(unit), "killer": getattr(unit, "last_combat_attacker", None)})
        self.emit_trigger("death", source=unit, source_owner=unit.owner, target=unit, event=death_event, context={"cause": cause, "destroyed_card": self.card_for_unit(unit)}, skip_death_effects=True)
        # 友方单位被消灭广播（1st_signal_regiment：其他友方单位被消灭时）
        for other in [x for x in self.units if x.owner == unit.owner and x.id != unit.id]:
            self.emit_trigger("friendly_death", source=other, source_owner=unit.owner, target=unit, event=death_event, context={"cause": cause, "destroyed_card": self.card_for_unit(unit), "destroyed_unit": unit.id})
        # 反制触发：友方单位被消灭时（rescue_mission）
        self.trigger_counterorders("death", unit.owner, death_event, source_name=unit.name, context={"cause": cause, "destroyed_card": self.card_for_unit(unit), "destroyed_unit": unit})
        # 亡计（已在 remove_unit 中统一触发，避免重复结算）
        self.check_victory()

    def line_units(self, owner: str, line: str) -> list[Unit]:
        return sorted([u for u in self.units if u.owner == owner and u.line == line], key=lambda u: u.slot)

    def _refresh_front_controller(self) -> None:
        """根据前线现有单位刷新占领方；前线空了则清空（未被占领）。"""
        owners = {u.owner for u in self.units if u.line == FRONT}
        if len(owners) > 1:
            # 不应出现混方，防御性处理：保留原占领方
            return
        self.front_controller = owners.pop() if owners else None

    def capacity_for_line(self, line: str) -> int | None:
        if self.line_capacity is None:
            return None
        if line in (FRIENDLY_SUPPORT, ENEMY_SUPPORT, "own_support", "enemy_support", "support"):
            return min(4, self.line_capacity)
        return self.line_capacity

    def line_has_capacity(self, owner: str, line: str, exclude_id: str | None = None) -> bool:
        cap = self.capacity_for_line(line)
        if cap is None:
            return True
        units = [u for u in self.line_units(owner, line) if u.id != exclude_id]
        return len(units) < cap

    def enemy_units(self, player_id: str) -> list[Unit]:
        # 隐蔽单位不参与任何结算（含群体效果结算），统一在这里过滤
        return [u for u in self.units if u.owner != player_id and not self._is_concealed(u)]

    def own_units(self, player_id: str) -> list[Unit]:
        # 隐蔽单位不参与任何结算（含单位数结算），统一在这里过滤
        return [u for u in self.units if u.owner == player_id and not self._is_concealed(u)]

    def concealed_units(self, player_id: str | None = None) -> list[Unit]:
        """隐蔽中的单位（保密计划c0 抽隐蔽单位 / c1 揭示隐蔽单位用）。"""
        if player_id is None:
            return [u for u in self.units if self._is_concealed(u)]
        return [u for u in self.units if u.owner == player_id and self._is_concealed(u)]

    def _is_concealed(self, u: Unit) -> bool:
        return bool(getattr(u, "concealed", False)) and not getattr(u, "revealed", False)

    def guarded(self, target: Unit) -> bool:
        # 守护：同阵线相邻位置的守护单位给目标施加被守护（跨阵线不算，目标自身有守护则不重复算）
        if target.guard:
            return False
        for g in self.units:
            if g.owner != target.owner or not g.guard or g.id == target.id:
                continue
            if g.line == target.line and abs(int(getattr(g, "slot", 0) or 0) - int(getattr(target, "slot", 0) or 0)) == 1:
                return True
        return False

    def can_attack_line(self, attacker: Unit, target_line: str) -> bool:
        if attacker.type in ("artillery", "fighter", "bomber"):
            return True
        # front 是双方共享阵线，步兵/坦克可以攻击同一前线上的目标
        if target_line == FRONT:
            return True
        # infantry/tank 相邻阵线
        return self.is_adjacent_line(attacker.line, target_line, attacker.owner, self.other_player(attacker.owner))

    def can_attack(self, attacker_id: str, target_kind: str, target_id: str | None = None) -> tuple[bool, str]:
        if self.game_over:
            return False, "game_over"
        try:
            a = self.get_unit(attacker_id)
        except KeyError:
            return False, "attacker_not_found"
        if a.owner != self.current_player:
            return False, "not_current_player"
        if not a.type in UNIT_TYPES:
            return False, "not_unit"
        if a.suppressed or a.inhibited:
            return False, "suppressed_or_inhibited"
        # 无法攻击（bp43_armored_train）
        if a.has("cannot_attack") or a.has("无法攻击"):
            return False, "cannot_attack"
        # 泥泞（mud）：下个敌方回合所有陆军无法攻击（陆军=非空军地面单位）
        lock = self.global_state.get("mud_lock_until_turn")
        if lock is not None and int(self.turn) <= int(lock) and self.current_player == self.global_state.get("mud_lock_victim"):
            if a.type in ("infantry", "tank", "artillery"):
                return False, "mud_ground_lockout"
        if a.attacks_this_turn >= a.max_attacks_per_turn():
            return False, "attack_limit"
        # 部署后当回合不能行动，除非闪击
        if a.deployed_turn == self.turn and not a.blitz:
            return False, "no_action_first_turn"
        # 仅坦克可一回合移动并攻击；其他不能 move+attack
        if a.moved and a.type != "tank" and not a.blitz:
            return False, "moved_cannot_attack"
        # 友方单位不可相互攻击
        if target_kind == "unit":
            t = self.get_unit(target_id or "")
            if t.owner == a.owner:
                return False, "cannot_attack_friendly"
            if not t.can_be_attacked:
                return False, "target_cannot_be_attacked"
            if not self.can_attack_line(a, t.line):
                return False, "attack_range"
            # 守护：步兵/坦克/战斗机只能攻击被守护目标；炮兵/轰炸机无视
            if a.type in ("infantry", "tank", "fighter") and self.guarded(t):
                # `guarded` returns True if protected. 我们反向检查 protected target list
                pass
            if a.type in ("infantry", "tank", "fighter") and self.is_guarded_target(t):
                return False, "guard"
            # 轰炸机优先战斗机
            if a.type == "bomber" and not self.bomber_target_ok(a, t):
                return False, "bomber_must_target_fighter_on_line"
        elif target_kind == "hq":
            owner = target_id or self.other_player(a.owner)
            if owner == a.owner:
                return False, "cannot_attack_friendly_hq"
            if a.has("cannot_attack_hq") or "cannot_attack_hq" in [str(x).lower() for x in a.abilities]:
                return False, "cannot_attack_hq"
            target_line = ENEMY_SUPPORT if owner != a.owner else FRIENDLY_SUPPORT
            if not self.can_attack_line(a, ENEMY_SUPPORT):
                return False, "attack_range"
            if a.type in ("infantry", "tank", "fighter") and self.is_hq_guarded(owner):
                return False, "guard"
        else:
            return False, "unknown_target"
        return True, ""

    def is_guarded_target(self, target: Unit) -> bool:
        # 守护：同阵线相邻位置的守护单位给目标施加被守护（跨阵线不算）
        if target.guard:
            return False
        for g in self.units:
            if g.owner != target.owner or not g.guard or g.id == target.id:
                continue
            if g.line == target.line and abs(int(getattr(g, "slot", 0) or 0) - int(getattr(target, "slot", 0) or 0)) == 1:
                return True
        return False

    def is_hq_guarded(self, hq_owner: str) -> bool:
        # HQ 位于支援阵线编号序列中；守护单位与 HQ 同阵线（支援线）相邻槽位才算保护 HQ
        hq_slot = int(getattr(self.players.get(hq_owner), "hq_slot", 0) or 0)
        for g in self.units:
            if g.owner == hq_owner and g.guard and g.line == FRIENDLY_SUPPORT:
                if abs(int(getattr(g, "slot", 0) or 0) - hq_slot) == 1:
                    return True
        return False

    def bomber_target_ok(self, attacker: Unit, target: Unit) -> bool:
        # 轰炸机：对于轰炸机攻击的目标，若目标阵线有战斗机，则必须优先攻击战斗机
        target_owner = target.owner
        line = target.line
        fighters = [u for u in self.units if u.owner == target_owner and u.line == line and u.type == "fighter" and u.can_be_attacked]
        if not fighters:
            return True
        return target.type == "fighter"

    # ---------- attack ----------

    def target_matches_vs(self, vs: str, target: Unit) -> bool:
        """True when `target` matches an explicit "attack_bonus_vs" selector.

        `vs` may be a card type ("tank"/"infantry"/...) or an ability ("blitz"/"闪击").
        """
        vs = str(vs or "").lower()
        if not vs or target is None or not isinstance(target, Unit):
            return False
        if vs in ("infantry", "tank", "artillery", "fighter", "bomber"):
            return str(target.type).lower() == vs
        if vs in ("ground", "陆军", "陆军单位"):
            return str(target.type).lower() in ("infantry", "tank", "artillery")
        if vs in ("air", "空军", "空军单位"):
            return str(target.type).lower() in ("fighter", "bomber")
        if vs in ("unit", "单位", "any"):
            return True
        if vs in ("hq", "总部"):
            return False
        if vs in ("blitz", "闪击"):
            return bool(target.blitz)
        if vs in ("veteran", "老兵"):
            return bool(target.has("veteran"))
        if vs in ("charge", "shock", "冲击"):
            return bool(target.charge)
        if vs in ("smoke", "smokescreen", "烟幕"):
            return bool(target.smoke)
        if vs in ("ambush", "伏击"):
            return bool(target.ambush)
        return False

    def attack_unit(self, attacker_id: str, target_id: str) -> dict[str, Any]:
        ok, reason = self.can_attack(attacker_id, "unit", target_id)
        if not ok:
            raise ValueError(f"cannot_attack: {reason}")
        a = self.get_unit(attacker_id)
        t = self.get_unit(target_id)
        # 支援阵线陆军免疫：f1m2_pete「在支援阵线时，无法被陆军攻击」
        if t.line == FRIENDLY_SUPPORT and t.owner != a.owner and a.type == "infantry" and (t.has("support_immune_infantry") or t.has("支援阵线陆军免疫")):
            raise ValueError("support_ground_immune")
        self.pay_operation(a.owner, self.effective_operation_cost(a))
        event = Event(kind="attack", phase=ORDER_ACTIVE, source_owner=a.owner, source_id=a.id, source_name=a.name, targets=[t.id], data={"target_owner": t.owner})
        self.trigger_counterorders("attack", a.owner, event)
        trigger_result = self.emit_trigger("attack", source=a, source_owner=a.owner, target=t, event=event, context={"target_owner": t.owner})
        attacked_result = self.emit_trigger("attacked", source=t, source_owner=t.owner, target=a, event=event, context={"target_owner": t.owner, "attacker": a})
        trigger_result = list(trigger_result) + list(attacked_result)
        applied: list[dict[str, Any]] = []
        temporary_adjust = sum(int(x.get("amount", 0)) for x in trigger_result if x.get("op") in (EffectOp.ADD_TEMPORARY_ATTACK.value, "add_temporary_attack"))
        dmg_mult = 1
        for x in trigger_result:
            if x.get("op") in (EffectOp.DOUBLE_DAMAGE_VS_TANK.value, "double_damage_vs_tank"):
                dmg_mult = max(1, int(x.get("multiplier", 2)))
        double_damage_vs_tank = dmg_mult > 1
        bonus_vs = 0
        for x in trigger_result:
            if x.get("op") in (EffectOp.ATTACK_BONUS_VS.value, "attack_bonus_vs") and x.get("matched"):
                bonus_vs += max(0, int(x.get("amount", 0)))
        # 被攻击者「对抗X时受到的对战伤害 -N」：attacked 触发 + vs 匹配 → 减伤
        reduction_vs = 0
        for x in trigger_result:
            if x.get("op") in (EffectOp.DAMAGE_REDUCTION_VS.value, "damage_reduction_vs") and x.get("matched"):
                reduction_vs += max(0, int(x.get("amount", 0)))

        # 隐蔽：攻击或被攻击后揭示；先保存是否 target smoke
        a.concealed = False; a.revealed = True
        t.concealed = False; t.revealed = True

        attacker_destroyed = False
        target_damaged = True

        # 伏击：被攻击时率先造成反击伤害；一回合只能触发一次
        if t.ambush and not t.ambush_used and self.target_can_counter(t, a):
            t.ambush_used = True
            counter_damage = max(0, t.attack)
            final = a.apply_damage(counter_damage)
            applied.append({"op": "ambush_counter", "unit": t.id, "damage": final})
            if a.defense <= 0:
                attacker_destroyed = True
                target_damaged = False
                self.destroy_unit(a, cause="ambush")
            # 若攻击方因此被消灭，被攻击单位不受被攻击的伤害
        if not attacker_destroyed:
            if t.id in [u.id for u in self.units]:
                damage = max(0, a.attack) + bonus_vs
                if double_damage_vs_tank and t.type == "tank":
                    damage *= dmg_mult
                damage = max(0, damage - reduction_vs)
                final = t.apply_damage(damage)
                self.emit_trigger("damage_dealt", source=a, source_owner=a.owner, target=t, event=Event(kind="damage_dealt", source_owner=a.owner, source_id=a.id), context={"amount": final, "target_unit": t, "cause": "attack", "killed": bool(t.defense <= 0)})
                self.emit_trigger("damage_received", source=t, source_owner=t.owner, event=Event(kind="damage_received", source_owner=t.owner, source_id=t.id), context={"amount": final, "attacker": a})
                # 受伤响应：受到本单位伤害的单位获得 -3 攻（b4_203mm_howitzer）
                for eff in self.card_effects.get(a.card_id, []):
                    if eff.trigger == "damage_dealt" and eff.op in ("add_temporary_attack", "add_temporary_buff"):
                        amt = int(eff.params.get("amount", 0))
                        t.attack += amt
                        applied.append({"op": eff.op, "unit": t.id, "attack": t.attack, "from": a.id})
                if temporary_adjust:
                    a.attack -= temporary_adjust
                    temporary_adjust = 0
                applied.append({"op": "attack_damage", "unit": t.id, "damage": final})
                if t.id in [u.id for u in self.units]:
                    t.attacked = True
                # 空军与本单位交战后将其压制（type_88_aa_gun：八八式高射炮）
                if a.type in ("fighter", "bomber") and t.card_id == "type_88_aa_gun" and t.id in [u.id for u in self.units] and not t.suppressed:
                    if not (a.has("无法被抑制") or a.has("无法撤退或被抑制")):
                        a.suppressed = True
                    applied.append({"op": "suppress_after_air_combat", "target": a.id, "by": t.id})
                # 反击
                if self.target_can_counter(t, a):
                    counter_damage = max(0, t.attack)
                    final_counter = a.apply_damage(counter_damage)
                    applied.append({"op": "counter_damage", "unit": a.id, "damage": final_counter})
                if t.defense <= 0:
                    overflow = max(0, damage - max(0, t.max_defense))
                    self.destroy_unit(t, cause="attack")
                    # 溢出伤害转移敌方总部（756th_regiment：攻击并消灭后溢出伤害转移到敌方总部）
                    if overflow > 0 and any(u.card_id == "756th_regiment" and u.id == a.id for u in self.units):
                        ep = self.players[t.owner]
                        ep.hq_defense = max(0, ep.hq_defense - overflow)
                        if overflow > 0:
                            ep.hq_damaged_this_turn = True
                        applied.append({"op": "overflow_to_hq", "target": t.owner, "damage": overflow, "by": a.id})
                if a.defense <= 0 and a.id in [u.id for u in self.units]:
                    self.destroy_unit(a, cause="counter")
            if temporary_adjust:
                a.attack -= temporary_adjust
                temporary_adjust = 0
            # 攻击后移除烟幕；冲击攻击#不算反制#后移除冲击
            if a.id in [u.id for u in self.units]:
                if a.smoke:
                    a.abilities = [x for x in a.abilities if x not in ("烟幕", "smoke", "smokescreen")]
                if a.charge:
                    a.abilities = [x for x in a.abilities if x not in ("冲击", "charge", "shock")]
            if a.id in [u.id for u in self.units]:
                a.attacks_this_turn += 1
                a.attacked = True
            # 收缴：攻击并消灭一个敌方单位后，将被收缴复制加入手牌
            if (t.defense <= 0 or t.id not in [u.id for u in self.units]) and (a.has("收缴") or a.has("salvage")) and a.id in [u.id for u in self.units]:
                copy_card = Card(id=t.card_id, name=t.name, type=t.type, nation=a.nation, rarity=None, cost=min(3, 3), attack=1, defense=1, abilities=list(t.abilities), effects=list(t.effects), salvaged=True, token=True)
                self.add_to_hand(a.owner, copy_card)
                applied.append({"op": "salvage", "card": t.card_id})
        # 交战并存活（28th_infantry_regiment 等 4 张）：攻击者攻击后还活着
        if a.id in [u.id for u in self.units]:
            self.emit_trigger("engage_survive", source=a, source_owner=a.owner, target=t, event=event, context={"target_owner": t.owner, "attacker": a, "target_unit": t})
        # 友方攻击广播（su85：友方苏联坦克攻击时）与友方被攻击广播（in_the_navy、m4_firefly_pl）
        self.emit_trigger("friendly_attack", source=a, source_owner=a.owner, target=t, event=event, context={"target_owner": t.owner})
        self.emit_trigger("friendly_attacked", source=t, source_owner=t.owner, target=a, event=event, context={"target_owner": t.owner, "attacker": a})
        self.check_victory()
        record = SettlementRecord(event=event, applied=applied, unapplied=[])
        self.history.append(record)
        return {"applied": applied, "event": event.kind}

    def combat_unit(self, a_id: str, d_id: str) -> dict[str, Any]:
        """战斗：双方忽略词条直接战斗。不算攻击（不触发 attack/attacked），触发 combat。

        语义规则（用户口述）：
        - 战斗 = 特殊字段，双方忽略词条直接战斗，不算攻击，只能由特殊效果触发
        - 交战 = 攻击 + 反击；战斗不算交战
        """
        a = self.get_unit(a_id)
        d = self.get_unit(d_id)
        event = Event(kind="combat", phase=ORDER_ACTIVE, source_owner=a.owner, source_id=a.id, source_name=a.name, targets=[d.id], data={"target_owner": d.owner})
        applied: list[dict[str, Any]] = []
        # 双方忽略词条直接战斗：按当前攻击力互伤
        dmg_to_d = max(0, a.attack)
        final_d = d.apply_damage(dmg_to_d)
        applied.append({"op": "combat_damage", "unit": d.id, "damage": final_d})
        self.emit_trigger("damage_received", source=d, source_owner=d.owner, event=Event(kind="damage_received", source_owner=d.owner, source_id=d.id), context={"amount": final_d, "attacker": a})
        if d.id in [u.id for u in self.units]:
            dmg_to_a = max(0, d.attack)
            final_a = a.apply_damage(dmg_to_a)
            applied.append({"op": "combat_counter", "unit": a.id, "damage": final_a})
        if d.defense <= 0:
            self.destroy_unit(d, cause="combat")
        if a.defense <= 0 and a.id in [u.id for u in self.units]:
            self.destroy_unit(a, cause="combat")
        self.check_victory()
        record = SettlementRecord(event=event, applied=applied, unapplied=[])
        self.history.append(record)
        return {"applied": applied, "event": event.kind}

    def target_can_counter(self, defender: Unit, attacker: Unit) -> bool:
        if not defender.deals_counter or not attacker.takes_counter:
            return False
        # 冲击：攻击时不受反击伤害
        if attacker.charge:
            return False
        # 轰炸机不造成反击
        if defender.type == "bomber":
            return False
        return True

    def attack_hq(self, attacker_id: str, hq_owner: str | None = None) -> dict[str, Any]:
        ok, reason = self.can_attack(attacker_id, "hq", hq_owner)
        if not ok:
            raise ValueError(f"cannot_attack_hq: {reason}")
        a = self.get_unit(attacker_id)
        owner = hq_owner or self.other_player(a.owner)
        p = self.players[owner]
        self.pay_operation(a.owner, self.effective_operation_cost(a))
        event = Event(kind="attack_hq", source_owner=a.owner, source_id=a.id, source_name=a.name, targets=[owner])
        self.trigger_counterorders("attack_hq", a.owner, event)
        a.concealed = False; a.revealed = True
        damage = max(0, a.attack)
        cap = getattr(p, "hq_damage_cap_this_turn", None)
        p.hq_defense = max(0, p.hq_defense - (min(damage, cap) if cap else damage))
        if damage > 0:
            p.hq_damaged_this_turn = True
        a.attacks_this_turn += 1
        a.attacked = True
        if a.smoke:
            a.abilities = [x for x in a.abilities if x not in ("烟幕", "smoke", "smokescreen")]
        if a.charge:
            a.abilities = [x for x in a.abilities if x not in ("冲击", "charge", "shock")]
        # 攻击总部的单位效果广播（a34_comet：本单位对敌方总部造成伤害时抽 1 张牌）
        self.emit_trigger("attack_hq", source=a, source_owner=a.owner, target=None,
                          event=Event(kind="attack_hq", source_owner=a.owner, source_id=a.id),
                          context={"amount": damage, "target_is_hq": True, "hq_owner": owner})
        self.check_victory()
        return {"damage": damage, "hq_defense": p.hq_defense}

    def move_unit(self, unit_id: str, line: str, slot: int | None = None, position: str | None = None) -> None:
        """移动单位到目标阵线。

        slot 与 position 二选一：
          - slot: 直接指定槽位（旧行为）
          - position: 目标线的"位置参数"，与部署一致 —— 空/右=末尾，左=最前，
            "X-Y"/"XY"=插在编号 X 与 Y 之间。单位从后线移到前线时，
            前线编号仅由已在线上的单位决定（不含 HQ，HQ 不参与前线序列）。
        """
        u = self.get_unit(unit_id)
        if u.owner != self.current_player:
            raise ValueError("not_current_player")
        if u.suppressed or u.inhibited:
            raise ValueError("suppressed_or_inhibited")
        if u.deployed_turn == self.turn and not u.blitz:
            raise ValueError("no_action_first_turn")
        if u.moved:
            raise ValueError("already_moved")
        if u.attacked and u.type != "tank" and not u.blitz:
            raise ValueError("attacked_cannot_move")
        if line not in LINES:
            raise ValueError("unknown_line")
        # 阵线移动规则（严格单向，同线不可互换位置）：
        #   己方后线 -> 前线        ✅ 唯一允许的主动移动
        #   前线 -> 己方后线         ❌ 不能主动撤退（撤退只能由卡牌效果造成）
        #   任何 <-> 敌方后线        ❌ 单位不能进入敌方后线
        #   同线内互换位置          ❌ 单位不可互换位置
        if u.line == FRONT and line == FRIENDLY_SUPPORT:
            raise ValueError("cannot_retreat")
        if line == ENEMY_SUPPORT or u.line == ENEMY_SUPPORT:
            raise ValueError("cannot_enter_enemy_support")
        if line == u.line:
            raise ValueError("cannot_swap_same_line")
        if u.line != FRIENDLY_SUPPORT or line != FRONT:
            raise ValueError("invalid_move")
        # 前线同一时间只能被一方占领：己方上前线前，若前线被敌方占领（哪怕只有1个），
        # 友方单位无法移动/部署到前线；己方已占领时，敌方也不能上。
        if line == FRONT:
            controller = self.front_controller
            if controller is not None and controller != u.owner:
                raise ValueError("front_controlled_by_enemy")
            front_cap = self.capacity_for_line(FRONT)
            if front_cap is not None:
                front_total = [x for x in self.units if x.line == FRONT and x.id != u.id]
                if len(front_total) >= front_cap:
                    raise ValueError("line_full")
        else:
            if line != u.line and not self.line_has_capacity(u.owner, line, exclude_id=u.id):
                raise ValueError("line_full")
        # position 优先：按目标线当前编号序列解析插入位置；slot 作为旧行为兼容。
        target_slot = None
        if position:
            target_slot = self._line_position_slot(
                u.owner, line, position, exclude_id=u.id,
                with_hq=(line == FRIENDLY_SUPPORT),
            )
        self.pay_operation(u.owner, self.effective_operation_cost(u))
        event = Event(kind="move", source_owner=u.owner, source_id=u.id, source_name=u.name, targets=[u.id])
        ctx = {"line": line, "destination_line": line, "slot": slot}
        self.trigger_counterorders("move", u.owner, event, source_name=u.name, context=ctx)
        self.emit_trigger("move", source=u, source_owner=u.owner, target=u, event=event, context=ctx)
        # 进军到前线（7th_regiment、sykes_regulars）
        if line == FRONT:
            self.emit_trigger("move_to_front", source=u, source_owner=u.owner, target=u, event=event, context=ctx)
        # 友方进军广播：场上其他友方单位作为来源（109th_combat_engineers：其他友方单位进军时，进军单位 +1 攻）
        for other in [x for x in self.units if x.owner == u.owner and x.id != u.id]:
            self.emit_trigger("friendly_move", source=other, source_owner=u.owner, target=u, event=event, context=dict(ctx, moved=u.id))
        # 预报（鸭式：友方回合中进军时）：标记待预报状态，由插件发起交互
        if self._unit_has_forecast(u) and self.current_player == u.owner:
            # 超时默认选第一张；timeout=None=永不超时（每人每回合 1.5min 的规则暂不启用）
            self.pending_forecast = {"player": u.owner, "unit": u.id, "stage": "direction", "direction": "", "timeout": None}
        # 烟幕限制：守护或位于前线时不能有烟幕。移动后校验。
        u.line = line
        self._refresh_front_controller()
        if target_slot is not None:
            u.slot = target_slot
        elif slot is not None:
            u.slot = int(slot)
        if u.smoke and (u.guard or u.line == FRONT):
            u.abilities = [x for x in u.abilities if x not in ("烟幕", "smoke", "smokescreen")]
        u.moved = True

    # ---------- deploy ----------

    def _line_position_slot(self, player_id: str, line: str, position: str | None,
                           exclude_id: str = "", with_hq: bool = False) -> int:
        """把 position（左/右/XY）解析为单元点在该线序列中的索引，并重排该线编号。

        position 支持:
          - 空 / None / "右" / "right": 放到该线序列最右
          - "左" / "left": 放到最左（已有元素索引顺延）
          - "X-Y" 或 "XY"（两个数字）: 插入到编号 X 的位置前（编号 X 即索引 X-1）
        with_hq=True 时把 HQ 视作序列固定元素（仅后线使用）；返回新单位的 slot（索引）。
        移动时传 exclude_id 排除自己，避免把自己算进原线元素。
        """
        text = str(position or "").strip().lower()
        same_line = sorted(
            (u for u in self.units if u.owner == player_id and u.line == line and u.id != exclude_id),
            key=lambda u: (getattr(u, "slot", 0) or 0, getattr(u, "id", "")),
        )
        hq_idx = int(getattr(self.players[player_id], "hq_slot", 0) or 0) if with_hq else -1
        n = len(same_line)
        total = n + (1 if with_hq else 0)

        def _renumber(insert_idx: int) -> int:
            elements: list[str] = ([("HQ", hq_idx)] if with_hq else []) + \
                                  [(u.id, int(getattr(u, "slot", 0) or 0)) for u in same_line]
            elements.sort(key=lambda e: (e[1], e[0]))
            insert_idx = max(0, min(insert_idx, len(elements)))
            elements.insert(insert_idx, ("NEW", -1))
            for idx, (eid, _s) in enumerate(elements):
                if eid == "HQ":
                    self.players[player_id].hq_slot = idx
                elif eid == "NEW":
                    new_slot = idx
                else:
                    u = next(x for x in self.units if x.id == eid)
                    u.slot = idx
            return new_slot

        if text in {"左", "left", "l"}:
            return _renumber(0)
        if text in {"右", "right", "r"} or not text:
            return _renumber(total)
        pair = None
        m = __import__("re").match(r"^(\d+)[-\s](\d+)$", text)
        if m:
            pair = (int(m.group(1)), int(m.group(2)))
        elif text.isdigit() and len(text) >= 2:
            pair = (int(text[0]), int(text[1]))
        if pair:
            left_i, _right_i = min(*pair), max(*pair)
            return _renumber(max(0, min(left_i, total)))
        return _renumber(total)

    def _resolve_deploy_slot(self, player_id: str, line: str, position: str | None, slot: int = 0) -> int:
        """根据部署位置参数决定新单位在后线编号序列中的位置，并重排 HQ 与单位编号。

        后线编号序列 = HQ + 该线单位，均以后线 slot（序列索引，0 起）表示位置。
        初始仅有 HQ（hq_slot=0，编号1）。单位部署到 position（左/右/XY）时插入序列，
        HQ 与所有单位按新序列重新编号（slot=序列索引，编号=slot+1）。

        position 支持:
          - 空 / None / "右" / "right": 部署到序列最右侧
          - "左" / "left": 部署到序列最左侧（HQ 编号顺延）
          - "X-Y" 或 "XY"（两个数字）: 部署在编号 X 与 Y 之间的位置（X/Y 为当前编号）
        返回新单位的 slot 值（即其在序列中的索引）。
        """
        p = self.players[player_id]
        # 该线已部署的单位（按 slot=序列索引排序）
        same_line = sorted(
            (u for u in self.units if u.owner == player_id and u.line == line),
            key=lambda u: (getattr(u, "slot", 0) or 0, getattr(u, "id", "")),
        )
        n = len(same_line)
        # HQ 当前在序列中的索引
        hq_idx = int(getattr(p, "hq_slot", 0) or 0)
        # 序列总长 = 1(HQ) + n
        total = 1 + n
        text = str(position or "").strip().lower()

        def _renumber(insert_idx: int) -> int:
            """把新单位插入到序列索引 insert_idx，重排 HQ 与单位编号。返回新单位 slot。"""
            # 收集序列元素：[("HQ",), ("unit", u)...]，按当前 slot 排序
            elements: list[str] = ["HQ"] + [u.id for u in same_line]
            # 当前各元素 slot：HQ 是 hq_idx，单位是各自 slot
            # 排序 key：HQ 为 hq_idx，单位为 u.slot
            def el_key(e):
                if e == "HQ":
                    return hq_idx
                u = next(x for x in self.units if x.id == e)
                return getattr(u, "slot", 0) or 0
            elements.sort(key=lambda e: (el_key(e), e))
            # 插入新单位
            insert_idx = max(0, min(insert_idx, total))
            elements.insert(insert_idx, "NEW")
            # 重排：HQ 和单位按新序列分配 slot=索引，编号=索引+1
            for idx, e in enumerate(elements):
                if e == "HQ":
                    p.hq_slot = idx
                elif e == "NEW":
                    new_slot = idx
                else:
                    u = next(x for x in self.units if x.id == e)
                    u.slot = idx
            return new_slot

        # 解析 "左/left" -> 插到序列最左（索引0）
        if text in {"左", "left", "l"}:
            return _renumber(0)

        # 解析 "右/right" -> 插到序列最右（索引 total）
        if text in {"右", "right", "r"} or not text:
            return _renumber(total)

        # 解析数字对 "X-Y" 或 "XY" -> 插在编号 X、Y 之间
        pair = None
        m = __import__("re").match(r"^(\d+)[-\s](\d+)$", text)
        if m:
            pair = (int(m.group(1)), int(m.group(2)))
        elif text.isdigit() and len(text) >= 2:
            pair = (int(text[0]), int(text[1]))
        if pair:
            left_i, right_i = pair
            left_i, right_i = min(left_i, right_i), max(left_i, right_i)
            # 插入在编号 left_i 与 right_i 之间（即索引 right_i-1 与 right_i 之间 -> 插入索引 right_i-1? 用 right_i-1 前）
            # 编号 = 索引+1，故编号 X 对应索引 X-1。插在 X、Y 之间即索引 X-1 与 Y-1 之间。
            insert_idx = max(0, min(left_i, total))
            return _renumber(insert_idx)

        # 其它情况：按传入 slot（序列索引）插入
        s = int(slot) if slot else total
        return _renumber(s)

    def play_card(self, player_id: str, hand_index: int, line: str = FRIENDLY_SUPPORT, slot: int = 0, target: Unit | None = None, source_name: str = "", choice: int | None = None, position: str | None = None) -> dict[str, Any]:
        p = self.players[player_id]
        if player_id != self.current_player:
            raise ValueError("not_current_player")
        if self.game_over:
            raise ValueError("game_over")
        card = p.hand[hand_index]
        # 先检查阵线容量，失败时不吞牌、不扣 K。
        if line not in LINES:
            raise ValueError("unknown_line")
        if card.is_unit:
            # 前线同一时间只能被一方占领：敌方占线时不能部署到前线
            if line == FRONT:
                controller = self.front_controller
                if controller is not None and controller != player_id:
                    raise ValueError("front_controlled_by_enemy")
                front_cap = self.capacity_for_line(FRONT)
                if front_cap is not None:
                    front_total = [x for x in self.units if x.line == FRONT]
                    if len(front_total) >= front_cap:
                        raise ValueError("line_full")
            elif not self.line_has_capacity(player_id, line):
                raise ValueError("line_full")
        # 隐蔽单位无法被指令/反制影响；这里部署不受影响。concealed target checks 在 order effect apply。
        is_first_order = (not card.is_unit) and (not p.first_order_used)
        order_cost = self.order_operation_cost(player_id, card, first_order=is_first_order)
        if p.k < order_cost:
            raise ValueError(f"not_enough_K {p.k}<{order_cost}")
        # 抉择卡挂起检查要在扣费前：没传 choice 就先问 1/2，卡不动、费不扣
        if choice is None:
            choice_opts = self._choice_options_for(card)
            if choice_opts is not None:
                self.pending_choice = {"player": player_id, "card_id": card.id, "card_name": card.name, "choices": choice_opts}
                return {"applied": [{"op": "choice_pending", "card": card.id, "choices": choice_opts}], "choice_pending": True}
        # 部署限制（13e_dragons：本回合部署过单位则无法被部署）；扣费前检查，卡不会丢失
        if card.is_unit:
            for eff in self.card_effects.get(card.id, []):
                if eff.trigger == "deploy_restriction" and self.condition_matches(eff.condition, None, player_id, None, None, {"card": card}):
                    raise ValueError("deploy_restricted_this_turn")
        p.k -= order_cost
        _hand_size_before = len(p.hand)
        card = p.hand.pop(hand_index)
        event = Event(kind="use", phase=ORDER_DEPLOY if card.is_unit else ORDER_ORDER, source_owner=player_id, source_id=card.id, source_name=card.name, targets=[target.id] if target else [], data={"card": card})
        applied: list[dict[str, Any]] = []
        unit: Unit | None = None
        countered = self.trigger_counterorders("use", player_id, event, source_name=card.name)
        order_cancelled = any(self.card_has_cancel_order(c.card) for c in countered)
        # 事件绑定被指令指向的目标（heinkel_he_219「部署：与 1 个敌方单位战斗」需要 target）
        if target is not None and not isinstance(target, str):
            event.targets = [target.id]
        elif isinstance(target, str):
            event.targets = [target]

        if card.type == "counterorder":
            # 反制指令：激活不是使用；若通过 play_card 调用，改走 activate_counterorder 语义但已扣费避免重复。
            state = CounterorderState(owner=player_id, card=card, activated=True, activation_order=self.activation_seq, source_name=source_name or card.name)
            self.activation_seq += 1
            p.activated_counterorders.append(state)
            applied.append({"op": "activate_counterorder", "card": card.id})
            if is_first_order:
                p.first_order_used = True
                self.emit_trigger("first_order", source=None, source_owner=player_id, event=event, card_id=card.id, context={"card": card, "first_order": is_first_order})
            # 反制指令未触发不移除；不加入 discard
            return {"applied": applied, "counterorder": True}

        if card.is_unit:
            # 衍生牌可对局获得；卡组构筑限制不在 play 时阻止
            uid = f"u{self.next_unit_seq}"
            self.next_unit_seq += 1
            # 单位只能部署到后线（友方支援线）：强制 line，忽略传入的前/中/敌线。
            line = FRIENDLY_SUPPORT
            # 部署位置：支持 position 参数（左/右/XY），据此决定该单位在该线的槽位，
            # 并重排同线已有单位的 slot 顺序（渲染按 slot 从左到右排布）。
            slot = self._resolve_deploy_slot(player_id, line, position, slot)
            unit = Unit.from_card(card, player_id, uid, line, slot, self.turn)
            # 手牌中被标记的牌：部署时获得标记加成（407 zhukov / 835 promotion）
            marks = p.card_marks.pop(card.id, []) if hasattr(p, "card_marks") else []
            for m in marks:
                ma = max(0, int(m.get("attack", 0))); md = max(0, int(m.get("defense", 0)))
                unit.attack += ma; unit.defense += md
                unit.max_attack += ma; unit.max_defense += md
                for ab in (m.get("abilities") or []):
                    if ab not in unit.abilities:
                        unit.abilities = list(unit.abilities) + [ab]
            if marks:
                applied.append({"op": "card_mark_applied", "unit": uid, "card": card.id, "marks": marks})
            # 烟幕限制：守护或前线不能有烟幕
            if unit.smoke and (unit.guard or unit.line == FRONT):
                unit.abilities = [x for x in unit.abilities if x not in ("烟幕", "smoke", "smokescreen")]
            # 条件闪击（M2A4：攻≥3 时具有闪击，持续检测）：部署时写入 extra
            cond_blitz = CARD_COND_BLITZ.get(card.id)
            if cond_blitz:
                unit.extra["cond_blitz"] = dict(cond_blitz)
            self.units.append(unit)
            p.deployed_this_turn = int(getattr(p, "deployed_this_turn", 0) or 0) + 1
            applied.append({"op": "deploy", "unit": uid, "card": card.id})
            # 协力：那一回合开始场上没有友方相同国家单位
            if unit.has("协力") or unit.has("aid") or unit.has("bond"):
                self.trigger_aid(player_id, unit.nation)
            # 动员：若场上没有友方其他单位，触发卡面额外效果
            if unit.has("动员") or unit.has("mobilize"):
                others = [u for u in self.units if u.owner == player_id and u.id != unit.id]
                if not others:
                    for eff in unit.effects:
                        if eff.trigger in ("mobilize", "on_mobilize", "动员"):
                            self.apply_effect(eff, source=unit, source_owner=player_id, target=unit)
            # 山地：部署或加入前，场上每有一个友方山地，加1加1
            if unit.has("山地") or unit.has("mountain") or unit.has("alpine"):
                count = len([u for u in self.units if u.owner == player_id and u.id != unit.id and (u.has("山地") or u.has("mountain") or u.has("alpine"))])
                for _ in range(count):
                    unit.attack += 1
                    unit.defense += 1
                    unit.max_attack += 1
                    unit.max_defense += 1
            # 部署特殊效果统一走 emit_trigger("deploy")（此前这里直接 apply 一遍导致双重复结算）
            applied.extend(self.emit_trigger("deploy", source=unit, source_owner=player_id, target=target if (target is not None and not isinstance(target, str)) else None, event=event, card_id=unit.card_id, context={"line": line, "slot": slot, "choice": choice, "deployed": unit.id}))
            # friendly_deploy 广播：其他友方单位响应"有单位部署了"（13_gebirgsjger 等）。
            # source=新部署的单位；响应者（场上的其他单位）以 (eff, responder) 绑定，
            # 让 target="source" 的效果拿到响应者自身而不是新部署者。
            _hand_size_after = len(self.players[player_id].hand)
            _from_left = (hand_index == 0)
            _from_right = (hand_index == _hand_size_after)  # 弹出后 hand_index==len(hand) 即原最右
            # 反制触发：敌方部署单位时（radar_alert 等）
            applied.extend(self.trigger_counterorders("deploy", player_id, event, source_name=card.name, context={"line": line, "slot": slot, "deployed": unit.id, "deployed_card": card, "deployed_cost": int(getattr(card, "cost", 0) or 0)}))
            # 友方部署广播：场上其他友方单位作为光环来源（source=光环单位, target=新部署单位）
            # 例：P-40B 战斧「友方步兵部署或加入时，使其获得 +1+1」
            _fd_ctx = {"deployed": unit.id, "deployed_card": card, "deployed_unit": unit, "line": line, "slot": slot,
                       "deployed_from_left": _from_left, "deployed_from_right": _from_right}
            for other in [x for x in self.units if x.owner == player_id and x.id != unit.id]:
                self.emit_trigger("friendly_deploy", source=other, source_owner=player_id, target=unit, event=event, context=_fd_ctx)
            # 部署者自己也响应友方部署（119 掷弹兵：自己部署时场上已有 35，应立即升级）
            self.emit_trigger("friendly_deploy", source=unit, source_owner=player_id, target=unit, event=event, context=_fd_ctx)
            # 敌方部署广播：敌方场上单位作为来源（pak_36：敌方坦克部署时对其造成 1 点伤害）
            enemy_pid = self.other_player(player_id)
            for other in [x for x in self.units if x.owner == enemy_pid]:
                self.emit_trigger("enemy_deploy", source=other, source_owner=enemy_pid, target=unit, event=event, context={"deployed": unit.id, "line": line, "slot": slot, "deployed_player": player_id})
        # 情报X：任何卡牌被使用时，敌方手中X张获得明牌
        intel = self.intel_x(card)
        if intel > 0:
            enemy = self.players[self.other_player(player_id)]
            for c in enemy.hand[:intel]:
                c.raw["明牌"] = True
                c.raw["revealed"] = True
            applied.append({"op": "intel", "x": intel})
        # 预报（抉择卡按所选分支：仅选了预报分支才触发，避免选「抽牌」还弹预报）
        _choice_effs = [e for e in (self.card_effects.get(card.id) or []) if e.condition.get("choice") is not None]
        _forecast_branch = any(
            (e.op == EffectOp.FORECAST.value or e.op == "forecast")
            and e.condition.get("choice") == choice
            for e in _choice_effs
        )
        if _choice_effs and not _forecast_branch:
            pass  # 抉择卡且当前分支不是预报 → 不触发通用预报
        elif card.forecast or "预报" in card.abilities or any(e.op == EffectOp.FORECAST.value or e.trigger == "on_forecast" for e in card.effects):
            applied.append({"op": "forecast_pending", "note": "调用 forecast(player_id,direction) 选择并生成2K/4K/6K同方向天气牌"})
        # 指令/反制触发后移除；单位部署不加入 discard；counterorder 未触发保留
        if not card.is_unit and card.type != "counterorder":
            p.discard.append(card)
            p.cards_used_this_turn.append(card.id)
        self.emit_trigger("on_use", source=None, source_owner=player_id, target=target, event=event, card_id=card.id, context={"card": card})
        # 被敌方指令指向（t3485、1005th_rifles：被敌方指令指向时抽 1 张牌）
        if target is not None and isinstance(target, Unit) and target.owner != player_id:
            self.emit_trigger("targeted_by_enemy_order", source=target, source_owner=target.owner, target=target, event=event, context={"card": card, "used_by": player_id, "player": player_id, "target": target})
        if not card.is_unit and card.type != "counterorder" and is_first_order:
            p.first_order_used = True
            self.emit_trigger("first_order", source=None, source_owner=player_id, target=target, event=event, card_id=card.id, context={"card": card, "first_order": is_first_order})
        if not order_cancelled and not card.is_unit and card.type != "counterorder":
            if card.id == "reserves":
                self.global_state["reserves_played"] = int(self.global_state.get("reserves_played", 0)) + 1
            applied.extend(self.emit_trigger("order", source=None, source_owner=player_id, target=target, event=event, card_id=card.id, context={"card": card, "choice": choice, "choice_out": choice if choice in (0, 1) else None, "hand_index": hand_index, "hand_size": _hand_size_before}))
        self.check_victory()
        _forced = getattr(self, "_force_end_turn", False)
        if _forced:
            self._force_end_turn = False
        return {"applied": applied, "unit": unit.id if unit else None, "force_end_turn": _forced}

    def _choice_options_for(self, card: Card) -> list[str] | None:
        """该卡是否待抉择：注册效果里有 choice 0/1 两个 order/deploy 分支则返回选项文本，否则 None。"""
        effs = self.card_effects.get(card.id) or []
        has0 = any(e.condition.get("choice") == 0 and e.trigger in ("order", "deploy") for e in effs)
        has1 = any(e.condition.get("choice") == 1 and e.trigger in ("order", "deploy") for e in effs)
        if not (has0 and has1):
            return None
        return self._choice_options(card)

    def _choice_options(self, card: Card) -> list[str]:
        """从本地卡表描述解析「抉择：A 或 B」的 A/B 文本；失败给通用文案。"""
        try:
            desc = ""
            raw = card.raw
            if isinstance(raw, dict):
                desc = str(raw.get("description") or "")
                if not desc:
                    inner = raw.get("raw")
                    if isinstance(inner, dict):
                        desc = str(inner.get("description") or "")
                        if not desc and isinstance(inner.get("raw"), dict):
                            desc = str(inner["raw"].get("description") or "")
            if "抉择" in desc and " 或 " in desc:
                body = desc.split("抉择", 1)[1].lstrip("：: ").strip()
                parts = body.split(" 或 ", 1)
                if len(parts) == 2 and parts[0].strip() and parts[1].strip():
                    # 各截断到第一个句号，去掉「。若有...」这类追加说明
                    a = parts[0].strip().split("。")[0].strip()
                    b = parts[1].strip().split("。")[0].strip()
                    return [a or parts[0].strip(), b or parts[1].strip()]
        except Exception:
            pass
        return ["选项 1", "选项 2"]

    def resolve_choice(self, player_id: str, choice: int) -> int:
        """玩家对挂起的抉择卡作出选择，返回该卡的当前手牌索引并清除挂起状态。"""
        pc = self.pending_choice
        if not pc or pc.get("player") != player_id:
            raise ValueError("no_pending_choice")
        # choice=2 仅用于「条件满足时两分支都触发」的卡（如震撼战术），其余卡只接受 0/1
        cid = pc.get("card_id")
        both_ok = any(
            e.op in ("choice_both_if_condition", EffectOp.CHOICE_BOTH_IF_CONDITION.value)
            for e in (self.card_effects.get(cid) or [])
        )
        if int(choice) not in ((0, 1, 2) if both_ok else (0, 1)):
            raise ValueError("choice_out_of_range")
        self.pending_choice = None
        card = next((c for c in self.players[player_id].hand if c.id == pc.get("card_id")), None)
        if card is None:
            raise ValueError("pending_choice_card_gone")
        return self.players[player_id].hand.index(card)

    def intel_x(self, card: Card) -> int:
        for a in card.abilities + [card.name]:
            s = str(a)
            if s.startswith("情报"):
                tail = s[2:].strip()
                if tail.isdigit():
                    return int(tail)
            if s.lower().startswith("intel"):
                tail = s[len("intel"):].strip().lstrip(":= ").strip()
                if tail.isdigit():
                    return int(tail)
        return int(card.raw.get("intel", 0) or 0)

    def activate_counterorder(self, player_id: str, card_id_or_hand_index: str | int, source_name: str = "") -> CounterorderState:
        p = self.players[player_id]
        if player_id != self.current_player:
            raise ValueError("not_current_player")
        if isinstance(card_id_or_hand_index, int):
            card = p.hand[card_id_or_hand_index]
            p.hand.pop(card_id_or_hand_index)
        else:
            card = next((c for c in p.hand if c.id == card_id_or_hand_index), None)
            if card is None:
                raise ValueError("counterorder_not_in_hand")
            p.hand.remove(card)
        if card.type != "counterorder":
            raise ValueError("not_counterorder")
        is_first_order = not p.first_order_used
        order_cost = self.order_operation_cost(player_id, card, first_order=is_first_order)
        if p.k < order_cost:
            raise ValueError("not_enough_K")
        p.k -= order_cost
        if is_first_order:
            p.first_order_used = True
        state = CounterorderState(owner=player_id, card=card, activated=True, activation_order=self.activation_seq, source_name=source_name or card.name)
        self.activation_seq += 1
        p.activated_counterorders.append(state)
        # 立即生效型反制：hq_damage_cap（national_fire_service：本回合 HQ 每次受伤至多 1）
        for eff in card.counter_effects:
            if getattr(eff, "op", "") in ("hq_damage_cap",):
                p.hq_damage_cap_this_turn = int(getattr(eff, "params", {}).get("cap", 1))
        event = Event(kind="counter_activate", source_owner=player_id, source_id=card.id, source_name=card.name)
        if is_first_order:
            self.emit_trigger("first_order", source=None, source_owner=player_id, event=event, card_id=card.id, context={"card": card, "first_order": is_first_order})
        self.emit_trigger("counter", source=None, source_owner=player_id, event=event, card_id=card.id, context={"card": card, "state": state})
        return state

    def card_has_cancel_order(self, card: Card) -> bool:
        effects = list(card.effects) + list(card.counter_effects) + list(self.card_effects.get(card.id, []))
        return any(e.op in (EffectOp.CANCEL_ORDER.value, "cancel_order") for e in effects)

    def _card_matches_draw_filter(self, card: Card, names: list[str], name_contains: list[str], keywords: list[str], types: list[str]) -> bool:
        if names and card.name not in names and card.id not in names:
            return False
        if name_contains and not any(s in card.name.lower() or s in card.id.lower() for s in name_contains):
            return False
        if keywords and not any(kw in card.abilities for kw in keywords):
            return False
        if types and card.type not in types:
            return False
        return True

    def _own_attack_ge_4(self, player_id: str) -> bool:
        """突击战术第二条件：若有攻击力不小于 4 的友方单位，两项都触发。"""
        return any(u.attack >= 4 for u in self.own_units(player_id))

    def _condition_value(self, name: str, source_owner: str) -> bool:
        if name == "own_attack_ge_4":
            return self._own_attack_ge_4(source_owner or self.current_player)
        return False

    def _card_matches_pool_filter(self, card: Card, params: dict[str, Any]) -> bool:
        nation = params.get("nation")
        if nation and str(card.nation).lower() != str(nation).lower():
            return False
        rarity = params.get("rarity")
        if rarity and str(card.rarity or "").lower() != str(rarity).lower():
            return False
        ctype = params.get("card_type") or params.get("type")
        if ctype and str(card.type).lower() != str(ctype).lower():
            return False
        nation2 = params.get("nation2")
        if nation2:
            nations = {str(nation).lower()}
            if nation2:
                nations.add(str(nation2).lower())
            if str(card.nation).lower() not in nations:
                return False
        min_cost = params.get("min_cost")
        if min_cost is not None and int(card.cost or 0) < int(min_cost):
            return False
        max_cost = params.get("max_cost")
        if max_cost is not None and int(card.cost or 0) > int(max_cost):
            return False
        if params.get("is_unit") is True and not card.is_unit:
            return False
        exclude_ids = params.get("exclude_ids") or []
        if isinstance(exclude_ids, str):
            exclude_ids = [exclude_ids]
        if card.id in set(str(x) for x in exclude_ids):
            return False
        name_filter = params.get("name_filter")
        if name_filter and str(name_filter) not in str(card.name):
            return False
        # 老兵卡不可被开发/随机召集（除非显式 include_veterans=True）
        if not params.get("include_veterans") and str(card.id).endswith("_vet"):
            return False
        return True

    def trigger_counterorders(self, trigger: str, source_player: str, event: Event | None = None, source_name: str = "", context: dict[str, Any] | None = None) -> list[CounterorderState]:
        # 反制由友方回合激活，敌方回合满足条件触发。此处只触发 owner != source_player 的 activated counterorders。
        triggered: list[CounterorderState] = []
        ctx = dict(context or {})
        if "destination_line" not in ctx and "line" in ctx:
            ctx["destination_line"] = ctx["line"]
        target_unit: Unit | None = None
        if event is not None and event.targets:
            try:
                target_unit = self.get_unit(event.targets[0])
            except KeyError:
                target_unit = None
        # For attack triggers, counter effects target the attacker (source unit), not the defender.
        if trigger in ("attack",) and event is not None and event.source_id:
            try:
                target_unit = self.get_unit(event.source_id)
            except KeyError:
                pass
        if ctx.get("target_unit_id"):
            try:
                target_unit = self.get_unit(ctx["target_unit_id"])
            except KeyError:
                pass
        all_states: list[CounterorderState] = []
        for pid, p in self.players.items():
            for c in p.activated_counterorders:
                all_states.append(c)
        # 场上单位自带反制（the_steelbacks：每回合一次，对方使用指令时反制）
        # 以伪 CounterorderState 包装场上单位，使其进入下面的候选流程
        if trigger == "use":
            for pid, p in self.players.items():
                if pid == source_player:
                    continue
                for u in list(self.own_units(pid)):
                    unit_effs = [e for e in self.card_effects.get(u.card_id, []) if e.trigger == "counter"]
                    if not unit_effs:
                        continue
                    if not any(e.op in (EffectOp.CANCEL_ORDER.value, "cancel_order") for e in unit_effs):
                        continue
                    pseudo_card = Card(id=u.card_id, name=u.name, type="counterorder", nation=u.nation)
                    pseudo = CounterorderState(owner=pid, card=pseudo_card, activated=True, activation_order=self.activation_seq, source_name=u.name)
                    pseudo.unit_source = u  # 记录来源单位，供 once_per_turn 使用
                    all_states.append(pseudo)
        # death 触发无阵营限制（rescue_mission：友方单位被消灭时触发，友方回合也生效）
        if trigger == "death":
            candidates = [c for c in all_states if c.activated and not c.settled]
        else:
            candidates = [c for c in all_states if c.activated and not c.settled and c.owner != source_player]
        def sort_key(c: CounterorderState) -> tuple[int, int, int]:
            intercept = c.intercept or c.card.id in self.intercept_overrides
            return (0 if intercept else 1, c.card.settlement_priority, c.activation_order)
        candidates.sort(key=sort_key)
        for c in candidates:
            if not self.counter_condition_matches(c.card.counter_condition, trigger, source_player, event, source_name, ctx):
                continue
            c.activated = False
            c.settled = True
            triggered.append(c)
            # trigger视为使用；执行卡面效果
            for eff in c.card.counter_effects:
                self.apply_effect(eff, source=None, source_owner=c.owner, target=target_unit, event=event, context=ctx)
            _pseudo_src = getattr(c, "unit_source", None)
            self.emit_trigger("counter", source=_pseudo_src, source_owner=c.owner, target=target_unit, event=event, card_id=c.card.id, context={"card": c.card, "state": c, "trigger": trigger, "source_player": source_player, **ctx})
            # 反制触发广播（blohm_voss_bv_138：友方反制触发时；mig_3：触发敌方反制时）
            self.emit_trigger("counter_triggered", source=_pseudo_src, source_owner=c.owner, target=target_unit, event=event, card_id=c.card.id, context={"card": c.card, "state": c, "trigger": trigger, "source_player": source_player, **ctx})
            for pid2 in self.players:
                if pid2 != c.owner:
                    self.emit_trigger("enemy_counter", source=_pseudo_src, source_owner=pid2, target=target_unit, event=event, card_id=c.card.id, context={"card": c.card, "counter_owner": c.owner, "trigger": trigger, "source_player": source_player, **ctx})
            # 结算优先级：误伤默认先于西苏精神
            self.history.append(SettlementRecord(event=Event(kind=f"counterorder:{trigger}", phase=ORDER_COUNTER, source_owner=c.owner, source_id=c.card.id, source_name=c.card.name), applied=[{"op": "counter_trigger", "card": c.card.id}], unapplied=[]))
        return triggered

    def counter_condition_matches(self, cond: dict[str, Any], trigger: str, source_player: str, event: Event | None, source_name: str, context: dict[str, Any] | None = None) -> bool:
        if not cond:
            return True
        ctx = context or {}
        wanted = cond.get("trigger", cond.get("event", trigger))
        if isinstance(wanted, list):
            if trigger not in wanted:
                return False
        elif str(wanted) != trigger:
            return False
        name = cond.get("name", cond.get("card_name"))
        if name and source_name != name and (event is None or event.source_name != name):
            return False
        for key, expected in cond.items():
            if key in ("trigger", "event", "name", "card_name"):
                continue
            actual = ctx.get(key)
            if key == "destination_line":
                actual = ctx.get("destination_line", ctx.get("line"))
            if actual != expected:
                return False
        return True

    # ---------- weather / forecast ----------

    def can_use_weather(self, player_id: str, card: Card) -> bool:
        if card.type != "weather":
            return True
        p = self.players[player_id]
        if card.weather_special or card.name in SPECIAL_WEATHER_NAMES:
            return True
        # 本地规则：普通天气每回合只能使用一张。冲突见 WEATHER_RULE_CONFLICT。
        return p.normal_weather_used < 1

    def play_weather(self, player_id: str, hand_index: int, line: str = FRIENDLY_SUPPORT, slot: int = 0) -> dict[str, Any]:
        p = self.players[player_id]
        card = p.hand[hand_index]
        if card.type != "weather":
            raise ValueError("not_weather")
        if not self.can_use_weather(player_id, card):
            raise ValueError("normal_weather_once_per_turn")
        result = self.play_card(player_id, hand_index, line=line, slot=slot)
        if not (card.weather_special or card.name in SPECIAL_WEATHER_NAMES):
            p.normal_weather_used += 1
        return result

    def make_forecast_options(self, direction: str, seed: int | None = None) -> list[Card]:
        if direction in WEATHER_DIRECTION_CN:
            direction = WEATHER_DIRECTIONS[list(WEATHER_DIRECTION_CN.values()).index(WEATHER_DIRECTION_CN[direction])] if False else direction
        if direction not in WEATHER_DIRECTIONS:
            raise ValueError(f"unknown_weather_direction {direction}")
        # 本地规则明确：2K/4K/6K 各一张。具体效果卡面，不伪造。
        return [
            Card(id=f"weather_{direction}_{cost}K_{i}", name=f"{WEATHER_DIRECTION_CN[direction]} {cost}K", type="weather", nation="neutral", rarity=None, token=True, cost=cost, weather_direction=direction, weather_normal=True, weather_special=False)
            for i, cost in enumerate((2, 4, 6), start=1)
        ]

    def _unit_has_forecast(self, u: Unit) -> bool:
        if "预报" in (u.abilities or []):
            return True
        for e in (u.effects or []):
            if getattr(e, "op", "") == EffectOp.FORECAST.value or getattr(e, "trigger", "") == "on_forecast":
                return True
        # 卡面 forecast 标记：从卡组/手牌找不到时按 card_id 查本地卡表
        try:
            from kards_engine.kards_engine import load_local_card_pool
            pool = getattr(self, "_card_pool", None)
            if pool is None:
                pool = {c.id: c for c in load_local_card_pool()}
                self._card_pool = pool
            c = pool.get(u.card_id)
            if c is not None and (getattr(c, "forecast", False) or "预报" in (c.abilities or [])):
                return True
        except Exception:
            pass
        return False

    def forecast_direction(self, player_id: str, direction: str) -> list[Card]:
        """预报第一步：选方向，返回该方向 2K/4K/6K 三张待选天气牌。"""
        pf = self.pending_forecast
        if not pf or pf.get("player") != player_id:
            raise ValueError("no_pending_forecast")
        if direction not in WEATHER_DIRECTION_CN:
            alias = {"1": "blue_sky", "2": "mist", "3": "gale", "蓝天": "blue_sky", "晴天": "blue_sky",
                     "薄雾": "mist", "雨": "mist", "雨天": "mist", "狂风": "gale", "风": "gale", "大风": "gale", "风天": "gale"}
            direction = alias.get(str(direction).strip(), direction)
        if direction not in WEATHER_DIRECTIONS:
            raise ValueError(f"unknown_weather_direction {direction}")
        pf["direction"] = direction
        pf["stage"] = "card"
        return self.make_forecast_options(direction)

    def forecast_pick(self, player_id: str, index: int) -> Card:
        """预报第二步：从三张天气牌里选一张，存 pending 下个友方回合进手牌。"""
        pf = self.pending_forecast
        if not pf or pf.get("player") != player_id or pf.get("stage") != "card":
            raise ValueError("no_pending_forecast_card")
        direction = pf.get("direction") or "blue_sky"
        options = self.make_forecast_options(direction)
        chosen = options[int(index) % len(options)]
        self.players[player_id].pending_weather.append(chosen)
        self.pending_forecast = None
        return chosen

    def forecast(self, player_id: str, direction: str, choose_index: int = 0) -> Card:
        options = self.make_forecast_options(direction)
        chosen = options[int(choose_index) % len(options)]
        p = self.players[player_id]
        # 下个友方回合：正常抽牌后加入手牌。存 pending。
        p.pending_weather.append(chosen)
        return chosen

    def process_pending_weather(self, player_id: str) -> None:
        p = self.players[player_id]
        ready = p.pending_weather[:]
        p.pending_weather = []
        for c in ready:
            self.add_to_hand(player_id, c)

    def _mobilize_pool_cards(self) -> list[dict]:
        """获取动员开发池中的候选卡牌列表。"""
        token_card_ids = ["neutral_guard", "neutral_force", "neutral_battalion"]
        try:
            _local_card_pool = r"C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards\deck_cards.json"
            with open(_local_card_pool, 'r', encoding='utf-8') as f:
                deck_data = json.load(f)
            cards_dict = deck_data.get('cards', {})
            card_id_to_data = {}
            for card_list in cards_dict.values():
                if isinstance(card_list, list) and len(card_list) >= 4:
                    cid = card_list[0]
                    card_id_to_data[cid] = card_list
            candidates = []
            for cid in token_card_ids:
                if cid in card_id_to_data:
                    card_list = card_id_to_data[cid]
                    if len(card_list) >= 10:
                        candidates.append({
                            "id": card_list[0],
                            "name": card_list[1],
                            "type": card_list[4],
                            "nation": card_list[3],
                            "rarity": card_list[5],
                            "cost": card_list[6],
                            "attack": card_list[8],
                            "defense": card_list[9],
                            "abilities": card_list[11],
                        })
            return candidates
        except Exception as e:
            self.unapplied.append({
                "card_id": "mobilize_pool",
                "trigger": "turn_start",
                "source_owner": self.current_player,
                "error": "mobilize_pool_load_error",
                "reason": f"读取动员开发池失败: {e}",
                "raw_effect": "动员开发中立token",
            })
            return []

    def process_pending_mobilize(self, player_id: str, choice: int) -> Card:
        """玩家选择动员开发的中立token。"""
        pm = self.pending_mobilize
        if not pm or pm.get("player") != player_id or pm.get("stage") != "pick":
            raise ValueError("no_pending_mobilize")
        options = pm.get("options", [])
        if not options:
            raise ValueError("mobilize_no_options")
        idx = int(choice) % len(options)
        chosen = options[idx]
        # 创建新卡对象加入手牌
        new_card = Card(**chosen)
        self.players[player_id].hand.append(new_card)
        # 移除动员：根据 unit_ids 查找单位并移除动员
        for unit_id in pm.get("unit_ids", []):
            u = self.get_unit(unit_id)
            if u:
                if "mobilize" in u.abilities:
                    u.abilities.remove("mobilize")
                if "动员" in u.abilities:
                    u.abilities.remove("动员")
        self.pending_mobilize = None
        return new_card

    # ---------- effects ----------

    def register_card_effects(self, card_id: str, effects: list[Effect | dict[str, Any]] | Effect | dict[str, Any], trigger: str | None = None, condition: dict[str, Any] | None = None) -> list[Effect]:
        """Attach explicit per-card effects. No inference from raw/semantic description."""
        if isinstance(effects, (Effect, dict)):
            effects = [effects]
        converted: list[Effect] = []
        for e in effects:
            if isinstance(e, Effect):
                converted.append(e)
            else:
                converted.append(Effect.from_dict(e))
        for e in converted:
            if trigger is not None and not e.trigger:
                e.trigger = trigger
            if condition is not None:
                e.condition = dict(condition)
        key = str(card_id)
        self.card_effects.setdefault(key, []).extend(converted)
        return list(converted)

    def clear_card_effects(self, card_id: str | None = None) -> None:
        if card_id is None:
            self.card_effects.clear()
        else:
            self.card_effects.pop(str(card_id), None)

    def _hq_damage_redirect_unit(self, player_id: str) -> Unit | None:
        """友方总部受伤时改为由该单位承受（royal_ulster_rifles）"""
        for u in self.own_units(player_id):
            if u.card_id == "royal_ulster_rifles" or u.name == "阿尔斯特来复枪团":
                return u
        return None

    def _cond_own_hq_damaged(self, source, source_owner, target, event, context, expected=True) -> bool:
        """本回合友方总部是否受过伤害（qf_40mm_mk_iii）"""
        pid = source_owner or self.current_player
        return bool(getattr(self.players.get(pid), "hq_damaged_this_turn", False)) is bool(expected)

    def _cond_enemy_hq_damaged(self, source, source_owner, target, event, context, expected=True) -> bool:
        """本回合敌方总部是否受过伤害（即友方对敌方 HQ 造成过伤害）"""
        pid = self.other_player(source_owner or self.current_player)
        return bool(getattr(self.players.get(pid), "hq_damaged_this_turn", False)) is bool(expected)

    def _cond_deck_top_navy(self, source, source_owner, target, event, context, expected=True) -> bool:
        """卡组顶是否为海军牌（本地卡池暂无 navy type，恒 False；卡池扩充后自动生效）"""
        pid = source_owner or self.current_player
        deck = self.players.get(pid).deck if pid in self.players else []
        top = next(iter(deck), None)
        is_navy = bool(top is not None and str(getattr(top, "type", "")).lower() in ("navy", "naval"))
        return is_navy is bool(expected)

    def register_intercept_override(self, card_id: str) -> None:
        """标记该反制为拦截型（优先结算）"""
        self.intercept_overrides.add(str(card_id))

    def register_order_cost_hook(self, card_id: str, hook: Any) -> None:
        """注册指令花费修正：hook(player_id, card) -> delta（正加负减）"""
        self.order_cost_hooks[str(card_id)] = hook

    def register_counterorder(self, card_id: str, condition: dict[str, Any], effects: list[Effect | dict[str, Any]]) -> None:
        """注册反制指令的触发条件与效果；start_game 时回填到玩家卡组中的该卡。"""
        converted = [e if isinstance(e, Effect) else Effect.from_dict(e) for e in effects]
        self.counterorder_registry[str(card_id)] = {"condition": dict(condition or {}), "effects": converted}
        return None

    def register_trigger_hook(self, hook: Callable[..., Any]) -> Callable[..., Any]:
        """Hook(trigger, source, source_owner, target, event, context) -> Effect/dict/list/None."""
        self.trigger_hooks.append(hook)
        return hook

    def remove_trigger_hook(self, hook: Callable[..., Any]) -> None:
        if hook in self.trigger_hooks:
            self.trigger_hooks.remove(hook)

    def register_replacement_hook(self, hook: Callable[..., Any]) -> Callable[..., Any]:
        """Hook(effect, source, source_owner, target, event, context) -> Effect/dict/list/None; None means no replacement."""
        self.replacement_hooks.append(hook)
        return hook

    def remove_replacement_hook(self, hook: Callable[..., Any]) -> None:
        if hook in self.replacement_hooks:
            self.replacement_hooks.remove(hook)

    def register_condition(self, name: str, check: Callable[..., bool]) -> Callable[..., bool]:
        self.conditions[str(name)] = check
        return check

    def condition_matches(self, condition: dict[str, Any] | None, source: Unit | None, source_owner: str, target: Unit | None, event: Event | None, context: dict[str, Any] | None = None) -> bool:
        if not condition:
            return True
        ctx = context or {}
        # p1y_ginga / ki21_sally「被弃掉时」：被弃的就是这张卡自己
        if condition.get("discarded_self"):
            return str(ctx.get("discarded", "")) == str(getattr(source, "id", getattr(source, "card_id", "")))
        for key, expected in condition.items():
            if key in self.conditions:
                try:
                    if not self.conditions[key](source, source_owner, target, event, ctx, expected):
                        return False
                    continue
                except Exception as exc:
                    self.unapplied.append({"condition": key, "error": str(exc), "condition_value": condition})
                    return False
            if key == "trigger":
                continue  # trigger filtering is handled by emit_trigger
            actual: Any = None
            if key in ctx:
                actual = ctx.get(key)
            elif key in ("nation", "faction"):
                actual = source.nation if source else source_owner
            elif key in ("owner", "source_owner"):
                actual = source_owner or (source.owner if source else "")
            elif key == "card_type":
                actual = source.type if source else None
            elif key in ("name", "card_name", "source_name"):
                actual = source.name if source else (event.source_name if event else "")
            elif key == "card_id":
                actual = source.card_id if source else None
            if actual != expected:
                return False
        return True

    def apply_replacement(self, effect: Effect, source: Unit | None, source_owner: str, target: Unit | None, event: Event | None, context: dict[str, Any] | None = None) -> list[Effect]:
        for hook in list(self.replacement_hooks):
            try:
                result = hook(effect, source, source_owner, target, event, context or {})
            except Exception as exc:
                self.unapplied.append({"effect": asdict(effect), "error": f"replacement_hook:{exc}", "source_owner": source_owner})
                continue
            if result is None:
                continue
            if result is False:
                return []
            items = result if isinstance(result, list) else [result]
            converted: list[Effect] = []
            for item in items:
                if isinstance(item, Effect):
                    converted.append(item)
                elif isinstance(item, dict):
                    converted.append(Effect.from_dict(item))
            return converted
        return [effect]

    def emit_trigger(self, trigger: str, source: Unit | None = None, source_owner: str = "", target: Unit | None = None, event: Event | None = None, card_id: str | None = None, context: dict[str, Any] | None = None, extra_effects: list[Effect | dict[str, Any]] | None = None, record_unapplied: bool = True, skip_death_effects: bool = False) -> list[dict[str, Any]]:
        """Emit a named trigger; apply only explicit registered/card effects + hook-returned effects."""
        source_owner = source_owner or (source.owner if source else "")
        context = dict(context or {})
        aliases = {
            "deploy": {"on_deploy", "onDeploy", "部署"},
            "on_deploy": {"deploy", "onDeploy", "部署"},
            "death": {"on_death", "onDeath", "destruction", "亡计"},
            "on_death": {"death", "onDeath", "destruction", "亡计"},
            "destruction": {"on_death", "death", "亡计"},
            "turn_start": {"on_turn_start", "start_turn", "onTurnStart"},
            "turn_end": {"on_turn_end", "end_turn", "onTurnEnd"},
            "attack": {"on_attack", "onAttack"},
            "attacked": {"on_attacked", "onAttacked"},
            "move": {"on_move", "onMove"},
            "friendly_move": {"on_friendly_move", "friendly_move"},
            "order": {"on_order", "onOrder", "on_use", "enemy_order", "friendly_order"},
            "counter": {"on_counter", "onCounter"},
            "k_change": {"on_k_change", "onKChange"},
            "slot_change": {"on_slot_change", "onSlotChange"},
            "veteran": {"on_veteran", "onVeteran"},
            "forecast": {"on_forecast", "onForecast", "预报"},
            "hq_defense_gain": {"on_hq_defense_gain", "onHqDefenseGain"},
        }
        names = {trigger} | aliases.get(trigger, set())
        key = str(card_id or (getattr(source, "card_id", None) or (source.id if isinstance(source, Card) else None) or (source.card_id if source else "")))
        if not key and event is not None and event.source_id:
            key = str(event.source_id)
        # Keep backwards-compatible six-arg hooks; expose card_id in context for skipped-card hooks.
        context["card_id"] = key
        effects: list[Effect] = []
        effects.extend(self.card_effects.get(key, []))
        for e in (extra_effects or []):
            effects.append(e if isinstance(e, Effect) else Effect.from_dict(e))
        # 全局触发（order）时遍历场上单位的同名触发效果（no_43_commando：友方使用指令后随机 2 伤）
        if trigger in ("order",):
            so = source_owner or (source.owner if source else "")
            if so:
                for u in list(self.own_units(so)):
                    for eff in self.card_effects.get(u.card_id, []):
                        if eff.trigger == "order":
                            effects.append(eff)
                        elif eff.trigger == "friendly_order":
                            effects.append((eff, u))
                # 敌方使用指令时触发（shibata_regiment / type_95_hago）
                # 注意：friendly_order 只绑定友方单位，敌方单位不应响应（否则敌方阿德莱德会被我方出牌治疗）
                _enemy_pid = self.other_player(so)
                for u in list(self.own_units(_enemy_pid)):
                    for eff in self.card_effects.get(u.card_id, []):
                        if eff.trigger == "enemy_order":
                            effects.append((eff, u))
        # lose_slots 全局广播：扫场上单位（e13a_jake：友方失去指挥点槽时全体 +1+1）
        if trigger == "lose_slots":
            _ls_pid = source_owner or self.current_player
            for u in list(self.own_units(_ls_pid)):
                for eff in self.card_effects.get(u.card_id, []):
                    if eff.trigger == "lose_slots":
                        effects.append((eff, u))
        # retreat 全局广播：扫场上单位（typhoon_mk_ib：陆军撤退时抽 1 张牌）
        if trigger == "retreat":
            so = source_owner or self.current_player
            for pid, p in self.players.items():
                for u in list(self.own_units(pid)):
                    if isinstance(source, Unit) and u.id == source.id:
                        continue
                    for eff in self.card_effects.get(u.card_id, []):
                        if eff.trigger == "retreat":
                            effects.append((eff, u))
        # turn_start/turn_end 全局广播时也扫场上单位 + 本回合使用过的卡的触发效果（order 触发的回合结束效果）
        # 场上单位以 (eff, unit) 绑定来源，避免 target="source" 的效果拿不到单位（16th_rifles 等）
        if trigger in ("turn_start", "turn_end") and not source:
            so = source_owner or self.current_player
            # 回合开始/结束扫描包含隐蔽单位（隐蔽只是不被指定为目标，自身效果照常触发）
            unit_ids = [u.card_id for u in self.units if u.owner == so and not self._is_concealed(u)]
            for u in [u for u in self.units if u.owner == so]:
                # 仅 t70_b-1 / t34_1942_b-1：被抑制失去效果后，不再被其自身效果消灭
                if trigger == "turn_end" and str(u.card_id) in ("t70_b-1", "t34_1942_b-1") and (u.inhibited or u.extra.get("destroy_lost_to_inhibit")):
                    continue
                for eff in self.card_effects.get(u.card_id, []):
                    if eff.trigger == trigger:
                        effects.append((eff, u))
        # 仅 t70_b-1 / t34_1942_b-1：被抑制/禁用则失去回合结束消灭效果（单位留在场上）
            # 总部持久效果（front_formation）
            if so in self.players:
                for eff in list(getattr(self.players[so], "hq_effects", []) or []):
                    if eff.trigger == trigger:
                        effects.append((eff, None))
            if so in self.players:
                scan_ids = list(dict.fromkeys(unit_ids + list(getattr(self.players[so], "cards_used_this_turn", []) or [])))
            else:
                scan_ids = list(dict.fromkeys(unit_ids))
            for cid in scan_ids:
                for eff in self.card_effects.get(cid, []):
                    if eff.trigger == trigger and cid not in unit_ids:
                        effects.append(eff)
                    elif eff.trigger == trigger and cid in unit_ids:
                        # 场上单位的效果已在上面以 (eff, unit) 绑定，跳过避免重复
                        pass
        # hq_damaged / hq_defense_gain 广播：HQ 受伤/回防方的场上单位可响应（52nd_rifle_regiment / 6th_gurkha_rifles / essex_regiment）
        # summon 广播：友方场上单位的召集响应效果（211th_basargino），递归保护不适用
        # 递归保护：heal_hq/damage_hq 结算内部会再次广播同名触发，嵌套时跳过场上单位扫描，防止 111th_indian_brigade 无限回血
        _hq_scan_allowed = (trigger in ("hq_damaged", "hq_defense_gain") and not getattr(self, "_hq_trigger_nested", False)) or trigger == "summon"
        if _hq_scan_allowed and not source:
            so = source_owner or self.current_player
            for u in list(self.own_units(so)):
                for eff in self.card_effects.get(u.card_id, []):
                    if eff.trigger == trigger:
                        effects.append((eff, u))
        applied: list[dict[str, Any]] = []
        # enemy_counter 广播：扫描双方手牌中带 enemy_counter 触发的卡（mig_3：敌方触发反制时，若在手牌中 -2 费）
        if trigger == "enemy_counter" and not source:
            for _pid in self.players:
                for _c in getattr(self.players[_pid], "hand", []) or []:
                    for eff in self.card_effects.get(str(getattr(_c, "id", "")), []):
                        if eff.trigger == "enemy_counter" and self.condition_matches(eff.condition, None, _pid, target, event, context):
                            _owner_pid = _pid
                            _amount = int(eff.params.get("amount", 0))
                            self.players[_owner_pid].hand_cost_mod_this_turn = _amount
                            applied.append({"op": eff.op, "target": _owner_pid, "hand_cost_mod": _amount, "card": str(getattr(_c, "id", ""))})
        unapplied_before = len(self.unapplied)
        for hook in list(self.trigger_hooks):
            try:
                result = hook(trigger, source, source_owner, target, event, context)
                if result is not None:
                    for item in (result if isinstance(result, list) else [result]):
                        if isinstance(item, Effect):
                            effects.append(item)
                        elif isinstance(item, dict):
                            effects.append(Effect.from_dict(item))
            except Exception as exc:
                self.unapplied.append({"trigger": trigger, "error": f"trigger_hook:{exc}", "source_owner": source_owner})
        # 澶勭悊鐗瑰畾 trigger 鐨勫己鍒舵紝鍥烏扩锛坣an_extension锛氭棤闇€娉ㄥ唽鍗″嵁鍙互鎺ュ叆锛?
        for ext in list(self.trigger_extensions):
            if ext["trigger"] in names:
                try:
                    result = ext["hook"](source, source_owner, target, event, context)
                    if result is not None:
                        for item in (result if isinstance(result, list) else [result]):
                            if isinstance(item, Effect):
                                effects.append(item)
                            elif isinstance(item, dict):
                                effects.append(Effect.from_dict(item))
                except Exception as exc:
                    self.unapplied.append({"trigger": trigger, "error": f"trigger_extension:{exc}", "source_owner": source_owner})
        # ---- 结算顺序排序 ----
        # 规则：部署(0) < 反制(1) < 单位主动/被动效果(2) < 指令(3)
        # 同优先级：卡面明确顺序(explicit_order)优先 → 单位前线到后线 → 单位从左到右 → 默认 order
        _line_rank = {"front": 0, "friendly_support": 1, "enemy_support": 2}
        def _resolve_sort_key(item):
            eff, src_u = (item if isinstance(item, tuple) else (item, None))
            pr = int(getattr(eff, "priority", ORDER_ACTIVE))
            eo = getattr(eff, "explicit_order", None)
            if eo is not None:
                return (pr, 0, int(eo), 0, 0, 0)
            if src_u is not None:
                lr = _line_rank.get(str(getattr(src_u, "line", "")), 3)
                _sl = getattr(src_u, "slot", 99)
                sl = int(_sl) if _sl is not None else 99
                return (pr, 1, 0, lr, sl, int(getattr(eff, "order", 0)))
            return (pr, 2, 0, 0, 0, int(getattr(eff, "order", 0)))
        try:
            effects = sorted(effects, key=_resolve_sort_key)
        except Exception as _sort_exc:
            self.unapplied.append({"trigger": trigger, "error": f"resolve_sort:{_sort_exc}"})
        for eff in effects:
            _eff_source = None
            if isinstance(eff, tuple):
                eff, _eff_source = eff
            if eff.trigger and eff.trigger not in names:
                continue
            if skip_death_effects and eff.trigger in ("on_death", "death", "亡计"):
                continue
            if not self.condition_matches(eff.condition, (_eff_source or source), source_owner, target, event, context):
                continue
            # enemy_order/friendly_order 触发绑定场上单位：效果相对单位主人结算（shibata：敌方用指令 → 打敌方 HQ）
            _eff_owner = _eff_source.owner if isinstance(_eff_source, Unit) and _eff_source.owner else source_owner
            try:
                applied.extend(self.apply_effect(eff, source=(_eff_source or source), source_owner=_eff_owner, target=target, event=event, record_unapplied=record_unapplied, context=context))
            except Exception as exc:
                if record_unapplied:
                    self.unapplied.append({"effect": asdict(eff), "error": str(exc), "trigger": trigger, "source_owner": source_owner})
                else:
                    raise
        # A skipped card is not a silent success. If no explicit effect ran and no
        # hook/condition recorded an error, preserve unknown as unapplied.
        if (
            self.record_skipped_unapplied
            and record_unapplied
            and trigger != "on_use"
            and key
            and not applied
            and len(self.unapplied) == unapplied_before
        ):
            skipped = next((s for s in self.skipped_cards if str(s.get("card_id", "")) == key), None)
            if skipped is not None:
                reason = str(skipped.get("reason", "")).lower()
                vanilla = reason == "vanilla_no_extra_effect" or reason.startswith("vanilla_") or skipped.get("vanilla") is True
                unknown = bool(skipped.get("unknown_effects_unapplied", True)) and not vanilla
                if unknown:
                    self.unapplied.append({
                        "card_id": key,
                        "trigger": trigger,
                        "source_owner": source_owner,
                        "error": "unknown_effect_unapplied",
                        "unknown_effects_unapplied": True,
                        "reason": skipped.get("reason"),
                        "raw_effect": skipped.get("raw_effect", ""),
                    })
        # p1y_ginga/ki21_sally：已注册 friendly_discard 效果靠事件上下文触发，
        # 条件不满足（弃的不是自己）时不算静默跳过，不记 unapplied
        if trigger == "friendly_discard" and key in ("p1y_ginga", "ki21_sally") and not applied and len(self.unapplied) == unapplied_before:
            pass
        return applied

    def apply_effect(self, effect: Effect | dict[str, Any], source: Unit | None = None, source_owner: str = "", target: Unit | None = None, event: Event | None = None, record_unapplied: bool = True, _skip_replacement: bool = False, context: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        if isinstance(effect, dict):
            effect = Effect.from_dict(effect)
        source_owner = source_owner or (source.owner if source else "")
        context = context or {}
        # 通用 k_cost（rock_of_the_marne：若可能，花费 6 点指挥点）——付不起则整个效果不结算
        _k_cost = effect.params.get("k_cost") if isinstance(effect.params, dict) else None
        if _k_cost is not None and source_owner in self.players:
            if int(self.players[source_owner].k) < int(_k_cost):
                if record_unapplied:
                    self.unapplied.append({"card": getattr(source, "card_id", ""), "op": effect.op, "reason": "not_enough_K_for_k_cost"})
                return []
            self.players[source_owner].k -= int(_k_cost)
        if not _skip_replacement:
            original = effect
            replacements = self.apply_replacement(effect, source, source_owner, target, event, context)
            if len(replacements) != 1 or replacements[0] is not original:
                applied: list[dict[str, Any]] = []
                for replaced in replacements:
                    applied.extend(self.apply_effect(replaced, source=source, source_owner=source_owner, target=target, event=event, record_unapplied=record_unapplied, _skip_replacement=True, context=context))
                return applied
        applied = []
        source_owner = source_owner or (source.owner if source else "")
        op = effect.op
        params = effect.params
        targets = self.resolve_targets(effect, source, source_owner, target)
        try:
            if op in (EffectOp.RETREAT.value, "retreat", "撤退") and not targets and record_unapplied:
                self.unapplied.append({"effect": asdict(effect), "error": "no_target", "source": source.id if source else "", "source_owner": source_owner})
            if op in (EffectOp.DAMAGE.value, "damage", "伤害"):
                amount = int(params.get("amount", params.get("x", 1)))
                # 友方指令伤害光环（j1n1_gekko：友方指令造成的伤害 +1）：仅指令触发的伤害生效
                if effect.trigger in ("order", "on_use"):
                    _pid = source_owner or self.current_player
                    for _u in self.own_units(_pid):
                        for _eff in self.card_effects.get(_u.card_id, []):
                            if _eff.op == "order_damage_aura" and _eff.trigger in ("static", "passive"):
                                if self.condition_matches(_eff.condition, _u, _pid, target, event, context):
                                    amount += int(_eff.params.get("amount", 1))
                if params.get("amount_from") == "distinct_own_unit_types":
                    types = set(u.type for u in self.own_units(source_owner or self.current_player))
                    amount = len(types) + 1
                if params.get("amount_from") == "friendly_bomber_count":
                    amount = sum(1 for u in self.own_units(source_owner or self.current_player) if u.type == "bomber") + 1
                # 本局对战中失去的指挥点槽数（144th_infantry_regiment：亡计伤害等于此值）
                if params.get("amount_from") == "lost_command_slots":
                    amount = int(getattr(self.players[source_owner or self.current_player], "slots_lost", 0))
                if params.get("amount_from") == "lost_command_slots_plus_1":
                    amount = int(getattr(self.players[source_owner or self.current_player], "slots_lost", 0)) + 1
                if params.get("amount_from") == "friendly_unit_count":
                    amount = len(self.own_units(source_owner or self.current_player))
                if params.get("amount_from") == "own_k":
                    amount = self.players[source_owner or self.current_player].k
                if params.get("amount_from") == "own_cost":
                    # me_410_hornisse：造成等同于其（触发单位）花费的伤害
                    _src_card = self.card_for_unit(source) if (source is not None and isinstance(source, Unit)) else None
                    amount = int(getattr(_src_card, "cost", 0)) if _src_card is not None else 0
                if params.get("amount_from") == "enemy_hand_count":
                    amount = len(self.players[self.other_player(source_owner or self.current_player)].hand)
                if params.get("amount_from") == "enemy_support_unit_count":
                    amount = len([u for u in self.enemy_units(source_owner or self.current_player) if u.line == FRIENDLY_SUPPORT])
                if params.get("amount_from") == "own_control_minus_enemy_control":
                    amount = max(0, len(self.own_units(source_owner or self.current_player)) - len(self.enemy_units(source_owner or self.current_player)))
                if params.get("amount_from") == "other_friendly_air_count":
                    amount = sum(1 for u in self.own_units(source_owner or self.current_player) if u.type in ("fighter", "bomber") and (source is None or u.id != source.id))
                if params.get("amount_from") == "friendly_mobilize_count":
                    # 每 1 个友方动员单位 → 一次加成（155_c_modle_1917：每动员单位+2攻）
                    amount = sum(1 for u in self.own_units(source_owner or self.current_player) if u.has("mobilize") or u.has("动员"))
                if params.get("amount_from") == "friendly_air_count":
                    amount = sum(1 for u in self.own_units(source_owner or self.current_player) if u.type in ("fighter", "bomber"))
                # y_service：每有 1 个友方喷火（名字带“喷火”的战斗机），伤害 +1（基础 2）
                if params.get("amount_from") == "friendly_spitfire_count":
                    amount = 2 + sum(1 for u in self.own_units(source_owner or self.current_player) if u.type == "fighter" and "喷火" in str(u.name))
                if params.get("amount_from") == "friendly_air_attack_sum":
                    amount = sum(u.attack for u in self.own_units(source_owner or self.current_player) if u.type in ("fighter", "bomber"))
                if params.get("amount_from") == "wounded_4_else_2":
                    amount = 4 if (target is not None and isinstance(target, Unit) and target.defense < target.max_defense) else 2
                for t in targets:
                    if isinstance(t, Unit):
                        if not t.can_be_affected_by_order_or_counter(effect.target):
                            continue
                        final = t.apply_damage(amount)
                        applied.append({"op": op, "target": t.id, "damage": final})
                        # 压制被本单位伤害的单位和其相邻单位（85mm_d44_field_gun）
                        if source is not None and source.card_id == "85mm_d44_field_gun" and not t.suppressed:
                            if not (t.has("无法被抑制") or t.has("无法撤退或被抑制")):
                                t.suppressed = True
                            t.extra.setdefault("suppressed_since", self.turn)
                            applied.append({"op": "suppress_on_damage", "target": t.id})
                            for nb in self.units:
                                if nb.owner == t.owner and nb.line == t.line and abs(nb.slot - t.slot) == 1 and not nb.suppressed:
                                    if not (nb.has("无法被抑制") or nb.has("无法撤退或被抑制")):
                                        nb.suppressed = True
                                    applied.append({"op": "suppress_on_damage", "target": nb.id, "adjacent": True})
                        self.emit_trigger("damage_dealt", source=source, source_owner=source_owner, target=t, event=Event(kind="damage_dealt", source_owner=source_owner, source_id=source.id if isinstance(source, Unit) else None), context={"amount": final, "target_unit": t, "cause": op})
                        self.emit_trigger("damage_received", source=t, source_owner=t.owner, event=Event(kind="damage_received", source_owner=t.owner, source_id=t.id), context={"amount": final, "attacker": None})
                        if t.defense <= 0:
                            self.destroy_unit(t, cause=op)
                        splash = params.get("adjacent_splash")
                        if splash is not None:
                            splash_amt = int(splash)
                            for n in list(self.units):
                                if n.id == t.id:
                                    continue
                                if n.owner == t.owner and n.line == t.line and abs(n.slot - t.slot) == 1:
                                    sfinal = n.apply_damage(splash_amt)
                                    applied.append({"op": "splash", "target": n.id, "damage": sfinal})
                                    self.emit_trigger("damage_received", source=n, source_owner=n.owner, event=Event(kind="damage_received", source_owner=n.owner, source_id=n.id), context={"amount": sfinal, "attacker": None})
                                    if n.defense <= 0:
                                        self.destroy_unit(n, cause="splash")
                    elif isinstance(t, Player) or (isinstance(t, str) and t in self.players):
                        p = self.players[t] if isinstance(t, str) else t
                        # 敌方回合中友方总部免疫（15th_motor_rifles）
                        if any(u.card_id == "15th_motor_rifles" and u.owner == p.id for u in self.units) and self.current_player != p.id:
                            applied.append({"op": op, "target": p.id, "immune": True, "by": "15th_motor_rifles"})
                            continue
                        cap = getattr(p, "hq_damage_cap_this_turn", None)
                        amount_capped = min(amount, cap) if cap else amount
                        # 伤害转移：royal_ulster_rifles 在场则由其承受
                        redirect = self._hq_damage_redirect_unit(t if isinstance(t, str) else t.id) if isinstance(t, (str, Player)) else None
                        if redirect is not None and amount_capped > 0:
                            redirect.defense -= amount_capped
                            applied.append({"op": op, "redirect_to": redirect.id, "damage": amount_capped})
                            if redirect.defense <= 0:
                                self.destroy_unit(redirect, cause="hq_redirect")
                            continue
                        p.hq_defense = max(0, p.hq_defense - amount_capped)
                        if amount_capped > 0:
                            p.hq_damaged_this_turn = True
                        applied.append({"op": op, "target": t.id if isinstance(t, Player) else t, "damage": amount})
                        # 本单位对敌方总部造成伤害后（type_94_tk_early、type_92_jyushokosha）
                        if source is not None and isinstance(source, Unit) and amount_capped > 0 and p.id != source_owner:
                            self.emit_trigger("hq_damage_dealt", source=source, source_owner=source_owner, target=source, event=event, context={"amount": amount_capped, "hq_owner": p.id})
                        self.check_victory()
            elif op in (EffectOp.DAMAGE_HQ.value, "damage_hq", "士气伤害"):
                pid = params.get("player", source_owner if params.get("self", False) else self.other_player(source_owner))
                amount = int(params.get("amount", params.get("n", 1)))
                # 敌方回合中友方总部免疫（15th_motor_rifles）：当前回合玩家 != HQ 主人 时免伤
                _hq_immune = (pid in self.players and any(u.card_id == "15th_motor_rifles" and u.owner == pid for u in self.units) and self.current_player != pid)
                if params.get("amount_from") == "own_cost":
                    # me_410_hornisse：造成等同于其（触发单位）花费的伤害
                    _src_card = self.card_for_unit(source) if (source is not None and isinstance(source, Unit)) else None
                    amount = int(getattr(_src_card, "cost", 0)) if _src_card is not None else 0
                if params.get("amount_from") == "enemy_hand_count":
                    amount = len(self.players[self.other_player(source_owner or self.current_player)].hand)
                if params.get("amount_from") == "friendly_bomber_count":
                    amount = sum(1 for u in self.own_units(source_owner or self.current_player) if u.type == "bomber") + 1
                if params.get("amount_from") == "own_hand_count":
                    amount = len(self.players[source_owner or self.current_player].hand)
                if params.get("amount_from") == "front_german_tank_cost_sum":
                    amount = sum(u.kredits for u in self.own_units(source_owner or self.current_player) if u.line == FRONT and u.type == "tank" and str(u.nation).lower() == "germany")
                if params.get("amount_from") == "friendly_non_french_unit_count":
                    amount = sum(1 for u in self.own_units(source_owner or self.current_player) if str(u.nation).lower() != "france")
                if params.get("amount_from") == "source_attack":
                    amount = source.attack if (source is not None and isinstance(source, Unit)) else 0
                # 本局对战中失去的指挥点槽数（144th_infantry_regiment / shinyo_motorboats）
                if params.get("amount_from") == "lost_command_slots":
                    amount = int(getattr(self.players[source_owner or self.current_player], "slots_lost", 0))
                if params.get("amount_from") == "lost_command_slots_plus_1":
                    amount = int(getattr(self.players[source_owner or self.current_player], "slots_lost", 0)) + 1
                p = self.players[pid]
                if _hq_immune:
                    applied.append({"op": op, "target": pid, "immune": "enemy_turn"})
                    amount = 0
                    cap = 0
                cap = getattr(p, "hq_damage_cap_this_turn", None) if not _hq_immune else 0
                amount_capped = min(amount, cap) if cap else amount
                # 伤害转移：royal_ulster_rifles 在场则由其承受
                redirect = self._hq_damage_redirect_unit(pid) if amount_capped > 0 else None
                if redirect is not None:
                    redirect.defense -= amount_capped
                    applied.append({"op": op, "redirect_to": redirect.id, "damage": amount_capped})
                    if redirect.defense <= 0:
                        self.destroy_unit(redirect, cause="hq_redirect")
                else:
                    p.hq_defense = max(0, p.hq_defense - amount_capped)
                    if amount_capped > 0:
                        p.hq_damaged_this_turn = True
                applied.append({"op": op, "target": pid, "damage": amount_capped})
                # 总部受到伤害广播（52nd_rifle_regiment：友方总部受到伤害时 +1+1）
                if amount_capped > 0:
                    self.emit_trigger("hq_damaged", source_owner=pid, event=Event(kind="hq_damaged", source_owner=pid), context={"amount": amount_capped, "player": pid, "by_friendly": str(source_owner or "") == str(pid)})
                self.check_victory()
            elif op in (EffectOp.HEAL_HQ.value, "heal_hq", "总部治疗"):
                if params.get("amount_from") == "deployed_operation_cost":
                    _du = (context or {}).get("deployed_unit")
                    params = dict(params or {})
                    params["amount"] = int(getattr(_du, "operation_cost", 0) or 0) if _du is not None else 0
                pid = params.get("player", source_owner if params.get("self", True) else self.other_player(source_owner))
                # 双方总部无法获得防御力（kagoshima_regiment）：场上存在该单位时治疗无效
                _blocker = next((u for u in self.units if u.card_id == "kagoshima_regiment"), None)
                # 所有单位无法被修复（tottori_regiment）：场上存在该单位时禁止治疗
                _no_heal = any(u.card_id == "tottori_regiment" for u in self.units)
                if not _blocker and _no_heal:
                    applied.append({"op": op, "target": pid, "blocked_by": "no_heal"})
                    params = dict(params or {})
                    params["amount"] = 0
                # 总部获得防御力改为受伤（type_89_chiro）：改为对 HQ 造成等量伤害
                _chiro = next((u for u in self.own_units(pid) if u.card_id == "type_89_chiro"), None)
                if _blocker is not None:
                    applied.append({"op": op, "target": pid, "blocked_by": _blocker.id})
                elif _chiro is not None:
                    _n = int(params.get("amount", params.get("n", 1)))
                    if params.get("amount_from") == "total_board_cards":
                        _n = len(self.units)
                    if params.get("amount_from") == "context_damage_amount":
                        _n = max(0, int((context or {}).get("amount", 0) or 0))
                    _p = self.players[pid]
                    _before = _p.hq_defense
                    _p.hq_defense = max(0, _p.hq_defense - _n)
                    if _p.hq_defense < _before:
                        _p.hq_damaged_this_turn = True
                    applied.append({"op": op, "target": pid, "converted_damage": _p.hq_defense - _before, "by": _chiro.id})
                else:
                    amount = int(params.get("amount", params.get("n", 1)))
                if params.get("amount_from") == "total_board_cards":
                    amount = len(self.units)
                if params.get("amount_from") == "context_damage_amount":
                    # Amount equals the damage taken in this event (e.g. 845th_rifles on damage_received).
                    amount = max(0, int((context or {}).get("amount", 0) or 0))
                # Explicit HQ-gain bonus from friendly units on board (e.g. 111th_indian_brigade).
                # Sums explicit hq_gain_bonus effects triggered by hq_defense_gain; non-recursive.
                bonus = 0
                for u in self.own_units(pid):
                    for eff in self.card_effects.get(u.card_id, []):
                        if eff.trigger in ("hq_defense_gain", "on_hq_defense_gain") and eff.op in (EffectOp.HQ_GAIN_BONUS.value, "hq_gain_bonus"):
                            bonus += int(eff.params.get("amount", 1))
                amount += bonus
                p = self.players[pid]
                before = p.hq_defense
                p.hq_defense = min(p.max_hq_defense, p.hq_defense + amount)
                healed = p.hq_defense - before
                applied.append({"op": op, "target": pid, "heal": healed, "bonus": bonus})
                self._hq_trigger_nested = True
                try:
                    self.emit_trigger("hq_defense_gain", source_owner=pid, event=Event(kind="hq_defense_gain", source_owner=pid), context={"amount": healed, "player": pid})
                finally:
                    self._hq_trigger_nested = False
            elif op in (EffectOp.SET_HQ_DEFENSE.value, "set_hq_defense", "设置总部防御"):
                pid = params.get("player", source_owner if params.get("self", True) else self.other_player(source_owner))
                # 双方总部无法获得防御力（kagoshima_regiment）：设值高于当前时无效
                _blocker = next((u for u in self.units if u.card_id == "kagoshima_regiment"), None)
                _p0 = self.players[pid]
                # 总部获得防御力改为受伤（type_89_chiro）：设值高于当前的部分改为伤害
                _chiro = next((u for u in self.own_units(pid) if u.card_id == "type_89_chiro"), None)
                _set_val = int(params.get("amount", params.get("value", 0)))
                if _blocker is not None and _set_val > _p0.hq_defense:
                    applied.append({"op": op, "target": pid, "blocked_by": _blocker.id})
                elif _chiro is not None and _set_val > _p0.hq_defense:
                    _p0.hq_defense = max(0, _set_val)
                    _p0.hq_damaged_this_turn = True
                    applied.append({"op": op, "target": pid, "set": _p0.hq_defense, "converted_by": _chiro.id})
                else:
                    target_val = int(params.get("amount", params.get("value", 0)))
                    p = self.players[pid]
                before = p.hq_defense
                p.hq_defense = max(0, min(p.max_hq_defense, target_val))
                delta = p.hq_defense - before
                applied.append({"op": op, "target": pid, "set": p.hq_defense, "delta": delta})
                self._hq_trigger_nested = True
                try:
                    self.emit_trigger("hq_defense_gain", source_owner=pid, event=Event(kind="hq_defense_gain", source_owner=pid), context={"amount": max(0, delta), "player": pid})
                finally:
                    self._hq_trigger_nested = False
            elif op in (EffectOp.HEAL.value, "heal", "治疗"):
                amount = int(params.get("amount", 1))
                for t in targets:
                    if isinstance(t, Unit):
                        applied.append({"op": op, "target": t.id, "heal": t.heal(amount)})
            elif op in (EffectOp.REPAIR.value, "repair", "修复"):
                for t in targets:
                    if isinstance(t, Unit):
                        t.defense = t.max_defense
                        applied.append({"op": op, "target": t.id, "defense": t.defense})
            elif op in (EffectOp.BUFF.value, "buff", "加1加1", "+1/+1"):
                if params.get("attack_from") == "deployed_operation_cost":
                    _du = (context or {}).get("deployed_unit")
                    a = int(getattr(_du, "operation_cost", 0) or 0) if _du is not None else 0
                elif params.get("attack_from") == "deployed_keywords":
                    _du = (context or {}).get("deployed_unit")
                    a = len([k for k in (getattr(_du, "abilities", []) or []) if k not in ("NONE",)]) if _du is not None else 0
                elif params.get("defense_from") == "deployed_keywords":
                    _du = (context or {}).get("deployed_unit")
                    d = len([k for k in (getattr(_du, "abilities", []) or []) if k not in ("NONE",)]) if _du is not None else 0
                elif params.get("attack_from") == "friendly_zero_op_count":
                    a = sum(1 for u in self.own_units(source_owner or self.current_player) if u.operation_cost == 0)
                elif params.get("attack_from") == "friendly_infantry_excl_source":
                    a = sum(1 for u in self.own_units(source_owner or self.current_player) if u.type == "infantry" and (source is None or u.id != source.id))
                elif params.get("attack_from") == "target_operation_cost":
                    a = int(target.operation_cost) if (target is not None and isinstance(target, Unit)) else 0
                elif params.get("attack_from") == "target_defense":
                    a = int(target.defense) if (target is not None and isinstance(target, Unit)) else 0
                elif params.get("attack_from") == "friendly_non_french_unit_count":
                    a = sum(1 for u in self.own_units(source_owner or self.current_player) if u.nation != "France")
                elif params.get("attack_from") == "own_hq_defense_gt_enemy_diff":
                    a = max(0, self.players[source_owner or self.current_player].hq_defense - self.players[self.other_player(source_owner or self.current_player)].hq_defense)
                elif params.get("attack_from") == "enemy_front_count_x2":
                    a = 2 * sum(1 for u in self.enemy_units(source_owner or self.current_player) if u.line == FRONT)
                elif params.get("attack_from") == "friendly_mobilize_count_x2":
                    # 每有 1 个友方动员单位 +2 攻击（155_c_modle_1917）
                    a = 2 * sum(1 for u in self.own_units(source_owner or self.current_player) if u.has("mobilize") or u.has("动员"))
                elif params.get("attack_from") == "enemy_unit_count":
                    a = len(self.enemy_units(source_owner or self.current_player))
                elif params.get("attack_from") == "other_friendly_air_count":
                    a = sum(1 for u in self.own_units(source_owner or self.current_player) if u.type in ("fighter", "bomber") and (source is None or u.id != source.id))
                elif params.get("attack_from") == "own_distinct_nation_count":
                    a = len({u.nation for u in self.own_units(source_owner or self.current_player)})
                elif params.get("attack_from") == "friendly_keyword_ge_2_count":
                    a = sum(1 for u in self.own_units(source_owner or self.current_player) if len(getattr(u, "abilities", []) or []) >= 2)
                elif params.get("attack_from") == "enemy_slot_diff":
                    # 敌方槽数比友方多出的差值（78th_yongsan：敌方每多 1 个槽 +1 攻）
                    _p = self.players[source_owner or self.current_player]
                    _e = self.players[self.other_player(source_owner or self.current_player)]
                    a = max(0, int(_e.slots) - int(_p.slots))
                else:
                    a = int(params.get("attack", params.get("atk", 1)))
                if params.get("defense_from") == "friendly_infantry_excl_source":
                    d = sum(1 for u in self.own_units(source_owner or self.current_player) if u.type == "infantry" and (source is None or u.id != source.id))
                elif params.get("defense_from") == "target_operation_cost":
                    d = int(target.operation_cost) if (target is not None and isinstance(target, Unit)) else 0
                elif params.get("defense_from") == "enemy_front_count_x2":
                    d = 2 * sum(1 for u in self.enemy_units(source_owner or self.current_player) if u.line == FRONT)
                elif params.get("defense_from") == "enemy_unit_count":
                    d = len(self.enemy_units(source_owner or self.current_player))
                elif params.get("defense_from") == "other_friendly_air_count":
                    d = sum(1 for u in self.own_units(source_owner or self.current_player) if u.type in ("fighter", "bomber") and (source is None or u.id != source.id))
                elif params.get("defense_from") == "own_distinct_nation_count":
                    d = len({u.nation for u in self.own_units(source_owner or self.current_player)})
                elif params.get("defense_from") == "friendly_keyword_ge_2_count":
                    d = sum(1 for u in self.own_units(source_owner or self.current_player) if len(getattr(u, "abilities", []) or []) >= 2)
                else:
                    d = int(params.get("defense", params.get("def", 1)))
                for t in targets:
                    if isinstance(t, Unit):
                        only_nations = params.get("only_nations_in")
                        if only_nations and str(t.nation).lower() not in [str(x).lower() for x in only_nations]:
                            continue
                        only_types = params.get("only_types_in")
                        if only_types and str(t.type).lower() not in [str(x).lower() for x in only_types]:
                            continue
                        only_cards = params.get("only_cards_in")
                        if only_cards and str(t.card_id).lower() not in [str(x).lower() for x in only_cards]:
                            continue
                        t.attack += a; t.defense += d; t.max_attack += a; t.max_defense += d
                        # buffed_by_this 标记（honor / final_push / juggernaut 回合结束消灭）
                        if source is not None:
                            t.last_buff_by = source.id
                        t.extra["last_buff_by_card"] = effect_card_id = (source.card_id if source else (context or {}).get("card_id", ""))
                        applied.append({"op": op, "target": t.id, "attack": a, "defense": d})
                    elif isinstance(t, Card) and params.get("buff_deck_card", False):
                        # 卡组中的卡（沙利文：卡组顶的单位 +1+1）
                        t.attack = min(99, t.attack + a); t.defense = min(99, t.defense + d)
                        t.max_attack = min(99, (t.max_attack or t.attack) + a); t.max_defense = min(99, (t.max_defense or t.defense) + d)
                        applied.append({"op": op, "target": t.id, "attack": a, "defense": d, "in_deck": True})
            elif op in (EffectOp.ADD_TEMPORARY_ATTACK.value, "add_temporary_attack", "临时加攻击"):
                amount = int(params.get("amount", params.get("value", 1)))
                for t in targets:
                    if isinstance(t, Unit):
                        t.attack += amount
                        applied.append({"op": op, "target": t.id, "amount": amount, "attack": t.attack})
            elif op in (EffectOp.ADD_TEMPORARY_BUFF.value, "add_temporary_buff", "临时增益"):
                batk = int(params.get("attack", 0))
                bdfn = int(params.get("defense", 0))
                bop = int(params.get("operation_cost", 0))
                babs = list(params.get("abilities", []) or [])
                for t in targets:
                    if isinstance(t, Unit):
                        t.attack += batk
                        t.defense += bdfn
                        t.max_attack = max(t.max_attack, t.attack)
                        t.max_defense = max(t.max_defense, t.defense)
                        if bop:
                            t.operation_cost = max(0, t.operation_cost + bop)
                        for ab in babs:
                            if str(ab) not in t.abilities:
                                t.abilities.append(str(ab))
                        t.extra.setdefault("_temp_buffs", []).append({"attack": batk, "defense": bdfn, "operation_cost": bop, "abilities": [str(x) for x in babs]})
                        applied.append({"op": op, "target": t.id, "attack": batk, "defense": bdfn, "operation_cost": bop, "abilities": [str(x) for x in babs]})
            elif op in (EffectOp.DOUBLE_DAMAGE_VS_TANK.value, "double_damage_vs_tank"):
                # Explicit marker; damage doubling is applied by attack_unit to tank targets.
                applied.append({"op": op, "source": source.id if source else "", "target_is_tank": bool(target is not None and target.type == "tank"), "multiplier": int(params.get("multiplier", 2))})
            elif op in (EffectOp.ATTACK_BONUS_VS.value, "attack_bonus_vs"):
                # Explicit marker; the bonus is added by attack_unit when the attacked unit
                # matches params["vs"] (a card type such as "tank", or an ability such as "blitz").
                vs = str(params.get("vs", params.get("against", ""))).lower()
                matched = bool(target is not None and isinstance(target, Unit)) and self.target_matches_vs(vs, target)
                applied.append({"op": op, "source": source.id if source else "", "target": target.id if isinstance(target, Unit) else "", "amount": int(params.get("amount", 0)), "vs": vs, "matched": matched})
            elif op in (EffectOp.DAMAGE_REDUCTION_VS.value, "damage_reduction_vs"):
                # 被攻击时若攻击者匹配 vs（类型或关键词），受到的攻击伤害减少 amount
                vs = str(params.get("vs", params.get("against", ""))).lower()
                matched = bool(target is not None and isinstance(target, Unit)) and self.target_matches_vs(vs, target)
                applied.append({"op": op, "source": source.id if source else "", "target": target.id if isinstance(target, Unit) else "", "amount": int(params.get("amount", 0)), "vs": vs, "matched": matched})
            elif op in ("grant_hq_effects", "总部获得效果"):
                # front_formation：把效果挂到友方总部，回合开始/结束持续触发
                if source_owner in self.players:
                    effs = [Effect.from_dict(x) for x in (params.get("effects") or [])]
                    self.players[source_owner].hq_effects.extend(effs)
                    applied.append({"op": op, "count": len(effs)})
            elif op in ("destroy_recorded", "消灭记录单位"):
                # front_formation：消灭本回合记录的 token
                key = str(params.get("record_key", ""))
                pid = source_owner
                uid = (self.players[pid].hq_extra.get(key) if pid in self.players else None)
                if uid:
                    try:
                        u = self.get_unit(str(uid))
                        self.destroy_unit(u, cause="front_formation")
                        self.players[pid].hq_extra.pop(key, None)
                        applied.append({"op": op, "unit": uid})
                    except KeyError:
                        applied.append({"op": op, "missing": uid})
                else:
                    applied.append({"op": op, "skipped": "no_record"})
            elif op in ("swap_stats", "swap_attack_defense", "交换属性"):
                # 交换目标单位的攻击力与防御力（51st_voroshilov）
                swapped = 0
                for t in [x for x in targets if isinstance(x, Unit)]:
                    if isinstance(t, Unit) and t.id in [u.id for u in self.units]:
                        a, d = t.attack, t.defense
                        t.attack, t.defense = d, a
                        # max 属性同步交换，避免后续 buff 基准错位
                        t.max_attack, t.max_defense = t.max_defense, t.max_attack
                        swapped += 1
                applied.append({"op": op, "swapped": swapped})
            elif op in (EffectOp.CANCEL_ORDER.value, "cancel_order"):
                # Explicit order cancellation marker; play_card suppresses cancelled order effects.
                applied.append({"op": op, "source": source.id if source else "", "target": "order"})
            elif op in (EffectOp.WITHDRAW_REPAIR.value, "withdraw_repair"):
                # 撤退 + 完全修复 + 再次行动（tactical_withdrawal）
                for t in targets:
                    if isinstance(t, Unit):
                        self.retreat(t)
                        t.defense = t.max_defense
                        t.attacked = False
                        applied.append({"op": op, "target": t.id, "defense": t.defense, "can_attack_again": True})
            elif op in (EffectOp.COPY_DESTROYED_TO_HAND.value, "copy_destroyed_to_hand"):
                # 被消灭单位的复制加入手牌（rescue_mission：2 张复制）
                destroyed = context.get("destroyed_card") if isinstance(context, dict) else None
                if destroyed is not None:
                    pid = source_owner or self.current_player
                    count = int(params.get("count", 1))
                    import copy as _copy
                    for _ in range(count):
                        self.add_to_hand(pid, _copy.deepcopy(destroyed))
                    applied.append({"op": op, "card": destroyed.id, "count": count})
                else:
                    self.unapplied.append({"effect": asdict(effect), "error": "no_destroyed_card", "source_owner": source_owner})
            elif op in (EffectOp.HAND_COST_MOD.value, "hand_cost_mod"):
                # 手牌花费修正（raid：下个敌方回合敌方手牌 +2；回合开始重置）
                # target="source" 且来源是手牌中的卡（mig_3）时，作用于来源方自己的手牌
                pid = params.get("player")
                if pid not in self.players:
                    _src_is_hand_card = source is not None and not isinstance(source, Unit) and str(getattr(effect, "target", "")) == "source"
                    if _src_is_hand_card:
                        pid = source_owner or self.current_player
                    else:
                        pid = self.other_player(source_owner or self.current_player)
                amount = int(params.get("amount", params.get("value", 2)))
                self.players[pid].hand_cost_mod_this_turn = amount
                applied.append({"op": op, "target": pid, "hand_cost_mod": amount})
            elif op in (EffectOp.SET_ATTACK.value, "set_attack"):
                for t in targets:
                    if isinstance(t, Unit):
                        if bool(params.get("from_defense", False)):
                            t.attack = t.defense
                            t.max_attack = t.defense
                        else:
                            t.attack = int(params.get("amount", params.get("value", 0)))
                            # "将攻击力设为N"也修改原数值
                            t.max_attack = t.attack
                        applied.append({"op": op, "target": t.id, "attack": t.attack, "from_defense": bool(params.get("from_defense", False))})
            elif op in (EffectOp.SET_DEFENSE.value, "set_defense"):
                for t in targets:
                    if isinstance(t, Unit):
                        t.defense = int(params.get("amount", params.get("value", 0)))
                        # 只有"设为N"才修改原数值（max_defense）
                        t.max_defense = t.defense
                        applied.append({"op": op, "target": t.id, "defense": t.defense})
            elif op in (EffectOp.DOUBLE.value, "double", "翻倍"):
                for t in targets:
                    if isinstance(t, Unit):
                        t.attack *= 2
                        t.defense *= 2
                        t.max_attack = max(t.max_attack, t.attack)
                        t.max_defense = max(t.max_defense, t.defense)
                        applied.append({"op": op, "target": t.id, "attack": t.attack, "defense": t.defense})
            elif op in (EffectOp.ADD_OPERATION_COST.value, "add_operation_cost", "add_op", "增加行动花费"):
                amount = int(params.get("amount", params.get("value", 1)))
                for t in targets:
                    if isinstance(t, Unit):
                        t.operation_cost = max(0, t.operation_cost + amount)
                        applied.append({"op": op, "target": t.id, "operation_cost": t.operation_cost})
                    elif isinstance(t, Player) and params.get("hand_orders"):
                        # 手牌中的指令获得花费调整（aerial_reconnaissance：-1，至少 1）
                        min_cost = int(params.get("min_cost", 0))
                        for c in t.hand:
                            if getattr(c, "is_order", False) or str(getattr(c, "type", "")).lower() == "order":
                                new_cost = max(min_cost, int(getattr(c, "cost", 0) or 0) + amount)
                                try:
                                    c.cost = new_cost
                                    applied.append({"op": op, "target": getattr(c, "id", "?"), "hand_order_cost": new_cost})
                                except Exception:
                                    pass
            elif op in (EffectOp.SET_OPERATION_COST.value, "set_operation_cost", "set_op", "设置行动花费"):
                amount = max(0, int(params.get("amount", params.get("value", 0))))
                for t in targets:
                    if isinstance(t, Unit):
                        t.operation_cost = amount
                        applied.append({"op": op, "target": t.id, "operation_cost": t.operation_cost})
            elif op in (EffectOp.DESTROY.value, "destroy", "消灭"):
                for t in targets:
                    if isinstance(t, Unit):
                        self.destroy_unit(t, cause=op)
                        applied.append({"op": op, "target": t.id})
            elif op in (EffectOp.DRAW.value, "draw", "抽牌"):
                player_ids = [t.id if isinstance(t, Player) else t for t in targets if (isinstance(t, Player) or (isinstance(t, str) and t in self.players))]
                pid = player_ids[0] if player_ids else params.get("player", source_owner)
                count = params.get("count", params.get("amount", 1))
                if isinstance(count, str) and count.startswith("{"):
                    count = int(context.get(count.strip("{}"), 0))
                count = int(count)
                if params.get("amount_from") == "target_attack":
                    count = int(target.attack) if (target is not None and isinstance(target, Unit)) else 0
                if params.get("amount_from") == "enemy_unit_count":
                    count = len(self.enemy_units(source_owner or self.current_player))
                if params.get("amount_from") == "friendly_keyword_ge_2_count":
                    count = sum(1 for u in self.own_units(source_owner or self.current_player) if len(getattr(u, "abilities", []) or []) >= 2)
                if params.get("amount_from") == "own_distinct_unit_type_count":
                    count = len({u.type for u in self.own_units(source_owner or self.current_player)})
                # 补抽到手牌数 N（4th_brigade_nz：若手牌数小于 3，抽牌直至手牌数为 3）
                if params.get("to_hand_size") is not None:
                    _target_hand = int(params["to_hand_size"])
                    _cur = len(self.players[pid].hand)
                    count = max(0, _target_hand - _cur)
                applied.extend({"op": op, "card": c.id} for c in self.draw(pid, count, only_units=bool(params.get("only_units", False))))
            elif op in (EffectOp.DISCARD.value, "discard", "弃置"):
                pid = params.get("player", source_owner)
                count = int(params.get("count", 1))
                for _ in range(count):
                    if self.players[pid].hand:
                        dc = self.discard_from_hand(pid, 0)
                        applied.append({"op": op, "card": dc.id})
                        self.emit_trigger("friendly_discard", source=source, source_owner=source_owner, target=None, event=Event(kind="friendly_discard", source_owner=source_owner), context={"discarded": dc.id, "player": pid})
            elif op in (EffectOp.DISCARD_NON_UNITS.value, "discard_non_units", "弃置非单位"):
                pid = params.get("player", source_owner)
                moved = []
                for c in list(self.players[pid].hand):
                    if not getattr(c, "is_unit", False):
                        self.players[pid].hand.remove(c)
                        self.players[pid].discard.append(c)
                        moved.append(c.id)
                applied.append({"op": op, "player": pid, "cards": moved})
            elif op in ("discard_name_cards", "弃掉指定名字"):
                # 弃掉手牌中所有指定名字的牌（workers_unite：弃轻步兵）
                pid = params.get("player", source_owner)
                nm = str(params.get("name", ""))
                moved = []
                for c in list(self.players[pid].hand):
                    if c.name == nm:
                        self.players[pid].hand.remove(c)
                        self.players[pid].discard.append(c)
                        moved.append(c.id)
                context["discarded_count"] = len(moved)
                applied.append({"op": op, "player": pid, "cards": moved, "count": len(moved)})
            elif op in (EffectOp.RANDOM_DISCARD.value, "random_discard"):
                player_ids = [t for t in targets if isinstance(t, str) and t in self.players]
                pid = player_ids[0] if player_ids else params.get("player", source_owner)
                count = int(params.get("count", 1))
                cost_le = params.get("cost_le")
                ctype = params.get("type") or params.get("card_type")
                moved: list[str] = []
                for _ in range(count):
                    hand = self.players[pid].hand
                    pool = [c for c in hand if (cost_le is None or int(getattr(c, "cost", 0) or 0) <= int(cost_le)) and (ctype is None or str(getattr(c, "type", "")).lower() == str(ctype).lower())]
                    if pool:
                        idx = self.rng.randrange(len(pool))
                        card = pool[idx]
                        hand.remove(card)
                        self.players[pid].discard.append(card)
                        moved.append(card.id)
                        self.emit_trigger("friendly_discard", source=source, source_owner=source_owner, target=None, event=Event(kind="friendly_discard", source_owner=source_owner), context={"discarded": card.id, "player": pid})
                applied.append({"op": op, "player": pid, "cards": moved, "cost_le": cost_le})
            elif op in (EffectOp.ADD_TO_HAND.value, "add_to_hand", "加入手牌"):
                pid = params.get("player", source_owner)
                card_data = params.get("card")
                if params.get("copy_source") and source is not None:
                    # 复制来源单位加入手牌（thunderbird：复制本体，费用改为 k_cost）
                    from dataclasses import asdict as _asdict
                    card = Card.from_dict(_asdict(source.card) if hasattr(source, "card") else {"id": source.card_id, "name": source.name, "type": source.type, "cost": source.operation_cost, "attack": source.attack, "defense": source.defense, "nation": source.nation})
                    card.token = True
                    card.out_of_deck = True
                    if params.get("k_cost") is not None:
                        card.cost = int(params.get("k_cost"))
                elif isinstance(card_data, Card):
                    card = card_data
                elif isinstance(card_data, dict):
                    card = Card.from_dict(card_data)
                else:
                    card = Card(id=str(params.get("id", "token")), name=str(params.get("name", params.get("id", "token"))), type=str(params.get("type", "order")), rarity=None, token=True)
                ok = self.add_to_hand(pid, card)
                applied.append({"op": op, "card": card.id, "added": ok, "discarded_if_full": not ok})
            elif op in (EffectOp.ADD_TOKEN.value, "add_token", "获得衍生牌"):
                player_ids = [t for t in targets if isinstance(t, str) and t in self.players]
                pid = player_ids[0] if player_ids else params.get("player", source_owner)
                count = params.get("count", 1)
                if isinstance(count, str) and count.startswith("{"):
                    _vars = {"own_reserves_played": int(self.global_state.get("reserves_played", 0))}
                    if isinstance(context, dict):
                        for _k, _v in context.items():
                            if isinstance(_v, int):
                                _vars.setdefault(_k, _v)
                    try:
                        count = int(eval(count.strip("{}"), {"__builtins__": {}}, _vars))
                    except Exception:
                        count = 1
                count = int(count)
                for ci in range(count):
                    if params.get("pool"):
                        # 随机召集：从卡池按过滤条件随机取 1 张（atlantic_convoy / radar_alert）
                        pool_params = dict(params.get("pool") or {})
                        # 相对花费模板："{deployed_cost}-1" → 基于本次部署卡的花费
                        base_cost = int(context.get("deployed_cost", 0) or 0)
                        for k in ("min_cost", "max_cost"):
                            v = pool_params.get(k)
                            if isinstance(v, str) and "{deployed_cost}" in v:
                                try:
                                    expr = v.replace("{deployed_cost}", str(base_cost))
                                    pool_params[k] = int(eval(expr, {"__builtins__": {}}, {}))
                                except Exception:
                                    pool_params.pop(k, None)
                        try:
                            pool_cards = [c for c in load_local_card_pool() if self._card_matches_pool_filter(c, pool_params)]
                        except Exception:
                            pool_cards = []
                        if not pool_cards:
                            applied.append({"op": op, "index": ci, "skipped": "pool_empty"})
                            continue
                        card = self.rng.choice(pool_cards)
                    else:
                        card_data = params.get("card", {"id": params.get("id", "token"), "name": params.get("name", "token"), "type": params.get("type", "order"), "rarity": None, "token": True, "cost": params.get("cost", 0), "attack": params.get("attack", 0), "defense": params.get("defense", 0), "abilities": params.get("abilities", [])})
                        # 上下文覆盖（iosef_stalin_ii：用被返回单位的真实属性生成复制）
                        ov = context.get("card_override") if isinstance(context, dict) else None
                        if isinstance(ov, dict) and ov:
                            card_data = dict(card_data)
                            for k in ("id", "name", "type", "cost", "attack", "defense"):
                                if k in ov:
                                    card_data[k] = ov[k]
                        card = Card.from_dict(card_data)
                        card.token = True; card.rarity = None; card.out_of_deck = True
                    grant = list(params.get("grant_abilities", []))
                    if grant and card.is_unit:
                        card.abilities = list(card.abilities) + [str(x) for x in grant if str(x) not in card.abilities]
                    if card.is_unit and params.get("add_to_board", False):
                        target_line = params.get("line", FRIENDLY_SUPPORT)
                        if target_line == "same_line":
                            # 25th / bp43：召集至来源单位所在线
                            _src_line = None
                            if source is not None and getattr(source, "line", None):
                                _src_line = source.line
                            target_line = _src_line or FRIENDLY_SUPPORT
                        if params.get("second_to_front", False) and ci == 1:
                            # line_of_engagement：第 2 个尽量上前线
                            target_line = FRONT if self.line_has_capacity(pid, FRONT) else FRIENDLY_SUPPORT
                        # 场满不召集（虎猫：支援线满时 token 作废）
                        if not self.line_has_capacity(pid, target_line):
                            applied.append({"op": op, "card": card.id, "index": ci, "skipped": "line_full"})
                            # until_full：召集到满为止，满即停止（no_surrender / the_peoples_army）
                            if params.get("until_full", False):
                                break
                            continue
                        uid = f"u{self.next_unit_seq}"; self.next_unit_seq += 1
                        slot = int(params.get("slot", 0)) + ci if params.get("slot_auto", False) else int(params.get("slot", 0))
                        u = Unit.from_card(card, pid, uid, target_line, slot, self.turn)
                        u.token = True
                        # 召集单位自带回合结束消灭（siberian_transfer / mobile_defense / 6th_airborne）
                        _eot = params.get("end_of_turn_destroy")
                        if _eot:
                            _offset = 1 if str(_eot) == "next_friendly" else 0
                            u.extra["destroy_at_turns"] = int(self.players[pid].turns_started) + _offset
                        self.units.append(u)
                        # front_formation：记录召集的 token，回合结束消灭用
                        _rk = params.get("record_key")
                        if _rk and pid in self.players:
                            self.players[pid].hq_extra[str(_rk)] = uid
                        # 召集广播（211th_basargino：友方单位召集时 +1 攻击和冲击）
                        self.emit_trigger("summon", source=None, source_owner=pid, target=u, event=Event(kind="summon", source_owner=pid), context={"summoned_unit": u, "card": card})
                        # friendly_deploy：召集也响应"部署或召集时"的场上单位效果
                        _fd_ctx2 = {"deployed": uid, "deployed_card": card, "deployed_unit": u}
                        for responder in [x for x in self.units if x.owner == pid and x.id != uid]:
                            for _eff in self.card_effects.get(str(responder.card_id), []):
                                if _eff.trigger == "friendly_deploy":
                                    if not self.condition_matches(_eff.condition, responder, pid, None, event, _fd_ctx2):
                                        continue
                                    applied.extend(self.apply_effect(_eff, source=responder, source_owner=pid, target=None, event=event, context=_fd_ctx2))
                        applied.append({"op": op, "unit": uid, "card": card.id, "index": ci})
                        # whispering_death：若本牌不是最右侧手牌，结束回合
                        if params.get("end_turn_if_not_rightmost", False):
                            _hi = (context or {}).get("hand_index")
                            _hs = (context or {}).get("hand_size")
                            if _hi is not None and _hs and int(_hi) != int(_hs) - 1:
                                applied.append({"op": "end_turn_forced", "reason": "not_rightmost"})
                                self._force_end_turn = True
                    else:
                        # until_full：手牌满即停止（the_peoples_army：手牌拉满轻步兵）
                        if params.get("until_full", False) and len(self.players[pid].hand) >= MAX_HAND:
                            applied.append({"op": op, "index": ci, "skipped": "hand_full"})
                            break
                        self.add_to_hand(pid, card); applied.append({"op": op, "card": card.id, "index": ci})
            elif op in (EffectOp.CHOOSE_RANDOM_CARD_TO_HAND.value, "choose_random_card_to_hand"):
                # Explicit random+choice effect. Pool filter is explicit params; "active/service pool"
                # is a known missing filter and must be supplied by caller/future fix (placeholder).
                pid = params.get("player", source_owner)
                count = int(params.get("count", 3))
                choice = context.get("choice_out")
                if choice is None:
                    choice = context.get("choice")
                if choice is None:
                    choice = params.get("choice")
                pool_cards = params.get("cards")
                if isinstance(pool_cards, list) and pool_cards and isinstance(pool_cards[0], Card):
                    candidates = list(pool_cards)
                elif params.get("from_deck") in ("enemy", "own"):
                    # 从指定玩家卡组取样（night_raid：敌方卡组中的指令复制加入手中）
                    deck_owner = self.other_player(source_owner or self.current_player) if params.get("from_deck") == "enemy" else (source_owner or self.current_player)
                    deck_cards = list(self.players[deck_owner].deck)
                    candidates = [c for c in deck_cards if self._card_matches_pool_filter(c, params)]
                else:
                    try:
                        candidates = [c for c in load_local_card_pool() if self._card_matches_pool_filter(c, params)]
                    except Exception as exc:
                        self.unapplied.append({"effect": asdict(effect), "error": f"card_pool_load:{exc}", "source_owner": source_owner})
                        candidates = []
                # TODO(active_pool): user confirmed this must be filtered to 现役卡池; placeholder currently uses local pool.
                sampled = self.rng.sample(candidates, k=min(count, len(candidates))) if candidates else []
                context["random_choices"] = [c.id for c in sampled]
                applied.append({"op": op, "choices": [c.id for c in sampled], "count": len(sampled), "active_pool_placeholder": True})
                if params.get("auto") and sampled:
                    # 直接随机加入手中，不需要玩家选择（night_raid 等）
                    picked = self.rng.choice(sampled)
                    ok = self.add_to_hand(pid, picked)
                    applied.append({"op": op, "auto": True, "card": picked.id, "added": ok})
                elif choice is None:
                    self.unapplied.append({"effect": asdict(effect), "error": "choice_required", "choices": [c.id for c in sampled], "source_owner": source_owner})
                else:
                    try:
                        idx = int(choice)
                    except Exception:
                        idx = -1
                    if len(sampled) == 1:
                        # 抉择选项序号≠候选序号：只抽 1 张时无论选 1/2 都取唯一的候选
                        idx = 0
                    if idx < 0 or idx >= len(sampled):
                        self.unapplied.append({"effect": asdict(effect), "error": "choice_out_of_range", "choice": choice, "choices": [c.id for c in sampled], "source_owner": source_owner})
                    else:
                        src = sampled[idx]
                        raw = getattr(src, "raw", None)
                        if isinstance(raw, dict) and isinstance(raw.get("raw"), list):
                            picked = card_from_bilikards(str(raw.get("key", src.id)), raw["raw"])
                        elif isinstance(raw, dict) and raw:
                            picked = Card.from_dict(raw)
                        else:
                            picked = Card.from_dict({k: v for k, v in asdict(src).items() if k != "raw"})
                        picked.token = bool(params.get("token", True))
                        picked.rarity = None if picked.token else picked.rarity
                        picked.out_of_deck = True
                        ok = self.add_to_hand(pid, picked)
                        applied.append({"op": "add_to_hand", "card": picked.id, "added": ok, "discarded_if_full": not ok, "choice": idx})
            elif op == "damage_adjacent_enemies":
                # 对相邻敌方目标造成伤害（75mm_field_artillery：本单位攻击时对相邻敌方目标 1 伤）
                amount = int(params.get("amount", params.get("n", 1)))
                if source is not None and isinstance(source, Unit):
                    for t in self.line_units(source.owner if False else self.other_player(source.owner), source.line):
                        if abs(int(getattr(t, "slot", 0)) - int(getattr(source, "slot", 0))) == 1:
                            final = t.apply_damage(amount)
                            applied.append({"op": op, "target": t.id, "damage": final})
                            self.emit_trigger("damage_dealt", source=source, source_owner=source.owner, target=t, event=Event(kind="damage_dealt", source_owner=source.owner, source_id=source.id), context={"amount": final, "target_unit": t, "cause": "effect"})
                            if t.defense <= 0:
                                self.destroy_unit(t, cause=op)
                self.check_victory()

            elif op in (EffectOp.SAME_NAME_BUFF.value, "same_name_buff"):
                # 同名 buff：目标单位 +X+Y，手牌与卡组中所有与目标同名的卡也 +X+Y
                a = int(params.get("attack", 0)); d = int(params.get("defense", 0))
                for t in targets:
                    if isinstance(t, Unit):
                        t.attack += a; t.defense += d; t.max_attack += a; t.max_defense += d
                        applied.append({"op": op, "target": t.id, "attack": a, "defense": d})
                        pid = t.owner
                        nm = t.name
                        pl = self.players.get(pid)
                        if pl is not None:
                            for c in list(pl.hand) + list(pl.deck):
                                if c.name == nm:
                                    c.attack = min(99, c.attack + a); c.defense = min(99, c.defense + d)
                                    c.max_attack = min(99, (c.max_attack or c.attack) + a)
                                    c.max_defense = min(99, (c.max_defense or c.defense) + d)
                                    applied.append({"op": op, "target": c.id, "attack": a, "defense": d, "same_name_in_hand_deck": True})
            elif op in (EffectOp.MARK_CARD_DEPLOY_BUFF.value, "mark_card_deploy_buff"):
                # Draw a card and mark it so that when it deploys it gains params
                # attack/defense/abilities. Pool scope is the local card pool; 现役卡池
                # filtering is an engine-wide TODO. Used by 407 zhukov / 835 promotion.
                pid = params.get("player", source_owner or self.current_player)
                count = int(params.get("count", 1))
                marks = {
                    "attack": max(0, int(params.get("attack", 0))),
                    "defense": max(0, int(params.get("defense", 0))),
                    "abilities": list(params.get("abilities", []) or []),
                }
                pool_params = {k: v for k, v in params.items() if k in ("nation", "rarity", "card_type", "type", "is_unit")}
                candidates = [c for c in load_local_card_pool() if self._card_matches_pool_filter(c, pool_params)]
                for idx in range(count):
                    if not candidates or pid not in self.players:
                        break
                    picked = candidates[self.rng.randrange(len(candidates))]
                    self.players[pid].card_marks.setdefault(picked.id, []).append(dict(marks))
                    added = self.add_to_hand(pid, picked)
                    applied.append({"op": op, "card": picked.id, "marked": True, "marks": marks, "added": added, "discarded_if_full": not added})
                if not candidates:
                    self.unapplied.append({"op": op, "error": "no_matching_card_in_pool", "pool_params": pool_params})
            elif op in ("lose_slots", "lose_command_slots", "失去指挥点槽"):
                amount = int(params.get("amount", params.get("x", 1)))
                # target 显式指定玩家：owner=自己，opponent=对方
                _explicit = params.get("player") or params.get("target_player")
                if not _explicit:
                    if str(effect.target) in ("opponent", "enemy", "enemy_player"):
                        _explicit = self.other_player(source_owner)
                    elif str(effect.target) in ("all_players", "both_players"):
                        _explicit = None
                    else:
                        _explicit = source_owner
                if str(effect.target) in ("all_players", "both_players"):
                    pids = list(self.players.keys())
                else:
                    player_ids = [t for t in targets if isinstance(t, str) and t in self.players]
                    pids = list(dict.fromkeys(player_ids)) or [_explicit]
                for pid in pids:
                    self.players[pid].slots_lost += amount
                    # 同步减少实际可用槽（slots 属性依赖 extra_slots）
                    self.players[pid].extra_slots -= amount
                    applied.append({"op": op, "player": pid, "slots_lost": self.players[pid].slots_lost, "slots": self.players[pid].slots})
                    # 失去指挥点槽广播（日本炸槽体系：e13a_jake / 5th_regiment / 38th_independent 等）
                    self.emit_trigger("lose_slots", source=None, source_owner=pid, target=None,
                                      event=Event(kind="lose_slots", source_owner=pid),
                                      context={"amount": amount, "player": pid,
                                               "total_lost": self.players[pid].slots_lost})
            elif op in (EffectOp.ADD_EXTRA_SLOTS.value, "add_extra_slots", "额外槽数", "增加槽数"):
                amount = int(params.get("amount", params.get("x", 1)))
                player_ids = [t for t in targets if isinstance(t, str) and t in self.players]
                pids = list(dict.fromkeys(player_ids)) or [params.get("player", source_owner)]
                for pid in pids:
                    self.players[pid].extra_slots += amount
                    applied.append({"op": op, "player": pid, "extra_slots": self.players[pid].extra_slots, "slots": self.players[pid].slots})
            elif op in (EffectOp.ADD_K.value, "add_k", "增加指挥点"):
                pid = params.get("player", source_owner)
                amount = params.get("amount", 1)
                if isinstance(amount, str) and amount.startswith("{"):
                    amount = int(context.get(amount.strip("{}"), 0))
                amount = int(amount)
                self.players[pid].k += amount
                applied.append({"op": op, "player": pid, "k": self.players[pid].k})
            elif op in (EffectOp.SET_K.value, "set_k"):
                pid = params.get("player", source_owner)
                self.players[pid].k = int(params.get("amount", params.get("value", 0)))
                applied.append({"op": op, "player": pid, "k": self.players[pid].k})
            elif op in (EffectOp.MORALE.value, "morale", "士气伤害"):
                pid = params.get("player", source_owner)
                self.trigger_morale(pid)
                applied.append({"op": op, "player": pid})
            elif op in (EffectOp.SUPPRESS.value, "suppress", "压制"):
                for t in targets:
                    if isinstance(t, Unit):
                        # 「无法撤退或被抑制」的"抑制"=压制(suppressed)，挡压制；「无法被抑制」单独也挡
                        if t.has("无法被抑制") or t.has("无法撤退或被抑制"):
                            applied.append({"op": op, "target": t.id, "immune": "no_suppress"})
                            continue
                        t.suppressed = True
                        t.extra.setdefault("suppressed_since", self.turn)
                        self.emit_trigger("unit_suppressed", source=source, source_owner=source_owner, target=t, event=Event(kind="unit_suppressed", source_owner=source_owner, source_id=source.id if isinstance(source, Unit) else None), context={"target_unit": t, "cause": op})
                        if params.get("mark"):
                            t.raw["sexton_pin"] = True
                        applied.append({"op": op, "target": t.id})
            elif op in (EffectOp.UNPIN.value, "unpin", "解除压制", "移除压制"):
                for t in targets:
                    if isinstance(t, Unit):
                        t.suppressed = False
                        t.extra.pop("suppressed_since", None)
                        applied.append({"op": op, "target": t.id})
            elif op in (EffectOp.INHIBIT.value, "inhibit", "抑制"):
                for t in targets:
                    if isinstance(t, Unit):
                        # 抑制（inhibit）只被「无法被抑制」挡；「无法撤退或被抑制」的"抑制"是压制(suppressed)，不挡 inhibit
                        if t.has("无法被抑制"):
                            applied.append({"op": op, "target": t.id, "immune": "no_inhibit"})
                            continue
                        t.clear_all_effects_for_inhibit(); applied.append({"op": op, "target": t.id})
            elif op in (EffectOp.GRANT.value, "grant", "获得"):
                ability = str(params.get("ability", params.get("name", "")))
                ability2 = params.get("grant2")
                for t in targets:
                    if isinstance(t, Card):
                        # 手牌中的卡获得关键词（deep_operation：手牌轻步兵获闪击）
                        if ability not in (t.abilities or []):
                            t.abilities = list(t.abilities or []) + [ability]
                        if ability2 and ability2 not in (t.abilities or []):
                            t.abilities = list(t.abilities or []) + [ability2]
                        applied.append({"op": op, "card": t.id, "ability": ability})
                        continue
                    if isinstance(t, Unit):
                        only_cards = params.get("only_cards_in")
                        if only_cards and str(t.card_id).lower() not in [str(x).lower() for x in only_cards]:
                            continue
                        only_types = params.get("only_types_in")
                        if only_types and str(t.type).lower() not in [str(x).lower() for x in only_types]:
                            continue
                        if ability not in t.abilities:
                            t.abilities.append(ability)
                        if ability2 and ability2 not in t.abilities:
                            t.abilities.append(ability2)
                        applied.append({"op": op, "target": t.id, "ability": ability, **({"ability2": ability2} if ability2 else {})})
            elif op in (EffectOp.REMOVE_ABILITY.value, "remove_ability"):
                ability = str(params.get("ability", params.get("name", "")))
                for t in targets:
                    if isinstance(t, Unit):
                        t.abilities = [a for a in t.abilities if a != ability]; applied.append({"op": op, "target": t.id, "ability": ability})
            elif op in (EffectOp.RETREAT.value, "retreat", "撤退"):
                for t in targets:
                    if isinstance(t, Unit):
                        if t.has("无法撤退") or t.has("无法撤退或被抑制"):
                            applied.append({"op": op, "target": t.id, "immune": "no_retreat_inhibit"})
                            continue
                        self.retreat(t); applied.append({"op": op, "target": t.id})
            elif op in (EffectOp.RETURN_TO_HAND.value, "return_to_hand", "返回手牌"):
                for t in targets:
                    if isinstance(t, Unit):
                        # 返回手牌用卡池原始面板：属性值、效果全部刷新（被移除再返回同理）
                        # 被收缴标记保留：被收缴的单位返回手牌后仍是被收缴状态
                        fresh = self.fresh_card_for(t.card_id)
                        back = fresh if fresh is not None else self.card_for_unit(t)
                        if t.salvaged and back is not None:
                            back.salvaged = True
                        self.remove_unit(t)
                        # 召集衍生牌（t70_b-1/t34_1942_b-1）：返回手牌后下个友方回合结束弃置（必发，不受芬兰男孩拦截）
                        if str(t.card_id) in ("t70_b-1", "t34_1942_b-1") and back is not None:
                            back.extra = dict(getattr(back, "extra", {}) or {})
                            back.extra["token_returned_discard"] = {"turn": self.turn, "owner": t.owner}
                        self.add_to_hand(t.owner, back)
                        applied.append({"op": op, "target": t.id})
                        # 被返回手中广播（iosef_stalin_ii「被返回手中时，召集 1 个复制」）
                        self.emit_trigger("return_to_hand", source=None, source_owner=t.owner, target=None, event=Event(kind="return_to_hand", source_owner=t.owner), context={"returned": t.card_id, "unit_name": t.name, "line": t.line})
                        # iosef_stalin_ii：返回手中后召集 1 个复制（需要在移除前记录属性）
                        for eff in self.card_effects.get(t.card_id, []):
                            if eff.trigger == "return_to_hand" and eff.op == "add_token":
                                tok = dict(eff.params.get("card", {}))
                                tok["id"] = t.card_id; tok["name"] = t.name; tok["type"] = t.type
                                tok["cost"] = t.kredits; tok["attack"] = t.attack; tok["defense"] = t.max_defense
                                line = t.line
                                owner = t.owner
                                self.apply_effect(eff, source=None, source_owner=owner, target=None, context={"returned": t.card_id, "card_override": tok, "line": line})
            elif op in ("exile_until_source_leaves", "放逐至来源离开"):
                # 仙台联队「部署：放逐 1 个敌方单位，直到仙台联队离开战场」
                for t in targets:
                    if isinstance(t, Unit):
                        self.remove_unit(t)
                        if isinstance(source, Unit):
                            source._exiled_units = getattr(source, "_exiled_units", []) + [t]
                            applied.append({"op": op, "target": t.id})
                        else:
                            applied.append({"op": op, "target": t.id, "note": "no_source_unit_permanent"})
            elif op in (EffectOp.TRANSFORM.value, "transform", "转换"):
                for t in targets:
                    if isinstance(t, Unit):
                        new_card = Card.from_dict(params.get("card", params.get("to", {})))
                        self.transform(t, new_card); applied.append({"op": op, "target": t.id})
            elif op in (EffectOp.REVEAL.value, "reveal", "明牌", "揭示"):
                for t in targets:
                    if isinstance(t, Unit):
                        # 揭示是保密计划这类卡的唯一作用，不受隐蔽保护拦截
                        t.revealed = True; t.concealed = False; applied.append({"op": op, "target": t.id})
                    elif t in self.players:
                        for c in self.players[t].hand:
                            c.raw["明牌"] = True; c.raw["revealed"] = True
                        applied.append({"op": op, "target": t})
            elif op in (EffectOp.CONCEAL.value, "conceal", "隐蔽"):
                for t in targets:
                    if isinstance(t, Unit):
                        t.concealed = True; t.revealed = False; applied.append({"op": op, "target": t.id})
            elif op in (EffectOp.ADD_TO_DECK_TOP.value, "add_to_deck_top"):
                for t in targets:
                    if isinstance(t, Unit):
                        owner = t.owner
                        # 洗入卡组用卡池原始面板：属性值、效果全部刷新；被收缴标记保留
                        fresh = self.fresh_card_for(t.card_id)
                        card = fresh if fresh is not None else self.card_for_unit(t)
                        if t.salvaged and card is not None:
                            card.salvaged = True
                        self.remove_unit(t)
                        self.players[owner].deck.insert(0, card)
                        applied.append({"op": op, "target": t.id, "owner": owner})
            elif op in (EffectOp.ADD_CARD_TO_DECK.value, "add_card_to_deck"):
                player_ids = [t for t in targets if isinstance(t, str) and t in self.players]
                pid = player_ids[0] if player_ids else params.get("player", source_owner)
                count = int(params.get("count", 1))
                for ci in range(count):
                    card_data = params.get("card")
                    if isinstance(card_data, Card):
                        card = card_data
                    elif isinstance(card_data, dict):
                        card = Card.from_dict(card_data)
                    else:
                        card = Card(id=str(params.get("id", "token")), name=str(params.get("name", params.get("id", "token"))), type=str(params.get("type", "order")), rarity=None, token=True)
                    if params.get("random_pos", False):
                        pos = self.rng.randrange(len(self.players[pid].deck) + 1)
                        self.players[pid].deck.insert(pos, card)
                    elif params.get("bottom", False):
                        self.players[pid].deck.append(card)
                    else:
                        self.players[pid].deck.insert(0, card)
                applied.append({"op": op, "player": pid, "card": card.id, "count": count, "bottom": bool(params.get("bottom", False)), "random_pos": bool(params.get("random_pos", False))})
            elif op in (EffectOp.RANDOM_HAND_TO_DECK_TOP.value, "random_hand_to_deck_top"):
                pid = params.get("player", self.other_player(source_owner))
                p = self.players[pid]
                count = int(params.get("amount", 1))
                moved: list[str] = []
                for _ in range(count):
                    if not p.hand:
                        break
                    idx = self.rng.randrange(len(p.hand))
                    card = p.hand.pop(idx)
                    p.deck.insert(0, card)
                    moved.append(card.id)
                applied.append({"op": op, "player": pid, "cards": moved})
            elif op in (EffectOp.VETERAN.value, "veteran", "老兵"):
                for t in targets:
                    if isinstance(t, Unit):
                        self.make_veteran(t); applied.append({"op": op, "target": t.id})
            elif op in (EffectOp.FORECAST.value, "forecast", "预报"):
                # 抉择卡选预报：挂起预报状态让玩家选方向/天气牌，不直接抽
                pid = params.get("player", source_owner)
                direction = params.get("direction", WEATHER_DIRECTIONS[0])
                if params.get("choose_index") is not None or params.get("immediate"):
                    chosen = self.forecast(pid, direction, int(params.get("choose_index", 0)))
                    applied.append({"op": op, "player": pid, "card": chosen.id})
                else:
                    self.pending_forecast = {"player": pid, "stage": "direction", "direction": direction}
                    applied.append({"op": op, "player": pid, "pending": True})
            elif op in (EffectOp.WEATHER.value, "weather", "天气"):
                pid = params.get("player", source_owner)
                card = Card.from_dict(params.get("card", {"id": params.get("id", "weather"), "name": params.get("name", "weather"), "type": "weather", "rarity": None, "token": True, "cost": params.get("cost", 0), "weather_direction": params.get("direction")}))
                if self.can_use_weather(pid, card):
                    self.players[pid].discard.append(card)
                    applied.append({"op": op, "card": card.id})
            elif op in (EffectOp.COPY.value, "copy", "复制"):
                for t in targets:
                    if isinstance(t, Unit):
                        # 复制老兵单位得到新兵形态（去掉 _vet 后缀）
                        _csrc = t.card_id
                        _cname = t.name
                        if str(_csrc).endswith("_vet"):
                            _recruit_id = str(_csrc)[:-4]
                            _pool = None
                            try:
                                _pool = load_local_card_pool()
                            except Exception:
                                _pool = None
                            _base = next((c for c in _pool if c.id == _recruit_id), None) if _pool else None
                            if _base is not None:
                                clone = Card(id=_base.id, name=_base.name, type=_base.type, nation=_base.nation, rarity=None, token=True, cost=_base.cost, attack=_base.attack, defense=_base.defense, abilities=list(_base.abilities), effects=list(_base.effects))
                                self.add_to_hand(source_owner, clone); applied.append({"op": op, "target": t.id, "veteran_copy_as_recruit": True})
                                continue
                        clone = Card(id=_csrc, name=_cname, type=t.type, nation=t.nation, rarity=None, token=True, cost=t.extra.get("cost", 0), attack=t.max_attack, defense=t.max_defense, abilities=list(t.abilities), effects=list(t.effects), salvaged=t.salvaged)
                        self.add_to_hand(source_owner, clone); applied.append({"op": op, "target": t.id})
            elif op in (EffectOp.SALVAGE.value, "salvage", "收缴"):
                for t in targets:
                    if isinstance(t, Unit):
                        # 收缴老兵单位得到新兵形态（去掉 _vet 后缀）
                        _sid, _sname = t.card_id, t.name
                        if str(_sid).endswith("_vet"):
                            _rid = str(_sid)[:-4]
                            try:
                                _rb = next((c for c in load_local_card_pool() if c.id == _rid), None)
                            except Exception:
                                _rb = None
                            if _rb is not None:
                                _sid, _sname = _rb.id, _rb.name
                        clone = Card(id=_sid, name=_sname, type=t.type, nation=source_owner and self.players[source_owner].nation or t.nation, rarity=None, token=True, cost=min(3, t.extra.get("cost", 3)), attack=1, defense=1, abilities=list(t.abilities), effects=list(t.effects), salvaged=True)
                        self.add_to_hand(source_owner, clone); applied.append({"op": op, "target": t.id})
            elif op in ("copy_self_to_hand", "复制自身到手牌"):
                # 442nd_infantry_regiment：亡计敌方回合把本单位复制加入手牌
                if source is not None:
                    cd = self.card_for_unit(source)
                    if cd is not None:
                        if isinstance(cd, dict):
                            c = Card.from_dict(dict(cd))
                        else:
                            c = Card.from_dict({"id": cd.id, "name": cd.name, "type": cd.type, "cost": cd.cost,
                                                "attack": cd.attack, "defense": cd.defense,
                                                "abilities": list(cd.abilities or [])})
                        c.token = True; c.out_of_deck = True
                        self.add_to_hand(source_owner, c)
                        applied.append({"op": op, "card": c.id})
            elif op in ("random_spawn", "随机召集"):
                # kokuras_sword：从卡池按过滤条件随机召集
                pool_params = dict(params.get("pool") or {})
                try:
                    pool_cards = [c for c in load_local_card_pool() if self._card_matches_pool_filter(c, pool_params)]
                except Exception:
                    pool_cards = []
                if not pool_cards:
                    applied.append({"op": op, "skipped": "pool_empty"})
                else:
                    card = self.rng.choice(pool_cards)
                    card_data = {"id": card.id, "name": card.name, "type": card.type, "rarity": None,
                                 "token": True, "cost": card.cost, "attack": card.attack, "defense": card.defense,
                                 "abilities": list(card.abilities or [])}
                    if params.get("grant_this_effect", False):
                        # 继承触发单位的亡计效果
                        if source is not None:
                            _de = [e2 for e2 in self.card_effects.get(str(source.card_id), []) if e2.trigger in ("death", "on_death", "亡计")]
                            card_data["effects"] = [asdict(e2) for e2 in _de]
                    uid = f"u{self.next_unit_seq}"; self.next_unit_seq += 1
                    target_line = params.get("line", FRIENDLY_SUPPORT)
                    if self.line_has_capacity(source_owner, target_line):
                        u = Unit.from_card(Card.from_dict(card_data), source_owner, uid, target_line, 0, self.turn)
                        self.units.append(u)
                        applied.append({"op": op, "unit": uid, "card": card.id})
            elif op in ("lose_k", "失去指挥点"):
                pid = params.get("player", source_owner)
                amount = params.get("amount", 1)
                if isinstance(amount, str) and amount.startswith("{"):
                    amount = int(context.get(amount.strip("{}"), 0))
                self.players[pid].k = max(0, int(self.players[pid].k) - int(amount))
                applied.append({"op": op, "player": pid, "k": self.players[pid].k})
            elif op in ("return_random_hand_to_deck_top", "随机手牌回卡组顶"):
                # pby_catalina：随机 1 张手牌放回卡组顶
                pid = params.get("player", source_owner)
                p = self.players[pid]
                if p.hand:
                    c = self.rng.choice(list(p.hand))
                    p.hand.remove(c)
                    p.deck.insert(0, c)
                    applied.append({"op": op, "card": c.id})
                else:
                    applied.append({"op": op, "skipped": "hand_empty"})
            elif op in ("copy_self_cost_n_to_hand", "复制等费自身到手牌"):
                # supply_chain：被弃掉时将 2 张花费为 1 的复制加入手牌
                if source is not None:
                    cd = self.card_for_unit(source) if isinstance(source, Unit) else source
                    cost = int(params.get("cost", getattr(cd, "cost", 0)))
                    n = int(params.get("count", 1))
                    for _ in range(n):
                        if isinstance(cd, dict):
                            c = Card.from_dict(dict(cd))
                        else:
                            c = Card.from_dict({"id": cd.id, "name": cd.name, "type": cd.type, "cost": cd.cost,
                                                "attack": cd.attack, "defense": cd.defense,
                                                "abilities": list(cd.abilities or [])})
                        c.cost = cost; c.token = True; c.out_of_deck = True
                        self.add_to_hand(source_owner, c)
                    applied.append({"op": op, "card": getattr(cd, "id", "?"), "count": n})
            elif op in ("no_heal_global", "全局无法修复"):
                # tottori_regiment：所有单位无法被修复
                self.global_state["no_heal"] = True
                applied.append({"op": op})
            elif op in ("remove_all_units", "移除所有单位"):
                # depths_of_winter：移除所有单位，等量轻步兵召集至同一阵线
                removed = list(self.units)
                _line_counts = {}
                for u in removed:
                    key = (u.owner, u.line)
                    _line_counts[key] = _line_counts.get(key, 0) + 1
                    self.destroy_unit(u, cause="removed_by_order")
                context["removed_units"] = len(removed)
                context["removed_line_counts"] = _line_counts
                applied.append({"op": op, "count": len(removed)})
            elif op in ("add_random_mix_to_hand", "随机混合加入手牌"):
                # irregular_recruits：随机将总计 N 张“轻步兵”和/或“爆破”加入手中
                total = int(params.get("total", 1))
                cards_def = list(params.get("pool") or [])
                picked = []
                for _ in range(total):
                    if not cards_def:
                        break
                    cd = self.rng.choice(cards_def)
                    c = Card.from_dict(dict(cd))
                    c.token = True; c.out_of_deck = True
                    self.add_to_hand(source_owner, c)
                    picked.append(c.id)
                context["mixed_picked"] = picked
                applied.append({"op": op, "cards": picked, "total": len(picked)})
            elif op in ("mud_lock", "泥泞"):
                # 下个敌方回合所有陆军无法攻击（mud 泥泞）
                pid = source_owner or self.current_player
                enemy = self.other_player(pid)
                # 敌方下个回合 = 敌方 turns_started + 1
                lock_turn = int(self.players[enemy].turns_started) + 1
                self.global_state["mud_lock_until_turn"] = lock_turn
                self.global_state["mud_lock_victim"] = enemy
                applied.append({"op": op, "lock_until_turn": lock_turn, "victim": enemy})
            elif op in (EffectOp.MOUNTAIN.value, "mountain", "山地"):
                for t in targets:
                    if isinstance(t, Unit):
                        t.attack += 1; t.defense += 1; t.max_attack += 1; t.max_defense += 1; applied.append({"op": op, "target": t.id})
            elif op in (EffectOp.MOBILIZE.value, "mobilize", "动员"):
                # 具体效果依卡面；这里仅记录触发，不伪造。
                applied.append({"op": op, "note": "具体效果依卡面；需要卡面 effects"})
            elif op in (EffectOp.MOVE_TO_LINE.value, "move_to_line", "移至前线"):
                line = str(params.get("line", FRONT))
                for t in targets:
                    if isinstance(t, Unit):
                        # 容量与前线控制权校验（do_18g：其他友方单位部署时移至前线）
                        if not self.line_has_capacity(t.owner, line, exclude_id=t.id):
                            applied.append({"op": op, "target": t.id, "skipped": "line_full", "line": line})
                            continue
                        if line == FRONT and self.front_controller not in (None, t.owner):
                            applied.append({"op": op, "target": t.id, "skipped": "front_controlled_by_enemy"})
                            continue
                        if t.suppressed or t.inhibited:
                            applied.append({"op": op, "target": t.id, "skipped": "suppressed_or_inhibited"})
                            continue
                        slot = len([u for u in self.units if u.owner == t.owner and u.line == line and u.id != t.id])
                        t.line = line; t.slot = slot; t.attacked = False; t.moved = True
                        self._refresh_front_controller()
                        applied.append({"op": op, "target": t.id, "line": line})
            elif op in (EffectOp.REMOVE_ABILITIES.value, "remove_abilities", "失去能力"):
                abilities = [str(x) for x in (params.get("abilities") or [])]
                for t in targets:
                    if isinstance(t, Unit):
                        t.abilities = [a for a in t.abilities if a not in abilities]
                        applied.append({"op": op, "target": t.id, "abilities": abilities})
                    elif isinstance(t, Player) or (isinstance(t, str) and t in self.players):
                        # 手牌级：让所有友方手牌失去指定能力（配给制）
                        pl = self.players[t] if isinstance(t, str) else t
                        changed = 0
                        for c in pl.hand:
                            before = list(c.abilities)
                            c.abilities = [a for a in c.abilities if a not in abilities]
                            if c.abilities != before:
                                changed += 1
                        applied.append({"op": op, "target": t if isinstance(t, str) else t.id, "hand_cards_changed": changed, "abilities": abilities})
            elif op in (EffectOp.IMMUNE_THIS_TURN.value, "immune_this_turn", "本回合免疫"):
                for t in targets:
                    if isinstance(t, Unit):
                        t.extra["_immune_until_turn"] = self.turn
                        applied.append({"op": op, "target": t.id, "until_turn": self.turn})
            elif op in (EffectOp.DRAW_FILTERED.value, "draw_filtered", "抽符合条件的牌"):
                pid = source_owner or self.current_player
                p = self.players[pid]
                count = int(params.get("amount", 1))
                names = [str(x) for x in (params.get("name_in") or [])]
                name_contains = [str(x).lower() for x in (params.get("name_contains") or [])]
                keywords = [str(x) for x in (params.get("keyword_in") or [])]
                types = [str(x).lower() for x in (params.get("type_in") or [])]
                drawn: list[str] = []
                keep_going = True
                while keep_going and len(drawn) < count:
                    idx = next((i for i, c in enumerate(p.deck) if self._card_matches_draw_filter(c, names, name_contains, keywords, types)), None)
                    if idx is None:
                        keep_going = False
                        break
                    card = p.deck.pop(idx)
                    ok_add = self.add_to_hand(pid, card)
                    drawn.append(card.id)
                    if not ok_add:
                        p.discard.append(card)
                applied.append({"op": op, "player": pid, "cards": drawn, "count": len(drawn)})
            elif op in ("draw_unit_copy", "抽单位并复制"):
                # 抽 N 张单位，并将每张的复制加入手牌（parade 阅兵）
                pid = source_owner or self.current_player
                p = self.players[pid]
                count = int(params.get("count", 1))
                got: list[str] = []
                while len(got) < count:
                    idx = next((i for i, c in enumerate(p.deck) if c.is_unit), None)
                    if idx is None:
                        break
                    card = p.deck.pop(idx)
                    ok_add = self.add_to_hand(pid, card)
                    if not ok_add:
                        p.discard.append(card)
                    got.append(card.id)
                    # 复制加入手牌（手满则弃置）
                    dup = Card.from_dict({"id": card.id, "name": card.name, "type": card.type, "nation": card.nation,
                                          "rarity": card.rarity, "cost": card.cost, "attack": card.attack,
                                          "defense": card.defense, "abilities": list(card.abilities)})
                    dup.token = card.token
                    ok_dup = self.add_to_hand(pid, dup)
                    if not ok_dup:
                        p.discard.append(dup)
                applied.append({"op": op, "player": pid, "cards": got, "count": len(got)})
            elif op in (EffectOp.DESTROY_COST_PARITY.value, "destroy_cost_parity", "消灭奇偶花费"):
                parity = str(params.get("parity", "odd")).lower()
                doomed = [u for u in list(self.units) if (int(u.extra.get("cost", u.attack + u.defense and 0) or 0) % 2 == (1 if parity == "odd" else 0))]
                # cost 从卡表取：extra["cost"] 不一定有，改用 card_for_unit
                doomed = []
                for u in list(self.units):
                    c = self.card_for_unit(u)
                    cst = int(getattr(c, "cost", 0) or 0)
                    if cst % 2 == (1 if parity == "odd" else 0):
                        doomed.append(u)
                for u in doomed:
                    self.destroy_unit(u, cause=op)
                applied.append({"op": op, "parity": parity, "targets": [u.id for u in doomed]})
            elif op in (EffectOp.BOTH_PLAYERS_TWICE.value, "both_players_twice", "双方进行两次"):
                # 妥协 1：双方各进行两次（从各自卡组顶抽 2 张；手牌满自动弃置）
                total_drawn: list[str] = []
                for pid in list(self.players.keys()):
                    for _ in range(2):
                        for c in self.draw(pid, count=1, trigger_morale=True):
                            total_drawn.append(c.id)
                applied.append({"op": op, "drawn": total_drawn})
            elif op in (EffectOp.CHOICE_BOTH_IF_CONDITION.value, "choice_both_if_condition", "两项都触发"):
                # 突击战术：若有攻击力不小于 4 的友方单位，把两个分支都执行一遍
                cond_name = str(params.get("condition", ""))
                if self._condition_value(cond_name, source_owner):
                    for extra_eff in self.card_effects.get(str((context or {}).get("card_id") or (source.card_id if source else "")) or "", []):
                        if extra_eff.condition.get("choice") in (0, 1) and extra_eff.trigger in ("order", "deploy"):
                            applied.extend(self.apply_effect(extra_eff, source=source, source_owner=source_owner, target=target, event=event, context=context))
                    applied.append({"op": op, "condition": cond_name, "both": True})
                else:
                    applied.append({"op": op, "condition": cond_name, "both": False})
            elif op in (EffectOp.DRAW_GRANT.value, "draw_grant", "抽牌并获得能力"):
                # 抽卡组顶符合条件的牌，并给抽到的牌加能力（妇女预备队 c1：抽单位+伏击冲击）
                pid = source_owner or self.current_player
                p = self.players[pid]
                count = int(params.get("amount", 1))
                keywords = [str(x) for x in (params.get("abilities") or [])]
                only_units = bool(params.get("only_units", False))
                drawn: list[str] = []
                keep_going = True
                while keep_going and len(drawn) < count:
                    idx = next((i for i, c in enumerate(p.deck) if (not only_units or c.is_unit)), None)
                    if idx is None:
                        break
                    card = p.deck.pop(idx)
                    for kw in keywords:
                        if kw not in card.abilities:
                            card.abilities.append(kw)
                    ok = self.add_to_hand(pid, card)
                    drawn.append(card.id)
                    if not ok:
                        p.discard.append(card)
                applied.append({"op": op, "player": pid, "cards": drawn, "granted": keywords})
            elif op in ("hq_defense_gain_from_damage", "造成伤害回防"):
                # 菲亚特 G.50：本单位造成伤害时，使友方总部获得同等防御力
                pid = source_owner or self.current_player
                if pid in self.players:
                    amount = int((context or {}).get("damage_amount", 0) or 0)
                    if amount > 0:
                        p = self.players[pid]
                        p.hq_defense = min(p.max_hq_defense, p.hq_defense + amount)
                        applied.append({"op": op, "player": pid, "gain": amount, "hq_defense": p.hq_defense})
                    else:
                        applied.append({"op": op, "skipped": "no_amount"})
            elif op in ("hq_defense_gain_from_damage_taken", "受到伤害回防"):
                # 步兵第 461 团：本单位受到伤害时，使友方总部获得等量防御力
                pid = source_owner or self.current_player
                if pid in self.players:
                    amount = int((context or {}).get("damage_amount", 0) or 0)
                    if amount > 0:
                        p = self.players[pid]
                        p.hq_defense = min(p.max_hq_defense, p.hq_defense + amount)
                        applied.append({"op": op, "player": pid, "gain": amount, "hq_defense": p.hq_defense})
                    else:
                        applied.append({"op": op, "skipped": "no_amount"})
            elif op in ("draw_top_choice", "卡组顶选抽"):
                # 战利品/三号坦克H：看卡组顶 N 张，选 1 张抽走，其余置底
                pid = source_owner or self.current_player
                p = self.players[pid]
                count = int(params.get("count", 3))
                pick = int(params.get("pick", 1))
                top = p.deck[:count]
                if not top:
                    applied.append({"op": op, "skipped": "deck_empty"})
                else:
                    # 无 UI 挂起：默认选第 1 张（可由外部 context 指定 pick_index）
                    idx = int((context or {}).get("pick_index", 0)) % len(top)
                    chosen = top[idx]
                    rest = [c for i, c in enumerate(top) if i != idx]
                    p.deck = rest + p.deck[count:]
                    ok = self.add_to_hand(pid, chosen)
                    applied.append({"op": op, "picked": chosen.id, "added": ok, "bottom": [c.id for c in rest]})
            elif op in ("enemy_turn_lock", "敌方回合锁"):
                # 希佩尔/U-48：下个敌方回合敌方无法抽牌/加槽/部署
                pid = source_owner or self.current_player
                enemy = self.other_player(pid)
                lock = self.global_state.setdefault("enemy_turn_lock", {})
                lock[enemy] = {
                    "no_draw": bool(params.get("no_draw")),
                    "no_k_slot": bool(params.get("no_k_slot")),
                    "no_deploy": bool(params.get("no_deploy")),
                    "turn": int(self.players[enemy].turns_started) + 1,
                }
                applied.append({"op": op, "victim": enemy, **lock[enemy]})
            elif op in ("discard_choice", "选择弃牌"):
                # 权衡/骤雨：抽完后选 1 张手牌弃掉（无 UI 时弃最后 1 张，可由 context 指定）
                pid = source_owner or self.current_player
                p = self.players[pid]
                amount = int(params.get("amount", 1))
                for _ in range(amount):
                    if not p.hand:
                        break
                    idx = int((context or {}).get("discard_index", len(p.hand) - 1)) % len(p.hand)
                    card = p.hand.pop(idx)
                    p.discard.append(card)
                    applied.append({"op": op, "discarded": card.id})
            elif op in ("operation_cost_gain", "行动花费获得"):
                # Bf 110/四号J：攻击后获得 +1 行动花费（临时，回合结束清）
                if isinstance(source, Unit):
                    amount = int(params.get("amount", 1))
                    source.operation_cost += amount
                    buffs = source.extra.setdefault("_temp_buffs", [])
                    buffs.append({"operation_cost": amount})
                    applied.append({"op": op, "unit": source.id, "operation_cost": source.operation_cost})
            elif op in ("copy_friendly_front", "复制友方前线"):
                # 包围：召集前线 1 个花费≤3 的友方单位的复制，获得闪击
                pid = source_owner or self.current_player
                p = self.players[pid]
                max_cost = int(params.get("max_cost", 99))
                cands = [u for u in self.own_units(pid) if u.line == FRONT and int((self.card_for_unit(u)).cost or 0) <= max_cost]
                if not cands:
                    applied.append({"op": op, "skipped": "no_candidate"})
                else:
                    src_u = cands[int((context or {}).get("copy_index", 0)) % len(cands)]
                    base = self.card_for_unit(src_u)
                    new_card = Card(id=base.id, name=base.name, type=base.type, nation=base.nation,
                                    rarity=None, token=True, cost=base.cost, attack=base.attack, defense=max(1, base.defense),
                                    abilities=list(base.abilities), out_of_deck=True)
                    for ab in (params.get("grant_abilities") or []):
                        if ab not in new_card.abilities:
                            new_card.abilities.append(ab)
                    uid = f"u{self.next_unit_seq}"
                    self.next_unit_seq += 1
                    slot = self._resolve_deploy_slot(pid, FRIENDLY_SUPPORT, None, 0)
                    unit = Unit(id=uid, card_id=new_card.id, name=new_card.name, owner=pid, nation=new_card.nation, type=new_card.type,
                                line=FRIENDLY_SUPPORT, slot=slot,
                                attack=new_card.attack, defense=max(1, new_card.defense), max_attack=new_card.attack, max_defense=new_card.defense,
                                abilities=list(new_card.abilities), effects=[], extra={"cost": new_card.cost})
                    self.units.append(unit)
                    self._refresh_front_controller()
                    applied.append({"op": op, "unit": uid, "card": new_card.id})
            elif op in ("draw_until_hand_equal", "抽到手牌相同"):
                # 恩尼格玛：抽到友方手牌数与敌方相同
                pid = source_owner or self.current_player
                p = self.players[pid]
                enemy = self.other_player(pid)
                drawn = []
                while len(p.hand) < len(self.players[enemy].hand) and p.deck:
                    card = p.deck.pop(0)
                    if self.add_to_hand(pid, card):
                        drawn.append(card.id)
                    else:
                        p.discard.append(card)
                applied.append({"op": op, "player": pid, "drawn": drawn})
            elif op in ("deploy_deck_top", "部署卡组顶"):
                # 西方盟友：将卡组顶的 1 张符合条件的单位加入支援阵线
                pid = source_owner or self.current_player
                p = self.players[pid]
                exclude = str(params.get("nation_exclude", "") or "")
                picked = None
                while p.deck:
                    cand = p.deck.pop(0)
                    if exclude and str(cand.nation).lower() == exclude.lower():
                        p.discard.append(cand)
                        continue
                    picked = cand
                    break
                if picked is None:
                    applied.append({"op": op, "skipped": "deck_empty"})
                else:
                    uid = f"u{self.next_unit_seq}"
                    self.next_unit_seq += 1
                    line = str(params.get("line", FRIENDLY_SUPPORT))
                    slot = self._resolve_deploy_slot(pid, line, None, 0)
                    unit = Unit(id=uid, card_id=picked.id, name=picked.name, owner=pid, nation=picked.nation, type=picked.type,
                                line=line, slot=slot,
                                attack=picked.attack, defense=max(1, picked.defense), max_attack=picked.attack, max_defense=picked.defense,
                                abilities=list(picked.abilities), effects=[], extra={"cost": picked.cost})
                    self.units.append(unit)
                    self._refresh_front_controller()
                    applied.append({"op": op, "unit": uid, "card": picked.id})
            elif op in ("next_turn_bonus", "下回合奖励"):
                # 帝国银行：下个友方回合获得 5 指挥点，且无法使用指令
                pid = source_owner or self.current_player
                bonus = self.global_state.setdefault("next_turn_bonus", {})
                bonus[pid] = {"k": int(params.get("k", 0)), "no_orders": bool(params.get("no_orders"))}
                applied.append({"op": op, "player": pid, **bonus[pid]})
            elif op in ("ignore_heavy_armor", "无视重甲"):
                # 三号突击炮G：本单位的伤害无视重甲
                if isinstance(source, Unit):
                    if "ignore_heavy_armor" not in source.abilities:
                        source.abilities.append("ignore_heavy_armor")
                    applied.append({"op": op, "unit": source.id})
            elif op in ("discard_filtered", "按条件弃牌"):
                # 武士道：选择并弃 1 张空军（无 UI 时弃第 1 张满足条件的）
                pid = source_owner or self.current_player
                p = self.players[pid]
                want = {str(t).lower() for t in (params.get("type_in") or [])}
                amount = int(params.get("amount", 1))
                for _ in range(amount):
                    idx = next((i for i, c in enumerate(p.hand) if str(c.type).lower() in want), None)
                    if idx is None:
                        break
                    card = p.hand.pop(idx)
                    p.discard.append(card)
                    applied.append({"op": op, "discarded": card.id})
            elif op in ("next_damage_bonus", "下次伤害加成"):
                # 诏令：本回合下个友方伤害指令 +1
                pid = source_owner or self.current_player
                self.global_state["next_damage_bonus"] = {
                    "player": pid, "amount": int(params.get("amount", 1)),
                    "orders_only": bool(params.get("orders_only", True)),
                }
                applied.append({"op": op, **self.global_state["next_damage_bonus"]})
            elif op in ("trigger_deploy", "触发部署"):
                # SM.79：触发 1 个友方单位的非指向部署效果
                if isinstance(target, Unit):
                    for eff in self.card_effects.get(str(target.card_id), []):
                        if eff.trigger in ("deploy", "on_deploy"):
                            cond = eff.condition or {}
                            if str(cond.get("target", "")) == "specified" or cond.get("targeted"):
                                continue  # 指向性跳过
                            applied.extend(self.apply_effect(eff, source=target, source_owner=target.owner, target=None, context=context))
                    applied.append({"op": op, "unit": target.id})
            elif op in ("discard_to_board", "弃置上场"):
                # G4M1：被弃掉时改为加入支援阵线
                pid = source_owner or self.current_player
                card = None
                if isinstance(source, Unit):
                    card = self.card_for_unit(source)
                else:
                    card = (context or {}).get("card")
                if card is None:
                    applied.append({"op": op, "skipped": "no_card"})
                else:
                    uid = f"u{self.next_unit_seq}"
                    self.next_unit_seq += 1
                    line = str(params.get("line", FRIENDLY_SUPPORT))
                    slot = self._resolve_deploy_slot(pid, line, None, 0)
                    unit = Unit(id=uid, card_id=card.id, name=card.name, owner=pid, nation=card.nation, type=card.type,
                                line=line, slot=slot,
                                attack=card.attack, defense=max(1, card.defense), max_attack=card.attack, max_defense=card.defense,
                                abilities=list(card.abilities), effects=[], extra={"cost": card.cost})
                    self.units.append(unit)
                    self._refresh_front_controller()
                    applied.append({"op": op, "unit": uid, "card": card.id})
            elif op in ("no_hq_gain", "禁疗"):
                # 布干维尔守备队：双方总部无法获得防御力
                self.global_state["no_hq_gain"] = True
                applied.append({"op": op})
            elif op in ("cannot_be_attacked_by_ground_in_support", "支援线免陆军攻击"):
                # F1M2：在支援阵线时无法被陆军攻击
                if isinstance(source, Unit):
                    if "support_immune_ground" not in source.abilities:
                        source.abilities.append("support_immune_ground")
                    applied.append({"op": op, "unit": source.id})
            elif op in ("copy_last_drawn_to_hand", "复制上次抽的牌"):
                # 阅兵：将 1 张复制加入手牌
                pid = source_owner or self.current_player
                last = (context or {}).get("last_drawn")
                if last is None:
                    applied.append({"op": op, "skipped": "no_last_drawn"})
                else:
                    dup = Card(id=last.id, name=last.name, type=last.type, nation=last.nation,
                               rarity=None, token=True, cost=last.cost, attack=last.attack, defense=last.defense,
                               abilities=list(last.abilities), out_of_deck=True)
                    ok = self.add_to_hand(pid, dup)
                    applied.append({"op": op, "card": dup.id, "added": ok})
            elif op in ("discard_enemy_choice_copy", "选敌弃牌并复制"):
                # 毁坏：从敌方 3 张手牌中选 1 张弃掉，将 1 张复制加入友方手牌
                pid = source_owner or self.current_player
                enemy = self.other_player(pid)
                ep = self.players[enemy]
                count = int(params.get("count", 3))
                pool = ep.hand[:count]
                if not pool:
                    applied.append({"op": op, "skipped": "enemy_hand_empty"})
                else:
                    idx = int((context or {}).get("pick_index", 0)) % len(pool)
                    victim = pool[idx]
                    ep.hand.remove(victim)
                    ep.discard.append(victim)
                    dup = Card(id=victim.id, name=victim.name, type=victim.type, nation=victim.nation,
                               rarity=None, token=True, cost=victim.cost, attack=victim.attack, defense=victim.defense,
                               abilities=list(victim.abilities), out_of_deck=True)
                    ok = self.add_to_hand(pid, dup)
                    applied.append({"op": op, "discarded": victim.id, "copied": dup.id, "added": ok})
            elif op in ("grant_random_keyword", "随机对战词条"):
                # 77th_guards：获得 1 个随机对战词条
                if isinstance(source, Unit):
                    import random as _rnd
                    keywords = ["blitz", "guard", "smokescreen", "concealed", "fury", "shock"]
                    kw = _rnd.choice(keywords)
                    if kw not in source.abilities:
                        source.abilities.append(kw)
                    applied.append({"op": op, "unit": source.id, "keyword": kw})
                else:
                    applied.append({"op": op, "skipped": "no_unit"})
            elif op in ("no_hq_attack", "禁攻总部"):
                # B7A2：无法攻击敌方总部
                if isinstance(source, Unit):
                    if "cannot_attack_hq" not in source.abilities:
                        source.abilities.append("cannot_attack_hq")
                    applied.append({"op": op, "unit": source.id})
            elif op in (EffectOp.UNKNOWN.value, "unknown"):
                raise ValueError("unknown_effect_op")
            else:
                raise ValueError(f"unknown_effect_op: {op}")
        except Exception as exc:
            if record_unapplied:
                self.unapplied.append({"effect": asdict(effect), "error": str(exc), "source": source.id if source else "", "source_owner": source_owner})
            if record_unapplied:
                return applied
            raise
        return applied

    def resolve_targets(self, effect: Effect, source: Unit | None, source_owner: str, target: Unit | None, record_unapplied: bool = True) -> list[Unit | str]:
        t = effect.target
        params = effect.params
        if t in ("self", "unit"):
            return [target or source] if (target or source) else []
        if t == "source":
            return [source] if source else []
        if t in ("owner", "own_hq", "self_hq", "friendly_hq"):
            return [source_owner or self.current_player]
        if t in ("opponent", "enemy_hq", "other_hq"):
            return [self.other_player(source_owner or self.current_player)]
        if t == "enemy_hq_defense":
            return [self.other_player(source_owner or self.current_player)]
        if t == "own_unit":
            return list(self.own_units(source_owner or self.current_player))
        if t in ("friendly_others", "own_other_units"):
            return [u for u in self.own_units(source_owner or self.current_player) if source is None or u.id != source.id]
        if t in ("friendly_britain_units", "own_britain_units"):
            nation = str(params.get("nation", "Britain")).lower()
            return [u for u in self.own_units(source_owner or self.current_player) if str(u.nation).lower() == nation]
        if t in ("own_neutral_units", "friendly_neutral_units"):
            return [u for u in self.own_units(source_owner or self.current_player) if str(u.nation).lower() == "neutral"]
        if t in ("own_subtype_units", "friendly_subtype_units"):
            want = [str(x) for x in (params.get("subtypes") or ([params.get("subtype")] if params.get("subtype") else []))]
            return [u for u in self.own_units(source_owner or self.current_player) if any(w in (u.subtypes or []) for w in want)]
        if t in ("own_name_cards_hand", "hand_name_cards"):
            want = str(params.get("name", params.get("name_contains", "")))
            exact = bool(params.get("name_exact", False))
            hand = self.players[source_owner or self.current_player].hand
            if exact:
                return [c for c in hand if c.name == want]
            return [c for c in hand if want in c.name]
        if t in ("own_name_units", "friendly_name_units"):
            # 按卡名精确/包含匹配（“轻步兵”等带引号的卡名引用）
            want = str(params.get("name", params.get("name_contains", "")))
            exact = bool(params.get("name_exact", False))
            if exact:
                return [u for u in self.own_units(source_owner or self.current_player) if u.name == want]
            return [u for u in self.own_units(source_owner or self.current_player) if want in u.name]
        if t in ("friendly_nation_units", "own_nation_units"):
            nation = str(params.get("nation", "")).lower()
            ctype = str(params.get("type", params.get("target_type", ""))).lower()
            units = [u for u in self.own_units(source_owner or self.current_player) if (not nation or str(u.nation).lower() == nation)]
            if ctype:
                units = [u for u in units if u.type == ctype]
            return units
        if t in ("friendly_front_units", "own_front_units"):
            types = params.get("types") or params.get("type")
            if isinstance(types, str):
                types = [types]
            types = [str(x).lower() for x in (types or [])]
            units = [u for u in self.own_units(source_owner or self.current_player) if u.line == FRONT]
            if types:
                units = [u for u in units if u.type.lower() in types]
            return units
        if t in ("friendly_air", "own_air_units"):
            units = [u for u in self.own_units(source_owner or self.current_player) if u.type in ("fighter", "bomber")]
            nation = params.get("nation")
            if nation:
                units = [u for u in units if str(u.nation).lower() == str(nation).lower()]
            return units
        if t in ("friendly_spitfires", "own_spitfire_units"):
            # 友方喷火（名字带“喷火”的战斗机）（y_service / essex_regiment / saucy_sixth）
            return [u for u in self.own_units(source_owner or self.current_player) if u.type == "fighter" and "喷火" in str(u.name)]
        if t in ("friendly_infantry", "own_infantry_units"):
            return [u for u in self.own_units(source_owner or self.current_player) if u.type == "infantry"]
        if t in ("friendly_ground_units", "own_ground_units"):
            return [u for u in self.own_units(source_owner or self.current_player) if u.type in ("infantry", "tank", "artillery")]
        if t in ("friendly_units_except_infantry",):
            return [u for u in self.own_units(source_owner or self.current_player) if u.type != "infantry"]
        if t in ("friendly_non_us_units",):
            return [u for u in self.own_units(source_owner or self.current_player) if str(u.nation).lower() != "america"]
        if t in ("friendly_bombers", "own_bombers"):
            return [u for u in self.own_units(source_owner or self.current_player) if u.type == "bomber"]
        if t in ("friendly_tanks_except_source",):
            return [u for u in self.own_units(source_owner or self.current_player) if u.type == "tank" and (source is None or u.id != source.id)]
        if t in ("friendly_support_units", "own_support_units"):
            return [u for u in self.own_units(source_owner or self.current_player) if u.line == FRIENDLY_SUPPORT]
        if t in ("friendly_wounded_nation_units",):
            nation = params.get("nation")
            return [u for u in self.own_units(source_owner or self.current_player) if (not nation or str(u.nation).lower() == str(nation).lower()) and u.defense < u.max_defense]
        if t == "enemy_unit":
            return list(self.enemy_units(source_owner or self.current_player))
        if t in ("enemy_support_units", "enemy_support", "enemy_support_line"):
            return [u for u in self.enemy_units(source_owner or self.current_player) if u.line == FRIENDLY_SUPPORT]
        if t in ("enemy_front_units", "enemy_front", "enemy_frontline"):
            return [u for u in self.enemy_units(source_owner or self.current_player) if u.line == FRONT]
        if t in ("enemy_air", "enemy_aircraft"):
            return [u for u in self.enemy_units(source_owner or self.current_player) if u.type in ("fighter", "bomber")]
        if t in ("enemy_all_units", "all_enemy_units", "enemy_all"):
            # 「对所有敌方目标」= 敌方单位 + 敌方总部（p1y_ginga / b5n_kate）
            return list(self.enemy_units(source_owner or self.current_player)) + [self.other_player(source_owner or self.current_player)]
        if t in ("enemy_ground", "enemy_land"):
            return [u for u in self.enemy_units(source_owner or self.current_player) if u.type in ("infantry", "tank", "artillery")]
        if t in ("non_veteran_units", "non_veteran"):
            return [u for u in self.units if not u.has("veteran") and not u.has("老兵")]
        if t in ("own_all_units", "all_friendly_units"):
            return list(self.own_units(source_owner or self.current_player))
        if t == "all_units":
            return list(self.units)
        if t in ("all_ground_units",):
            return [u for u in self.units if u.type in ("infantry", "tank", "artillery")]
        if t in ("all_air_units",):
            return [u for u in self.units if u.type in ("fighter", "bomber")]
        if t in ("all_wounded_units_except_source",):
            return [u for u in self.units if (source is None or u.id != source.id) and u.defense < u.max_defense]
        if t in ("front_units", "frontline_units"):
            return list(u for u in self.units if u.line == FRONT)
        if t == "enemy_hand":
            return [self.other_player(source_owner or self.current_player)]
        if t == "owner_hand":
            return [source_owner or self.current_player]
        if t in ("owner_hand_cards", "own_hand_cards", "friendly_hand_cards"):
            # 手牌里的卡（用于「手牌失去协力」这类卡牌级效果）；以 Player 对象传递，op 分支自行读 hand
            return [self.players[source_owner or self.current_player]]
        if t in ("own_deck_top_unit", "deck_top_unit"):
            pid = source_owner or self.current_player
            deck = self.players[pid].deck
            top = next((c for c in deck if getattr(c, "is_unit", False)), None)
            return [top] if top else []
        if t in ("enemy_deck_top_unit",):
            pid = self.other_player(source_owner or self.current_player)
            deck = self.players[pid].deck
            top = next((c for c in deck if getattr(c, "is_unit", False)), None)
            return [top] if top else []
        if t == "sexton_pinned":
            # 被友方 sexton 压制标记的敌方单位（每回合开始再次压制）
            pid = source_owner or self.current_player
            return [u for u in self.enemy_units(pid) if u.raw.get("sexton_pin")]
        if t in ("random_enemy", "random_enemy_unit"):
            # 随机 1 个敌方目标（no_43_commando：随机对 1 个敌方目标造成 2 点伤害）
            enemies = self.enemy_units(source_owner or self.current_player)
            if enemies:
                return [self.rng.choice(enemies)]
            return [self.other_player(source_owner or self.current_player)]
        if t in ("random_friendly", "random_friendly_unit"):
            # 随机 1 个友方单位（164th_infantry_regiment：亡计随机使 1 个友方单位 +1+1）
            friends = self.own_units(source_owner or self.current_player)
            if friends:
                return [self.rng.choice(friends)]
            return []
        if t == "specified":
            uid = params.get("unit_id") or params.get("target_id")
            if uid:
                u = self.get_unit(uid)
                return [u] if u else ([target] if target else [])
            # 指定目标但调用方没给：记 no_target 而不是静默跳过
            if target is None and record_unapplied:
                self.unapplied.append({"effect": asdict(effect), "error": "no_target", "source": source.id if source else "", "source_owner": source_owner})
            return [target] if target else []
        if t == "target_owner":
            return [target.owner] if (target is not None and isinstance(target, Unit)) else []
        if t in ("last_buffed", "buffed_by_this"):
            # 被本卡（或本回合使用过的卡）buff 过的单位（final_push / juggernaut / honor 回合结束消灭）
            pid = source_owner or self.current_player
            _card_ids = set()
            if source is not None:
                _card_ids.add(str(source.card_id))
            if pid in self.players:
                _card_ids.update(str(x) for x in getattr(self.players[pid], "cards_used_this_turn", []) or [])
            cands = [u for u in self.own_units(pid) if str((getattr(u, "extra", {}) or {}).get("last_buff_by_card", "")) in _card_ids]
            return cands
        if t in ("last_token", "last_summoned"):
            # 最近一次 add_token 召集的单位（siberian_transfer / mobile_defense：回合结束消灭）
            pid = source_owner or self.current_player
            cands = [u for u in self.own_units(pid) if getattr(u, "deployed_turn", -1) == self.turn and getattr(u, "token", False)]
            if cands:
                return [cands[-1]]
            # 无 token 时退而求其次：本回合部署的最后 1 个友方单位
            cands2 = [u for u in self.own_units(pid) if getattr(u, "deployed_turn", -1) == self.turn]
            return [cands2[-1]] if cands2 else []
        if t in ("adjacent_units", "adjacent"):
            if target is None:
                return []
            return [u for u in self.units if u.owner == target.owner and u.line == target.line and abs(u.slot - target.slot) == 1]
        if t == "hq":
            return [params.get("player", self.other_player(source_owner or self.current_player))]
        return [target or source] if (target or source) else []

    # ---------- special effects ----------

    def retreat(self, unit: Unit) -> None:
        p = self.players[unit.owner]
        # 撤退广播（typhoon_mk_ib：陆军撤退时抽 1 张牌）
        _retreat_line = unit.line
        _retreat_type = unit.type
        self.emit_trigger("retreat", source=unit, source_owner=unit.owner, target=unit,
                          event=Event(kind="retreat", source_owner=unit.owner, source_id=unit.id),
                          context={"from_line": _retreat_line, "unit_type": _retreat_type,
                                   "retreating_unit": unit})
        if unit.line == FRONT:
            unit.line = FRIENDLY_SUPPORT
            # 支援阵线已满 -> hand; 容量未知则不阻塞
            if self.line_capacity is not None and len(self.line_units(unit.owner, FRIENDLY_SUPPORT)) > self.line_capacity:
                self.remove_unit(unit)
                self.add_to_hand(unit.owner, self.card_for_unit(unit))
            return
        # 若支援阵线已满 -> hand; 本来就在支援阵线 -> hand
        if self.line_capacity is not None and len(self.line_units(unit.owner, FRIENDLY_SUPPORT)) >= self.line_capacity:
            self.remove_unit(unit)
            self.add_to_hand(unit.owner, self.card_for_unit(unit))
            return
        self.remove_unit(unit)
        self.add_to_hand(unit.owner, self.card_for_unit(unit))
        # 手牌已满 -> remove；add_to_hand 已弃置，但这里语义是移除，不进 discard。
        if len(p.hand) >= MAX_HAND:
            # add_to_hand 会 discard；撤退规则要移除，撤销 discard 追加
            discarded = p.discard[-1] if p.discard else None
            if discarded and discarded.id == unit.card_id:
                p.discard.pop()

    def transform(self, unit: Unit, new_card: Card) -> None:
        line = unit.line; slot = unit.slot; owner = unit.owner; uid = unit.id; turn = unit.deployed_turn
        # 转换等同离开战场：被放逐的单位先返还（刷新后重新上场）
        exiled = getattr(unit, "_exiled_units", None)
        if exiled:
            for ex in list(exiled):
                if isinstance(ex, Unit) and ex not in self.units:
                    fresh = self.fresh_card_for(ex.card_id)
                    if fresh is not None:
                        self.units.append(Unit.from_card(fresh, ex.owner, ex.id, ex.line, ex.slot, ex.deployed_turn))
                    else:
                        self.units.append(ex)
            unit._exiled_units = []
        self.remove_unit(unit)
        replacement = Unit.from_card(new_card, owner, uid, line, slot, turn)
        self.units.append(replacement)
        # 升为老兵广播（102nd_rifles_vet / panzer_ib_vet 等 on_veteran 效果）
        self.emit_trigger("veteran", source=replacement, source_owner=owner, target=replacement,
                          event=Event(kind="veteran", source_owner=owner), context={"unit_id": uid})

    def make_veteran(self, unit: Unit) -> None:
        # 需要卡面老兵面板；本引擎不伪造。优先卡面配置，其次本地同卡 _vet 版本。
        face = unit.extra.get("veteran_face")
        new_card: Card | None = None
        if face:
            new_card = Card.from_dict(face)
        else:
            veteran_id = unit.card_id + "_vet"
            try:
                new_card = next((c for c in load_local_card_pool() if c.id == veteran_id), None)
            except (FileNotFoundError, ValueError, TypeError, json.JSONDecodeError):
                new_card = None
        if new_card is None:
            raise ValueError("veteran_face_missing")
        self.transform(unit, new_card)

    def card_for_unit(self, unit: Unit) -> Card:
        return Card(id=unit.card_id, name=unit.name, type=unit.type, nation=unit.nation, rarity=None, token=True, cost=unit.extra.get("cost", 0), attack=unit.attack, defense=max(1, unit.defense), abilities=list(unit.abilities), effects=list(unit.effects), salvaged=unit.salvaged, out_of_deck=unit.out_of_deck)

    def fresh_card_for(self, card_id: str) -> Card | None:
        """按 card_id 从本地卡池取原始卡（返回手牌/洗入卡组时用干净面板，属性效果全部刷新）。"""
        try:
            return next((c for c in load_local_card_pool() if c.id == card_id), None)
        except Exception:
            return None

    # ---------- ordering ----------

    def settle_event(self, event: Event, effects: list[Effect], source: Unit | None = None, source_owner: str = "") -> SettlementRecord:
        applied: list[dict[str, Any]] = []
        unapplied_before = len(self.unapplied)
        ordered = sorted(effects, key=lambda e: (
            e.priority,
            e.explicit_order if e.explicit_order is not None else e.order,
            self.morale_priority(e),
            self.unit_order(source),
            self.settlement_name_order(e),
        ))
        for eff in ordered:
            applied.extend(self.apply_effect(eff, source=source, source_owner=source_owner or event.source_owner, event=event))
        event.settled = True
        record = SettlementRecord(event=event, applied=applied, unapplied=self.unapplied[unapplied_before:])
        self.history.append(record)
        return record

    def morale_priority(self, effect: Effect) -> int:
        name = str(effect.params.get("name", effect.params.get("settlement_name", "")))
        if name in MORALE_PRIORITY_BEFORE:
            return -1
        if name in MORALE_PRIORITY_AFTER:
            return 1
        return 0

    def unit_order(self, unit: Unit | None) -> tuple[int, int, int, str]:
        if not unit:
            return (0, 0, 0, "")
        return (unit.slot, self.global_line(unit.owner, unit.line), self.line_rank(unit.line), unit.id)

    def settlement_name_order(self, effect: Effect) -> str:
        return str(effect.params.get("settlement_name", ""))

    # ---------- victory ----------

    def check_victory(self) -> None:
        if self.game_over:
            return
        p0, p1 = list(self.players.values())[0], list(self.players.values())[1]
        if p0.hq_defense <= 0 and p1.hq_defense <= 0:
            self.game_over = True
            self.winner = None
            self.loss_reason = "both_hq_destroyed_unresolved_by_local_rules"
            return
        if p1.hq_defense <= 0:
            self.game_over = True; self.winner = p0.id; self.loss_reason = "p1_hq_destroyed"; return
        if p0.hq_defense <= 0:
            self.game_over = True; self.winner = p1.id; self.loss_reason = "p0_hq_destroyed"; return

    # ---------- serialization ----------

    def snapshot(self) -> dict[str, Any]:
        return {
            "current_player": self.current_player,
            "first_player": self.first_player,
            "turn": self.turn,
            "game_over": self.game_over,
            "winner": self.winner,
            "loss_reason": self.loss_reason,
            "weather_rule_conflict": self.weather_rule_conflict,
            "unapplied": self.unapplied,
            "pending_forecast": self.pending_forecast,
            "pending_choice": self.pending_choice,
            "players": [
                {
                    "id": p.id, "nation": p.nation, "hq_defense": p.hq_defense, "max_hq_defense": p.max_hq_defense,
                    "k": p.k, "natural_slots": p.natural_slots, "extra_slots": p.extra_slots, "slots": p.slots, "morale": p.morale,
                    "hand_size": len(p.hand), "deck_size": len(p.deck), "discard_size": len(p.discard), "mulligan_used": p.mulligan_used,
                    "normal_weather_used": p.normal_weather_used, "pending_weather": [c.id for c in p.pending_weather],
                    "counterorders": [{"card": c.card.id, "activated": c.activated, "activation_order": c.activation_order, "settled": c.settled} for c in p.activated_counterorders],
                    "hand": [c.id for c in p.hand], "deck": [c.id for c in p.deck], "discard": [c.id for c in p.discard],
                } for p in self.players.values()
            ],
            "units": [asdict(u) for u in sorted(self.units, key=lambda u: (self.global_line(u.owner, u.line), u.line, u.slot, u.id))],
        }

    def to_json(self) -> str:
        return json.dumps(self.snapshot(), ensure_ascii=False, indent=2, default=str)

    def save(self, path: str | Path) -> None:
        Path(path).write_text(self.to_json(), encoding="utf-8")

    def export_full(self) -> dict[str, Any]:
        players = []
        for p in self.players.values():
            players.append({
                "id": p.id, "nation": p.nation, "hq_defense": p.hq_defense, "max_hq_defense": p.max_hq_defense,
                "deck": [asdict(c) for c in p.deck], "hand": [asdict(c) for c in p.hand], "discard": [asdict(c) for c in p.discard],
                "k": p.k, "natural_slots": p.natural_slots, "extra_slots": p.extra_slots, "morale": p.morale,
                "mulligan_used": p.mulligan_used, "turns_started": p.turns_started, "normal_weather_used": p.normal_weather_used,
                "deployed_this_turn": int(getattr(p, "deployed_this_turn", 0) or 0),
                "hq_slot": int(getattr(p, "hq_slot", 0) or 0),
                "turn_start_own_nations": sorted(p.turn_start_own_nations),
                "activated_counterorders": [{"owner": c.owner, "card": asdict(c.card), "activated": c.activated, "activation_order": c.activation_order, "settled": c.settled, "source_name": c.source_name} for c in p.activated_counterorders],
                "pending_weather": [asdict(c) for c in p.pending_weather],
            })
        return {
            "current_player": self.current_player, "first_player": self.first_player, "turn": self.turn,
            "game_over": self.game_over, "winner": self.winner, "loss_reason": self.loss_reason,
            "next_unit_seq": self.next_unit_seq, "activation_seq": self.activation_seq, "event_seq": self.event_seq,
            "line_capacity": self.line_capacity, "front_controller": self.front_controller, "unapplied": self.unapplied, "pending_forecast": self.pending_forecast,
            "pending_choice": self.pending_choice, "pending_mobilize": self.pending_mobilize,
            "players": players, "units": [asdict(u) for u in self.units],
        }

    @staticmethod
    def from_export(data: dict[str, Any]) -> "KardsEngine":
        eng = KardsEngine()
        eng.current_player = data.get("current_player", "")
        eng.first_player = data.get("first_player", "")
        eng.turn = int(data.get("turn", 1))
        eng.game_over = bool(data.get("game_over", False))
        eng.winner = data.get("winner")
        eng.loss_reason = data.get("loss_reason")
        eng.next_unit_seq = int(data.get("next_unit_seq", 1))
        eng.activation_seq = int(data.get("activation_seq", 1))
        eng.event_seq = int(data.get("event_seq", 1))
        eng.line_capacity = data.get("line_capacity")
        eng.front_controller = data.get("front_controller")
        eng.unapplied = list(data.get("unapplied", []))
        eng.pending_forecast = data.get("pending_forecast") or None
        eng.pending_choice = data.get("pending_choice") or None
        eng.pending_mobilize = data.get("pending_mobilize") or None
        for pd in data.get("players", []):
            p = Player(id=pd["id"], nation=pd.get("nation", "neutral"), hq_defense=pd.get("hq_defense", HQ_INITIAL_DEFENSE), max_hq_defense=pd.get("max_hq_defense", HQ_MAX_DEFENSE))
            p.k = int(pd.get("k", 0)); p.natural_slots = int(pd.get("natural_slots", 0)); p.extra_slots = int(pd.get("extra_slots", 0))
            p.morale = int(pd.get("morale", 0)); p.mulligan_used = bool(pd.get("mulligan_used", False)); p.turns_started = int(pd.get("turns_started", 0)); p.normal_weather_used = int(pd.get("normal_weather_used", 0)); p.hq_slot = int(pd.get("hq_slot", 0) or 0)
            p.deployed_this_turn = int(pd.get("deployed_this_turn", 0) or 0)
            p.turn_start_own_nations = set(pd.get("turn_start_own_nations", []))
            p.deck = [Card.from_dict(c) for c in pd.get("deck", [])]
            p.hand = [Card.from_dict(c) for c in pd.get("hand", [])]
            p.discard = [Card.from_dict(c) for c in pd.get("discard", [])]
            p.pending_weather = [Card.from_dict(c) for c in pd.get("pending_weather", [])]
            p.activated_counterorders = [CounterorderState(owner=c.get("owner", p.id), card=Card.from_dict(c.get("card", {})), activated=bool(c.get("activated", False)), activation_order=int(c.get("activation_order", 0)), settled=bool(c.get("settled", False)), source_name=c.get("source_name", "")) for c in pd.get("activated_counterorders", [])]
            eng.players[p.id] = p
        for ud in data.get("units", []):
            u = Unit(**ud)
            u.effects = [Effect.from_dict(e) if isinstance(e, dict) else e for e in ud.get("effects", [])]
            eng.units.append(u)
        return eng

    def save_full(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.export_full(), ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    @staticmethod
    def load_full(path: str | Path) -> "KardsEngine":
        return KardsEngine.from_export(json.loads(Path(path).read_text(encoding="utf-8")))

    @staticmethod
    def replay_card_log(cards: list[Card], operations: list[dict[str, Any]], first_player: str = "p1", seed: int | None = None) -> "KardsEngine":
        # 最小 replay：用于 QQ 记录/测试；不自动执行未知卡面效果。
        eng = KardsEngine(seed=seed)
        eng.add_player("p1"); eng.add_player("p2")
        eng.start_game(first_player=first_player, initial_draw=False)
        for op in operations:
            if op.get("type") == "end_turn":
                eng.end_turn()
        return eng

# ---------- local bilikards card pool ----------


# ---------- 子兵种标签 ----------
_SUBTYPE_INFANCY_PAT = [
    ("海军陆战队", re.compile(r"陆战|海军步兵|海军陆战队|特别陆战队")),
    ("伞兵", re.compile(r"伞兵|空降")),
    ("摩托化", re.compile(r"摩托化")),
    ("工兵", re.compile(r"先锋|工兵")),
    ("近卫", re.compile(r"近卫|卫队")),
]

# 喷火战斗机（按卡名/ID 精确匹配，不含安森）
_SPITFIRE_IDS = {
    "spitfire_mk_ia", "spitfire_mk_v", "spitfire_mk_iia", "spitfire_mk_ii",
    "spitfire_mk_v_pl", "seafire_mk_xv", "usaaf_spitfire_mk_v", "usaaf_spitfire_ix",
}
_SPITFIRE_NAMES = {"喷火 Mk Ia", "喷火 Mk V", "喷火 Mk IIa", "喷火 Mk II",
                   "喷火 Mk V PL", "海火 Mk XV", "USAAF 喷火 Mk V", "USAAF 喷火 IX"}
# 五国研发链起始的 3 费研发指令
_RESEARCH_IDS = {"soviet_military_research", "us_military_research", "royal_research",
                 "reich_research", "imperial_research"}
_RESEARCH_NAMES = {"苏联军事研发", "美国军事研发", "皇家研发", "德意志帝国研发", "帝国研发"}
# 突击队步兵（搜「突击队 步兵」命中，排除麦瑞尔突击队/魔鬼旅/牛津郡和白金汉郡轻步兵团）
_COMMANDO_IDS = {"no_43_commando", "no_1_commando", "no_10_commando", "no_3_commando",
                 "commandos_kieffer", "no_9_commando", "40_royal_marine", "layforce", "no_46_commando",
                 "devils_brigade"}

def derive_subtypes(name: str, card_type: str, kredits: int, keywords: list[str], card_id: str = "") -> list[str]:
    """子兵种标签：官方标签数据未接入；喷火系列战斗机打「喷火」，其余 NONE（框架保留，后续重刷）"""
    if card_id in _SPITFIRE_IDS or name in _SPITFIRE_NAMES:
        return ["喷火"]
    if card_id in _RESEARCH_IDS or name in _RESEARCH_NAMES:
        return ["研发"]
    if card_id in _COMMANDO_IDS:
        return ["突击队"]
    return ["NONE"]

def card_from_bilikards(key: str, raw: Any) -> Card:
    """Convert kards_match/bilikards local card JSON to Card.

    raw can be list [card_id,name_zh,name_en,faction,card_type,rarity,kredits,operation_cost,attack,defense,description,keywords,tags]
    or dict. No card-specific effects are inferred; description is preserved in raw.
    """
    source_key = str(key)
    if isinstance(raw, list):
        def at(i: int, default: Any = None) -> Any:
            return raw[i] if len(raw) > i else default
        card_id = str(at(0, source_key) or source_key)
        name = str(at(1, "") or at(2, "") or card_id)
        name_en = str(at(2, "") or "")
        nation = str(at(3, "neutral") or "neutral")
        card_type = str(at(4, "order") or "order")
        rarity = at(5) or None
        # bilikards raw 顺序: [6]=kredits [7]=operation_cost [8]=attack [9]=defense
        kredits = int(at(6, 0) or 0)
        operation_cost = at(7)
        attack = int(at(8, 0) or 0)
        defense = int(at(9, 0) or 0)
        description = str(at(10, "") or "")
        keywords = list(at(11, []) or [])
        tags = list(at(12, []) or [])
    elif isinstance(raw, dict):
        card_id = str(raw.get("card_id") or raw.get("id") or source_key)
        name = str(raw.get("name_zh") or raw.get("nameZh") or raw.get("name") or raw.get("name_en") or card_id)
        name_en = str(raw.get("name_en") or raw.get("nameEn") or "")
        nation = str(raw.get("faction") or raw.get("nation") or "neutral")
        card_type = str(raw.get("card_type") or raw.get("cardType") or raw.get("type") or "order")
        rarity = raw.get("rarity") or None
        kredits = int(raw.get("kredits", raw.get("cost", 0)) or 0)
        operation_cost = raw.get("operation_cost", raw.get("operationCost"))
        attack = int(raw.get("attack", 0) or 0)
        defense = int(raw.get("defense", 0) or 0)
        description = str(raw.get("description") or raw.get("effect") or "")
        keywords = list(raw.get("keywords", []) or [])
        tags = list(raw.get("tags", []) or [])
    else:
        raise ValueError(f"unsupported raw card {raw!r}")
    ctype = CARD_TYPE_ALIASES.get(card_type.lower(), card_type.lower())
    if ctype not in CARD_TYPES:
        ctype = "order"
    abilities = [str(x) for x in keywords if x]
    raw_dict = {
        "key": source_key,
        "raw": raw,
        "name_en": name_en,
        "description": description,
        "keywords": keywords,
        "tags": tags,
        "operation_cost": operation_cost,
        "kredits": kredits,
    }
    return Card(
        id=card_id,
        name=name,
        type=ctype,
        nation=nation,
        rarity=rarity,
        token=(rarity is None or str(rarity).strip().lower() == "token"),
        cost=kredits,
        attack=attack,
        defense=defense,
        abilities=abilities,
        max_copies=MAX_COPIES.get(str(rarity)) if rarity else None,
        out_of_deck=str((at(13, "") if isinstance(raw, list) else raw.get("set", "")) or "").lower() == "onlyspawnable",
        forecast="预报" in description or "forecast" in description.lower() or "预报" in abilities,
        raw=raw_dict,
        subtypes=derive_subtypes(name, card_type, kredits, keywords, card_id=card_id),
    )

def build_qq_deck(size: int = QQ_KARDS_MATCH_STORED_MAIN_CARDS, path: str | Path | None = None) -> list[Card]:
    """Build a local-card QQ demo deck. No card effects are invented; raw descriptions preserved."""
    import copy
    pool = [c for c in load_local_card_pool(path) if c.is_unit and not c.is_token]
    if not pool:
        raise ValueError("NO_LOCAL_UNIT_CARDS")
    pool.sort(key=lambda c: (c.rarity != "Standard", c.cost, c.id))
    counts: dict[str, int] = {}
    deck: list[Card] = []
    i = 0
    while len(deck) < size:
        src = pool[i % len(pool)]
        max_copies = src.max_copies or 4
        if counts.get(src.id, 0) < max_copies:
            c = copy.deepcopy(src)
            deck.append(c)
            counts[src.id] = counts.get(src.id, 0) + 1
        i += 1
        if i > size * 100:
            break
    if len(deck) < size:
        raise ValueError(f"NOT_ENOUGH_LOCAL_CARDS for size={size}; got {len(deck)}")
    return deck

def build_nation_deck(nation: str, size: int = 40, path: str | Path | None = None) -> list[Card]:
    """Build a balanced AI deck for one nation from the local card pool.

    Curves cost 1-6, prefers Standard/Limited units, fills with cheaper units
    and a few orders. Falls back to the generic demo deck when the nation
    pool cannot fill the requested size.
    """
    import copy
    pool = [c for c in load_local_card_pool(path) if not c.is_token]
    own = [c for c in pool if str(c.nation).lower() == str(nation).lower()]
    if not own:
        return build_qq_deck(size, path)
    units = [c for c in own if c.is_unit]
    orders = [c for c in own if not c.is_unit]
    # 均衡曲线：低费优先，普通/限定优先
    def score(c: Card) -> tuple:
        rarity_rank = {"Standard": 0, "Limited": 1, "Special": 2, "Elite": 3}.get(str(c.rarity), 2)
        return (rarity_rank, abs(c.cost - 3), c.cost, c.id)
    units.sort(key=score)
    orders.sort(key=score)
    deck: list[Card] = []
    counts: dict[str, int] = {}

    def take(candidates: list[Card], want: int) -> None:
        i = 0
        while want > 0 and candidates and i < len(candidates) * 4:
            c = candidates[i % len(candidates)]
            cap = min(c.max_copies or 4, 4)
            if counts.get(c.id, 0) < cap:
                deck.append(copy.deepcopy(c))
                counts[c.id] = counts.get(c.id, 0) + 1
                want -= 1
            i += 1

    # 约 34 单位 + 6 order，单位按费用分层拿，保证 1-5 费都有
    low = [c for c in units if c.cost <= 2]
    mid = [c for c in units if 3 <= c.cost <= 4]
    high = [c for c in units if c.cost >= 5]
    take(low, 14)
    take(mid, 12)
    take(high, 8)
    take(orders, 6)
    # 不够就按整池补齐
    take(units + orders, size - len(deck))
    if len(deck) < size:
        return build_qq_deck(size, path)
    return deck[:size]

def load_semantic_card_pool(path: str | Path, key_field: str = "card_id") -> list[Card]:
    """Load strict semantic JSONL while preserving raw fields; never infer executable Effects from text."""
    cards: list[Card] = []
    semantic_path = Path(path)
    for line_no, line in enumerate(semantic_path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        key = str(row.get("key") or row.get("card_id") or row.get("card_index") or line_no)
        card_id = str(row.get(key_field) or row.get("card_id") or key)
        raw = [
            card_id,
            str(row.get("name_zh") or ""),
            str(row.get("name_en") or ""),
            str(row.get("faction") or "neutral"),
            str(row.get("card_type") or "order"),
            str(row.get("rarity") or ""),
            int(row.get("kredits") or 0),
            int(row.get("operation_cost") or 0),
            int(row.get("attack") or 0),
            int(row.get("defense") or 0),
            str(row.get("raw_effect") or row.get("description") or ""),
            list(row.get("keywords") or []),
            list(row.get("tags") or []),
        ]
        card = card_from_bilikards(key, raw)
        card.raw["semantic"] = dict(row)
        card.raw["semantic_source"] = str(semantic_path)
        card.raw["semantic_alignment_unverified"] = True
        card.raw["engine_summary_is_executable"] = False
        cards.append(card)
    return cards

def load_local_card_pool(path: str | Path | None = None) -> list[Card]:
    """Load local bilikards/kards_match card pool. Length is read live from raw (currently 1665)."""
    candidates = [Path(path)] if path else [Path(LOCAL_CARD_POOL), Path(LOCAL_CARD_POOL_FALLBACK)]
    last_error: Exception | None = None
    for p in candidates:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            raw_cards = data.get("cards", {}) if isinstance(data, dict) else {}
            items = raw_cards.items() if isinstance(raw_cards, dict) else enumerate(raw_cards)
            cards = [card_from_bilikards(str(k), v) for k, v in items]
            return cards
        except Exception as e:
            last_error = e
            continue
    raise FileNotFoundError(f"CARD_TABLE_NOT_FOUND {[str(p) for p in candidates]}: {last_error}")

def local_card_pool_count(path: str | Path | None = None) -> int:
    return len(load_local_card_pool(path))

# ---------- weather card pool ----------

def generate_weather_cards() -> list[Card]:
    """生成本地规则描述的 27 张天气牌；具体效果保留 raw 空，不伪造卡面。"""
    cards: list[Card] = []
    for direction in WEATHER_DIRECTIONS:
        for cost in (2, 4, 6):
            for variant in range(1, 4):
                cards.append(Card(id=f"weather_{direction}_{cost}K_{variant}", name=f"{WEATHER_DIRECTION_CN[direction]} {cost}K {variant}", type="weather", nation="neutral", rarity=None, token=True, cost=cost, weather_direction=direction, weather_normal=True, weather_special=False))
    return cards

# ---------- QQ adapter ----------

def qq_result_text(text: str, prefix: str = "") -> str:
    return f"{prefix}{text}" if prefix else text

class QQKardsAdapter:
    """QQ/AstrBot kards_match 可直接使用的纯文本适配。"""
    def __init__(self, engine: KardsEngine) -> None:
        self.engine = engine

    def plain_result_text(self, text: str, prefix: str = "") -> str:
        return qq_result_text(text, prefix)

    def status(self, player_id: str) -> str:
        snap = self.engine.snapshot()
        p = next(p for p in snap["players"] if p["id"] == player_id)
        # 将英文状态转换为中文
        turn = snap['turn']
        current = snap['current_player']
        hq = p['hq_defense']
        kp = p['k']
        slots = p['slots']
        hand = p['hand_size']
        deck = p['deck_size']
        game_over = "已结束" if snap['game_over'] else "进行中"
        winner = snap['winner']
        # 构建中文状态字符串
        return (f"游戏状态 回合={turn} 当前={current} "
                f"总部={hq} 指挥点={kp} 槽={slots} 手牌={hand} 卡组={deck} "
                f"状态={game_over} 胜者={winner}")

    def snapshot_json(self) -> str:
        return self.engine.to_json()

    def display_deployed_units(self, player_id: str) -> str:
        """显示指定玩家的已部署单位信息。"""
        return display_deployed_units(self.engine, player_id)

KardsEngineCore = KardsEngine

# 新增：部署单位显示功能
def display_deployed_units(engine: KardsEngine, player_id: str) -> str:
    """显示指定玩家的已部署单位信息。"""
    snapshot = engine.snapshot()
    units = snapshot.get("units", [])
    
    # 筛选指定玩家的单位
    player_units = [u for u in units if u["owner"] == player_id]
    
    if not player_units:
        return f"{player_id} 暂无部署单位"
    
    # 按线路和槽位排序
    player_units.sort(key=lambda u: (u["line"], u["slot"]))
    
    lines = {u["line"] for u in player_units}
    text = f"部署单位列表（{player_id}）:\n"
    
    for line in sorted(lines):
        line_units = [u for u in player_units if u["line"] == line]
        line_name = {"front": "前线", "friendly_support": "支援", "enemy_support": "敌方支援"}.get(line, line)
        text += f"\n【{line_name}】\n"
        
        for u in line_units:
            # 显示单位基本信息
            attack = u["attack"]
            defense = u["defense"]
            max_attack = u["max_attack"]
            max_defense = u["max_defense"]
            rarity = u.get("rarity", "")
            
            # 计算部署回合数
            turn = snapshot.get("turn", 0)
            deployed_turn = u.get("deployed_turn", 0)
            deployed_rounds = turn - deployed_turn
            
            # 状态标签
            status_tags = []
            if u.get("concealed"):
                status_tags.append("隐蔽")
            if u.get("suppressed"):
                status_tags.append("压制")
            if u.get("inhibited"):
                status_tags.append("禁疗")
            if u.get("ambush_used"):
                status_tags.append("伏击已用")
            if u.get("attacked"):
                status_tags.append("已攻")
            
            # 稀有度显示
            rarity_str = ""
            if rarity == "Elite":
                rarity_str = "金卡"
            elif rarity == "Special":
                rarity_str = "紫卡"
            elif rarity == "Limited":
                rarity_str = "蓝卡"
            elif rarity == "Standard":
                rarity_str = "白卡"
            
            # 构建显示文本
            unit_info = (
                f"  {u['name']} "
                f"({attack}/{defense}) "
                f"【{rarity_str}】 "
                f"部署{deployed_rounds}回合"
                + (f" 【{' '.join(status_tags)}】" if status_tags else "")
            )
            text += unit_info + "\n"
    
    return text


