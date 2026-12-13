from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from kards_engine import KardsEngine, Unit, Card, Effect, load_semantic_card_pool, FRIENDLY_SUPPORT


class KardsEngineHookTest(unittest.TestCase):
    def test_per_card_trigger_condition_and_replacement_hooks(self):
        eng = KardsEngine(seed=0)
        p = eng.add_player("p1", nation="Britain")
        p.k = 0
        c = Card(id="hook_card", name="hook", type="infantry", nation="Britain", rarity="Standard", cost=1, attack=1, defense=1)
        u = Unit.from_card(c, "p1", "u1", FRIENDLY_SUPPORT, 0, 0)

        # No raw/semantic inference; only explicit registered effects run.
        self.assertEqual(eng.emit_trigger("turn_start", source=u, source_owner="p1"), [])
        self.assertEqual(p.k, 0)

        eng.register_condition("is_infantry", lambda source, *args: source is not None and source.type == "infantry")
        eng.register_card_effects(
            "hook_card",
            [Effect(op="add_k", target="owner", params={"amount": 1}, trigger="turn_start", condition={"is_infantry": True})],
        )
        eng.emit_trigger("turn_start", source=u, source_owner="p1")
        self.assertEqual(p.k, 1)

        eng.register_trigger_hook(lambda trigger, source, source_owner, target, event, context: Effect(op="add_k", target="owner", params={"amount": 10}) if trigger == "custom" else None)
        eng.emit_trigger("custom", source=u, source_owner="p1")
        self.assertEqual(p.k, 11)

        def replace_add_k(effect, source, source_owner, target, event, context):
            if effect.op == "add_k":
                return Effect(op="add_k", target="owner", params={"amount": 3})
            return None

        eng.register_replacement_hook(replace_add_k)
        eng.apply_effect(Effect(op="add_k", target="owner", params={"amount": 100}), source=u, source_owner="p1")
        self.assertEqual(p.k, 14)

    def test_load_semantic_card_pool_preserves_raw_but_does_not_infer_effects(self):
        row = {
            "card_index": 1,
            "key": "01",
            "card_id": "x",
            "name_zh": "测试",
            "name_en": "X",
            "faction": "Neutral",
            "card_type": "order",
            "rarity": "Standard",
            "kredits": 2,
            "operation_cost": 0,
            "attack": 0,
            "defense": 0,
            "keywords": [],
            "raw_effect": "对所有敌方单位造成 999 点伤害。",
            "engine_summary": "misaligned summary should not become Effect",
            "trigger": "on play",
            "target": "all enemy units",
            "effect": "999 damage",
            "conditions": "",
            "numbers": "999",
            "replacement_or_exception": "",
            "ordering": "",
            "hidden_info": "",
            "unknown": "",
            "confidence": "RAW_ONLY_UNVERIFIED",
            "unapplied": [],
        }
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "semantic.jsonl"
            p.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
            cards = load_semantic_card_pool(p)
        self.assertEqual(len(cards), 1)
        c = cards[0]
        self.assertEqual(c.id, "x")
        self.assertEqual(c.raw["description"], "对所有敌方单位造成 999 点伤害。")
        self.assertEqual(c.raw["semantic"]["engine_summary"], "misaligned summary should not become Effect")
        self.assertFalse(c.raw["engine_summary_is_executable"])
        self.assertTrue(c.raw["semantic_alignment_unverified"])
        self.assertEqual(c.effects, [])
        self.assertEqual(c.counter_effects, [])


if __name__ == "__main__":
    unittest.main()
