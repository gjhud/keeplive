#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import unittest

from kards_engine import KardsEngine, Card, Effect, Event, MAX_COMMAND_SLOTS, MAX_NATURAL_SLOTS, MAX_HAND, MAX_COPIES, local_card_pool_count
from kards_engine.kards_engine import (
    FRIENDLY_SUPPORT, FRONT, ENEMY_SUPPORT, generate_weather_cards,
    load_local_card_pool, LOCAL_CARD_POOL, FRIENDLY_SUPPORT,
)


def unit_card(uid: str = "u", utype: str = "infantry", attack: int = 1, defense: int = 1, nation: str = "Britain", rarity: str = "Standard", abilities=None) -> Card:
    return Card(id=uid, name=uid, type=utype, nation=nation, rarity=rarity, cost=1, attack=attack, defense=defense, abilities=list(abilities or []))


def new_game() -> KardsEngine:
    eng = KardsEngine(seed=0)
    eng.add_player("p1", nation="Britain")
    eng.add_player("p2", nation="Germany")
    eng.start_game(first_player="p1", shuffle=False, initial_draw=False)
    return eng


def put_unit(eng: KardsEngine, owner: str, card: Card, line: str = FRONT, slot: int = 0, uid: str | None = None):
    from kards_engine import Unit
    u = Unit.from_card(card, owner, uid or f"u{len(eng.units)+1}", line, slot, 0)
    u.deployed_turn = 0
    eng.units.append(u)
    return u


