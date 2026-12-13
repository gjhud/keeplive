# -*- coding: utf-8 -*-
"""Read skipped per-card records and attach explicit external effect hooks.

No text is inferred into Effects. A skipped card remains unapplied unless an
external hook explicitly returns Effect/dict objects. Unknown remains unapplied.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping

from kards_engine.kards_engine import Effect, Event, KardsEngine, Unit

SkippedCard = dict[str, Any]
SkippedCardEffectHook = Callable[["SkippedCardHookContext"], Any]
ConditionCheck = Callable[..., bool]

BASE_SKIPPED_MODULE = "kards_engine.per_card_effects"
REMAINING_SKIPPED_MODULE = "kards_engine.per_card_effects_remaining"
SKIPPED_BATCH_PREFIX = "SKIPPED_BATCH_"
VANILLA_REASON = "vanilla_no_extra_effect"


@dataclass
class SkippedCardHookConfig:
    """Configuration for reading skipped records and filtering explicit hooks."""

    include_base: bool = True
    include_remaining: bool = True
    include_vanilla: bool = False
    extra_cards: list[SkippedCard] = field(default_factory=list)
    card_ids: set[str] | None = None
    triggers: set[str] | None = None
    card_types: set[str] | None = None
    record_unapplied: bool = True
    hook_error_unapplied: bool = True
    conditions: dict[str, ConditionCheck] = field(default_factory=dict)


# Short alias for callers that prefer configuration naming.
SkippedCardConfig = SkippedCardHookConfig


@dataclass
class SkippedCardHookContext:
    """Runtime context passed to a skipped-card hook."""

    engine: KardsEngine
    card: SkippedCard
    trigger: str
    source: Unit | None
    source_owner: str
    target: Unit | None
    event: Event | None
    card_id: str
    context: dict[str, Any]
    config: SkippedCardHookConfig


def _copy_card(card: Mapping[str, Any], source_module: str) -> SkippedCard:
    out = deepcopy(dict(card))
    out["card_id"] = str(out.get("card_id") or out.get("id") or "")
    raw = out.get("raw") or {}
    raw_description = raw.get("description", "") if isinstance(raw, Mapping) else ""
    out["raw_effect"] = str(out.get("raw_effect", raw_description) or "")
    out["unknown_effects_unapplied"] = bool(out.get("unknown_effects_unapplied", True))
    out.setdefault("reason", "unknown_effect_not_expressible_in_current_effect_ops_unapplied")
    out["source_module"] = source_module
    return out


def _batch_sort_key(name: str) -> tuple[int, str]:
    try:
        return (int(name.removeprefix(SKIPPED_BATCH_PREFIX)), name)
    except ValueError:
        return (10**9, name)


def _module_skipped_cards(module_name: str) -> list[SkippedCard]:
    import importlib

    module = importlib.import_module(module_name)
    cards: list[SkippedCard] = []
    names = sorted(
        (name for name in vars(module) if name.startswith(SKIPPED_BATCH_PREFIX)),
        key=_batch_sort_key,
    )
    for name in names:
        value = getattr(module, name)
        if not isinstance(value, list):
            continue
        for item in value:
            if isinstance(item, Mapping) and (item.get("card_id") or item.get("id")):
                cards.append(_copy_card(item, module_name + "." + name))
    return cards


def _is_vanilla(card: Mapping[str, Any]) -> bool:
    reason = str(card.get("reason", "")).lower()
    return bool(
        card.get("vanilla") is True
        or reason == VANILLA_REASON
        or reason.startswith("vanilla_")
        or reason.startswith("vanilla ")
    )


def get_skipped_cards(
    config: SkippedCardHookConfig | None = None,
    *,
    include_base: bool | None = None,
    include_remaining: bool | None = None,
    include_vanilla: bool | None = None,
    extra_cards: Iterable[Mapping[str, Any]] | None = None,
) -> list[SkippedCard]:
    """Read existing SKIPPED_BATCH_* records without modifying source data.

    By default vanilla records are excluded because they are not unknown effects.
    `extra_cards` are appended explicitly and are never inferred into effects.
    """

    cfg = config or SkippedCardHookConfig()
    use_base = cfg.include_base if include_base is None else include_base
    use_remaining = cfg.include_remaining if include_remaining is None else include_remaining
    use_vanilla = cfg.include_vanilla if include_vanilla is None else include_vanilla

    cards: list[SkippedCard] = []
    if use_base:
        cards.extend(_module_skipped_cards(BASE_SKIPPED_MODULE))
    if use_remaining:
        cards.extend(_module_skipped_cards(REMAINING_SKIPPED_MODULE))
    cards.extend(_copy_card(c, "extra_cards") for c in cfg.extra_cards)
    if extra_cards is not None:
        cards.extend(_copy_card(c, "extra_cards") for c in extra_cards)

    if not use_vanilla:
        cards = [c for c in cards if not _is_vanilla(c)]
    if cfg.card_ids is not None:
        allowed = {str(x) for x in cfg.card_ids}
        cards = [c for c in cards if c.get("card_id") in allowed]
    return cards


# Explicit alias.
all_skipped_cards = get_skipped_cards


def find_skipped_card(
    card_id: str,
    config: SkippedCardHookConfig | None = None,
) -> SkippedCard | None:
    cid = str(card_id)
    for card in get_skipped_cards(config):
        if str(card.get("card_id")) == cid:
            return card
    return None


def load_skipped_cards(
    engine: KardsEngine,
    config: SkippedCardHookConfig | None = None,
) -> list[SkippedCard]:
    """Load normalized skipped records into `engine.skipped_cards`; no effects inferred."""

    cfg = config or SkippedCardHookConfig()
    cards = get_skipped_cards(cfg)
    engine.skipped_cards = cards
    engine.record_skipped_unapplied = bool(cfg.record_unapplied)
    for name, check in cfg.conditions.items():
        engine.register_condition(name, check)
    return list(cards)


def _card_id_from_runtime(
    source: Unit | None,
    event: Event | None,
    card_id: str | None,
    context: Mapping[str, Any],
) -> str:
    if card_id:
        return str(card_id)
    runtime_card_id = context.get("card_id")
    if runtime_card_id:
        return str(runtime_card_id)
    if source is not None and source.card_id:
        return str(source.card_id)
    if event is not None and event.source_id:
        return str(event.source_id)
    card = context.get("card")
    if card is not None:
        value = getattr(card, "id", None)
        if value is None and isinstance(card, Mapping):
            value = card.get("card_id", card.get("id"))
        if value:
            return str(value)
    return ""


def register_skipped_card_effects(
    engine: KardsEngine,
    card_id: str,
    effects: Effect | Mapping[str, Any] | Iterable[Effect | Mapping[str, Any]],
    *,
    trigger: str | None = None,
    condition: dict[str, Any] | None = None,
    load_skipped: bool = True,
    config: SkippedCardHookConfig | None = None,
) -> list[Effect]:
    """Explicitly register Effects for a skipped card; no raw-text inference."""

    if load_skipped:
        load_skipped_cards(engine, config)
    return engine.register_card_effects(card_id, effects, trigger=trigger, condition=condition)


def register_skipped_card_hook(
    engine: KardsEngine,
    hook: SkippedCardEffectHook,
    *,
    config: SkippedCardHookConfig | None = None,
    card_id: str | None = None,
    triggers: Iterable[str] | None = None,
) -> Callable[..., Any]:
    """Register an external trigger hook for skipped cards.

    Hook signature: `hook(context: SkippedCardHookContext) -> Effect|dict|list|None`.
    Returning None means no explicit effect; unknown remains unapplied.
    Existing `KardsEngine.register_replacement_hook` remains available for
    replacement hooks, and `KardsEngine.register_condition` for conditions.
    """

    cfg = config or SkippedCardHookConfig()
    skipped = load_skipped_cards(engine, cfg)
    by_id = {str(c.get("card_id")): c for c in skipped}
    allowed_triggers = set(triggers) if triggers is not None else cfg.triggers
    if allowed_triggers is not None:
        allowed_triggers = {str(x) for x in allowed_triggers}
    allowed_types = {str(x) for x in cfg.card_types} if cfg.card_types is not None else None

    def wrapped(
        trigger: str,
        source: Unit | None,
        source_owner: str,
        target: Unit | None,
        event: Event | None,
        context: dict[str, Any],
    ) -> Any:
        cid = _card_id_from_runtime(source, event, None, context or {})
        if not cid or cid not in by_id:
            return None
        if card_id is not None and cid != str(card_id):
            return None
        if allowed_triggers is not None and trigger not in allowed_triggers:
            return None
        card = by_id[cid]
        if allowed_types is not None and str(card.get("card_type", card.get("type", ""))) not in allowed_types:
            return None
        hook_context = SkippedCardHookContext(
            engine=engine,
            card=card,
            trigger=trigger,
            source=source,
            source_owner=source_owner or (source.owner if source else ""),
            target=target,
            event=event,
            card_id=cid,
            context=context or {},
            config=cfg,
        )
        try:
            result = hook(hook_context)
        except Exception as exc:
            if cfg.hook_error_unapplied:
                engine.unapplied.append({
                    "card_id": cid,
                    "trigger": trigger,
                    "source_owner": hook_context.source_owner,
                    "error": f"skipped_card_hook:{exc}",
                    "unknown_effects_unapplied": True,
                })
            return None
        if result is None or result is False:
            return None
        if isinstance(result, Effect):
            return result
        if isinstance(result, Mapping):
            return dict(result)
        if isinstance(result, Iterable) and not isinstance(result, (str, bytes, bytearray)):
            items = list(result)
            out = []
            for item in items:
                if isinstance(item, Effect):
                    out.append(item)
                elif isinstance(item, Mapping):
                    out.append(dict(item))
            return out
        return None

    engine.register_trigger_hook(wrapped)
    return wrapped


# Explicit longer alias.
add_skipped_card_hook = register_skipped_card_hook
