#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .kards_engine import KardsEngine, Card, load_local_card_pool, generate_weather_cards, WEATHER_RULE_CONFLICT


def cmd_demo(args: argparse.Namespace) -> None:
    eng = KardsEngine(seed=args.seed)
    eng.add_player("p1", nation="Britain")
    eng.add_player("p2", nation="Germany")
    # 最小 demo 不构筑 40 张；明确 initial_draw=False，不伪造卡组。
    eng.start_game(first_player="p1", shuffle=False, initial_draw=False)
    print(eng.to_json())


def cmd_cards(args: argparse.Namespace) -> None:
    cards = load_local_card_pool(args.path)
    needle = (args.query or "").lower()
    hits = [c for c in cards if not needle or needle in json.dumps(c.raw, ensure_ascii=False, default=str).lower() or needle in c.name.lower() or needle in c.id.lower()]
    print(f"卡牌总数 {len(cards)}")
    print(f"搜索结果 {len(hits)}")
    selected = hits if not args.limit else hits[:args.limit]
    for c in selected:
        print(json.dumps({"编号": c.id, "名称": c.name, "国家": c.nation, "类型": c.type, "稀有度": c.rarity, "费用": c.cost, "行动费用": c.raw.get("operation_cost"), "攻击": c.attack, "防御": c.defense, "最多张数": c.max_copies, "能力": c.abilities, "描述": c.raw.get("description"), "原始": c.raw.get("raw")}, ensure_ascii=False, sort_keys=False))
    if args.limit and len(hits) > args.limit:
        # CLI limit is display-only; complete output available via no limit. Engine itself no truncation.
        print(f"显示限制 {args.limit}; 总命中 {len(hits)}; 使用 --limit 0 获取全部")


def cmd_weather(args: argparse.Namespace) -> None:
    cards = generate_weather_cards()
    print(f"天气卡 {len(cards)}")
    print(WEATHER_RULE_CONFLICT)
    for c in cards:
        print(json.dumps(c.__dict__, ensure_ascii=False, default=str))


def cmd_validate_rules(args: argparse.Namespace) -> None:
    print(WEATHER_RULE_CONFLICT)
    # 将英文键名改为中文
    rules = {
        "最多张数": {"普通": 4, "限定": 3, "特殊": 2, "精英": 1},
        "卡组大小（含总部）": 40,
        "QQ_KARDS_MATCH 存储主卡": 39,
        "最大手牌": 9,
        "最大自然槽": 12,
        "最大指挥槽": 24,
        "总部初始防御": 20,
        "总部最大防御": 99
    }
    print(json.dumps(rules, ensure_ascii=False, indent=2))


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(prog="python -m kards_engine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo"); d.add_argument("--seed", type=int, default=0); d.set_defaults(func=cmd_demo)
    c = sub.add_parser("cards"); c.add_argument("--path"); c.add_argument("--query", default=""); c.add_argument("--limit", type=int, default=0); c.set_defaults(func=cmd_cards)
    w = sub.add_parser("weather"); w.set_defaults(func=cmd_weather)
    v = sub.add_parser("validate-rules"); v.set_defaults(func=cmd_validate_rules)
    args = ap.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()