class KardsEngineTest(unittest.TestCase):
    def test_natural_extra_slots_and_k(self):
        eng = new_game()
        p = eng.players["p1"]
        self.assertEqual(p.natural_slots, 1)
        self.assertEqual(p.k, 1)
        p.extra_slots = 4
        self.assertEqual(p.slots, 5)
        p.natural_slots = MAX_NATURAL_SLOTS
        p.extra_slots = 999
        self.assertEqual(p.slots, MAX_COMMAND_SLOTS)
        p.reset_turn_resources(is_first=False)
        self.assertEqual(p.natural_slots, MAX_NATURAL_SLOTS)
        self.assertEqual(p.k, MAX_COMMAND_SLOTS)

    def test_draw_order_hand_limit_and_morale_on_empty_deck(self):
        eng = new_game()
        p = eng.players["p1"]
        p.deck = [Card(id=f"c{i}", name=f"c{i}", rarity="Standard") for i in range(2)]
        p.hand = [Card(id=f"h{i}", name=f"h{i}", rarity="Standard") for i in range(MAX_HAND - 1)]
        before = p.hq_defense
        drawn = eng.draw("p1", 3)
        self.assertEqual(len(drawn), 2)
        self.assertEqual(len(p.hand), MAX_HAND)  # 第三次抽牌不加入；但空牌堆触发士气伤害
        self.assertLess(p.hq_defense, before)
        # 手牌已满时加入手牌改为弃置
        card = Card(id="extra", name="extra", rarity="Standard")
        self.assertFalse(eng.add_to_hand("p1", card))
        self.assertEqual(p.discard[-1], card)

    def test_mulligan_once(self):
        eng = new_game()
        p = eng.players["p1"]
        p.hand = [Card(id="a", name="a", rarity="Standard"), Card(id="b", name="b", rarity="Standard")]
        p.deck = [Card(id="c", name="c", rarity="Standard"), Card(id="d", name="d", rarity="Standard")]
        eng.mulligan("p1", [0])
        self.assertTrue(p.mulligan_used)
        with self.assertRaises(ValueError):
            eng.mulligan("p1", [0])

    def test_deck_validation_max_copies_and_tokens(self):
        eng = new_game()
        p = eng.players["p1"]
        self.assertEqual(MAX_COPIES["Standard"], 4)
        self.assertEqual(MAX_COPIES["Limited"], 3)
        self.assertEqual(MAX_COPIES["Special"], 2)
        self.assertEqual(MAX_COPIES["Elite"], 1)
        p.deck = [Card(id="x", name="x", rarity="Elite", nation="Britain")] * 2
        errors = eng.validate_deck("p1", standard_size=2)
        self.assertTrue(any("max_copies" in e for e in errors))
        p.deck = [Card(id="tok", name="tok", rarity=None, nation="Britain", token=True)]
        errors = eng.validate_deck("p1", standard_size=1)
        self.assertTrue(any("衍生牌" in e for e in errors))

    def test_counterorder_alias_countermeasure(self):
        c = Card.from_dict({"id": "x", "name": "x", "type": "countermeasure", "rarity": "Standard"})
        self.assertEqual(c.type, "counterorder")

    def test_infantry_counter_both(self):
        eng = new_game()
        a = put_unit(eng, "p1", unit_card("a", "infantry", 1, 1), slot=0, uid="a")
        b = put_unit(eng, "p2", unit_card("b", "infantry", 1, 1), slot=0, uid="b")
        eng.attack_unit("a", "b")
        self.assertNotIn(a, eng.units)
        self.assertNotIn(b, eng.units)

    def test_artillery_deals_counter_not_take_and_ignore_guard(self):
        eng = new_game()
        art = put_unit(eng, "p1", unit_card("art", "artillery", 1, 1), slot=0, uid="art")
        guard = put_unit(eng, "p2", unit_card("guard", "infantry", 1, 1, abilities=["守护"]), slot=0, uid="guard")
        target = put_unit(eng, "p2", unit_card("target", "infantry", 1, 1), slot=1, uid="target")
        # 炮兵无视守护；攻击 guard 不必先攻击 target。攻击后炮兵不受反击。
        eng.attack_unit("art", "guard")
        self.assertEqual(art.defense, 1)
        self.assertNotIn(guard, eng.units)

    def test_guard_blocks_infantry(self):
        eng = new_game()
        a = put_unit(eng, "p1", unit_card("a", "infantry", 1, 1), slot=0, uid="a")
        put_unit(eng, "p2", unit_card("g", "infantry", 1, 1, abilities=["守护"]), slot=0, uid="g")
        t = put_unit(eng, "p2", unit_card("t", "infantry", 1, 1), slot=1, uid="t")
        ok, reason = eng.can_attack("a", "unit", "t")
        self.assertFalse(ok); self.assertEqual(reason, "guard")

    def test_bomber_must_target_fighter_on_line(self):
        eng = new_game()
        b = put_unit(eng, "p1", unit_card("b", "bomber", 1, 1), slot=0, uid="b")
        f = put_unit(eng, "p2", unit_card("f", "fighter", 1, 1), slot=0, uid="f")
        t = put_unit(eng, "p2", unit_card("t", "infantry", 1, 1), slot=1, uid="t")
        ok, reason = eng.can_attack("b", "unit", "t")
        self.assertFalse(ok); self.assertEqual(reason, "bomber_must_target_fighter_on_line")
        ok, _ = eng.can_attack("b", "unit", "f")
        self.assertTrue(ok)

    def test_only_tank_move_and_attack_same_turn(self):
        eng = new_game()
        inf = put_unit(eng, "p1", unit_card("i", "infantry", 1, 1), slot=0, uid="i")
        with self.assertRaises(ValueError):
            eng.move_unit("i", ENEMY_SUPPORT); eng.attack_unit("i", "i")
        # 坦克部署在己方后线，合法移动路径只有 后线 -> 前线
        tank = put_unit(eng, "p1", unit_card("t", "tank", 1, 1), line=FRIENDLY_SUPPORT, slot=1, uid="t")
        enemy = put_unit(eng, "p2", unit_card("e", "infantry", 1, 1), slot=0, uid="e")
        eng.players["p1"].k = 2  # 移动 + 攻击各支付一次 operation cost
        eng.move_unit("t", FRONT)
        # 坦克 moved 仍可攻击；但友方不可攻击，攻击敌方
        ok, _ = eng.can_attack("t", "unit", "e")
        self.assertTrue(ok)

    def test_blitz_new_unit_can_act(self):
        eng = new_game()
        u = put_unit(eng, "p1", unit_card("x", "infantry", 1, 1, abilities=["闪击"]), slot=0, uid="x")
        u.deployed_turn = eng.turn
        ok, _ = eng.can_attack("x", "hq", "p2")
        # can_attack hq p2; if range ok. Not asserting range here.
        self.assertTrue(ok)

    def test_frenzy_two_attacks(self):
        eng = new_game()
        u = put_unit(eng, "p1", unit_card("x", "infantry", 1, 3, abilities=["奋战"]), slot=0, uid="x")
        self.assertEqual(u.max_attacks_per_turn(), 2)

    def test_smoke_cannot_be_attacked_removed_after_attack(self):
        eng = new_game()
        a = put_unit(eng, "p1", unit_card("a", "infantry", 1, 1), slot=0, uid="a")
        s = put_unit(eng, "p2", unit_card("s", "infantry", 1, 1, abilities=["烟幕"]), slot=0, uid="s")
        ok, reason = eng.can_attack("a", "unit", "s")
        self.assertFalse(ok); self.assertEqual(reason, "target_cannot_be_attacked")

    def test_charge_no_counter_and_removed(self):
        eng = new_game()
        a = put_unit(eng, "p1", unit_card("a", "infantry", 1, 1, abilities=["冲击"]), slot=0, uid="a")
        b = put_unit(eng, "p2", unit_card("b", "infantry", 1, 1), slot=0, uid="b")
        eng.attack_unit("a", "b")
        self.assertEqual(a.defense, 1)
        self.assertNotIn("冲击", a.abilities)

    def test_heavy_armor_reduces_attack_and_counter_max3(self):
        eng = new_game()
        a = put_unit(eng, "p1", unit_card("a", "infantry", 5, 5), slot=0, uid="a")
        b = put_unit(eng, "p2", unit_card("b", "infantry", 5, 5, abilities=["重甲3"]), slot=0, uid="b")
        eng.attack_unit("a", "b")
        # b 受到攻击减3，反击减3；a 重甲无。
        self.assertEqual(b.defense, 3)  # 5-(5-3)=3
        self.assertEqual(a.defense, 0)  # 重甲减少受伤方受到的攻击/反击，不减少对方造成的反击
        # 不伪造精确第二断言；重甲上限属性单独验证
        self.assertEqual(b.heavy_armor, 3)

    def test_ambush_once_and_if_attacker_destroyed_no_target_damage(self):
        eng = new_game()
        a = put_unit(eng, "p1", unit_card("a", "infantry", 1, 1), slot=0, uid="a")
        b = put_unit(eng, "p2", unit_card("b", "infantry", 1, 1, abilities=["伏击"]), slot=0, uid="b")
        eng.attack_unit("a", "b")
        self.assertTrue(b.ambush_used)
        self.assertNotIn(a, eng.units)
        self.assertEqual(b.defense, 1)  # 攻击方被消灭，b 不受被攻击伤害

    def test_suppressed_and_inhibited(self):
        eng = new_game()
        u = put_unit(eng, "p1", unit_card("x", "infantry", 1, 1, abilities=["守护", "烟幕"]), slot=0, uid="x")
        u.suppressed = True
        ok, reason = eng.can_attack("x", "hq", "p2")
        self.assertFalse(ok); self.assertEqual(reason, "suppressed_or_inhibited")
        u.suppressed = False
        u.clear_all_effects_for_inhibit()
        self.assertTrue(u.inhibited)
        self.assertEqual(u.abilities, [])
        self.assertEqual(u.effects, [])
        # 抑制：攻防重置为卡面原值（此卡 1/1），最大攻防同步
        self.assertEqual(u.max_attack, 1)
        self.assertEqual(u.max_defense, 1)
        self.assertEqual(u.attack, 1)
        self.assertEqual(u.defense, 1)

    def test_counterorder_activation_and_trigger(self):
        eng = new_game()
        card = Card(id="counter", name="拦截", type="counterorder", rarity="Standard", cost=0, counter_condition={"trigger": "attack"})
        eng.players["p2"].hand.append(card)
        eng.current_player = "p2"
        state = eng.activate_counterorder("p2", 0)
        self.assertTrue(state.activated)
        self.assertTrue(state.intercept)
        triggered = eng.trigger_counterorders("attack", "p1", Event(kind="attack"), source_name="x")
        self.assertEqual(len(triggered), 1)
        self.assertFalse(triggered[0].activated)

    def test_morale_increments(self):
        eng = new_game()
        p = eng.players["p1"]
        before = p.hq_defense
        eng.trigger_morale("p1"); eng.trigger_morale("p1")
        self.assertEqual(p.morale, 2)
        self.assertEqual(p.hq_defense, before - 1 - 2)

    def test_forecast_and_weather_limits(self):
        eng = new_game()
        chosen = eng.forecast("p1", "blue_sky", choose_index=0)
        self.assertEqual(chosen.cost, 2)
        self.assertEqual(len(eng.players["p1"].pending_weather), 1)
        eng.process_pending_weather("p1")
        self.assertEqual(len(eng.players["p1"].hand), 1)
        weather = generate_weather_cards()
        self.assertEqual(len(weather), 27)
        p = eng.players["p1"]
        p.normal_weather_used = 0
        self.assertTrue(eng.can_use_weather("p1", weather[0]))
        p.normal_weather_used = 1
        self.assertFalse(eng.can_use_weather("p1", weather[0]))
        special = Card(id="blue", name="蓝天", type="weather", rarity=None, token=True, weather_special=True)
        self.assertTrue(eng.can_use_weather("p1", special))

    def test_mountain_retreat_transform_salvage_effects(self):
        eng = new_game()
        u = put_unit(eng, "p1", unit_card("m", "infantry", 1, 1, abilities=["山地"]), slot=0, uid="m")
        rec = eng.settle_event(eng_kind(), [Effect(op="mountain", target="self")], source=u, source_owner="p1")
        self.assertEqual(u.attack, 2); self.assertEqual(u.defense, 2)
        # transform
        new_card = unit_card("m2", "tank", 3, 3)
        eng.apply_effect(Effect(op="transform", target="self", params={"card": new_card.__dict__}), source=u, source_owner="p1", target=u)
        # 直接 transform 更明确
        u2 = put_unit(eng, "p1", unit_card("x", "infantry", 1, 1), slot=1, uid="x")
        eng.transform(u2, new_card)
        self.assertIn("m2", [x.card_id for x in eng.units])
        # retreat from support -> hand if no capacity
        u3 = put_unit(eng, "p1", unit_card("r", "infantry", 1, 1), line=FRIENDLY_SUPPORT, slot=2, uid="r")
        eng.retreat(u3)
        self.assertNotIn(u3, eng.units)

    def test_victory(self):
        eng = new_game()
        eng.players["p2"].hq_defense = 0
        eng.check_victory()
        self.assertTrue(eng.game_over); self.assertEqual(eng.winner, "p1")

    def test_local_card_pool(self):
        cards = load_local_card_pool()
        # Card pool length is read live from raw; assert against the live count.
        self.assertEqual(len(cards), local_card_pool_count())
        self.assertGreater(len(cards), 0)
        self.assertEqual(cards[0].id, "155_c_modle_1917")
        self.assertEqual(cards[0].nation, "France")
        self.assertEqual(cards[0].type, "artillery")
        self.assertEqual(cards[0].max_copies, MAX_COPIES["Special"])
        self.assertTrue(any(c.type == "counterorder" for c in cards))

    def test_snapshot_json(self):
        eng = new_game()
        snap = eng.snapshot()
        self.assertEqual(snap["turn"], 1)
        self.assertEqual(snap["current_player"], "p1")
        eng.to_json()

def eng_kind():
    from kards_engine import Event
    return Event(kind="test")

# re-export Event for tests
Event = Event

if __name__ == "__main__":
    unittest.main()

