# -*- coding: utf-8 -*-
"""Explicit per-card effects, written in batches. No inference from raw/semantic text."""
from __future__ import annotations

from kards_engine import Effect, KardsEngine, Unit, FRONT, FRIENDLY_SUPPORT, ENEMY_SUPPORT

BATCH_SIZE = 10

# Batch 1: raw deck_cards.json order, keys CARD_INDEX local to this batch.
BATCH_1 = {
    "1st_airborne": [
        Effect(op="add_operation_cost", target="source", params={"amount": -1}, trigger="turn_start", condition={"target_is_mobilize": True}),
    ],
    "1st_airlanding_brigade": [
        Effect(op="retreat", target="specified", trigger="deploy", priority=2, order=0),
        Effect(op="grant", target="source", params={"ability": "blitz"}, trigger="deploy", priority=2, order=1, condition={"front_empty": True}),
    ],
    "22nd_guards_brigade": [
        Effect(op="veteran", target="source", trigger="turn_start", condition={"unit_turns_started_at_least": 3}),
    ],
    # 4. 25_pounder: no extra effect -> nothing to register.
    "2_pounder": [
        Effect(op="add_temporary_attack", target="source", params={"amount": 1}, trigger="attack", condition={"target_is_tank": True}),
    ],
    "3_7_antiair_gun": [
        Effect(op="suppress", target="enemy_air", trigger="deploy"),
    ],
    "bl_4_5_medium_gun": [
        Effect(op="suppress", target="specified", trigger="deploy"),
    ],
    # 8. 5th_brigade: no extra effect -> nothing to register.
    "6_pounder": [
        Effect(op="double_damage_vs_tank", target="source", trigger="attack", condition={"target_is_tank": True}),
    ],
    "85_pioneer_company": [
        Effect(op="add_operation_cost", target="order", params={"amount": -1}, trigger="first_order", condition={"first_order": True}),
    ],
    # BATCH_1 coverage repair: raw currently starts with 155_c_modle_1917..the_empire_strikes.
    # 1 155_c_modle_1917: mobilize-count scaling not implemented -> skipped.
    "aa_barrage": [
        Effect(op="retreat", target="specified", trigger="order", condition={"target_is_air": True}),
        Effect(op="heal_hq", target="own_hq", params={"amount": 2}, trigger="order"),
    ],
    # 3 aerial_reconnaissance: countermeasure -> skipped.
    # 4 atlantic_convoy: random US unit pool -> skipped.
    # 5 blockade: navy-deck-top detection -> skipped.
    "carpet_bombing": [
        Effect(op="damage", target="enemy_unit", params={"amount": 3}, trigger="order"),
    ],
    "close_air_support": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 1}, trigger="order", condition={"target_is_air": True, "target_nation": "Britain", "target_is_enemy": False}),
        Effect(op="buff", target="adjacent", params={"attack": 1, "defense": 1}, trigger="order"),
    ],
    "convoy_hx_175": [
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="order"),
    ],
    "cup_of_tea": [
        Effect(op="buff", target="friendly_nation_units", params={"attack": 0, "defense": 2, "nation": "Britain"}, trigger="order"),
    ],
    "the_empire_strikes": [
        Effect(op="damage", target="enemy_unit", params={"amount_from": "friendly_bomber_count"}, trigger="order"),
        Effect(op="damage_hq", target="enemy_hq", params={"amount_from": "friendly_bomber_count"}, trigger="order"),
    ],
}

SKIPPED_BATCH_1 = [
    {"card_id": "155_c_modle_1917", "name_zh": "155 毫米榴弹炮 1917", "batch": 1, "index": 1, "reason": "mobilize_count_scaling_not_implemented"},
    {"card_id": "aerial_reconnaissance", "name_zh": "空中侦察", "batch": 1, "index": 3, "reason": "countermeasure_not_implemented"},
    {"card_id": "atlantic_convoy", "name_zh": "大西洋护航队", "batch": 1, "index": 4, "reason": "random_us_unit_pool_not_implemented"},
    {"card_id": "blockade", "name_zh": "封锁", "batch": 1, "index": 5, "reason": "navy_deck_top_detection_not_implemented"},
]

VANILLA_BATCH_1 = {"25_pounder", "5th_brigade"}

# Batch 2: raw CARD_INDEX 11-20 in deck_cards.json order.
BATCH_2 = {
    "ultra": [
        Effect(op="cancel_order", target="order", trigger="counter"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="counter"),
    ],
    "unexpected_resistance": [
        Effect(op="suppress", target="unit", trigger="counter", condition={"destination_line": FRONT, "target_is_blitz": False}),
        Effect(op="destroy", target="unit", trigger="counter", condition={"destination_line": FRONT, "target_is_blitz": True}),
    ],
    "air_power": [
        Effect(op="destroy", target="specified", trigger="order", condition={"choice": 0, "target_is_tank": True}),
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order", condition={"choice": 1}),
    ],
    "delaying_tactics": [
        Effect(op="retreat", target="front_units", trigger="order"),
    ],
    "his_majestys_chosen": [
        Effect(op="choose_random_card_to_hand", target="owner", params={"nation": "Britain", "rarity": "Elite", "is_unit": True, "count": 3, "exclude_ids": ["his_majestys_chosen"], "token": True, "pool": "active_placeholder"}, trigger="order"),
    ],
    "rule_britannia": [
        Effect(op="buff", target="friendly_britain_units", params={"attack": 0, "defense": 2}, trigger="order", order=0),
        Effect(op="set_attack", target="friendly_britain_units", params={"from_defense": True}, trigger="order", order=1),
    ],
    "111th_indian_brigade": [
        Effect(op="hq_gain_bonus", target="own_hq", params={"amount": 1}, trigger="hq_defense_gain"),
    ],
    "17_pounder": [
        Effect(op="suppress", target="specified", trigger="deploy"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="deploy", condition={"target_is_tank": True}),
    ],
    "daylight_bombing": [
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order"),
        Effect(op="add_extra_slots", target="opponent", params={"amount": -1}, trigger="order"),
    ],
    "the_desert_rats": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="order"),
        Effect(op="suppress", target="specified", trigger="order"),
    ],
}

SKIPPED_BATCH_2 = []

VANILLA_BATCH_2: set[str] = set()

# Batch 3: raw CARD_INDEX 21-30 in deck_cards.json order.
BATCH_3 = {
    "finest_hour": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 1}, trigger="order", condition={"target_is_air": True}),
        Effect(op="grant", target="specified", params={"ability": "blitz"}, trigger="order", condition={"target_is_air": True}),
    ],
    "fortification": [
        Effect(op="heal_hq", target="owner", params={"amount": 7}, trigger="order"),
    ],
    # 23 precision_bombing: self-cost reduction not implemented -> skipped.
    "for_the_king": [
        Effect(op="damage", target="specified", params={"amount": 5}, trigger="order", condition={"target_is_tank": True}),
    ],
    "grounded": [
        Effect(op="add_to_deck_top", target="specified", trigger="order"),
    ],
    "hms_illustrious": [
        Effect(op="add_token", target="owner", params={"count": 2, "card": {"id": "swordfish_mk_i", "name": "剑鱼 Mk I", "type": "bomber", "rarity": None, "token": True, "cost": 1, "attack": 1, "defense": 3, "abilities": []}, "add_to_board": True, "line": FRIENDLY_SUPPORT, "slot": 0, "slot_auto": True, "grant_abilities": ["blitz"]}, trigger="order"),
    ],
    # 27 interception: order cancellation target filtering not implemented -> skipped.
    "lend_lease": [
        Effect(op="draw", target="owner", params={"amount": 4}, trigger="order"),
    ],
    "mi5": [
        Effect(op="random_hand_to_deck_top", target="opponent", params={"amount": 1}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
}

SKIPPED_BATCH_3 = [
    {"card_id": "precision_bombing", "name_zh": "精准轰炸", "batch": 3, "index": 3, "reason": "self_cost_reduction_not_implemented"},
    {"card_id": "interception", "name_zh": "拦截", "batch": 3, "index": 7, "reason": "order_cancellation_target_filter_not_implemented"},
    {"card_id": "the_merchant_navy", "name_zh": "商船队", "batch": 3, "index": 9, "reason": "attacker_retreat_on_attack_not_implemented"},
]

VANILLA_BATCH_3: set[str] = set()

# Batch 4: raw CARD_INDEX 31-40 in deck_cards.json order.
BATCH_4 = {
    # 31 monty: adjacent target expansion not implemented -> skipped.
    "monty": [
        Effect(op="suppress", target="specified", trigger="order"),
        Effect(op="suppress", target="adjacent_units", trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    # 32 national_fire_service: per-instance HQ damage cap not implemented -> skipped.
    "naval_power": [
        Effect(op="suppress", target="specified", trigger="order"),
        Effect(op="heal_hq", target="owner", params={"amount": 3}, trigger="order"),
    ],
    "naval_support": [
        Effect(op="set_attack", target="specified", params={"from_defense": True}, trigger="order"),
    ],
    # 35 night_raid: random order copy + local token not implemented -> skipped.
    # 36 radar_alert: random faction air + cost closeness not implemented -> skipped.
    # 37 raid: next-enemy-turn hand cost +2 not implemented -> skipped.
    # 38 rescue_mission: copy original + add 2 not implemented -> skipped.
    "resolute_defense": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 3}, trigger="order", condition={"target_is_guard": True}),
    ],
    # 40 secret_operatives: cancellation + target buff not implemented -> skipped.
}

SKIPPED_BATCH_4 = [
    {"card_id": "national_fire_service", "name_zh": "国家消防局", "batch": 4, "index": 2, "reason": "per_instance_hq_damage_cap_not_implemented"},
    {"card_id": "night_raid", "name_zh": "夜袭", "batch": 4, "index": 5, "reason": "random_order_copy_and_local_token_not_implemented"},
    {"card_id": "radar_alert", "name_zh": "雷达警报", "batch": 4, "index": 6, "reason": "random_faction_air_and_cost_closeness_not_implemented"},
    {"card_id": "raid", "name_zh": "奇袭", "batch": 4, "index": 7, "reason": "next_enemy_turn_hand_cost_modifier_not_implemented"},
    {"card_id": "rescue_mission", "name_zh": "营救任务", "batch": 4, "index": 8, "reason": "copy_original_and_add_2_not_implemented"},
    {"card_id": "secret_operatives", "name_zh": "秘密特工", "batch": 4, "index": 10, "reason": "order_cancellation_and_target_buff_not_implemented"},
]

VANILLA_BATCH_4: set[str] = set()

# Batch 5: raw CARD_INDEX 41-50 in deck_cards.json order.
BATCH_5 = {
    "shelling": [
        Effect(op="suppress", target="enemy_unit", trigger="order"),
        Effect(op="damage", target="enemy_unit", params={"amount": 1}, trigger="order"),
        Effect(op="add_extra_slots", target="opponent", params={"amount": -1}, trigger="order"),
    ],
    "supply_drop": [
        Effect(op="buff", target="specified", params={"attack": 0, "defense": 4}, trigger="order", condition={"target_type_in": ["tank", "infantry"]}),
        Effect(op="grant", target="specified", params={"ability": "guard"}, trigger="order", condition={"target_type_in": ["tank", "infantry"]}),
        Effect(op="remove_ability", target="specified", params={"ability": "smoke"}, trigger="order", condition={"target_type_in": ["tank", "infantry"]}),
    ],
    # 43 tactical_withdrawal: retreat + repair + reactivation not implemented -> skipped.
    "the_commonwealth": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 20}, trigger="order", condition={"own_hq_defense_at_least_30": True}),
        Effect(op="draw", target="owner", params={"amount": 4}, trigger="order", condition={"own_hq_defense_at_least_30": True}),
    ],
    # 45 1st_airborne: already recorded in batch1 skipped.
    # 46 1st_airlanding_brigade: already recorded in batch1 skipped.
    # 47 22nd_guards_brigade: already recorded in batch1 skipped.
    # 48 25_pounder: already batch1 vanilla.
    # 49 2_pounder: already batch1 skipped.
    # 50 3_7_antiair_gun: already batch1 registered.
}

SKIPPED_BATCH_5 = [
    {"card_id": "tactical_withdrawal", "name_zh": "战术撤退", "batch": 5, "index": 3, "reason": "retreat_repair_and_reactivation_not_implemented"},
]

VANILLA_BATCH_5: set[str] = set()

# Batch 6: raw CARD_INDEX 51-60 in deck_cards.json order.
BATCH_6 = {
    # 51 bl_4_5_medium_gun: duplicate batch1 registered.
    # 52 5th_brigade: vanilla + guard; no extra effect.
    # 53 6_pounder: duplicate batch1 skipped.
    # 54 85_pioneer_company: duplicate batch1 skipped.
    "mosquito_fb_mk_vi": [
        Effect(op="damage", target="specified", params={"amount": 4}, trigger="deploy"),
    ],
    # 56 no_43_commando: random after order not implemented -> skipped.
    "raaf_lightning_f4": [
        Effect(op="retreat", target="specified", trigger="deploy"),
    ],
    "p40_kittyhawk": [
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="deploy", condition={"choice": 0, "target_is_ground": True}),
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 2}, trigger="deploy", condition={"choice": 1}),
    ],
    # 59 qf_40mm_mk_iii: conditional copy not implemented -> skipped.
    "26_engineer_regiment": [
        Effect(op="buff", target="friendly_others", params={"attack": 0, "defense": 2}, trigger="deploy"),
    ],
}

SKIPPED_BATCH_6 = [
    {"card_id": "no_43_commando", "name_zh": "第 43 突击队", "batch": 6, "index": 6, "reason": "random_after_friendly_order_not_implemented"},
    {"card_id": "qf_40mm_mk_iii", "name_zh": "40 毫米高射炮  Mk III", "batch": 6, "index": 9, "reason": "conditional_copy_not_implemented"},
]

VANILLA_BATCH_6 = {"5th_brigade"}

# Batch 7: raw CARD_INDEX 61-70 in deck_cards.json order.
BATCH_7 = {
    # 61 royal_ulster_rifles: HQ damage redirect not implemented -> skipped.
    "royal_west_kents": [
        Effect(op="buff", target="friendly_others", params={"attack": 2, "defense": 0}, trigger="passive", condition={"target_is_guard": True}),
        Effect(op="grant", target="friendly_others", params={"ability": "blitz"}, trigger="passive", condition={"target_is_guard": True}),
    ],
    # 63 sexton: remembered target re-pin not implemented -> skipped.
    "blackburn_skua_mk_ii": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="deploy"),
        Effect(op="suppress", target="specified", trigger="deploy"),
    ],
    # 65 spitfire_mk_ia: vanilla.
    # 66 spitfire_mk_v: vanilla.
    "stirling_mk_i_s3": [
        Effect(op="add_token", target="owner", params={"count": 1, "card": {"id": "gladiator_escort", "name": "角斗士护航机", "type": "fighter", "rarity": None, "token": True, "cost": 1, "attack": 1, "defense": 1, "abilities": []}, "add_to_board": True, "line": FRIENDLY_SUPPORT, "slot": 0}, trigger="deploy"),
    ],
    # 68 swordfish_mk_i: vanilla.
    # 69 tempest_mk_v: enemy-turn duration not implemented -> skipped.
    # 70 typhoon_mk_ib: global retreat trigger not implemented -> skipped.
}

SKIPPED_BATCH_7 = [
    {"card_id": "royal_ulster_rifles", "name_zh": "皇家阿尔斯特步枪兵团", "batch": 7, "index": 1, "reason": "hq_damage_redirect_not_implemented"},
    {"card_id": "sexton", "name_zh": "司事火炮", "batch": 7, "index": 3, "reason": "remembered_target_repin_not_implemented"},
    {"card_id": "tempest_mk_v", "name_zh": "暴风 Mk V", "batch": 7, "index": 9, "reason": "enemy_turn_duration_not_implemented"},
    {"card_id": "typhoon_mk_ib", "name_zh": "台风 Mk Ib", "batch": 7, "index": 10, "reason": "global_retreat_trigger_not_implemented"},
]

VANILLA_BATCH_7 = {"spitfire_mk_ia", "spitfire_mk_v", "swordfish_mk_i"}

# Batch 8: raw CARD_INDEX 71-80 in deck_cards.json order.
BATCH_8 = {
    # 71 valentine_mk_iii: vanilla + fury.
    "welsh_guards": [
        Effect(op="buff", target="specified", params={"attack": 0, "defense": 1}, trigger="deploy"),
    ],
    # 73 east_surrey_regiment: vanilla + guard.
    # 74 m3a3_honey: global friendly-draw trigger not implemented -> skipped.
    "m3a3_honey": [
        Effect(op="draw_hq_bonus", target="own_hq", params={"amount": 1}, trigger="draw"),
    ],
    # 75 no_1_commando: combat-damage kill wording needs precise verification -> skipped.
    "albacore_mk_i": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="deploy", condition={"target_is_ground": True}),
        Effect(op="suppress", target="specified", trigger="deploy", condition={"target_is_ground": True}),
    ],
    # 77 argyllshire_highlanders: other-guard trigger not implemented -> skipped.
    "baluch_regiment": [
        Effect(op="heal_hq", target="owner", params={"amount": 3}, trigger="deploy"),
    ],
    # 79 black_watch: enemy order cost +2 not implemented -> skipped.
    # 80 blenheim_mk_iv: vanilla.
}

SKIPPED_BATCH_8 = [
    {"card_id": "no_1_commando", "name_zh": "第 1 突击队", "batch": 8, "index": 5, "reason": "combat_damage_kill_wording_needs_precise_verification"},
    {"card_id": "argyllshire_highlanders", "name_zh": "阿盖尔和萨瑟兰高地人团", "batch": 8, "index": 7, "reason": "other_guard_trigger_not_implemented"},
    {"card_id": "black_watch", "name_zh": "黑卫士兵团", "batch": 8, "index": 9, "reason": "enemy_order_cost_modifier_not_implemented"},
]

VANILLA_BATCH_8 = {"valentine_mk_iii", "east_surrey_regiment", "blenheim_mk_iv"}

# Batch 9: raw CARD_INDEX 81-90 in deck_cards.json order.
BATCH_9 = {
    "m4_firefly": [
        Effect(op="damage", target="specified", params={"amount": 5}, trigger="deploy", condition={"target_is_tank": True}),
    ],
    # 82 churchill_mk_iv: vanilla + guard/heavyArmor.
    # 83 9_2_coastal_gun: damage-to-HQ equality not implemented -> skipped.
    "coldstream_guards": [
        Effect(op="add_to_hand", target="owner", params={"card": {"id": "naval_support", "name": "海军支援", "type": "order", "rarity": None, "token": True, "cost": 2}}, trigger="deploy"),
    ],
    # 85 a34_comet: on-HQ-damage draw not implemented -> skipped.
    # 86 no_10_commando: random after Britain order not implemented -> skipped.
    # 87 cromwell_mk_iv: pin-to-inhibit trigger not implemented -> skipped.
    # 88 crusader_mk_ii: faction-filtered draw trigger not implemented -> skipped.
    # 89 humber_mk_ii: vanilla + fury.
    # 90 gladiator_mk_i: vanilla.
}

SKIPPED_BATCH_9 = [
    {"card_id": "9_2_coastal_gun", "name_zh": "9.2 英寸岸防炮", "batch": 9, "index": 3, "reason": "damage_to_hq_equality_not_implemented"},
    {"card_id": "a34_comet", "name_zh": "A34 彗星", "batch": 9, "index": 5, "reason": "on_hq_damage_draw_not_implemented"},
    {"card_id": "no_10_commando", "name_zh": "第 10 突击队", "batch": 9, "index": 6, "reason": "random_after_britain_order_not_implemented"},
    {"card_id": "cromwell_mk_iv", "name_zh": "克伦威尔 Mk IV", "batch": 9, "index": 7, "reason": "pin_to_inhibit_trigger_not_implemented"},
    {"card_id": "crusader_mk_ii", "name_zh": "十字军 Mk II", "batch": 9, "index": 8, "reason": "faction_filtered_draw_trigger_not_implemented"},
]

VANILLA_BATCH_9 = {"churchill_mk_iv", "humber_mk_ii", "gladiator_mk_i"}

# Batch 10: raw CARD_INDEX 91-100 in deck_cards.json order.
BATCH_10 = {
    "manchester_ia": [
        Effect(op="add_to_hand", target="owner", params={"card": {"id": "precision_bombing", "name": "精准轰炸", "type": "order", "rarity": None, "token": True, "cost": 7}}, trigger="deploy"),
    ],
}
SKIPPED_BATCH_10 = [
    {"card_id": "gladiator_escort", "name_zh": "角斗士护航机", "batch": 10, "index": 1, "reason": "named_unit_damage_redirect_not_implemented"},
    {"card_id": "hudson_mk_iii", "name_zh": "哈德逊 Mk III", "batch": 10, "index": 4, "reason": "on_kill_grant_fury_until_end_turn_not_implemented"},
    {"card_id": "lancaster_b_iii", "name_zh": "兰开斯特 B.III", "batch": 10, "index": 9, "reason": "on_hq_damage_enemy_hand_cost_not_implemented"},
]
VANILLA_BATCH_10 = {"grenadier_guards", "hampden_mk_i", "hurricane_mk_i", "hurricane_mk_iia", "lancashire_fusiliers", "lancaster_mk_i"}

# Batch 11: raw CARD_INDEX 101-110 in deck_cards.json order.
BATCH_11 = {
    # 101 matilda_mk_ii: pin on damaged-by-self not implemented -> skipped.
    # 102 french_75: first-unit-per-turn not implemented -> skipped.
    "expeditionary_corps": [
        Effect(op="add_card_to_deck", target="opponent", params={"card": {"id": "resistance_b", "name": "抵抗", "type": "order", "rarity": None, "token": True, "cost": 0}}, trigger="deploy"),
    ],
    "h75c1": [
        Effect(op="grant", target="specified", params={"ability": "mobilize"}, trigger="deploy"),
    ],
    # 105 hotchkiss_h35: non-France other trigger not implemented -> skipped.
    # 106 2e_rmt: non-France filtered mass buff not implemented -> skipped.
    # 107 m_s_406: vanilla.
    "1er_rgiment_tranger": [
        Effect(op="grant", target="source", params={"ability": "blitz"}, trigger="deploy", condition={"choice": 0}),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="deploy", condition={"choice": 0}),
        Effect(op="grant", target="source", params={"ability": "guard"}, trigger="deploy", condition={"choice": 1}),
        Effect(op="heal_hq", target="owner", params={"amount": 4}, trigger="deploy", condition={"choice": 1}),
    ],
    # 109 km_admiral_hipper: return hand + next enemy turn restrictions not implemented -> skipped.
    # 110 airstrike: countermeasure return + random discard not implemented -> skipped.
}

SKIPPED_BATCH_11 = [
    {"card_id": "matilda_mk_ii", "name_zh": "玛蒂尔达 Mk II", "batch": 11, "index": 1, "reason": "pin_damaged_by_self_not_implemented"},
    {"card_id": "french_75", "name_zh": "75 毫米野战炮", "batch": 11, "index": 2, "reason": "first_unit_per_turn_not_implemented"},
    {"card_id": "hotchkiss_h35", "name_zh": "哈奇开斯 H35", "batch": 11, "index": 5, "reason": "non_france_other_trigger_not_implemented"},
    {"card_id": "2e_rmt", "name_zh": "乍得行进团", "batch": 11, "index": 6, "reason": "non_france_filtered_mass_buff_not_implemented"},
    {"card_id": "km_admiral_hipper", "name_zh": "KM 希佩尔海军上将号", "batch": 11, "index": 9, "reason": "return_hand_and_next_enemy_turn_restrictions_not_implemented"},
    {"card_id": "airstrike", "name_zh": "空袭", "batch": 11, "index": 10, "reason": "countermeasure_return_and_random_discard_not_implemented"},
]

VANILLA_BATCH_11 = {"m_s_406"}

# Batch 12: raw CARD_INDEX 111-120 in deck_cards.json order.
BATCH_12 = {
    "air_blitz": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 3}, trigger="order"),
    ],
    "annihilation": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_cost_le": 5}),
        Effect(op="random_discard", target="opponent", params={"count": 1}, trigger="order"),
    ],
    "km_bismarck": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 8}, trigger="order"),
    ],
    "blackout": [
        Effect(op="suppress", target="enemy_air", trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    # 115 blitzkrieg: operation-cost reduction + temporary duration not implemented -> skipped.
    # 116 breakthrough: on-kill operation-cost reduction not implemented -> skipped.
    # 117 careless_talk: enemy-deploy trigger not implemented -> skipped.
    # 118 combined_arms: distinct-type count not implemented -> skipped.
    # 119 dive_bombing: temporary attack-zero duration not implemented -> skipped.
    "eagle_claws": [
        Effect(op="damage", target="enemy_support_units", params={"amount": 2}, trigger="order"),
    ],
}

SKIPPED_BATCH_12 = [
    {"card_id": "blitzkrieg", "name_zh": "闪电战", "batch": 12, "index": 5, "reason": "operation_cost_reduction_and_temporary_duration_not_implemented"},
    {"card_id": "breakthrough", "name_zh": "突破", "batch": 12, "index": 6, "reason": "on_kill_operation_cost_reduction_not_implemented"},
    {"card_id": "careless_talk", "name_zh": "无心漫谈", "batch": 12, "index": 7, "reason": "enemy_deploy_trigger_not_implemented"},
    {"card_id": "combined_arms", "name_zh": "协同作战", "batch": 12, "index": 8, "reason": "distinct_type_count_not_implemented"},
    {"card_id": "dive_bombing", "name_zh": "俯冲轰炸", "batch": 12, "index": 9, "reason": "temporary_attack_zero_duration_not_implemented"},
]

VANILLA_BATCH_12: set[str] = set()

# Batch 13: raw CARD_INDEX 121-130 in deck_cards.json order.
BATCH_13 = {
    # 121 encirclement: copy to same line + blitz not implemented -> skipped.
    # 122 enigma: draw until hand parity not implemented -> skipped.
    # 123 arming_the_resistance: overflow-to-deck resistance not implemented -> skipped.
    "call_to_the_colonies": [
        Effect(op="heal_hq", target="owner", params={"amount": 8}, trigger="order", condition={"choice": 0}),
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="order", condition={"choice": 1}),
    ],
    "fortified_position": [
        Effect(op="suppress", target="specified", trigger="order"),
        Effect(op="retreat", target="specified", trigger="order", condition={"target_is_front": True}),
    ],
    # 126 western_allies: deck-top source + support not implemented -> skipped.
    "liberation": [
        Effect(op="add_card_to_deck", target="opponent", params={"count": 3, "card": {"id": "resistance_b", "name": "抵抗", "type": "order", "rarity": None, "token": True, "cost": 0}}, trigger="order"),
        Effect(op="heal_hq", target="owner", params={"amount": 6}, trigger="order"),
    ],
    # 128 sabotage: discard + copy to own hand not implemented -> skipped.
    "sortie": [
        Effect(op="grant", target="specified", params={"ability": "mobilize"}, trigger="order", condition={"choice": 0}),
        Effect(op="add_to_hand", target="owner", params={"card": {"id": "frappe", "name": "攻击", "type": "order", "rarity": None, "token": True, "cost": 1}}, trigger="order", condition={"choice": 1}),
    ],
    "vive_la_resistance": [
        Effect(op="add_card_to_deck", target="opponent", params={"count": 2, "card": {"id": "resistance_b", "name": "抵抗", "type": "order", "rarity": None, "token": True, "cost": 0}}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
}

SKIPPED_BATCH_13 = [
    {"card_id": "encirclement", "name_zh": "包围", "batch": 13, "index": 1, "reason": "copy_same_line_and_blitz_not_implemented"},
    {"card_id": "enigma", "name_zh": "恩尼格玛", "batch": 13, "index": 2, "reason": "draw_until_hand_parity_not_implemented"},
    {"card_id": "arming_the_resistance", "name_zh": "武装抵抗", "batch": 13, "index": 3, "reason": "overflow_to_deck_resistance_not_implemented"},
    {"card_id": "western_allies", "name_zh": "西方盟友", "batch": 13, "index": 6, "reason": "deck_top_source_and_support_not_implemented"},
    {"card_id": "sabotage", "name_zh": "毁坏", "batch": 13, "index": 8, "reason": "discard_and_copy_not_implemented"},
]

VANILLA_BATCH_13: set[str] = set()

# Batch 14: raw CARD_INDEX 131-140 in deck_cards.json order.
BATCH_14 = {
    "2e_brigade": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="turn_start", condition={"target_is_mobilize": True}),
    ],
    # 132 48e_rgiment_dinfanterie: conditional guard not implemented -> skipped.
    # 133 b26_groupe_bretagne: first-order HQ damage not implemented -> skipped.
    # 134 char_b1_bis: first-unit conditional blitz not implemented -> skipped.
    # 135 dewoitine_d_520: vs-air damage +2 not implemented -> skipped.
    "fast_heinz": [
        Effect(op="buff", target="friendly_nation_units", params={"attack": 2, "defense": 1, "nation": "Germany", "type": "tank"}, trigger="order"),
    ],
    # 137 from_the_deep: enemy-deploy destroy not implemented -> skipped.
    "iron_from_the_north": [
        Effect(op="add_k", target="owner", params={"amount": 3}, trigger="order", condition={"own_front": True}),
    ],
    "joint_operation": [
        Effect(op="damage", target="specified", params={"amount_from": "distinct_own_unit_types"}, trigger="order"),
    ],
    "kriegsmarine": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount_from": "enemy_hand_count"}, trigger="order"),
        Effect(op="random_discard", target="opponent", params={"count": 1}, trigger="order"),
    ],
}

SKIPPED_BATCH_14 = [
    {"card_id": "48e_rgiment_dinfanterie", "name_zh": "第 48 团", "batch": 14, "index": 2, "reason": "conditional_guard_not_implemented"},
    {"card_id": "b26_groupe_bretagne", "name_zh": "B-26 布列塔尼大队", "batch": 14, "index": 3, "reason": "first_order_hq_damage_not_implemented"},
    {"card_id": "char_b1_bis", "name_zh": "B1 重型坦克 II 型", "batch": 14, "index": 4, "reason": "first_unit_conditional_blitz_not_implemented"},
    {"card_id": "dewoitine_d_520", "name_zh": "地瓦丁 D.520", "batch": 14, "index": 5, "reason": "vs_air_damage_bonus_not_implemented"},
    {"card_id": "from_the_deep", "name_zh": "来自深处", "batch": 14, "index": 7, "reason": "enemy_deploy_destroy_not_implemented"},
]

VANILLA_BATCH_14: set[str] = set()

# Batch 15: raw CARD_INDEX 141-150 in deck_cards.json order.
BATCH_15 = {
    # 141 lurking_danger: draw countermeasures not implemented -> skipped.
    # 142 missing: move-to-front destroy trigger not implemented -> skipped.
    # 143 reichsbank: next turn +5 + no orders not implemented -> skipped.
    "reinforcements": [
        Effect(op="repair", target="own_unit", trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    # 145 retaliation: on-own-HQ-damage mirror not implemented -> skipped.
    "10_5_cm_lefh": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 2}, trigger="deploy"),
    ],
    # 147 141_gebirgsjger: enemy-order immunity not implemented -> skipped.
    # 148 158_nachschub: once-per-turn on-kill add_k not implemented -> skipped.
    # 149 15_cm_autokanone: friendly deployed HQ damage not implemented -> skipped.
    # 150 1_infantry_regiment: vanilla.
}

SKIPPED_BATCH_15 = [
    {"card_id": "lurking_danger", "name_zh": "潜在危险", "batch": 15, "index": 1, "reason": "draw_countermeasures_not_implemented"},
    {"card_id": "missing", "name_zh": "失踪", "batch": 15, "index": 2, "reason": "move_to_front_destroy_trigger_not_implemented"},
    {"card_id": "reichsbank", "name_zh": "德意志帝国银行", "batch": 15, "index": 3, "reason": "next_turn_add_k_and_no_orders_not_implemented"},
    {"card_id": "retaliation", "name_zh": "复仇", "batch": 15, "index": 5, "reason": "on_own_hq_damage_mirror_not_implemented"},
    {"card_id": "141_gebirgsjger", "name_zh": "第 141 山地猎兵团", "batch": 15, "index": 7, "reason": "enemy_order_immunity_not_implemented"},
    {"card_id": "158_nachschub", "name_zh": "第 158 补给营", "batch": 15, "index": 8, "reason": "once_per_turn_on_kill_add_k_not_implemented"},
    {"card_id": "15_cm_autokanone", "name_zh": "150 毫米榴弹炮", "batch": 15, "index": 9, "reason": "friendly_deployed_hq_damage_not_implemented"},
]

VANILLA_BATCH_15 = {"1_infantry_regiment"}

# Batch 16: raw CARD_INDEX 151-160 in deck_cards.json order.
BATCH_16 = {
    "22_infantry_regiment": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="turn_end", condition={"own_front": True}),
    ],
    "25_panzergrenadier": [
        Effect(op="grant", target="source", params={"ability": "guard"}, trigger="move", condition={"line": FRONT}),
    ],
    "33_panzergrenadier": [
        Effect(op="buff", target="friendly_nation_units", params={"attack": 2, "defense": 0, "type": "tank"}, trigger="deploy"),
    ],
    # 154 3_fallschirmjger: per-line tank count not implemented -> skipped.
    "4_pioneer_battalion": [
        Effect(op="buff", target="friendly_front_units", params={"defense": 1, "types": ["infantry", "tank", "artillery"]}, trigger="deploy"),
    ],
    # 156 88_mm_flak: double damage vs air/tank not implemented -> skipped.
    # 157 greif: other-tank operation-cost reduction not implemented -> skipped.
    # 158 arado_ar_196: conditional order draw not implemented -> skipped.
    "komet": [
        Effect(op="return_to_hand", target="source", trigger="turn_end"),
    ],
    # 160 dornier_do_217: on-kill random discard not implemented -> skipped.
}

SKIPPED_BATCH_16 = [
    {"card_id": "3_fallschirmjger", "name_zh": "第 3 空降猎兵团", "batch": 16, "index": 4, "reason": "per_line_tank_count_not_implemented"},
    {"card_id": "88_mm_flak", "name_zh": "88 毫米高射炮", "batch": 16, "index": 6, "reason": "double_damage_vs_air_tank_not_implemented"},
    {"card_id": "greif", "name_zh": "狮鹫指挥车", "batch": 16, "index": 7, "reason": "other_tank_operation_cost_reduction_not_implemented"},
    {"card_id": "arado_ar_196", "name_zh": "Ar 196", "batch": 16, "index": 8, "reason": "conditional_order_draw_not_implemented"},
    {"card_id": "dornier_do_217", "name_zh": "Do 217", "batch": 16, "index": 10, "reason": "on_kill_random_discard_not_implemented"},
]

VANILLA_BATCH_16: set[str] = set()

# Batch 17: raw CARD_INDEX 161-170 in deck_cards.json order.
BATCH_17 = {
    # 161 rush_production: temporary on-deploy buff not implemented -> skipped.
    "sky_barons": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_is_air": True}),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    # 163 spoils_of_war: deck top 3 reorder not implemented -> skipped.
    # 164 stranglehold: clear remaining K not implemented -> skipped.
    "sudden_strike": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_kredits_at_most_2": True}),
    ],
    "suppression": [
        Effect(op="inhibit", target="specified", trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order", condition={"own_air": True}),
    ],
    "tactical_strike": [
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order", condition={"target_is_support": False}),
        Effect(op="damage", target="specified", params={"amount": 4}, trigger="order", condition={"target_is_support": True}),
    ],
    # 168 u375: random filtered discard -> implemented with cost_le.
    "u375": [
        Effect(op="random_discard", target="opponent", params={"count": 1, "cost_le": 5}, trigger="order"),
    ],
    # 169 u48: next enemy turn no deploy not implemented -> skipped.
    "wolfpack": [
        Effect(op="return_to_hand", target="specified", trigger="order"),
        Effect(op="random_discard", target="opponent", params={"count": 1}, trigger="order"),
    ],
}

SKIPPED_BATCH_17 = [
    {"card_id": "rush_production", "name_zh": "加急生产", "batch": 17, "index": 1, "reason": "temporary_on_deploy_buff_not_implemented"},
    {"card_id": "spoils_of_war", "name_zh": "战利品", "batch": 17, "index": 3, "reason": "deck_top_3_reorder_not_implemented"},
    {"card_id": "stranglehold", "name_zh": "截断", "batch": 17, "index": 4, "reason": "clear_remaining_k_not_implemented"},
    {"card_id": "u48", "name_zh": "U-48", "batch": 17, "index": 9, "reason": "next_enemy_turn_no_deploy_not_implemented"},
]

VANILLA_BATCH_17: set[str] = set()

# Batch 18: raw CARD_INDEX 171-180 in deck_cards.json order.
BATCH_18 = {
    # 171 exploit_the_gap: conditional deck reorder + cost zero not implemented -> skipped.
    # 172 pursuit: retreat + temporary operation reduction not implemented -> skipped.
    # 173 afrika_korps: random Germany Elite not implemented -> skipped.
    "root_out_the_enemy": [
        Effect(op="buff", target="all_units", params={"attack": -1, "defense": -2}, trigger="order"),
    ],
    # 175 8_fallschirmjger: vanilla + blitz + fury.
    # 176 3_7cm_flak_37: vanilla + blitz.
    "flammpanzer": [
        Effect(op="destroy", target="specified", trigger="deploy", condition={"target_kredits_at_most_1": True}),
    ],
    "fw_190_a": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="deploy"),
    ],
    # 179 980_volksgrenadier: vanilla.
    # 180 heinkel_he_219: explicit fight op not implemented -> skipped.
}

SKIPPED_BATCH_18 = [
    {"card_id": "exploit_the_gap", "name_zh": "扩大优势", "batch": 18, "index": 1, "reason": "conditional_deck_reorder_and_cost_zero_not_implemented"},
    {"card_id": "pursuit", "name_zh": "追击", "batch": 18, "index": 2, "reason": "retreat_and_temporary_operation_reduction_not_implemented"},
    {"card_id": "afrika_korps", "name_zh": "非洲军团", "batch": 18, "index": 3, "reason": "random_germany_elite_not_implemented"},
    {"card_id": "heinkel_he_219", "name_zh": "He 219 夜枭", "batch": 18, "index": 10, "reason": "explicit_fight_op_not_implemented"},
]

VANILLA_BATCH_18 = {"8_fallschirmjger", "3_7cm_flak_37", "980_volksgrenadier"}

# Batch 19: raw CARD_INDEX 181-190 in deck_cards.json order.
BATCH_19 = {
    # 181 henschel_hs_123: vanilla.
    # 182 henschel_hs_126: per-line distinct non-tank type buff not implemented -> skipped.
    "hummel": [
        Effect(op="retreat", target="specified", trigger="deploy", condition={"own_tank": True}),
    ],
    # 184 jagdpanther: vanilla.
    # 185 sd_kfz_222: adjacent ground attack aura not implemented -> skipped.
    "stug_iiif": [
        Effect(op="double_damage_vs_tank", target="source", trigger="attack", condition={"target_is_tank": True}),
    ],
    # 187 stug_iiig: damage ignores heavy armor not implemented -> skipped.
    "stug_iv": [
        Effect(op="double_damage_vs_tank", target="source", trigger="attack", condition={"target_is_tank": True}),
    ],
    # 189 tiger_ih: cannot be pinned not implemented -> skipped.
    # 190 tiger_ie: enemy order immunity not implemented -> skipped.
}

SKIPPED_BATCH_19 = [
    {"card_id": "henschel_hs_126", "name_zh": "Hs 126", "batch": 19, "index": 2, "reason": "distinct_non_tank_type_count_not_implemented"},
    {"card_id": "sd_kfz_222", "name_zh": "Sd KFz 222", "batch": 19, "index": 5, "reason": "adjacent_ground_buff_not_implemented"},
    {"card_id": "stug_iiig", "name_zh": "三号突击炮 G 型", "batch": 19, "index": 7, "reason": "damage_ignores_heavy_armor_not_implemented"},
    {"card_id": "tiger_ih", "name_zh": "虎式坦克 H 型", "batch": 19, "index": 9, "reason": "cannot_be_pinned_not_implemented"},
    {"card_id": "tiger_ie", "name_zh": "虎式坦克 E 型", "batch": 19, "index": 10, "reason": "enemy_order_immunity_not_implemented"},
]

VANILLA_BATCH_19 = {"henschel_hs_123", "jagdpanther"}

# Batch 20: raw CARD_INDEX 191-200 in deck_cards.json order.
BATCH_20 = {
    # 191 wirbelwind: enemy-air deployed pin while front not implemented -> skipped.
    "361_afrika_regiment": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 3}, trigger="move", condition={"line": FRONT}),
    ],
    # 193 panzer_iiig: pincer raw + cannot-be-pinned not implemented -> skipped.
    # 194 wespe: conditional +1 attack not implemented -> skipped.
    # 195 blohm_voss_bv_138: friendly-counter trigger not implemented -> skipped.
    # 196 junkers_ju_188_e: vanilla + fury.
    # 197 junkers_ju_88_a: vanilla.
    "ju_87_b2": [
        Effect(op="add_to_hand", target="owner", params={"card": {"id": "dive_bombing", "name": "俯冲轰炸", "type": "order", "rarity": "Standard", "cost": 1, "attack": 0, "defense": 0}}, trigger="deploy"),
    ],
    # 199 ju_87_b_stuka: on-HQ-damage random discard not implemented -> skipped.
    # 200 marder_iii_h: friendly-kill draw unit not implemented -> skipped.
}

SKIPPED_BATCH_20 = [
    {"card_id": "wirbelwind", "name_zh": "旋风防空坦克", "batch": 20, "index": 1, "reason": "enemy_air_deployed_pin_while_front_not_implemented"},
    {"card_id": "panzer_iiig", "name_zh": "三号坦克 G 型", "batch": 20, "index": 3, "reason": "pincer_and_cannot_be_pinned_not_implemented"},
    {"card_id": "wespe", "name_zh": "黄蜂式自行火炮", "batch": 20, "index": 4, "reason": "conditional_attack_bonus_not_implemented"},
    {"card_id": "blohm_voss_bv_138", "name_zh": "Bv 138 海龙", "batch": 20, "index": 5, "reason": "friendly_counter_trigger_not_implemented"},
    {"card_id": "ju_87_b_stuka", "name_zh": "Ju 87 B 斯图卡", "batch": 20, "index": 9, "reason": "on_hq_damage_random_discard_not_implemented"},
    {"card_id": "marder_iii_h", "name_zh": "黄鼠狼 III H 型", "batch": 20, "index": 10, "reason": "friendly_kill_draw_unit_not_implemented"},
]

VANILLA_BATCH_20 = {"junkers_ju_188_e", "junkers_ju_88_a"}

# Batch 21: raw CARD_INDEX 201-210 in deck_cards.json order.
BATCH_21 = {
    "me_262a_schwalbe": [
        Effect(op="destroy", target="enemy_air", trigger="deploy"),
    ],
    # 202 me_bf_109_e: vanilla.
    "me_bf_110": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="turn_end", condition={"own_front": True}),
    ],
    "nebelwerfer_42": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="deploy"),
    ],
    # 205 pak_36: enemy tank deployed trigger not implemented -> skipped.
    "pak_38": [
        Effect(op="double_damage_vs_tank", target="source", trigger="attack", params={"multiplier": 3}, condition={"target_is_tank": True}),
    ],
    # 207 panther_g: enemy-order immunity not implemented -> skipped.
    # 208 panther_a: move-front next-turn no-draw not implemented -> skipped.
    # 209 59_panzergrenadier: inherent move+attack not implemented -> skipped.
    "panzerzug_61_bp42": [
        Effect(op="add_token", target="owner", params={"count": 2, "card": {"id": "59_panzergrenadier", "name": "第 59 装甲掷弹兵团", "type": "infantry", "rarity": None, "token": True, "cost": 2, "attack": 1, "defense": 3}, "add_to_board": True, "line": FRIENDLY_SUPPORT, "grant_abilities": ["blitz"], "slot_auto": True}, trigger="deploy"),
    ],
}

SKIPPED_BATCH_21 = [
    {"card_id": "pak_36", "name_zh": "Pak 36 反坦克炮", "batch": 21, "index": 5, "reason": "enemy_tank_deployed_trigger_not_implemented"},
    {"card_id": "panther_g", "name_zh": "豹式坦克 G 型", "batch": 21, "index": 7, "reason": "enemy_order_immunity_not_implemented"},
    {"card_id": "panther_a", "name_zh": "豹式坦克 A 型", "batch": 21, "index": 8, "reason": "move_front_next_turn_no_draw_not_implemented"},
    {"card_id": "59_panzergrenadier", "name_zh": "第 59 装甲掷弹兵团", "batch": 21, "index": 9, "reason": "inherent_move_and_attack_not_implemented"},
]

VANILLA_BATCH_21 = {"me_bf_109_e"}

# Batch 22: raw CARD_INDEX 211-220 in deck_cards.json order.
BATCH_22 = {
    "panzer_35t": [
        Effect(op="add_operation_cost", target="source", params={"amount": -1}, trigger="deploy", condition={"own_infantry": True}),
    ],
    "panzer_38t": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="deploy"),
    ],
    # 213 panzer_iiil: distinct non-tank count not implemented -> skipped.
    # 214 panzer_iiih: deck-top reorder not implemented -> skipped.
    # 215 panzer_iiij: vanilla + blitz.
    # 216 panzer_iiie: other blitz tank buff not implemented -> skipped.
    # 217 panzer_iia: vanilla + blitz + smokescreen.
    # 218 panzer_iic: friendly veteran trigger not implemented -> skipped.
    "panzer_iv_f2": [
        Effect(op="retreat", target="specified", trigger="deploy"),
    ],
    # 220 panzer_ivg: vanilla.
}

SKIPPED_BATCH_22 = [
    {"card_id": "panzer_iiil", "name_zh": "三号坦克 L 型", "batch": 22, "index": 3, "reason": "distinct_non_tank_count_not_implemented"},
    {"card_id": "panzer_iiih", "name_zh": "三号坦克 H 型", "batch": 22, "index": 4, "reason": "deck_top_reorder_not_implemented"},
    {"card_id": "panzer_iiie", "name_zh": "三号坦克 E 型", "batch": 22, "index": 6, "reason": "other_blitz_tank_buff_not_implemented"},
    {"card_id": "panzer_iic", "name_zh": "二号坦克 C 型", "batch": 22, "index": 8, "reason": "friendly_veteran_trigger_not_implemented"},
]

VANILLA_BATCH_22 = {"panzer_iiij", "panzer_iia", "panzer_ivg"}

# Batch 23: raw CARD_INDEX 221-230 in deck_cards.json order.
BATCH_23 = {
    "leopold": [
        Effect(op="return_to_hand", target="enemy_unit", trigger="deploy"),
    ],
    "colonial_dreams": [
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="order", condition={"own_hand_units_gt_enemy": True}),
        Effect(op="draw", target="opponent", params={"amount": 2}, trigger="order", condition={"enemy_hand_units_gt_own": True}),
    ],
    "desert_push": [
        Effect(op="repair", target="specified", trigger="order", condition={"target_is_ground": True}),
        Effect(op="unpin", target="specified", trigger="order", condition={"target_is_pinned": True}),
    ],
    # 224 eastern_front_bound: alpine unit filter + draw alpine not implemented -> skipped.
    "human_torpedo": [
        Effect(op="destroy", target="specified", trigger="order"),
    ],
    # 226 mediterranean_raid: own-count replacement damage not implemented -> skipped.
    # 227 pact_of_steel: draw-discard lowest repeat not implemented -> skipped.
    # 228 code_of_bushido: discard air + destroy not implemented -> skipped.
    "deadly_duty": [
        Effect(op="destroy", target="specified", trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="order"),
    ],
}

SKIPPED_BATCH_23 = [
    {"card_id": "eastern_front_bound", "name_zh": "东线边界", "batch": 23, "index": 4, "reason": "alpine_unit_filter_and_draw_alpine_not_implemented"},
    {"card_id": "mediterranean_raid", "name_zh": "地中海突袭", "batch": 23, "index": 6, "reason": "damage_replacement_own_count_not_implemented"},
    {"card_id": "pact_of_steel", "name_zh": "钢铁条约", "batch": 23, "index": 7, "reason": "draw_discard_lowest_repeat_not_implemented"},
    {"card_id": "code_of_bushido", "name_zh": "武士道准则", "batch": 23, "index": 8, "reason": "discard_air_and_destroy_not_implemented"},
]
VANILLA_BATCH_23: set[str] = set()

# Batch 24: raw CARD_INDEX 231-240 in deck_cards.json order.
BATCH_24 = {
    "divine_wind": [
        Effect(op="destroy", target="specified", trigger="order"),
        Effect(op="random_discard", target="owner", params={"count": 1}, trigger="order"),
    ],
    # 232 elusive_force: next enemy no orders (cross-turn state) -> skipped.
    "empire_of_the_sun": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_is_enemy": True}),
        Effect(op="draw", target="owner", params={"amount_from": "target_attack"}, trigger="order"),
    ],
    "for_glory": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_is_elite": True}),
    ],
    "for_prosperity": [
        Effect(op="buff", target="friendly_nation_units", params={"attack": 1, "defense": 1, "nation": "Japan"}, trigger="order"),
    ],
    "for_the_emperor": [
        Effect(op="add_temporary_buff", target="friendly_nation_units", params={"attack": 1, "operation_cost": -1, "nation": "Japan"}, trigger="order"),
    ],
    # 237 gunboat_hit: support damage + add gunboat_run to hand modelled; "discard at turn end" not modelled.
    "gunboat_hit": [
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order", condition={"target_is_enemy": True, "target_is_support": True}),
        Effect(op="add_to_hand", target="owner", params={"card": {"id": "gunboat_run", "name": "炮艇出击", "type": "order", "rarity": None, "token": True, "cost": 1}}, trigger="order"),
    ],
    "gunboat_raid": [
        Effect(op="damage", target="specified", params={"amount": 3}, trigger="order", condition={"target_is_enemy": True, "target_is_front": True}),
        Effect(op="add_to_hand", target="owner", params={"card": {"id": "gunboat_hit", "name": "炮艇命中", "type": "order", "rarity": None, "token": True, "cost": 1}}, trigger="order"),
    ],
    # 239 gunboat_run: HQ damage modelled; "discard at turn end" not modelled.
    "gunboat_run": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 1}, trigger="order"),
    ],
    # 240 home_defense: dynamic cost (HQ<=10 -> 4K) + add two local units -> skipped.
}

SKIPPED_BATCH_24 = [
    {"card_id": "elusive_force", "name_zh": "潜在力量", "batch": 24, "index": 2, "reason": "next_enemy_no_orders_not_implemented"},
    {"card_id": "home_defense", "name_zh": "本土决战", "batch": 24, "index": 10, "reason": "dynamic_cost_and_add_two_local_units_not_implemented"},
]
VANILLA_BATCH_24: set[str] = set()

# Batch 25: raw CARD_INDEX 241-250 in deck_cards.json order.
BATCH_25 = {
    # 241 honor: +4+4 + destroy self at end not implemented -> skipped.
    "honorable_death": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_attack_at_most_3": True}),
        Effect(op="draw", target="target_owner", params={"amount": 1}, trigger="order"),
    ],
    # 243 imperial_decree: next friendly damage order +1 not implemented -> skipped.
    "imperial_order": [
        Effect(op="repair", target="specified", trigger="order"),
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 1}, trigger="order"),
    ],
    # 245 imperial_strength: discard active counters + damage_hq not implemented -> skipped.
    # 246 isolation: remove + restore next turn not implemented -> skipped.
    "kamikaze": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 1}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    "last_rites": [
        Effect(op="add_card_to_deck", target="owner", params={"count": 8, "card": {"id": "kamikaze", "name": "神风特攻队", "type": "order", "rarity": None, "token": True, "cost": 1}, "random_pos": True}, trigger="order"),
    ],
    # 249 lightning_conquest: temporary immune + move+attack not implemented -> skipped.
    "naval_operation": [
        Effect(op="suppress", target="enemy_ground", trigger="order"),
        Effect(op="damage", target="enemy_ground", params={"amount": 1}, trigger="order"),
    ],
}

SKIPPED_BATCH_25 = [
    {"card_id": "honor", "name_zh": "玉碎", "batch": 25, "index": 1, "reason": "buff_and_destroy_self_at_end_not_implemented"},
    {"card_id": "imperial_decree", "name_zh": "诏令", "batch": 25, "index": 3, "reason": "next_friendly_damage_order_bonus_not_implemented"},
    {"card_id": "imperial_strength", "name_zh": "帝国之力", "batch": 25, "index": 5, "reason": "discard_active_counters_and_damage_hq_not_implemented"},
    {"card_id": "isolation", "name_zh": "孤立", "batch": 25, "index": 6, "reason": "remove_and_restore_next_turn_not_implemented"},
    {"card_id": "lightning_conquest", "name_zh": "闪电征服", "batch": 25, "index": 9, "reason": "temporary_immune_and_move_attack_not_implemented"},
]
VANILLA_BATCH_25: set[str] = set()

# Batch 26: raw CARD_INDEX 251-260 in deck_cards.json order.
BATCH_26 = {
    # 251 naval_supply_run: +2+1 + next turn random discard not implemented -> skipped.
    # 252 long_range_recon: dynamic HQ defense count not implemented -> skipped.
    # 253 expansion: friendly Japan front condition not implemented -> skipped.
    "long_range_recon": [
        Effect(op="heal_hq", target="own_hq", params={"amount_from": "total_board_cards"}, trigger="order"),
    ],
    "expansion": [
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="order", condition={"own_front_japan": True}),
    ],
    # 254 spirit_of_rome: HQ-lead count infantry scaling not implemented -> skipped.
    # 255 186th_folgore: alpine-deploy trigger not implemented -> skipped.
    "2nd_alpini_regiment": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="deploy", condition={"own_alpine_other": True}),
    ],
    "33rd_livorno_regiment": [
        Effect(op="buff", target="source", params={"attack": -1, "defense": 0}, trigger="attacked", condition={"attacker_attack_gt1": True}),
    ],
    # 258 39th_bologna_regiment: in-hand friendly-death trigger not implemented -> skipped.
    # 259 3rd_alpini_regiment: vanilla + alpine.
    "fiat_c_r_42": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 0}, trigger="deploy", condition={"own_units_gt_enemy": True}),
    ],
}

SKIPPED_BATCH_26 = [
    {"card_id": "naval_supply_run", "name_zh": "海上补给运输", "batch": 26, "index": 1, "reason": "buff_and_next_turn_random_discard_not_implemented"},
    {"card_id": "spirit_of_rome", "name_zh": "罗马精神", "batch": 26, "index": 4, "reason": "hq_lead_count_infantry_scaling_not_implemented"},
    {"card_id": "186th_folgore", "name_zh": "第 186 雷电伞兵团", "batch": 26, "index": 5, "reason": "alpine_deploy_trigger_not_implemented"},
    {"card_id": "39th_bologna_regiment", "name_zh": "博洛尼亚第 39 团", "batch": 26, "index": 8, "reason": "in_hand_friendly_death_trigger_not_implemented"},
]
VANILLA_BATCH_26 = {"3rd_alpini_regiment"}

# Batch 27: raw CARD_INDEX 261-270 in deck_cards.json order.
BATCH_27 = {
    "fiat_g_55": [
        Effect(op="buff", target="source", params={"attack": 2, "defense": 2}, trigger="deploy", condition={"own_hq_ge_enemy_plus5": True}),
    ],
    # 262 savoia_cavalleria: also-counts-as-tank not implemented -> skipped.
    "l640": [
        Effect(op="retreat", target="own_unit", trigger="death"),
    ],
    "macchi_c_202": [
        Effect(op="damage", target="source", params={"amount": 2}, trigger="turn_end", condition={"own_hq_less_enemy": True}),
    ],
    # 265 obice_da_7513: alpine move+attack not implemented -> skipped.
    "semovente_da_7518": [
        Effect(op="double_damage_vs_tank", target="source", trigger="attack", condition={"target_is_tank": True}),
    ],
    # 267 savoiamarchetti_sm_79: trigger non-targeted deploy not implemented -> skipped.
    "m1340": [
        Effect(op="grant", target="source", params={"ability": "blitz"}, trigger="deploy", condition={"own_infantry": True}),
    ],
    "air_superiority": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="order", condition={"own_air": False}),
        Effect(op="damage", target="specified", params={"amount": 3}, trigger="order", condition={"own_air": True}),
    ],
    "amphibious_assault": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_attack_at_most_3": True, "target_is_enemy": True}),
    ],
}

SKIPPED_BATCH_27 = [
    {"card_id": "savoia_cavalleria", "name_zh": "萨沃亚骑兵团", "batch": 27, "index": 2, "reason": "also_counts_as_tank_not_implemented"},
    {"card_id": "obice_da_7513", "name_zh": "75/13 式山炮", "batch": 27, "index": 5, "reason": "alpine_move_attack_not_implemented"},
    {"card_id": "savoiamarchetti_sm_79", "name_zh": "萨沃亚-马尔凯蒂 SM.79", "batch": 27, "index": 7, "reason": "trigger_non_targeted_deploy_not_implemented"},
]
VANILLA_BATCH_27: set[str] = set()

# Batch 28: raw CARD_INDEX 271-280 in deck_cards.json order.
BATCH_28 = {
    # 271 ancient_empire: set HQ8 + local card not implemented -> skipped.
    "ancient_empire": [
        Effect(op="set_hq_defense", target="own_hq", params={"amount": 8}, trigger="order"),
        Effect(op="add_to_hand", target="owner", params={"card": {"id": "ancient_empire", "name": "古老帝国", "type": "order", "rarity": None, "token": True, "cost": 2}}, trigger="order"),
    ],
    "blade_of_the_samurai": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_is_enemy": True}),
    ],
    "bombing_raid": [
        Effect(op="damage", target="specified", params={"amount": 3, "adjacent_splash": 2}, trigger="order", condition={"target_is_enemy": True}),
    ],
    "burning_sun": [
        Effect(op="add_temporary_buff", target="friendly_air", params={"attack": 3}, trigger="order"),
    ],
    "burst_of_fire": [
        Effect(op="add_temporary_buff", target="specified", params={"attack": 1, "abilities": ["fury"]}, trigger="order", condition={"target_type_in": ["fighter"], "target_is_enemy": False}),
    ],
    # 276 sneak_maneuver below.
    # 274 burning_sun: temporary duration not implemented -> skipped.
    # 275 burst_of_fire: temporary +1 + fury not implemented -> skipped.
    "sneak_maneuver": [
        Effect(op="buff", target="specified", params={"attack": 2, "defense": 0}, trigger="order", condition={"target_operation_zero": True, "target_type_in": ["infantry", "tank"]}),
    ],
    "surprise_attack": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_is_pinned": True}),
        Effect(op="suppress", target="specified", trigger="order", condition={"target_is_pinned": False}),
    ],
    "tora_tora_tora": [
        Effect(op="damage", target="enemy_unit", params={"amount": 1}, trigger="order"),
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 1}, trigger="order"),
    ],
    "to_the_last_man": [
        Effect(op="destroy", target="all_units", trigger="order"),
    ],
    "admiral_yamamoto": [
        Effect(op="add_temporary_buff", target="friendly_air", params={"attack": 1, "abilities": ["blitz"]}, trigger="order"),
    ],
}

SKIPPED_BATCH_28 = [
]
VANILLA_BATCH_28: set[str] = set()

# Batch 29: raw CARD_INDEX 281-290 in deck_cards.json order.
BATCH_29 = {
    "outflank": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_is_guard": True}),
    ],
    "scouting_party": [
        Effect(op="add_token", target="owner", params={"count": 2, "card": {"id": "33rd_recon", "name": "搜索第三十三联队", "type": "infantry", "rarity": None, "token": True, "cost": 1, "attack": 1, "defense": 2}, "add_to_board": True, "line": FRIENDLY_SUPPORT, "slot": 0, "slot_auto": True}, trigger="order"),
    ],
    # 283 soul_of_old_japan: random Japan Elite not implemented -> skipped.
    "target_acquired": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_attacked_this_turn": True}),
    ],
    "28cm_coastal_howitzer": [
        Effect(op="grant", target="source", params={"ability": "cannot_attack_hq"}, trigger="deploy"),
    ],
    "2nd_raiding_brigade": [
        Effect(op="destroy", target="specified", trigger="deploy", condition={"target_attack_at_most_2": True, "target_is_enemy": True}),
    ],
    "33rd_recon": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="damage_received"),
    ],
    # 288 34th_infantry_regiment: turn_end draw1+discard1; "discard the drawn card" approximated (any card) -> noted.
    "34th_infantry_regiment": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="turn_end"),
        Effect(op="discard", target="owner", params={"count": 1}, trigger="turn_end"),
    ],
    # 289 41st_bicycle_regiment: vanilla + blitz + fury.
    # 290 6th_infantry_regiment: vanilla + fury.
}

SKIPPED_BATCH_29 = [
    {"card_id": "soul_of_old_japan", "name_zh": "苇原之魂", "batch": 29, "index": 3, "reason": "random_japan_elite_not_implemented"},
]
VANILLA_BATCH_29 = {"41st_bicycle_regiment", "6th_infantry_regiment"}

# Batch 30: raw CARD_INDEX 291-300 in deck_cards.json order.
BATCH_30 = {
    # 291 75mm_field_artillery: on-attack adjacent enemy splash not implemented -> skipped.
    "75mm_mountain_gun": [
        Effect(op="grant", target="source", params={"ability": "cannot_attack_hq"}, trigger="deploy"),
    ],
    "a5m4_claude": [
        Effect(op="add_operation_cost", target="specified", params={"amount": -1}, trigger="deploy", condition={"target_is_enemy": False}),
    ],
    # 294 a6m3_zeke: enemy counter cost modifier not implemented -> skipped.
    # 295 aichi_d3a2: other d3a attack scaling not implemented -> skipped.
    # 296 akita_regiment: death random enemy target not implemented -> skipped.
    # 297 c6n_saiun: support ground immunity + counter disable not implemented -> skipped.
    "d4y_suisei": [
        Effect(op="suppress", target="specified", trigger="deploy"),
        Effect(op="suppress", target="adjacent", trigger="deploy"),
    ],
    # 299 m6a1_seiran: friendly order damage bonus not implemented -> skipped.
    # 300 g4m1_betty: discard replacement + random discard not implemented -> skipped.
}
SKIPPED_BATCH_30 = [
    {"card_id": "75mm_field_artillery", "name_zh": "九零式野战炮", "batch": 30, "index": 1, "reason": "on_attack_adjacent_enemy_splash_not_implemented"},
    {"card_id": "a6m3_zeke", "name_zh": "A6M3 零战三二型", "batch": 30, "index": 4, "reason": "enemy_countermeasure_cost_modifier_not_implemented"},
    {"card_id": "aichi_d3a2", "name_zh": "D3A2 九九舰爆", "batch": 30, "index": 5, "reason": "other_d3a_attack_scaling_not_implemented"},
    {"card_id": "akita_regiment", "name_zh": "秋田联队", "batch": 30, "index": 6, "reason": "death_random_enemy_target_not_implemented"},
    {"card_id": "c6n_saiun", "name_zh": "C6N 彩云舰侦", "batch": 30, "index": 7, "reason": "support_ground_immunity_and_counter_disable_not_implemented"},
    {"card_id": "m6a1_seiran", "name_zh": "M6A1 晴岚特攻", "batch": 30, "index": 9, "reason": "friendly_order_damage_bonus_not_implemented"},
    {"card_id": "g4m1_betty", "name_zh": "G4M1 一式陆攻", "batch": 30, "index": 10, "reason": "discard_replacement_and_random_discard_not_implemented"},
]
VANILLA_BATCH_30: set[str] = set()

# Batch 31: raw CARD_INDEX 301-310 in deck_cards.json order.
BATCH_31 = {
    "ki43_hayabusa": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 2}, trigger="death"),
    ],
    # 302 himeji_regiment: vanilla.
    # 303 j1n1_gekko: friendly order damage +1 not implemented -> skipped.
    # 304 jade_division: Japan order trigger + guard threshold not implemented -> skipped.
    # 305 kagoshima_regiment: no-HQ-defense-gain not implemented -> skipped.
    # 306 ki27_nate: random Japan unit source not implemented -> skipped.
    "ki44_tojo": [
        Effect(op="random_discard", target="opponent", params={"count": 1, "type": "bomber"}, trigger="deploy"),
    ],
    "ki51_sonia": [
        Effect(op="destroy", target="specified", trigger="attack", condition={"target_is_pinned": True}),
    ],
    # 309 ki61_hien: vanilla + blitz.
    # 310 ki61ii_tony: enemy-end-turn K spend deploy not implemented -> skipped.
}

SKIPPED_BATCH_31 = [
    {"card_id": "j1n1_gekko", "name_zh": "J1N1 月光夜战", "batch": 31, "index": 3, "reason": "friendly_order_damage_bonus_not_implemented"},
    {"card_id": "jade_division", "name_zh": "玉兵团", "batch": 31, "index": 4, "reason": "japan_order_trigger_and_guard_threshold_not_implemented"},
    {"card_id": "kagoshima_regiment", "name_zh": "布干维尔守备队", "batch": 31, "index": 5, "reason": "no_hq_defense_gain_not_implemented"},
    {"card_id": "ki27_nate", "name_zh": "Ki-27 九七战", "batch": 31, "index": 6, "reason": "random_japan_unit_source_not_implemented"},
    {"card_id": "ki61ii_tony", "name_zh": "Ki-61 三式战改 飞燕", "batch": 31, "index": 10, "reason": "enemy_end_turn_k_spend_deploy_not_implemented"},
]
VANILLA_BATCH_31 = {"himeji_regiment", "ki61_hien"}

# Batch 32: current raw CARD_INDEX 311-320 (raw deck_cards.json order after external reorder).
BATCH_32 = {
    # 311 144th_infantry_regiment: death = lost friendly K-slot count damage -> skipped.
    # 312 15th_cavalry_regiment: vanilla.
    # 313 1st_signal_regiment: other friendly destroyed trigger -> skipped.
    # 317 mito_regiment: registered in per_card_effects_remaining.BATCH_32 (death HQ damage 2) — not re-implemented here to avoid double registration.
    "1st_yokosuka": [
        Effect(op="buff", target="source", params={"attack_from": "friendly_zero_op_count", "defense": 0}, trigger="deploy"),
    ],
    "ki84_frank": [
        Effect(op="grant", target="source", params={"ability": "cannot_attack_hq"}, trigger="deploy"),
    ],
    # 316 kumamoto_regiment: vanilla.
    "model_25": [
        Effect(op="add_temporary_buff", target="specified", params={"attack": 2}, trigger="deploy", condition={"target_type_in": ["infantry"], "target_is_enemy": False}),
    ],
    # 319 b5n_kate: friendly-discard trigger -> skipped.
    # 320 osaka_regiment: vanilla.
}

SKIPPED_BATCH_32 = [
    {"card_id": "144th_infantry_regiment", "name_zh": "步兵第百四十四联队", "batch": 32, "index": 1, "reason": "lost_friendly_k_slot_count_damage_not_implemented"},
    {"card_id": "1st_signal_regiment", "name_zh": "电信第一联队", "batch": 32, "index": 3, "reason": "other_friendly_destroyed_trigger_not_implemented"},
    {"card_id": "b5n_kate", "name_zh": "B5N 九七舰攻", "batch": 32, "index": 9, "reason": "friendly_discard_trigger_not_implemented"},
]
VANILLA_BATCH_32 = {"15th_cavalry_regiment", "kumamoto_regiment", "osaka_regiment"}

# Batch 33: current raw CARD_INDEX 321-330.
BATCH_33 = {
    # 321 p1y_ginga: discard trigger not implemented -> skipped.
    # 322 f1m2_pete: support ground immunity not implemented -> skipped.
    # 323 ki21_sally: discard trigger not implemented -> skipped.
    # 324 sendai_regiment: exile-until-leaves trigger not implemented -> skipped.
    "arctic_convoy": [
        Effect(op="draw", target="owner", params={"amount": 2, "only_units": True}, trigger="order"),
    ],
    # 326 frontal_assault: light-infantry conditional not implemented -> skipped.
    # 327 barrage: choice not implemented -> skipped.
    "bloody_sickle": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="order"),
        Effect(op="damage_hq", target="own_hq", params={"amount": 1, "self": True}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    "blood_red_sky": [
        Effect(op="buff", target="friendly_air", params={"attack": 2, "defense": 2, "nation": "Soviet"}, trigger="order"),
    ],
    "burning_sky": [
        Effect(op="damage", target="specified", params={"amount": 4}, trigger="order", condition={"target_is_air": True, "target_is_enemy": True}),
    ],
}

SKIPPED_BATCH_33 = [
    {"card_id": "p1y_ginga", "name_zh": "P1Y 银河陆爆", "batch": 33, "index": 1, "reason": "discard_trigger_not_implemented"},
    {"card_id": "f1m2_pete", "name_zh": "F1M2 零式水观", "batch": 33, "index": 2, "reason": "support_ground_immunity_not_implemented"},
    {"card_id": "ki21_sally", "name_zh": "Ki-21 九七重爆", "batch": 33, "index": 3, "reason": "discard_trigger_not_implemented"},
    {"card_id": "sendai_regiment", "name_zh": "仙台联队", "batch": 33, "index": 4, "reason": "exile_until_leaves_trigger_not_implemented"},
    {"card_id": "frontal_assault", "name_zh": "正面突击", "batch": 33, "index": 6, "reason": "light_infantry_conditional_not_implemented"},
    {"card_id": "barrage", "name_zh": "弹幕", "batch": 33, "index": 7, "reason": "choice_not_implemented"},
]
VANILLA_BATCH_33: set[str] = set()

# Batch 34: current raw CARD_INDEX 331-340.
BATCH_34 = {
    "close_combat": [
        Effect(op="add_temporary_buff", target="friendly_infantry", params={"attack": 3}, trigger="order"),
    ],
    # 332 juggernaut: end-turn conditional destroy not implemented -> skipped.
    # 333 counter_offensive: wounded-count buff not implemented -> skipped.
    "critical_hit": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_is_wounded": True}),
    ],
    # 335 final_push: end-turn destroy not implemented -> skipped.
    "from_the_people": [
        Effect(op="damage", target="specified", params={"amount": 3}, trigger="order"),
    ],
    "mass_attack": [
        Effect(op="damage", target="specified", params={"amount_from": "friendly_unit_count"}, trigger="order"),
    ],
    # 338 men_of_steel: choice not implemented -> skipped.
    # 339 mobile_defense: T-70 token spawn + delayed destroy not implemented -> skipped.
    # 340 mother_russia: destroyed-this-turn copies not implemented -> skipped.
}

SKIPPED_BATCH_34 = [
    {"card_id": "juggernaut", "name_zh": "主宰者", "batch": 34, "index": 2, "reason": "end_turn_conditional_destroy_not_implemented"},
    {"card_id": "counter_offensive", "name_zh": "反击攻势", "batch": 34, "index": 3, "reason": "wounded_count_buff_not_implemented"},
    {"card_id": "final_push", "name_zh": "最后一击", "batch": 34, "index": 5, "reason": "end_turn_destroy_not_implemented"},
    {"card_id": "men_of_steel", "name_zh": "钢铁之躯", "batch": 34, "index": 8, "reason": "choice_not_implemented"},
    {"card_id": "mobile_defense", "name_zh": "机动防御", "batch": 34, "index": 9, "reason": "t70_token_spawn_and_delayed_destroy_not_implemented"},
    {"card_id": "mother_russia", "name_zh": "俄罗斯母亲", "batch": 34, "index": 10, "reason": "destroyed_this_turn_copies_not_implemented"},
]
VANILLA_BATCH_34: set[str] = set()

# Batch 35: current raw CARD_INDEX 341-350.
BATCH_35 = {
    # 341 mud「下个敌方回合，所有陆军无法攻击。」
    "mud": [
        Effect(op="mud_lock", target="owner", trigger="order"),
    ],
    # 342 night_witches: Po-2-II token to hand not implemented -> skipped.
    # 344 no_surrender: 召集数个“轻步兵”直到已满，使其获得闪击
    "no_surrender": [
        Effect(op="add_token", target="owner", trigger="on_use",
               params={"card": {"id": "light_infantry", "name": "轻步兵", "type": "infantry", "rarity": None,
                                "token": True, "cost": 1, "attack": 1, "defense": 1, "abilities": []},
                       "count": 10, "add_to_board": True, "line": "friendly_support", "until_full": True,
                       "grant_abilities": ["闪击"]}),
    ],
    "order_227": [
        Effect(op="buff", target="friendly_wounded_nation_units", params={"attack": 2, "defense": 0, "nation": "Soviet"}, trigger="order"),
        Effect(op="repair", target="friendly_wounded_nation_units", params={"nation": "Soviet"}, trigger="order"),
    ],
    # 347 shibata_regiment「敌方使用指令时，对其总部造成 1 点伤害。」
    "shibata_regiment": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 1}, trigger="enemy_order"),
    ],
    # 348 n1kj_shiden: vanilla.
    # 349 aichi_d3a1: enemy-turn death token spawn not implemented -> skipped.
    "takasaki_regiment": [
        Effect(op="random_discard", target="opponent", params={"count": 1}, trigger="death"),
    ],
}

# turn_start / discard 触发批次
BATCH_TURN_START = {
    # me_410_hornisse「友方回合开始时，抽 1 张牌，对敌方总部造成等同于其花费的伤害。」
    "me_410_hornisse": [
        Effect(op="draw", target="owner", params={"count": 1}, trigger="turn_start"),
        Effect(op="damage_hq", target="enemy_hq", params={"amount_from": "own_cost"}, trigger="turn_start"),
    ],
    # yak_7「友方回合开始时，抽 1 张牌，对友方总部造成 1 点伤害。」
    "yak_7": [
        Effect(op="draw", target="owner", params={"count": 1}, trigger="turn_start"),
        Effect(op="damage_hq", target="own_hq", params={"amount": 1, "self": True}, trigger="turn_start"),
    ],
    # pby_catalina「友方回合开始时，抽 2 张牌，将 1 张手牌放回卡组顶。」
    "pby_catalina": [
        Effect(op="draw", target="owner", params={"count": 2}, trigger="turn_start"),
        Effect(op="return_random_hand_to_deck_top", target="owner", trigger="turn_start"),
    ],
    # 101st_bezhitsa「友方回合开始时，使友方单位获得 +2 攻击力，失去 2 个指挥点。」
    "101st_bezhitsa": [
        Effect(op="buff", target="own_all_units", params={"attack": 2, "defense": 0}, trigger="turn_start"),
        Effect(op="lose_k", target="owner", params={"amount": 2}, trigger="turn_start"),
    ],
    # ryhm_susi「友方回合开始时，失去 1 个指挥点，抽 1 张牌。」
    "ryhm_susi": [
        Effect(op="lose_k", target="owner", params={"amount": 1}, trigger="turn_start"),
        Effect(op="draw", target="owner", params={"count": 1}, trigger="turn_start"),
    ],
    # supply_chain「抽 1 张牌。被弃掉时，将 2 张花费为 1 的复制加入手牌。」
    "supply_chain": [
        Effect(op="draw", target="owner", params={"count": 1}, trigger="order"),
        Effect(op="copy_self_cost_n_to_hand", target="owner", params={"count": 2, "cost": 1}, trigger="friendly_discard"),
    ],
}

# ABCD 包围网（日本）
BATCH_MISC = {
    # abcd_encirclement（日本）「抽 1 张牌。若友方总部防御力大于 10，对友方总部造成 3 点伤害。」
    "abcd_encirclement": [
        Effect(op="draw", target="owner", params={"count": 1}, trigger="order"),
        Effect(op="damage_hq", target="own_hq", params={"amount": 3, "self": True}, trigger="order",
               condition={"own_hq_defense_gt": 10}),
    ],
}

# Batch 94/104: 日军步兵补充
BATCH_JAPAN_INFANTRY = {
    # 442nd_infantry_regiment「亡计：若是敌方回合，将 1 张本单位的复制加入手牌。」
    "442nd_infantry_regiment": [
        Effect(op="copy_self_to_hand", trigger="death",
               condition={"enemy_turn": True}),
    ],
    # kokuras_sword「亡计：若是敌方回合，随机召集 1 个日本陆军，使其获得此效果。」
    "kokuras_sword": [
        Effect(op="random_spawn", trigger="death",
               params={"pool": {"nation": "Japan", "types": ["infantry"]},
                       "add_to_board": True, "line": "friendly_support", "count": 1,
                       "grant_this_effect": True},
               condition={"enemy_turn": True}),
    ],
    # tottori_regiment「所有单位无法被修复。」
    "tottori_regiment": [
        Effect(op="no_heal_global", trigger="deploy"),
    ],
}

# Batch 38x: 轻步兵系列补充
BATCH_LIGHT_INFANTRY = {
    # 25th_infantry_regiment「友方回合结束时，将 1 个“轻步兵”召集至同一阵线。」
    "25th_infantry_regiment": [
        Effect(op="add_token", trigger="turn_end",
               params={"card": {"id": "light_infantry", "name": "轻步兵", "type": "infantry",
                                "cost": 1, "attack": 1, "defense": 1},
                       "add_to_board": True, "line": "friendly_support", "count": 1}),
    ],
    # deep_operation「将 2 张“轻步兵”加入手牌，使手牌中的“轻步兵”获得闪击。」
    "deep_operation": [
        Effect(op="add_token", trigger="order",
               params={"card": {"id": "light_infantry", "name": "轻步兵", "type": "infantry",
                                "cost": 1, "attack": 1, "defense": 1},
                       "add_to_hand": True, "count": 2}),
        Effect(op="grant", target="own_name_cards_hand", params={"ability": "闪击", "name": "轻步兵"}, trigger="order"),
    ],
    # line_of_engagement「召集 2 个“轻步兵”，若可能，将其中 1 个召集至前线。」
    "line_of_engagement": [
        Effect(op="add_token", trigger="order",
               params={"card": {"id": "light_infantry", "name": "轻步兵", "type": "infantry",
                                "cost": 1, "attack": 1, "defense": 1},
                       "add_to_board": True, "line": "friendly_support", "count": 2,
                       "second_to_front": True}),
    ],
    # depths_of_winter「移除所有单位。将等量“轻步兵”召集至同一阵线。」
    "depths_of_winter": [
        Effect(op="remove_all_units", target="all_units", trigger="order"),
        Effect(op="add_token", trigger="order",
               params={"card": {"id": "light_infantry", "name": "轻步兵", "type": "infantry",
                                "cost": 1, "attack": 1, "defense": 1},
                       "add_to_board": True, "line": "friendly_support",
                       "count": "{removed_units}", "same_line_as_removed": True}),
    ],
    # the_peoples_army「将数张“轻步兵”加入手牌并召集至支援阵线，直到已满。使其获得闪击。」
    "the_peoples_army": [
        Effect(op="add_token", trigger="order",
               params={"card": {"id": "light_infantry", "name": "轻步兵", "type": "infantry",
                                "cost": 1, "attack": 1, "defense": 1},
                       "count": 10, "add_to_hand": True,
                       "until_full": True, "grant_abilities": ["闪击"]}),
        Effect(op="add_token", trigger="order",
               params={"card": {"id": "light_infantry", "name": "轻步兵", "type": "infantry",
                                "cost": 1, "attack": 1, "defense": 1},
                       "count": 10, "add_to_board": True, "line": "friendly_support",
                       "until_full": True, "grant_abilities": ["闪击"]}),
    ],
    # form_battle_line「抉择：召集 3 个“轻步兵”，使其获得闪击 或 +1+1。」
    "form_battle_line": [
        Effect(op="add_token", trigger="order",
               params={"card": {"id": "light_infantry", "name": "轻步兵", "type": "infantry",
                                "cost": 1, "attack": 1, "defense": 1},
                       "add_to_board": True, "line": "friendly_support", "count": 3,
                       "grant_abilities": ["闪击"]},
               condition={"choice": 0}),
        Effect(op="add_token", trigger="order",
               params={"card": {"id": "light_infantry", "name": "轻步兵", "type": "infantry",
                                "cost": 1, "attack": 1, "defense": 1},
                       "add_to_board": True, "line": "friendly_support", "count": 3,
                       "grant_attack": 1, "grant_defense": 1},
               condition={"choice": 1}),
    ],
    # irregular_recruits「随机将总计 2 张“轻步兵”和/或“爆破”加入手中。」
    "irregular_recruits": [
        Effect(op="add_random_mix_to_hand", trigger="order",
               params={"total": 2,
                       "pool": [{"id": "light_infantry", "name": "轻步兵", "type": "infantry", "cost": 1, "attack": 1, "defense": 1},
                                {"id": "blast", "name": "爆破", "type": "order", "cost": 0}]}),
    ],
}

SKIPPED_BATCH_35 = [
    {"card_id": "mud", "name_zh": "泥泞", "batch": 35, "index": 1, "reason": "next_enemy_turn_ground_attack_lockout_not_implemented"},
    {"card_id": "night_witches", "name_zh": "黑夜女巫", "batch": 35, "index": 2, "reason": "po2ii_token_to_hand_not_implemented", "raw_effect": "将 3 张“波-2-II”加入手牌。", "unknown_effects_unapplied": True, "raw": {"card_id": "night_witches", "name_zh": "黑夜女巫", "name_en": "NIGHT WITCHES", "faction": "Soviet", "card_type": "order", "rarity": "Elite", "kredits": 3, "operation_cost": 0, "attack": 0, "defense": 0, "description": "将 3 张“波-2-II”加入手牌。", "keywords": []}},
    {"card_id": "no_retreat", "name_zh": "背水一战", "batch": 35, "index": 3, "reason": "cannot_retreat_suppress_grant_not_enforced"},
    {"card_id": "no_surrender", "name_zh": "决不投降", "batch": 35, "index": 4, "reason": "light_infantry_token_spawn_not_implemented"},
    {"card_id": "parade", "name_zh": "阅兵", "batch": 35, "index": 6, "reason": "draw_unit_and_copy_not_implemented"},
    {"card_id": "shibata_regiment", "name_zh": "新发田联队", "batch": 35, "index": 7, "reason": "enemy_order_trigger_not_implemented"},
]
VANILLA_BATCH_35 = {"n1kj_shiden"}

# Batch 36: current raw CARD_INDEX 351-360.
BATCH_36 = {
    # 351 type_94_tk: 偷袭 token to hand not implemented -> skipped.
    "type_1_37mm": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="deploy", condition={"own_hq_defense_le_10": True}),
        Effect(op="grant", target="source", params={"ability": "blitz"}, trigger="deploy", condition={"own_hq_defense_le_10": True}),
    ],
    # 353 type_1_chihe: friendly-turn +4 attack aura not implemented -> skipped.
    # 354 type_3_chinu: support-line ambush/guard grant not implemented -> skipped.
    # 355 type_4_horo: vanilla.
    # 356 type_88_aa_gun: air-combat suppress trigger not implemented -> skipped.
    # 357 type_89_chiro: HQ gain inverted to damage not implemented -> skipped.
    # 358 type_93: other-friendly +1 attack aura not implemented -> skipped.
    # 359 type_95_hago: both-players-order trigger not implemented -> skipped.
    # 360 type_96_aa_gun: enemy-air-deploy set-defense-1 trigger not implemented -> skipped.
}

SKIPPED_BATCH_36 = [
    {"card_id": "type_94_tk", "name_zh": "九四式轻装甲车", "batch": 36, "index": 1, "reason": "sneak_attack_token_to_hand_not_implemented"},
    {"card_id": "type_1_chihe", "name_zh": "一式中战车", "batch": 36, "index": 3, "reason": "friendly_turn_attack_aura_not_implemented"},
    {"card_id": "type_3_chinu", "name_zh": "三式中战车", "batch": 36, "index": 4, "reason": "support_line_ambush_guard_grant_not_implemented"},
    {"card_id": "type_88_aa_gun", "name_zh": "八八式高射炮", "batch": 36, "index": 6, "reason": "air_combat_suppress_trigger_not_implemented"},
    {"card_id": "type_89_chiro", "name_zh": "八九式中战车", "batch": 36, "index": 7, "reason": "hq_gain_inverted_to_damage_not_implemented"},
    {"card_id": "type_93", "name_zh": "九三式装甲车", "batch": 36, "index": 8, "reason": "other_friendly_attack_aura_not_implemented"},
    {"card_id": "type_95_hago", "name_zh": "九五式轻战车", "batch": 36, "index": 9, "reason": "both_players_order_trigger_not_implemented"},
    {"card_id": "type_96_aa_gun", "name_zh": "九六式高射炮", "batch": 36, "index": 10, "reason": "enemy_air_deploy_set_defense_one_not_implemented"},
]
VANILLA_BATCH_36 = {"type_4_horo"}

# Batch 37: current raw CARD_INDEX 361-370.
BATCH_37 = {
    # 361 type_97_chiha: infantry attack aura not implemented -> skipped.
    # 362 type_98_keni: prior-friendly-attack conditional not implemented -> skipped.
    "a6m2_zero": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="deploy"),
    ],
    "1st_taipei_regiment": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 2}, trigger="death"),
    ],
    "61st_infantry_regiment": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="death"),
    ],
    "b6n_tenzan": [
        Effect(op="destroy", target="specified", trigger="deploy", condition={"target_is_pinned": True}, priority=1, order=0),
        Effect(op="suppress", target="specified", trigger="deploy", priority=1, order=1),
    ],
    # 367 ki83: friendly-turn-start global draw not implemented -> skipped.
    "patriotic_firestorm": [
        Effect(op="add_temporary_buff", target="friendly_support_units", params={"attack": 2}, trigger="order"),
    ],
    "great_patriotic_war": [
        Effect(op="set_hq_defense", target="own_hq", params={"amount": 12, "self": True}, trigger="order"),
        Effect(op="set_hq_defense", target="enemy_hq", params={"amount": 12, "self": False}, trigger="order"),
    ],
    # 370 red_banner: destroy + random higher-cost token not implemented -> skipped.
}

SKIPPED_BATCH_37 = [
    {"card_id": "type_97_chiha", "name_zh": "九七式中战车", "batch": 37, "index": 1, "reason": "infantry_attack_aura_not_implemented"},
    {"card_id": "type_98_keni", "name_zh": "九八式轻战车", "batch": 37, "index": 2, "reason": "prior_friendly_attack_conditional_not_implemented"},
    {"card_id": "ki83", "name_zh": "Ki-83 试制重战", "batch": 37, "index": 7, "reason": "friendly_turn_start_global_draw_not_implemented"},
    {"card_id": "red_banner", "name_zh": "红色旗帜", "batch": 37, "index": 10, "reason": "destroy_and_random_higher_cost_token_not_implemented"},
]
VANILLA_BATCH_37: set[str] = set()

# Batch 38: current raw CARD_INDEX 371-380.
BATCH_38 = {
    "red_october": [
        Effect(op="buff", target="specified", params={"attack": 3, "defense": 3}, trigger="order", condition={"target_nation": "Soviet", "target_type_in": ["tank", "infantry"], "target_is_enemy": False}),
    ],
    # 372 reserves: light-infantry token count not implemented -> skipped.
    # 373 scorched_earth: all-units op-cost set not implemented -> skipped.
    # 374 siberian_transfer: T-34 token + delayed destroy not implemented -> skipped.
    "tamanskaya": [
        Effect(op="repair", target="friendly_ground_units", trigger="order"),
    ],
    "the_hammer": [
        Effect(op="damage", target="specified", params={"amount": 6}, trigger="order", condition={"target_is_ground": True}),
    ],
    # 377 ural_factories: destroy + random higher-cost token not implemented -> skipped.
    # 378 10th_guards_regiment: cannot-retreat/suppress enforcement not implemented -> skipped.
    # 379 329th_engineer_battalion: other-friendly-destroyed trigger not implemented -> skipped.
    # 380 1271st_rifles: reserves token to hand not implemented -> skipped.
}

SKIPPED_BATCH_38 = [
    {"card_id": "reserves", "name_zh": "预备役", "batch": 38, "index": 2, "reason": "light_infantry_token_count_not_implemented"},
    {"card_id": "scorched_earth", "name_zh": "焦土政策", "batch": 38, "index": 3, "reason": "all_units_op_cost_set_not_implemented"},
    {"card_id": "siberian_transfer", "name_zh": "西伯利亚转移", "batch": 38, "index": 4, "reason": "t34_token_and_delayed_destroy_not_implemented"},
    {"card_id": "ural_factories", "name_zh": "乌拉尔工厂", "batch": 38, "index": 7, "reason": "destroy_and_random_higher_cost_token_not_implemented"},
    {"card_id": "10th_guards_regiment", "name_zh": "近卫步兵第 10 团", "batch": 38, "index": 8, "reason": "cannot_retreat_suppress_enforcement_not_implemented"},
    {"card_id": "329th_engineer_battalion", "name_zh": "工兵第 329 营", "batch": 38, "index": 9, "reason": "other_friendly_destroyed_trigger_not_implemented"},
    {"card_id": "1271st_rifles", "name_zh": "步兵第 1271 团", "batch": 38, "index": 10, "reason": "reserves_token_to_hand_not_implemented"},
]
VANILLA_BATCH_38: set[str] = set()

# Batch 39: current raw CARD_INDEX 381-390.
BATCH_39 = {
    # 381 13th_rifle_regiment: random Soviet infantry pool not implemented -> skipped.
    "16th_rifles": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="turn_start"),
    ],
    "2nd_rifles": [
        Effect(op="attack_bonus_vs", target="source", params={"amount": 2, "vs": "blitz"}, trigger="attack"),
    ],
    # 384 321st_rifle_regiment: light-infantry token to support not implemented -> skipped.
    # 385 34th_guards: hand cost reduction on friendly HQ damage not implemented -> skipped.
    # 386 35th_rifle_regiment: conditional deploy cost 0 not implemented -> skipped.
    # 387 3rd_guards_regiment: vanilla.
    "42nd_rifles": [
        Effect(op="repair", target="source", trigger="turn_start"),
    ],
    "45_mm_antitank_gun": [
        Effect(op="attack_bonus_vs", target="source", params={"amount": 2, "vs": "tank"}, trigger="attack"),
    ],
    # 390 554th_rifle_regiment: vanilla.
}

SKIPPED_BATCH_39 = [
    {"card_id": "13th_rifle_regiment", "name_zh": "步兵第 13 团", "batch": 39, "index": 1, "reason": "random_soviet_infantry_pool_not_implemented"},
    {"card_id": "321st_rifle_regiment", "name_zh": "步兵第 321 团", "batch": 39, "index": 4, "reason": "light_infantry_token_to_support_not_implemented"},
    {"card_id": "34th_guards", "name_zh": "近卫步兵第 34 团", "batch": 39, "index": 5, "reason": "hand_cost_reduction_on_friendly_hq_damage_not_implemented"},
    {"card_id": "35th_rifle_regiment", "name_zh": "步兵第 35 团", "batch": 39, "index": 6, "reason": "conditional_deploy_cost_zero_not_implemented"},
]
VANILLA_BATCH_39 = {"3rd_guards_regiment", "554th_rifle_regiment"}

# Batch 40: current raw CARD_INDEX 391-400.
BATCH_40 = {
    # 391 6th_airborne: T-34 token + delayed destroy not implemented -> skipped.
    # 392 15th_motor_rifles: enemy-turn HQ immunity not implemented -> skipped.
    # 393 6th_naval_brigade: vanilla.
    # 394 756th_regiment: overflow-damage-to-HQ trigger not implemented -> skipped.
    # 395 76_mm_howitzer_1939: vanilla.
    "83rd_naval_brigade": [
        Effect(op="destroy", target="specified", trigger="deploy", condition={"target_is_wounded": True, "target_is_enemy": True}),
    ],
    "845th_rifles": [
        Effect(op="heal_hq", target="owner", params={"amount_from": "context_damage_amount"}, trigger="damage_received"),
    ],
    # 398 84th_infantry_regiment: vanilla.
    # 399 85mm_d44_field_gun: damage-suppress trigger not implemented -> skipped.
    # 400 89th_infantry_regiment: vanilla.
}

SKIPPED_BATCH_40 = [
    {"card_id": "6th_airborne", "name_zh": "近卫空降第 6 团", "batch": 40, "index": 1, "reason": "t34_token_and_delayed_destroy_not_implemented"},
    {"card_id": "15th_motor_rifles", "name_zh": "摩托化步兵第 15 团", "batch": 40, "index": 2, "reason": "enemy_turn_hq_immunity_not_implemented"},
    {"card_id": "756th_regiment", "name_zh": "步兵第 756 团", "batch": 40, "index": 4, "reason": "overflow_damage_to_hq_trigger_not_implemented"},
    {"card_id": "85mm_d44_field_gun", "name_zh": "85 毫米野战炮", "batch": 40, "index": 9, "reason": "damage_suppress_trigger_not_implemented"},
]
VANILLA_BATCH_40 = {"6th_naval_brigade", "76_mm_howitzer_1939", "84th_infantry_regiment", "89th_infantry_regiment"}

# Batch 41: current raw CARD_INDEX 401-410.
BATCH_41 = {
    # 401 1st_rifles: motor-rifles token to support not implemented -> skipped.
    "95th_rifle_regiment": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="deploy"),
        Effect(op="damage_hq", target="own_hq", params={"amount": 1, "self": True}, trigger="deploy"),
    ],
    # 403 veteran_pilots: choice not implemented -> skipped.
    "war_production": [
        Effect(op="add_k", target="owner", params={"amount": 2}, trigger="order"),
        Effect(op="discard_non_units", target="owner", params={}, trigger="order"),
    ],
    "winter_warfare": [
        Effect(op="damage", target="all_units", params={"amount": 1}, trigger="order"),
    ],
    # 406 workers_unite: light-infantry token discard count not implemented -> skipped.
    # 407 zhukov: draw 1 Soviet infantry from the local pool, marked to gain +1+1 and
    # blitz on deploy. Pool scope is a documented engine-wide placeholder.
    "zhukov": [
        Effect(op="mark_card_deploy_buff", target="owner", params={"nation": "Soviet", "card_type": "infantry", "count": 1, "attack": 1, "defense": 1, "abilities": ["闪击"]}, trigger="order"),
    ],
    # 408 conscripts: reserves shuffle count not implemented -> skipped.
    # 409 heroes_of_the_soviet_union: random elite choice not implemented -> skipped.
    "stand_fast": [
        Effect(op="buff", target="specified", params={"attack": 5, "defense": 5}, trigger="order", condition={"target_type_in": ["infantry", "tank"], "target_is_enemy": False}),
        Effect(op="add_operation_cost", target="specified", params={"amount": 5}, trigger="order", condition={"target_type_in": ["infantry", "tank"], "target_is_enemy": False}),
    ],
}

SKIPPED_BATCH_41 = [
    {"card_id": "1st_rifles", "name_zh": "近卫步兵第 1 团", "batch": 41, "index": 1, "reason": "motor_rifles_token_to_support_not_implemented"},
    {"card_id": "veteran_pilots", "name_zh": "资深飞行员", "batch": 41, "index": 3, "reason": "choice_not_implemented"},
    {"card_id": "workers_unite", "name_zh": "无产者，联合起来！", "batch": 41, "index": 6, "reason": "light_infantry_token_discard_count_not_implemented"},
    {"card_id": "conscripts", "name_zh": "征召兵", "batch": 41, "index": 8, "reason": "reserves_shuffle_count_not_implemented"},
    {"card_id": "heroes_of_the_soviet_union", "name_zh": "苏联英雄", "batch": 41, "index": 9, "reason": "random_elite_choice_not_implemented"},
]
VANILLA_BATCH_41: set[str] = set()

# Batch 42: current raw CARD_INDEX 411-420.
BATCH_42 = {
    # 411 tractor_factories: T-34 token spawn not implemented -> skipped.
    # 412 ura: turn-scoped +3 + overflow not implemented -> skipped.
    # 413 confusion: control enemy unit not implemented -> skipped.
    # 414 a20b: cost aura per US unit not implemented -> skipped.
    # 415 bp43_armored_train: cannot-attack + token not implemented -> skipped.
    # 416 b4_203mm_howitzer: damage-debuff trigger not implemented -> skipped.
    # 417 bt7: vanilla.
    # 418 4th_kuban_cossacks: vanilla.
    "isu152": [
        Effect(op="destroy", target="all_wounded_units_except_source", trigger="deploy"),
    ],
    # 420 iosef_stalin_ii: return-to-hand copy trigger not implemented -> skipped.
}

SKIPPED_BATCH_42 = [
    {"card_id": "tractor_factories", "name_zh": "拖拉机厂", "batch": 42, "index": 1, "reason": "t34_token_spawn_not_implemented"},
    {"card_id": "ura", "name_zh": "呜啦！", "batch": 42, "index": 2, "reason": "turn_scoped_attack_and_overflow_not_implemented"},
    {"card_id": "confusion", "name_zh": "混乱", "batch": 42, "index": 3, "reason": "control_enemy_unit_not_implemented"},
    {"card_id": "a20b", "name_zh": "A-20B", "batch": 42, "index": 4, "reason": "cost_aura_per_us_unit_not_implemented"},
    {"card_id": "bp43_armored_train", "name_zh": "BP-43 装甲列车", "batch": 42, "index": 5, "reason": "cannot_attack_and_token_not_implemented"},
    {"card_id": "b4_203mm_howitzer", "name_zh": "203 毫米榴弹炮", "batch": 42, "index": 6, "reason": "damage_debuff_trigger_not_implemented"},
    {"card_id": "iosef_stalin_ii", "name_zh": "IS-2", "batch": 42, "index": 10, "reason": "return_to_hand_copy_trigger_not_implemented"},
]
VANILLA_BATCH_42 = {"bt7", "4th_kuban_cossacks"}

# Batch 43: current raw CARD_INDEX 421-430.
BATCH_43 = {
    # 421 i15_chaika: I-16 token to support not implemented -> skipped.
    # 422 i16_ishak: vanilla.
    # 423 katyusha: random on-attack extra damage not implemented -> skipped.
    # 424 503rd_motors: light-infantry subtype buff not implemented -> skipped.
    # 425 kv1_1939: vanilla.
    # 426 kv1_1941: enemy-draw HQ damage trigger not implemented -> skipped.
    # 427 kv2: friendly heavy-armor order-damage reduction not implemented -> skipped.
    # 428 la5: vanilla.
    # 429 37_mm_antiaircraft_gun: enemy-air op-cost aura not implemented -> skipped.
    # 430 light_infantry: vanilla.
}

SKIPPED_BATCH_43 = [
    {"card_id": "i15_chaika", "name_zh": "伊-15 海鸥", "batch": 43, "index": 1, "reason": "i16_token_to_support_not_implemented"},
    {"card_id": "katyusha", "name_zh": "喀秋莎", "batch": 43, "index": 3, "reason": "random_on_attack_extra_damage_not_implemented"},
    {"card_id": "503rd_motors", "name_zh": "摩托化步兵第 503 团", "batch": 43, "index": 4, "reason": "light_infantry_subtype_buff_not_implemented"},
    {"card_id": "kv1_1941", "name_zh": "KV-1 1941", "batch": 43, "index": 6, "reason": "enemy_draw_hq_damage_trigger_not_implemented"},
    {"card_id": "kv2", "name_zh": "KV-2", "batch": 43, "index": 7, "reason": "friendly_heavy_armor_order_damage_reduction_not_implemented"},
    {"card_id": "37_mm_antiaircraft_gun", "name_zh": "37 毫米高射炮", "batch": 43, "index": 9, "reason": "enemy_air_op_cost_aura_not_implemented"},
]
VANILLA_BATCH_43 = {"i16_ishak", "kv1_1939", "la5", "light_infantry"}

# Batch 44: current raw CARD_INDEX 431-440.
BATCH_44 = {
    # 431 mig_3: hand cost reduction on enemy counter not implemented -> skipped.
    # 432 petlyakov_pe2: vanilla.
    # 433 polikarpov_po2: vanilla.
    "p40b_tomahawk": [
        Effect(op="buff", target="unit", params={"attack": 1, "defense": 1}, trigger="friendly_deploy", condition={"target_type_in": ["infantry"]}),
    ],
    # 435 shturmovik_il2m: overflow damage to HQ not implemented -> skipped.
    "su_152": [
        Effect(op="buff", target="friendly_tanks_except_source", params={"attack": 1, "defense": 0}, trigger="deploy"),
        Effect(op="grant", target="friendly_tanks_except_source", params={"ability": "重甲1"}, trigger="deploy"),
    ],
    "su76m": [
        Effect(op="damage_hq", target="own_hq", params={"amount": 2, "self": True}, trigger="deploy"),
    ],
    # 438 su85: friendly-Soviet-tank attack trigger not implemented -> skipped.
    # 439 t34_1942: vanilla.
    # 440 t34_1942_b: end-turn self-destroy timing not implemented -> skipped.
}

SKIPPED_BATCH_44 = [
    {"card_id": "mig_3", "name_zh": "米格-3", "batch": 44, "index": 1, "reason": "hand_cost_reduction_on_enemy_counter_not_implemented"},
    {"card_id": "shturmovik_il2m", "name_zh": "伊尔-2M", "batch": 44, "index": 5, "reason": "overflow_damage_to_hq_not_implemented"},
    {"card_id": "su85", "name_zh": "SU-85", "batch": 44, "index": 8, "reason": "friendly_soviet_tank_attack_trigger_not_implemented"},
    {"card_id": "t34_1942_b", "name_zh": "T-34 1942", "batch": 44, "index": 10, "reason": "end_turn_self_destroy_timing_not_implemented"},
]
VANILLA_BATCH_44 = {"petlyakov_pe2", "polikarpov_po2", "t34_1942"}

# Batch 45: current raw CARD_INDEX 441-450.
BATCH_45 = {
    # 441 t3485: targeted-by-enemy-order draw not implemented -> skipped.
    # 442 ot34: double damage vs infantry/HQ not implemented -> skipped.
    # 443 t70: vanilla.
    # 444 t70_b: next-friendly-turn-end destroy timing not implemented -> skipped.
    "t80": [
        Effect(op="damage_hq", target="own_hq", params={"amount": 1, "self": True}, trigger="death"),
    ],
    "yak_3": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 0}, trigger="deploy", condition={"friendly_non_soviet": True}),
        Effect(op="grant", target="source", params={"ability": "ambush"}, trigger="deploy", condition={"friendly_non_soviet": True}),
    ],
    "yak_9": [
        # Draw a random Soviet card. Pool scope is the local card pool; the applied
        # record flags active_pool_placeholder because 现役卡池 filtering is an engine-wide TODO.
        Effect(op="choose_random_card_to_hand", target="owner", params={"nation": "Soviet", "count": 1, "choice": 0}, trigger="death"),
    ],
    "17th_rifle_regiment": [
        Effect(op="repair", target="source", trigger="turn_start"),
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="turn_start"),
    ],
    "retribution_k": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 1}, trigger="order"),
        Effect(op="set_operation_cost", target="specified", params={"amount": 0}, trigger="order"),
    ],
}

SKIPPED_BATCH_45 = [
    {"card_id": "t3485", "name_zh": "T-34-85", "batch": 45, "index": 1, "reason": "targeted_by_enemy_order_draw_not_implemented"},
    {"card_id": "ot34", "name_zh": "OT-34", "batch": 45, "index": 2, "reason": "double_damage_vs_infantry_and_hq_not_implemented"},
    {"card_id": "t70_b", "name_zh": "T-70", "batch": 45, "index": 4, "reason": "next_friendly_turn_end_destroy_timing_not_implemented"},
    {"card_id": "1005th_rifles", "name_zh": "步兵第 1005 团", "batch": 45, "index": 8, "reason": "targeted_by_enemy_order_draw_not_implemented"},
]
VANILLA_BATCH_45 = {"t70"}
# t70_b 已在 BATCH_500 用 next_friendly_turn_end 条件补注册（下个友方回合结束消灭）

# Batch 46: current raw CARD_INDEX 451-460.
BATCH_46 = {
    # 451 retribution_l: countermeasure random destroy not implemented -> skipped.
    # 452 garrison: turn-start conditional HQ damage not implemented -> skipped.
    # 453 outrage: develop 惩戒 card not implemented -> skipped.
    # 454 179th_tomahawks_vet: turn-start random destroy not implemented -> skipped.
    # 455 22nd_marines_vet: deck-top navy double damage not implemented -> skipped.
    # 456 327th_pathfinders_vet: turn-start random retreat not implemented -> skipped.
    # 457 47th_infantry_regiment_vet: move-to-front copy not implemented -> skipped.
    # 458 the_regulars_vet: veteran trigger token not implemented -> skipped.
    # 459 brewster_f2a: front-line +1 attack aura not implemented -> skipped.
    # 460 b24d: conditional -3 cost not implemented -> skipped.
}

SKIPPED_BATCH_46 = [
    {"card_id": "retribution_l", "name_zh": "惩戒", "batch": 46, "index": 1, "reason": "countermeasure_random_destroy_not_implemented"},
    {"card_id": "garrison", "name_zh": "卫戍", "batch": 46, "index": 2, "reason": "turn_start_conditional_hq_damage_not_implemented"},
    {"card_id": "outrage", "name_zh": "激怒", "batch": 46, "index": 3, "reason": "develop_card_not_implemented"},
    {"card_id": "179th_tomahawks_vet", "name_zh": "第 179 战斧步兵团", "batch": 46, "index": 4, "reason": "turn_start_random_destroy_not_implemented"},
    {"card_id": "22nd_marines_vet", "name_zh": "第 22 陆战团", "batch": 46, "index": 5, "reason": "deck_top_navy_double_damage_not_implemented"},
    {"card_id": "327th_pathfinders_vet", "name_zh": "第 327 探路者步兵团", "batch": 46, "index": 6, "reason": "turn_start_random_retreat_not_implemented"},
    {"card_id": "47th_infantry_regiment_vet", "name_zh": "第 47 步兵团", "batch": 46, "index": 7, "reason": "move_to_front_copy_not_implemented"},
    {"card_id": "the_regulars_vet", "name_zh": "正规军装甲步兵团", "batch": 46, "index": 8, "reason": "veteran_trigger_token_not_implemented"},
    {"card_id": "brewster_f2a", "name_zh": "F2A 水牛", "batch": 46, "index": 9, "reason": "front_line_attack_aura_not_implemented"},
    {"card_id": "b24d", "name_zh": "B-24D", "batch": 46, "index": 10, "reason": "conditional_cost_reduction_not_implemented"},
]
VANILLA_BATCH_46: set[str] = set()

# Batch 47: current raw CARD_INDEX 461-470.
BATCH_47 = {
    "b24j": [
        Effect(op="suppress", target="specified", trigger="deploy"),
        Effect(op="suppress", target="adjacent", trigger="deploy"),
    ],
    # 462 cyclone_division_vet: turn-start random Sherman token not implemented -> skipped.
    # 463 wolfhounds_vet: infantry-deploy aura not implemented -> skipped.
    # 464 mosquito_f_mk_ii: end-turn transform not implemented -> skipped.
    # 465 matilda_mk_iv_vet: turn-start random suppress not implemented -> skipped.
    # 466 hurricane_mk_iic_trop_vet: vanilla.
    # 467 tank_maneuver: buff + air-support token not implemented -> skipped.
    "air_support": [
        Effect(op="buff", target="specified", params={"attack": 2, "defense": 2}, trigger="order", condition={"target_type_in": ["fighter"], "target_is_enemy": False}),
    ],
    # 469 contest_doctrine: develop + HQ aura not implemented -> skipped.
    # 470 22nd_guards_brigade_vet: veteran trigger not implemented -> skipped.
}

SKIPPED_BATCH_47 = [
    {"card_id": "cyclone_division_vet", "name_zh": "龙卷师", "batch": 47, "index": 2, "reason": "turn_start_random_sherman_token_not_implemented"},
    {"card_id": "wolfhounds_vet", "name_zh": "猎狼犬团", "batch": 47, "index": 3, "reason": "infantry_deploy_aura_not_implemented"},
    {"card_id": "mosquito_f_mk_ii", "name_zh": "蚊式 F Mk II", "batch": 47, "index": 4, "reason": "end_turn_transform_not_implemented"},
    {"card_id": "matilda_mk_iv_vet", "name_zh": "玛蒂尔达 Mk IV", "batch": 47, "index": 5, "reason": "turn_start_random_suppress_not_implemented"},
    {"card_id": "tank_maneuver", "name_zh": "坦克机动", "batch": 47, "index": 7, "reason": "buff_and_air_support_token_not_implemented"},
    {"card_id": "contest_doctrine", "name_zh": "竞争战法", "batch": 47, "index": 9, "reason": "develop_and_hq_aura_not_implemented"},
    {"card_id": "22nd_guards_brigade_vet", "name_zh": "第 22 卫队旅", "batch": 47, "index": 10, "reason": "veteran_trigger_not_implemented"},
]
VANILLA_BATCH_47 = {"hurricane_mk_iic_trop_vet"}

# Batch 48: current raw CARD_INDEX 471-480.
BATCH_48 = {
    # 471 materials: conditional draw by turns-in-deck not implemented -> skipped.
    # 472 armaments: conditional damage by turns-in-deck not implemented -> skipped.
    # 473 sissi: combat-damage destroy trigger not implemented -> skipped.
    # 474 resistance_b: draw-use multi not implemented -> skipped.
    # 475 12th_guards_mechanised_vet: veteran trigger not implemented -> skipped.
    # 476 14th_guard_rifles_vet: vanilla.
    # 477 190th_guard_rifles_vet: turn-start rush not implemented -> skipped.
    # 478 252nd_rifles_vet: cannot-suppress + combat damage reduction not implemented -> skipped.
    # 479 266th_guard_rifles_vet: friendly-deploy veteran aura not implemented -> skipped.
    # 480 269th_rifles_vet: friendly-tank op-cost aura not implemented -> skipped.
}

SKIPPED_BATCH_48 = [
    {"card_id": "materials", "name_zh": "原料", "batch": 48, "index": 1, "reason": "conditional_draw_by_turns_in_deck_not_implemented"},
    {"card_id": "armaments", "name_zh": "军备", "batch": 48, "index": 2, "reason": "conditional_damage_by_turns_in_deck_not_implemented"},
    {"card_id": "sissi", "name_zh": "游击队员", "batch": 48, "index": 3, "reason": "combat_damage_destroy_trigger_not_implemented"},
    {"card_id": "resistance_b", "name_zh": "抵抗", "batch": 48, "index": 4, "reason": "draw_use_multi_not_implemented"},
    {"card_id": "12th_guards_mechanised_vet", "name_zh": "近卫机械化第 12 旅", "batch": 48, "index": 5, "reason": "veteran_trigger_not_implemented"},
    {"card_id": "190th_guard_rifles_vet", "name_zh": "近卫步兵第 190 团", "batch": 48, "index": 7, "reason": "turn_start_rush_not_implemented"},
    {"card_id": "252nd_rifles_vet", "name_zh": "步兵第 252 团", "batch": 48, "index": 8, "reason": "cannot_suppress_and_combat_damage_reduction_not_implemented"},
    {"card_id": "266th_guard_rifles_vet", "name_zh": "近卫步兵第 266 团", "batch": 48, "index": 9, "reason": "friendly_deploy_veteran_aura_not_implemented"},
    {"card_id": "269th_rifles_vet", "name_zh": "步兵第 269 团", "batch": 48, "index": 10, "reason": "friendly_tank_op_cost_aura_not_implemented"},
]
VANILLA_BATCH_48 = {"14th_guard_rifles_vet"}

# Batch 49: current raw CARD_INDEX 481-490.
BATCH_49 = {
    # 481 392nd_rifles_vet: wounded-attack aura not implemented -> skipped.
    # 482 414th_rifles: death multi + shuffle token not implemented -> skipped.
    # 483 bt7_1937_vet: enemy-draw HQ damage trigger not implemented -> skipped.
    # 484 advanced_soviet_research: choice not implemented -> skipped.
    # 485 aerosani: ground/HQ + adjacent splash not implemented -> skipped.
    # 486 expanded_soviet_research: choice not implemented -> skipped.
    # 487 sloped_armor: IS-2 token + combat + return not implemented -> skipped.
    # 488 stalins_organ: random distribution not implemented -> skipped.
    # 489 standard_ammo: hand+deck cost modifier not implemented -> skipped.
    # 490 216th_guards_vet: veteran trigger not implemented -> skipped.
}

SKIPPED_BATCH_49 = [
    {"card_id": "392nd_rifles_vet", "name_zh": "步兵第 392 团", "batch": 49, "index": 1, "reason": "wounded_attack_aura_not_implemented"},
    {"card_id": "414th_rifles", "name_zh": "步兵第 414 团", "batch": 49, "index": 2, "reason": "death_multi_and_shuffle_token_not_implemented"},
    {"card_id": "bt7_1937_vet", "name_zh": "BT-7 1937", "batch": 49, "index": 3, "reason": "enemy_draw_hq_damage_trigger_not_implemented"},
    {"card_id": "advanced_soviet_research", "name_zh": "高级苏联研发", "batch": 49, "index": 4, "reason": "choice_not_implemented"},
    {"card_id": "aerosani", "name_zh": "气动雪橇", "batch": 49, "index": 5, "reason": "ground_hq_and_adjacent_splash_not_implemented"},
    {"card_id": "expanded_soviet_research", "name_zh": "扩展苏联研发", "batch": 49, "index": 6, "reason": "choice_not_implemented"},
    {"card_id": "sloped_armor", "name_zh": "倾斜装甲", "batch": 49, "index": 7, "reason": "is2_token_combat_return_not_implemented"},
    {"card_id": "stalins_organ", "name_zh": "斯大林管风琴", "batch": 49, "index": 8, "reason": "random_distribution_not_implemented"},
    {"card_id": "standard_ammo", "name_zh": "标准弹药", "batch": 49, "index": 9, "reason": "hand_and_deck_cost_modifier_not_implemented"},
    {"card_id": "216th_guards_vet", "name_zh": "近卫步兵第 216 团", "batch": 49, "index": 10, "reason": "veteran_trigger_not_implemented"},
]
VANILLA_BATCH_49: set[str] = set()

# Batch 50: current raw CARD_INDEX 491-500.
BATCH_50 = {
    # 491 511th_regiment_vet: defense-1 infantry aura not implemented -> skipped.
    # 492 641st_rifles_vet: conditional death draw not implemented -> skipped.
    # 493 tupolev_tu2: friendly-veteran draw trigger not implemented -> skipped.
    # 494 monsoon_rain: both-remove-highest-cost not implemented -> skipped.
    # 495 gale: weather not implemented -> skipped.
    # 496 thunderstorm: random distribution not implemented -> skipped.
    # 497 tropical_storm: shuffle+draw both not implemented -> skipped.
    "cyclone": [
        Effect(op="draw", target="owner", params={"amount": 3}, trigger="order"),
        Effect(op="damage_hq", target="own_hq", params={"amount_from": "own_hand_count", "self": True}, trigger="order"),
    ],
    # 499 blue_sky: weather not implemented -> skipped.
    "heatwave": [
        Effect(op="add_temporary_buff", target="all_ground_units", params={"attack": 2}, trigger="order"),
        Effect(op="add_temporary_buff", target="all_air_units", params={"attack": 3}, trigger="order"),
    ],
}

SKIPPED_BATCH_50 = [
    {"card_id": "511th_regiment_vet", "name_zh": "步兵第 511 团", "batch": 50, "index": 1, "reason": "defense_one_infantry_aura_not_implemented"},
    {"card_id": "641st_rifles_vet", "name_zh": "步兵第 641 团", "batch": 50, "index": 2, "reason": "conditional_death_draw_not_implemented"},
    {"card_id": "tupolev_tu2", "name_zh": "图-2", "batch": 50, "index": 3, "reason": "friendly_veteran_draw_trigger_not_implemented"},
    {"card_id": "monsoon_rain", "name_zh": "季风雨", "batch": 50, "index": 4, "reason": "both_remove_highest_cost_not_implemented"},
    {"card_id": "gale", "name_zh": "狂风", "batch": 50, "index": 5, "reason": "weather_not_implemented"},
    {"card_id": "thunderstorm", "name_zh": "雷暴", "batch": 50, "index": 6, "reason": "random_distribution_not_implemented"},
    {"card_id": "tropical_storm", "name_zh": "热带风暴", "batch": 50, "index": 7, "reason": "shuffle_and_draw_both_not_implemented"},
    {"card_id": "blue_sky", "name_zh": "蓝天", "batch": 50, "index": 9, "reason": "weather_not_implemented"},
]
VANILLA_BATCH_50: set[str] = set()

# Batch 51: current raw CARD_INDEX 501-510.
BATCH_51 = {
    # 501 jungle_fever: all-unit buff + suppress non-attackers not implemented -> skipped.
    # 502 scorching_sun: all-hand-units to board not implemented -> skipped.
    "plan": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    "production": [
        Effect(op="add_k", target="owner", params={"amount": 1}, trigger="order"),
    ],
    # 505 cedar_division_vet: turn-start empty-hand draw not implemented -> skipped.
    # 506 ki45_dragon_slayer_vet: vanilla.
    # 507 7075_aluminium: token + custom death-copy not implemented -> skipped.
    # 508 advanced_imperial_rd: choice not implemented -> skipped.
    "balloon_bombs": [
        Effect(op="suppress", target="enemy_unit", trigger="order"),
    ],
    # 510 expanded_imperial_rd: choice not implemented -> skipped.
}

SKIPPED_BATCH_51 = [
    {"card_id": "jungle_fever", "name_zh": "丛林热", "batch": 51, "index": 1, "reason": "all_unit_buff_and_suppress_non_attackers_not_implemented"},
    {"card_id": "scorching_sun", "name_zh": "骄阳", "batch": 51, "index": 2, "reason": "all_hand_units_to_board_not_implemented"},
    {"card_id": "cedar_division_vet", "name_zh": "杉兵团", "batch": 51, "index": 5, "reason": "turn_start_empty_hand_draw_not_implemented"},
    {"card_id": "7075_aluminium", "name_zh": "7075 铝", "batch": 51, "index": 7, "reason": "token_and_custom_death_copy_not_implemented"},
    {"card_id": "advanced_imperial_rd", "name_zh": "高级帝国研发", "batch": 51, "index": 8, "reason": "choice_not_implemented"},
    {"card_id": "expanded_imperial_rd", "name_zh": "扩展帝国研发", "batch": 51, "index": 10, "reason": "choice_not_implemented"},
]
VANILLA_BATCH_51 = {"ki45_dragon_slayer_vet"}

# Batch 52: current raw CARD_INDEX 511-520.
BATCH_52 = {
    # 511 imperial_weapon_no_2: tokens to deck top not implemented -> skipped.
    "long_lance": [
        Effect(op="destroy", target="specified", trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="order", condition={"target_attack_at_most_3": True}),
    ],
    "engage_up_close": [
        Effect(op="destroy", target="specified", trigger="order"),
    ],
    # 514 fw_ta_152_vet: enemy-action suppress trigger not implemented -> skipped.
    # 515 102_grenadier_vet: vanilla.
    # 516 stuka_87g_vet: friendly-destroy-ground random discard trigger not implemented -> skipped.
    # 517 panzer_ib_vet: veteran trigger token not implemented -> skipped.
    # 518 panzer_ivh_vet: blitz aura not implemented -> skipped.
    # 519 panzer_iiij_late_vet: vanilla.
    # 520 ace_of_spades_vet: turn-start return-all not implemented -> skipped.
}

SKIPPED_BATCH_52 = [
    {"card_id": "imperial_weapon_no_2", "name_zh": "皇国二号兵器", "batch": 52, "index": 1, "reason": "tokens_to_deck_top_not_implemented"},
    {"card_id": "fw_ta_152_vet", "name_zh": "Ta 152", "batch": 52, "index": 4, "reason": "enemy_action_suppress_trigger_not_implemented"},
    {"card_id": "stuka_87g_vet", "name_zh": "Ju 87 G 斯图卡", "batch": 52, "index": 6, "reason": "friendly_destroy_ground_random_discard_trigger_not_implemented"},
    {"card_id": "panzer_ib_vet", "name_zh": "一号坦克 B 型", "batch": 52, "index": 7, "reason": "veteran_trigger_token_not_implemented"},
    {"card_id": "panzer_ivh_vet", "name_zh": "四号坦克 H 型", "batch": 52, "index": 8, "reason": "blitz_aura_not_implemented"},
    {"card_id": "ace_of_spades_vet", "name_zh": "黑桃 A 师", "batch": 52, "index": 10, "reason": "turn_start_return_all_not_implemented"},
]
VANILLA_BATCH_52 = {"102_grenadier_vet", "panzer_iiij_late_vet"}

# Batch 53: current raw CARD_INDEX 521-530.
BATCH_53 = {
    # 521 7_schtzen_vet: veteran trigger not implemented -> skipped.
    # 522 64_panzergrenadier_vet: veteran trigger not implemented -> skipped.
    # 523 50_infantry_regiment_vet: vanilla.
    # 524 35_grenadier_vet: friendly-turn-end trigger not implemented -> skipped.
    # 525 119_grenadier_vet: friendly-turn-end enemy debuff not implemented -> skipped.
    # 526 routed_troops: vanilla (token).
    "blast": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="order"),
    ],
    # 528 18th_bersaglieri: shuffle token to deck not implemented -> skipped.
    # 529 mist: weather not implemented -> skipped.
    # 530 deluge: random defense distribution not implemented -> skipped.
}

SKIPPED_BATCH_53 = [
    {"card_id": "7_schtzen_vet", "name_zh": "第 7 步枪兵团", "batch": 53, "index": 1, "reason": "veteran_trigger_not_implemented"},
    {"card_id": "64_panzergrenadier_vet", "name_zh": "第 64 装甲掷弹兵团", "batch": 53, "index": 2, "reason": "veteran_trigger_not_implemented"},
    {"card_id": "35_grenadier_vet", "name_zh": "第 35 掷弹兵团", "batch": 53, "index": 4, "reason": "friendly_turn_end_trigger_not_implemented"},
    {"card_id": "119_grenadier_vet", "name_zh": "第 119 掷弹兵团", "batch": 53, "index": 5, "reason": "friendly_turn_end_enemy_debuff_not_implemented"},
    {"card_id": "18th_bersaglieri", "name_zh": "第 18 神射手团", "batch": 53, "index": 8, "reason": "shuffle_token_to_deck_not_implemented"},
    {"card_id": "mist", "name_zh": "薄雾", "batch": 53, "index": 9, "reason": "weather_not_implemented"},
    {"card_id": "deluge", "name_zh": "暴雨", "batch": 53, "index": 10, "reason": "random_defense_distribution_not_implemented"},
]
VANILLA_BATCH_53 = {"50_infantry_regiment_vet", "routed_troops"}

# Batch 54: current raw CARD_INDEX 531-540.
BATCH_54 = {
    "torrential_rain": [
        Effect(op="buff", target="friendly_infantry", params={"attack": 0, "defense": 3}, trigger="order"),
        Effect(op="heal_hq", target="own_hq", params={"amount": 3, "self": True}, trigger="order"),
        Effect(op="buff", target="friendly_units_except_infantry", params={"attack": 0, "defense": 2}, trigger="order"),
    ],
    # 532 tropic_lightning_vet: turn-start develop not implemented -> skipped.
    "fifth_ohio": [
        Effect(op="destroy", target="specified", trigger="deploy", condition={"target_attack_def_le_6": True, "target_is_enemy": True}),
    ],
    # 534 tropic_lightning: multi-stage K-slot trigger not implemented -> skipped.
    # 535 the_tigers: non-deck-card trigger not implemented -> skipped.
    # 536 7th_brigade_vet: veteran trigger not implemented -> skipped.
    # 537 7th_brigade: no-hand veteran + deploy discard not implemented -> skipped.
    # 538 4th_brigade_nz: conditional draw-to-3 not implemented -> skipped.
    # 539 3_7_inch_mountain_howitzer: attack-left-splash not implemented -> skipped.
}

SKIPPED_BATCH_54 = [
    {"card_id": "tropic_lightning_vet", "name_zh": "热带闪电师", "batch": 54, "index": 2, "reason": "turn_start_develop_not_implemented"},
    {"card_id": "tropic_lightning", "name_zh": "热带闪电师", "batch": 54, "index": 4, "reason": "multi_stage_k_slot_trigger_not_implemented"},
    {"card_id": "the_tigers", "name_zh": "老虎团", "batch": 54, "index": 5, "reason": "non_deck_card_trigger_not_implemented"},
    {"card_id": "7th_brigade_vet", "name_zh": "第 7 旅", "batch": 54, "index": 6, "reason": "veteran_trigger_not_implemented"},
    {"card_id": "7th_brigade", "name_zh": "第 7 旅", "batch": 54, "index": 7, "reason": "no_hand_veteran_and_deploy_discard_not_implemented"},
    {"card_id": "4th_brigade_nz", "name_zh": "新西兰第 4 旅", "batch": 54, "index": 8, "reason": "conditional_draw_to_three_not_implemented"},
    {"card_id": "3_7_inch_mountain_howitzer", "name_zh": "3.7 英寸山地榴弹炮", "batch": 54, "index": 9, "reason": "attack_left_splash_not_implemented"},
]
VANILLA_BATCH_54: set[str] = set()

# Batch 55: current raw CARD_INDEX 541-550.
BATCH_55 = {
    # 541 repel_the_attack: all-enemy retreat + end-turn not implemented -> skipped.
    # 542 forward_base: discard-leftmost + cost-damage not implemented -> skipped.
    # 543 corps_command: leftmost/rightmost hand modifier not implemented -> skipped.
    # 544 parachute_assault: airborne token spawn not implemented -> skipped.
    # 545 usaaf: draw by nation+type not implemented -> skipped.
    # 546 1st_infantry_regiment: friendly-infantry deploy aura not implemented -> skipped.
    # 547 the_holy_boys: neutral-card trigger not implemented -> skipped.
    # 548 2nd_west_africa: draw-lowest-order repeat not implemented -> skipped.
    # 549 the_rock_of_gibraltar: develop not implemented -> skipped.
    # 550 pams: develop British order not implemented -> skipped.
}

SKIPPED_BATCH_55 = [
    {"card_id": "repel_the_attack", "name_zh": "击退进攻", "batch": 55, "index": 1, "reason": "all_enemy_retreat_and_end_turn_not_implemented"},
    {"card_id": "forward_base", "name_zh": "前沿基地", "batch": 55, "index": 2, "reason": "discard_leftmost_and_cost_damage_not_implemented"},
    {"card_id": "corps_command", "name_zh": "军司令部", "batch": 55, "index": 3, "reason": "leftmost_rightmost_hand_modifier_not_implemented"},
    {"card_id": "parachute_assault", "name_zh": "伞降突袭", "batch": 55, "index": 4, "reason": "airborne_token_spawn_not_implemented"},
    {"card_id": "usaaf", "name_zh": "美国陆军航空队", "batch": 55, "index": 5, "reason": "draw_by_nation_and_type_not_implemented"},
    {"card_id": "1st_infantry_regiment", "name_zh": "永先者团", "batch": 55, "index": 6, "reason": "friendly_infantry_deploy_aura_not_implemented"},
    {"card_id": "the_holy_boys", "name_zh": "神圣男孩步兵团", "batch": 55, "index": 7, "reason": "neutral_card_trigger_not_implemented"},
    {"card_id": "2nd_west_africa", "name_zh": "第 2 西非旅", "batch": 55, "index": 8, "reason": "draw_lowest_order_repeat_not_implemented"},
    {"card_id": "the_rock_of_gibraltar", "name_zh": "直布罗陀巨岩", "batch": 55, "index": 9, "reason": "develop_not_implemented"},
    {"card_id": "pams", "name_zh": "警察辅助信使队", "batch": 55, "index": 10, "reason": "develop_british_order_not_implemented"},
]
VANILLA_BATCH_55: set[str] = set()

# Batch 56: current raw CARD_INDEX 551-560.
BATCH_56 = {
    # 551 ski_troops: countermeasure + token not implemented -> skipped.
    # 552 rally_caledonia: blitz routed token not implemented -> skipped.
    # 553 rasputitsa: op-cost damage not implemented -> skipped.
    # 554 102nd_rifles: turn-start veteran + death draw not implemented -> skipped.
    # 555 102nd_rifles_vet: veteran trigger token not implemented -> skipped.
    # 556 75th_rifle_regiment: targeted-by-enemy copy trigger not implemented -> skipped.
    # 557 79th_infantry_regiment: sunny-card trigger not implemented -> skipped.
    "ruffians": [
        Effect(op="buff", target="source", params={"attack_from": "friendly_infantry_excl_source", "defense_from": "friendly_infantry_excl_source"}, trigger="deploy"),
    ],
    # 559 182_landwehr_vet: friendly-action K gain trigger not implemented -> skipped.
    # 560 stz5_katyusha: combat-damage blast token trigger not implemented -> skipped.
}

SKIPPED_BATCH_56 = [
    {"card_id": "ski_troops", "name_zh": "滑雪部队", "batch": 56, "index": 1, "reason": "countermeasure_and_token_not_implemented"},
    {"card_id": "rally_caledonia", "name_zh": "喀里多尼亚归附", "batch": 56, "index": 2, "reason": "blitz_routed_token_not_implemented"},
    {"card_id": "rasputitsa", "name_zh": "泥泞季", "batch": 56, "index": 3, "reason": "op_cost_damage_not_implemented"},
    {"card_id": "102nd_rifles", "name_zh": "步兵第 102 团", "batch": 56, "index": 4, "reason": "turn_start_veteran_and_death_draw_not_implemented"},
    {"card_id": "102nd_rifles_vet", "name_zh": "步兵第 102 团", "batch": 56, "index": 5, "reason": "veteran_trigger_token_not_implemented"},
    {"card_id": "75th_rifle_regiment", "name_zh": "步兵第 75 团", "batch": 56, "index": 6, "reason": "targeted_by_enemy_copy_trigger_not_implemented"},
    {"card_id": "79th_infantry_regiment", "name_zh": "步兵第七十九联队", "batch": 56, "index": 7, "reason": "sunny_card_trigger_not_implemented"},
    {"card_id": "182_landwehr_vet", "name_zh": "第 182 国土防卫团", "batch": 56, "index": 9, "reason": "friendly_action_k_gain_trigger_not_implemented"},
    {"card_id": "stz5_katyusha", "name_zh": "STZ-5 喀秋莎", "batch": 56, "index": 10, "reason": "combat_damage_blast_token_trigger_not_implemented"},
]
VANILLA_BATCH_56: set[str] = set()

# Batch 57: current raw CARD_INDEX 561-570.
BATCH_57 = {
    # 561 panther_a_zimmerit: action-count gain trigger not implemented -> skipped.
    # 562 14_panzergrenadier_vet: suppressed-can-act aura not implemented -> skipped.
    # 563 14_panzergrenadier: friendly-tank-deploy veteran aura not implemented -> skipped.
    "tank_wedge": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 1}, trigger="order", condition={"target_is_tank": True, "target_nation": "germany", "target_is_enemy": False}),
        Effect(op="buff", target="adjacent", params={"attack": 1, "defense": 1}, trigger="order"),
    ],
    # 565 28th_infantry_regiment: combat-survivor trigger not implemented -> skipped.
    # 566 4th_alpini_regiment: deploy deck-token not implemented -> skipped.
    # 568 last_ditch_force: destroy-all + K-slots + deck attack not implemented -> skipped.
    # 569 7th_recon: death conditional face-up draw not implemented -> skipped.
    # 570 j2m_raiden: enemy-order trigger not implemented -> skipped.
}

SKIPPED_BATCH_57 = [
    {"card_id": "panther_a_zimmerit", "name_zh": "豹式坦克 A 型 防磁装甲型", "batch": 57, "index": 1, "reason": "action_count_gain_trigger_not_implemented"},
    {"card_id": "14_panzergrenadier_vet", "name_zh": "第 14 装甲掷弹兵团", "batch": 57, "index": 2, "reason": "suppressed_can_act_aura_not_implemented"},
    {"card_id": "14_panzergrenadier", "name_zh": "第 14 装甲掷弹兵团", "batch": 57, "index": 3, "reason": "friendly_tank_deploy_veteran_aura_not_implemented"},
    {"card_id": "28th_infantry_regiment", "name_zh": "第 28 步兵团", "batch": 57, "index": 5, "reason": "combat_survivor_trigger_not_implemented"},
    {"card_id": "4th_alpini_regiment", "name_zh": "第 4 山地团", "batch": 57, "index": 6, "reason": "deploy_deck_token_not_implemented"},
    {"card_id": "last_ditch_force", "name_zh": "最后一搏", "batch": 57, "index": 8, "reason": "destroy_all_and_k_slots_and_deck_attack_not_implemented"},
    {"card_id": "7th_recon", "name_zh": "搜索第七联队", "batch": 57, "index": 9, "reason": "death_conditional_face_up_draw_not_implemented"},
    {"card_id": "j2m_raiden", "name_zh": "J2M 雷电局地战", "batch": 57, "index": 10, "reason": "enemy_order_trigger_not_implemented"},
]
VANILLA_BATCH_57: set[str] = set()

# Batch 58: current raw CARD_INDEX 571-580.
BATCH_58 = {
    # 58-1 116th_infantry_regiment: 部署：使 1 个友方步兵和手中及卡组中所有同名单位 +5+5
    "116th_infantry_regiment": [
        Effect(op="same_name_buff", target="specified", params={"attack": 5, "defense": 5}, trigger="deploy", condition={"target_type_in": ["infantry"], "target_is_enemy": False}),
    ],
    # 571 116th_infantry_regiment: hand+deck same-name buff not implemented -> skipped.
    # 572 kawanishi_e7k: reveal trigger not implemented -> skipped.
    "patriotic_zeal": [
        Effect(op="double", target="specified", trigger="order", condition={"target_is_enemy": False}),
    ],
    # 574 patton: hand cost + temporary blitz not implemented -> skipped.
    # 575 seaborne_invasion: retreat + random token not implemented -> skipped.
    # 576 strafing: choice not implemented -> skipped.
    "strategic_bombing": [
        Effect(op="damage", target="enemy_support_units", params={"amount": 3}, trigger="order"),
        Effect(op="add_extra_slots", target="enemy_hand", params={"amount": -1}, trigger="order"),
    ],
    "strategic_planning": [
        Effect(op="double", target="own_unit", trigger="order"),
    ],
    # 579 supply_chain: discard trigger not implemented -> skipped.
    "supply_front": [
        Effect(op="repair", target="front_units", trigger="order"),
        Effect(op="buff", target="front_units", params={"attack": 1, "defense": 2}, trigger="order"),
    ],
}

SKIPPED_BATCH_58 = [

    {"card_id": "kawanishi_e7k", "name_zh": "E7K 九四水侦", "batch": 58, "index": 2, "reason": "reveal_trigger_not_implemented"},
    {"card_id": "patton", "name_zh": "巴顿", "batch": 58, "index": 4, "reason": "hand_cost_and_temporary_blitz_not_implemented"},
    {"card_id": "seaborne_invasion", "name_zh": "海上入侵", "batch": 58, "index": 5, "reason": "retreat_and_random_token_not_implemented"},
    {"card_id": "strafing", "name_zh": "低空扫射", "batch": 58, "index": 6, "reason": "choice_not_implemented"},
    {"card_id": "supply_chain", "name_zh": "供应链", "batch": 58, "index": 9, "reason": "discard_trigger_not_implemented"},
]
VANILLA_BATCH_58: set[str] = set()

# Batch 59: current raw CARD_INDEX 581-590.
BATCH_59 = {
    "supply_shipment": [
        Effect(op="buff", target="specified", params={"attack": 2, "defense": 3}, trigger="order", condition={"target_is_front": True}),
    ],
    "the_alliance": [
        Effect(op="buff", target="friendly_non_us_units", params={"attack": 2, "defense": 2}, trigger="order"),
    ],
    "the_war_machine": [
        Effect(op="add_extra_slots", target="owner", params={"amount": 1}, trigger="order"),
    ],
    "torpedo_attack": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_is_front": True, "target_is_enemy": True}),
    ],
    # 585 uncle_sam: random copy hand unit not implemented -> skipped.
    # 586 unity_is_strength: per-infantry buff not implemented -> skipped.
    "usace": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 1}, trigger="order", condition={"target_type_in": ["tank", "infantry"]}),
    ],
    # 588 war_bonds: delayed draw trigger not implemented -> skipped.
    "we_can_do_it": [
        Effect(op="buff", target="own_unit", params={"attack": 0, "defense": 3}, trigger="order"),
        Effect(op="heal_hq", target="own_hq", params={"amount": 3, "self": True}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    # 590 a_few_good_men: random choice not implemented -> skipped.
}

SKIPPED_BATCH_59 = [
    {"card_id": "uncle_sam", "name_zh": "山姆大叔", "batch": 59, "index": 5, "reason": "random_copy_hand_unit_not_implemented"},
    {"card_id": "unity_is_strength", "name_zh": "团结就是力量", "batch": 59, "index": 6, "reason": "per_infantry_buff_not_implemented"},
    {"card_id": "war_bonds", "name_zh": "战争债券", "batch": 59, "index": 8, "reason": "delayed_draw_trigger_not_implemented"},
    {"card_id": "a_few_good_men", "name_zh": "好人寥寥", "batch": 59, "index": 10, "reason": "random_choice_not_implemented"},
]
VANILLA_BATCH_59: set[str] = set()

# Batch 60: current raw CARD_INDEX 591-600.
BATCH_60 = {
    "direct_hit": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="order", condition={"target_operation_zero": False}),
        Effect(op="destroy", target="specified", trigger="order", condition={"target_operation_zero": True}),
    ],
    # 592 high_altitude_bombing: random destroy not implemented -> skipped.
    # 593 patrol: remove-abilities + damage not implemented -> skipped.
    # 594 special_delivery: discard-by-cost + draw not implemented -> skipped.
    # 595 air_defense: countermeasure not implemented -> skipped.
    "awoken_giant": [
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order", condition={"target_is_front": True, "target_is_enemy": True}),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order", condition={"target_defense_le_0": True}),
    ],
    "cadet_nurse_corps": [
        Effect(op="repair", target="own_unit", trigger="order"),
        Effect(op="buff", target="own_unit", params={"attack": 1, "defense": 1}, trigger="order"),
    ],
    # 598 carrier_cover: choice not implemented -> skipped.
    # 599 counter_strike: countermeasure not implemented -> skipped.
    # 600 death_from_above: random destroy not implemented -> skipped.
}

SKIPPED_BATCH_60 = [
    {"card_id": "high_altitude_bombing", "name_zh": "高空轰炸", "batch": 60, "index": 2, "reason": "random_destroy_not_implemented"},
    {"card_id": "patrol", "name_zh": "巡逻队", "batch": 60, "index": 3, "reason": "remove_abilities_and_damage_not_implemented"},
    {"card_id": "special_delivery", "name_zh": "特快专递", "batch": 60, "index": 4, "reason": "discard_by_cost_and_draw_not_implemented"},
    {"card_id": "air_defense", "name_zh": "防空", "batch": 60, "index": 5, "reason": "countermeasure_not_implemented"},
    {"card_id": "carrier_cover", "name_zh": "航母掩护", "batch": 60, "index": 8, "reason": "choice_not_implemented"},
    {"card_id": "counter_strike", "name_zh": "反袭", "batch": 60, "index": 9, "reason": "countermeasure_not_implemented"},
    {"card_id": "death_from_above", "name_zh": "死神降临", "batch": 60, "index": 10, "reason": "random_destroy_not_implemented"},
]
VANILLA_BATCH_60: set[str] = set()

# Batch 61: current raw CARD_INDEX 601-610.
BATCH_61 = {
    # 601 embargo: next-turn enemy K loss not implemented -> skipped.
    # 602 enemy_spotted: countermeasure not implemented -> skipped.
    "for_freedom": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 1}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    "gunship_mission": [
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order", condition={"target_is_support": True, "target_is_enemy": True}),
        Effect(op="heal_hq", target="own_hq", params={"amount": 2, "self": True}, trigger="order"),
    ],
    # 605 industrial_might: deployed-this-turn count draw not implemented -> skipped.
    # 606 in_the_navy: countermeasure not implemented -> skipped.
    "land_of_the_free": [
        Effect(op="set_operation_cost", target="specified", params={"amount": 0}, trigger="order"),
    ],
    # 608 magic: choice not implemented -> skipped.
    # 609 mobilization: draw-units + end-turn discard not implemented -> skipped.
    # 610 naval_bombardment: return-to-hand + conditional cost not implemented -> skipped.
}

SKIPPED_BATCH_61 = [
    {"card_id": "embargo", "name_zh": "禁止通商", "batch": 61, "index": 1, "reason": "next_turn_enemy_k_loss_not_implemented"},
    {"card_id": "enemy_spotted", "name_zh": "发现敌人", "batch": 61, "index": 2, "reason": "countermeasure_not_implemented"},
    {"card_id": "industrial_might", "name_zh": "工业力量", "batch": 61, "index": 5, "reason": "deployed_this_turn_count_draw_not_implemented"},
    {"card_id": "in_the_navy", "name_zh": "海军服役", "batch": 61, "index": 6, "reason": "countermeasure_not_implemented"},
    {"card_id": "magic", "name_zh": "魔法", "batch": 61, "index": 8, "reason": "choice_not_implemented"},
    {"card_id": "mobilization", "name_zh": "动员", "batch": 61, "index": 9, "reason": "draw_units_and_end_turn_discard_not_implemented"},
    {"card_id": "naval_bombardment", "name_zh": "海军轰炸", "batch": 61, "index": 10, "reason": "return_to_hand_and_conditional_cost_not_implemented"},
]
VANILLA_BATCH_61: set[str] = set()

# Batch 62: current raw CARD_INDEX 611-620.
BATCH_62 = {
    # 611 naval_task_force: choice not implemented -> skipped.
    # 612 overwhelming_force: discard-unit + buff not implemented -> skipped.
    # 613 463rd_battalion: attack random splash trigger not implemented -> skipped.
    # 614 506th_airborne: vanilla.
    # 615 75mm_pack_howitzer: vanilla.
    # 616 7th_regiment: move-to-front draw trigger not implemented -> skipped.
    # 617 8th_cavalry_regiment: friendly-turn HQ immune aura not implemented -> skipped.
    "99th_infantry_battalion": [
        Effect(op="buff", target="specified", params={"attack": 2, "defense": 2}, trigger="deploy", condition={"own_front": True, "target_is_enemy": False}),
    ],
    "a20_havoc": [
        Effect(op="add_temporary_buff", target="friendly_bombers", params={"operation_cost": -2}, trigger="deploy"),
    ],
    # 620 a26_invader: vanilla.
}

SKIPPED_BATCH_62 = [
    {"card_id": "naval_task_force", "name_zh": "海军特遣队", "batch": 62, "index": 1, "reason": "choice_not_implemented"},
    {"card_id": "overwhelming_force", "name_zh": "势不可挡", "batch": 62, "index": 2, "reason": "discard_unit_and_buff_not_implemented"},
    {"card_id": "463rd_battalion", "name_zh": "第 463 空降炮兵营", "batch": 62, "index": 3, "reason": "attack_random_splash_trigger_not_implemented"},
    {"card_id": "7th_regiment", "name_zh": "第 7 步兵团", "batch": 62, "index": 6, "reason": "move_to_front_draw_trigger_not_implemented"},
    {"card_id": "8th_cavalry_regiment", "name_zh": "第 8 骑兵团", "batch": 62, "index": 7, "reason": "friendly_turn_hq_immune_aura_not_implemented"},
]
VANILLA_BATCH_62 = {"506th_airborne", "75mm_pack_howitzer", "a26_invader"}

# Batch 63: current raw CARD_INDEX 621-630.
BATCH_63 = {
    "a24_banshee": [
        Effect(op="damage", target="specified", params={"amount_from": "own_k"}, trigger="deploy", condition={"target_is_enemy": True}),
    ],
    # 622 a36_apache: attack trigger +1+1 aura not implemented -> skipped.
    # 623 b17_flying_fortress: random destroy not implemented -> skipped.
    # 624 b24_liberator: vanilla.
    "b25_h": [
        Effect(op="add_to_hand", target="owner", params={"id": "gunship_mission", "type": "order", "name": "炮艇任务"}, trigger="deploy"),
    ],
    # 626 b25_mitchell: random damage not implemented -> skipped.
    # 627 b26_marauder: non-targeted deploy double trigger not implemented -> skipped.
    # 628 b29_superfortress: random distribution not implemented -> skipped.
    # 629 corsair_f4u1c: vanilla.
    # 630 corsair_f4u1d: death random destroy not implemented -> skipped.
}

SKIPPED_BATCH_63 = [
    {"card_id": "a36_apache", "name_zh": "A-36 阿帕齐", "batch": 63, "index": 2, "reason": "attack_trigger_buff_aura_not_implemented"},
    {"card_id": "b17_flying_fortress", "name_zh": "B-17 飞行堡垒", "batch": 63, "index": 3, "reason": "random_destroy_not_implemented"},
    {"card_id": "b25_mitchell", "name_zh": "B-25 米切尔", "batch": 63, "index": 6, "reason": "random_damage_not_implemented"},
    {"card_id": "b26_marauder", "name_zh": "B-26 掠夺者", "batch": 63, "index": 7, "reason": "non_targeted_deploy_double_trigger_not_implemented"},
    {"card_id": "b29_superfortress", "name_zh": "B-29 超级堡垒", "batch": 63, "index": 8, "reason": "random_distribution_not_implemented"},
    {"card_id": "corsair_f4u1d", "name_zh": "F4U-1D 海盗", "batch": 63, "index": 10, "reason": "death_random_destroy_not_implemented"},
]
VANILLA_BATCH_63 = {"b24_liberator", "corsair_f4u1c"}

# Batch 64: current raw CARD_INDEX 631-640.
BATCH_64 = {
    # 631 f4f3_wildcat: vanilla.
    # 632 f4f4_wildcat: move-to-front spawn not implemented -> skipped.
    # 633 f6f3_hellcat: attack trigger not implemented -> skipped.
    "m16_halftrack": [
        Effect(op="retreat", target="specified", trigger="deploy", condition={"target_is_enemy": True, "target_type_in": ["fighter", "bomber", "infantry"]}),
    ],
    # 635 m18_hellcat: double-damage-vs-tank passive not implemented -> skipped.
    # 636 long_tom: attack random trigger not implemented -> skipped.
    # 637 m24_chaffee: move-to-front copy not implemented -> skipped.
    # 638 m26_pershing: HQ min-defense aura not implemented -> skipped.
    "101st_airborne": [
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="deploy", condition={"target_is_support": True, "target_is_enemy": True}),
    ],
    # 640 106th_quartermasters: extra-K-slot trigger not implemented -> skipped.
}

SKIPPED_BATCH_64 = [
    {"card_id": "f4f4_wildcat", "name_zh": "F4F-4 野猫", "batch": 64, "index": 2, "reason": "move_to_front_spawn_not_implemented"},
    {"card_id": "f6f3_hellcat", "name_zh": "F6F-3 地狱猫", "batch": 64, "index": 3, "reason": "attack_trigger_not_implemented"},
    {"card_id": "m18_hellcat", "name_zh": "M18 地狱猫", "batch": 64, "index": 5, "reason": "double_damage_vs_tank_passive_not_implemented"},
    {"card_id": "long_tom", "name_zh": "长腿汤姆", "batch": 64, "index": 6, "reason": "attack_random_trigger_not_implemented"},
    {"card_id": "m24_chaffee", "name_zh": "M24 霞飞", "batch": 64, "index": 7, "reason": "move_to_front_copy_not_implemented"},
    {"card_id": "m26_pershing", "name_zh": "M26 潘兴", "batch": 64, "index": 8, "reason": "hq_min_defense_aura_not_implemented"},
    {"card_id": "106th_quartermasters", "name_zh": "第 106 军需连", "batch": 64, "index": 10, "reason": "extra_k_slot_trigger_not_implemented"},
]
VANILLA_BATCH_64 = {"f4f3_wildcat"}

# Batch 65: current raw CARD_INDEX 641-650.
BATCH_65 = {
    # 65-1 109th_combat_engineers: 其他友方单位进军时，进军单位 +1 攻击力
    "109th_combat_engineers": [
        Effect(op="add_temporary_attack", target="unit", params={"amount": 1}, trigger="friendly_move", condition={"line": FRONT}),
    ],
    # 641 109th_combat_engineers: other-move-front trigger not implemented -> skipped.
    # 642 10th_engineers_battalion: adjacent-ground aura not implemented -> skipped.
    "11th_infantry_regiment": [
        Effect(op="repair", target="specified", trigger="deploy", condition={"target_is_enemy": False}),
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 1}, trigger="deploy", condition={"target_is_enemy": False}),
    ],
    # 644 12th_infantry_regiment: spend-K dynamic buff not implemented -> skipped.
    "17th_infantry_regiment": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 1}, trigger="deploy", condition={"target_is_enemy": False}),
    ],
    # 646 155mm_1918_model: attack random trigger not implemented -> skipped.
    # 647 1st_marines: move-front HQ smoke trigger not implemented -> skipped.
    # 648 30th_regiment: vanilla.
    "332nd_engineer_regiment": [
        Effect(op="add_extra_slots", target="owner", params={"amount": 1}, trigger="deploy"),
        Effect(op="heal_hq", target="own_hq", params={"amount": 2, "self": True}, trigger="deploy"),
    ],
    # 650 m36_jackson: replacement not implemented -> skipped.
}

SKIPPED_BATCH_65 = [

    {"card_id": "10th_engineers_battalion", "name_zh": "第 10 工兵营", "batch": 65, "index": 2, "reason": "adjacent_ground_aura_not_implemented"},
    {"card_id": "12th_infantry_regiment", "name_zh": "第 12 步兵团", "batch": 65, "index": 4, "reason": "spend_k_dynamic_buff_not_implemented"},
    {"card_id": "155mm_1918_model", "name_zh": "155 毫米榴弹炮 1918", "batch": 65, "index": 6, "reason": "attack_random_trigger_not_implemented"},
    {"card_id": "1st_marines", "name_zh": "第 1 陆战团", "batch": 65, "index": 7, "reason": "move_front_hq_smoke_trigger_not_implemented"},
    {"card_id": "m36_jackson", "name_zh": "M36 杰克逊", "batch": 65, "index": 10, "reason": "replacement_not_implemented"},
]
VANILLA_BATCH_65 = {"30th_regiment"}

# Batch 66: current raw CARD_INDEX 651-660.
BATCH_66 = {
    # 651 m5_stuart: vs-infantry combat modifier not implemented -> skipped.
    # 652 m4a1: immune-to-enemy-order + discard-draw not implemented -> skipped.
    "m4_sherman": [
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="deploy", condition={"own_front_us": True}),
    ],
    # 654 m4a3r3_zippo: vs-infantry/HQ combat modifier not implemented -> skipped.
    "m7_priest": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="deploy", condition={"own_front": True}),
    ],
    # 656 m8_greyhound: front-support aura not implemented -> skipped.
    # 657 m8_howitzer: random distribution not implemented -> skipped.
    # 658 3rd_marine_regiment: vanilla.
    # 659 5th_infantry_regiment: move-front trigger not implemented -> skipped.
    # 660 p38d_lightning: friendly-bomber aura not implemented -> skipped.
}

SKIPPED_BATCH_66 = [
    {"card_id": "m5_stuart", "name_zh": "M5 斯图亚特", "batch": 66, "index": 1, "reason": "vs_infantry_combat_modifier_not_implemented"},
    {"card_id": "m4a1", "name_zh": "M4A1", "batch": 66, "index": 2, "reason": "immune_to_enemy_order_and_discard_draw_not_implemented"},
    {"card_id": "m4a3r3_zippo", "name_zh": "M4A3R3 打火机", "batch": 66, "index": 4, "reason": "vs_infantry_hq_combat_modifier_not_implemented"},
    {"card_id": "m8_greyhound", "name_zh": "M8 灰狗", "batch": 66, "index": 6, "reason": "front_support_aura_not_implemented"},
    {"card_id": "m8_howitzer", "name_zh": "M8 榴弹炮", "batch": 66, "index": 7, "reason": "random_distribution_not_implemented"},
    {"card_id": "5th_infantry_regiment", "name_zh": "第 5 步兵团", "batch": 66, "index": 9, "reason": "move_front_trigger_not_implemented"},
    {"card_id": "p38d_lightning", "name_zh": "P-38D 闪电", "batch": 66, "index": 10, "reason": "friendly_bomber_aura_not_implemented"},
]
VANILLA_BATCH_66 = {"3rd_marine_regiment"}

# Batch 67: current raw CARD_INDEX 661-670.
BATCH_67 = {
    # 661 p40_n5: enemy-deploy op-cost trigger not implemented -> skipped.
    # 662 p40_warhawk: vs-ground/HQ combat modifier not implemented -> skipped.
    # 663 p47d_thunderbolt: kill trigger not implemented -> skipped.
    # 664 p51_mustang: random air damage not implemented -> skipped.
    # 665 p61_black_widow: turn-start random immune not implemented -> skipped.
    # 666 sbd_3_dauntless: vanilla.
    # 667 t19_howitzer: combat guard-removal not implemented -> skipped.
    # 668 tbf1_avenger: random destroy not implemented -> skipped.
    # 669 593rd_jasco: HQ damage reduction aura not implemented -> skipped.
    # 670 164th_infantry_regiment: death random buff not implemented -> skipped.
}

SKIPPED_BATCH_67 = [
    {"card_id": "p40_n5", "name_zh": "P-40 N-5", "batch": 67, "index": 1, "reason": "enemy_deploy_op_cost_trigger_not_implemented"},
    {"card_id": "p40_warhawk", "name_zh": "P-40 战鹰", "batch": 67, "index": 2, "reason": "vs_ground_hq_combat_modifier_not_implemented"},
    {"card_id": "p47d_thunderbolt", "name_zh": "P-47D 雷电", "batch": 67, "index": 3, "reason": "kill_trigger_not_implemented"},
    {"card_id": "p51_mustang", "name_zh": "P-51 野马", "batch": 67, "index": 4, "reason": "random_air_damage_not_implemented"},
    {"card_id": "p61_black_widow", "name_zh": "P-61 黑寡妇", "batch": 67, "index": 5, "reason": "turn_start_random_immune_not_implemented"},
    {"card_id": "t19_howitzer", "name_zh": "T19 榴弹炮", "batch": 67, "index": 7, "reason": "combat_guard_removal_not_implemented"},
    {"card_id": "tbf1_avenger", "name_zh": "TBF-1 复仇者", "batch": 67, "index": 8, "reason": "random_destroy_not_implemented"},
    {"card_id": "593rd_jasco", "name_zh": "第 593 联合通信连", "batch": 67, "index": 9, "reason": "hq_damage_reduction_aura_not_implemented"},
    {"card_id": "164th_infantry_regiment", "name_zh": "第 164 步兵团", "batch": 67, "index": 10, "reason": "death_random_buff_not_implemented"},
]
VANILLA_BATCH_67 = {"sbd_3_dauntless"}

# Batch 68: current raw CARD_INDEX 671-680.
BATCH_68 = {
    # 671 25_marines: vs-front combat modifier not implemented -> skipped.
    # 672 p39_airacobra: vs-ground combat damage reduction not implemented -> skipped.
    # 673 m10_wolverine: combat kill trigger not implemented -> skipped.
    # 674 m2a4: conditional blitz not implemented -> skipped.
    # 675 feigned_retreat: discard-all + HQ aura not implemented -> skipped.
    # 676 fog_of_war: remove + deck-top copies not implemented -> skipped.
    # 677 long_range_desert_group: grant kill aura not implemented -> skipped.
    # 678 second_chance: draw-orders not implemented -> skipped.
    # 679 seaforth_highlanders: enemy-turn attack bonus not implemented -> skipped.
    # 680 advanced_reich_rd: choice not implemented -> skipped.
}

SKIPPED_BATCH_68 = [
    {"card_id": "25_marines", "name_zh": "第 5 陆战团 2 营", "batch": 68, "index": 1, "reason": "vs_front_combat_modifier_not_implemented"},
    {"card_id": "p39_airacobra", "name_zh": "P-39 飞蛇", "batch": 68, "index": 2, "reason": "vs_ground_combat_damage_reduction_not_implemented"},
    {"card_id": "m10_wolverine", "name_zh": "M10 狼獾", "batch": 68, "index": 3, "reason": "combat_kill_trigger_not_implemented"},
    {"card_id": "m2a4", "name_zh": "M2A4", "batch": 68, "index": 4, "reason": "conditional_blitz_not_implemented"},
    {"card_id": "feigned_retreat", "name_zh": "假装撤退", "batch": 68, "index": 5, "reason": "discard_all_and_hq_aura_not_implemented"},
    {"card_id": "fog_of_war", "name_zh": "战争迷雾", "batch": 68, "index": 6, "reason": "remove_and_deck_top_copies_not_implemented"},
    {"card_id": "long_range_desert_group", "name_zh": "长距离沙漠群", "batch": 68, "index": 7, "reason": "grant_kill_aura_not_implemented"},
    {"card_id": "second_chance", "name_zh": "第二次机会", "batch": 68, "index": 8, "reason": "draw_orders_not_implemented"},
    {"card_id": "seaforth_highlanders", "name_zh": "锡福斯高地人团", "batch": 68, "index": 9, "reason": "enemy_turn_attack_bonus_not_implemented"},
    {"card_id": "advanced_reich_rd", "name_zh": "高级德意志帝国研发", "batch": 68, "index": 10, "reason": "choice_not_implemented"},
]
VANILLA_BATCH_68: set[str] = set()

# Batch 69: current raw CARD_INDEX 681-690.
BATCH_69 = {
    # 681 expanded_reich_rd: choice not implemented -> skipped.
    # 682 lightning_strike: countermeasure not implemented -> skipped.
    # 683 rapid_engagement: remove-return-blitz not implemented -> skipped.
    # 684 reich_research: choice not implemented -> skipped.
    # 685 night_hunters: countermeasure not implemented -> skipped.
    # 686 synthetic_oil: delayed trigger not implemented -> skipped.
    # 687 type_xxi_uboat: destroy + random discard not implemented -> skipped.
    # 688 uranprojekt: destroy-all + per-destroy K not implemented -> skipped.
    "v1_flying_bomb": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_cost_le": 3}),
    ],
    # 690 87_grenadier: countermeasure trigger not implemented -> skipped.
}

SKIPPED_BATCH_69 = [
    {"card_id": "expanded_reich_rd", "name_zh": "扩展德意志帝国研发", "batch": 69, "index": 1, "reason": "choice_not_implemented"},
    {"card_id": "lightning_strike", "name_zh": "闪电袭击", "batch": 69, "index": 2, "reason": "countermeasure_not_implemented"},
    {"card_id": "rapid_engagement", "name_zh": "迅速交战", "batch": 69, "index": 3, "reason": "remove_return_blitz_not_implemented"},
    {"card_id": "reich_research", "name_zh": "德意志帝国研发", "batch": 69, "index": 4, "reason": "choice_not_implemented"},
    {"card_id": "night_hunters", "name_zh": "暗夜猎手", "batch": 69, "index": 5, "reason": "countermeasure_not_implemented"},
    {"card_id": "synthetic_oil", "name_zh": "合成机油", "batch": 69, "index": 6, "reason": "delayed_trigger_not_implemented"},
    {"card_id": "type_xxi_uboat", "name_zh": "XXI 级 U 型潜艇", "batch": 69, "index": 7, "reason": "destroy_and_random_discard_not_implemented"},
    {"card_id": "uranprojekt", "name_zh": "铀工程", "batch": 69, "index": 8, "reason": "destroy_all_and_per_destroy_k_not_implemented"},
    {"card_id": "87_grenadier", "name_zh": "第 87 掷弹兵团", "batch": 69, "index": 10, "reason": "countermeasure_trigger_not_implemented"},
]
VANILLA_BATCH_69: set[str] = set()

# Batch 70: current raw CARD_INDEX 691-700.
BATCH_70 = {
    # 691 fw_200_condor: deploy cannot-attack-HQ not implemented -> skipped.
    # 692 me_410_hornisse: turn-start trigger not implemented -> skipped.
    # 693 campaign_trail: temp op-cost + end-turn repair not implemented -> skipped.
    # 694 expanded_us_research: choice not implemented -> skipped.
    "manhattan_project": [
        Effect(op="damage", target="enemy_unit", params={"amount": 6}, trigger="order"),
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 6}, trigger="order"),
    ],
    "penicillin": [
        Effect(op="buff", target="own_unit", params={"attack": 0, "defense": 6}, trigger="order"),
        Effect(op="heal_hq", target="own_hq", params={"amount": 6, "self": True}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 4}, trigger="order"),
    ],
    # 697 us_military_research: choice not implemented -> skipped.
    # 698 47th_infantry_regiment: turn-start conditional veteran not implemented -> skipped.
    # 699 4th_marines: vanilla.
    # 700 c47_skytrain: turn-end random token not implemented -> skipped.
}

SKIPPED_BATCH_70 = [
    {"card_id": "fw_200_condor", "name_zh": "Fw 200 秃鹰", "batch": 70, "index": 1, "reason": "deploy_cannot_attack_hq_not_implemented"},
    {"card_id": "me_410_hornisse", "name_zh": "Me 410 大黄蜂", "batch": 70, "index": 2, "reason": "turn_start_trigger_not_implemented"},
    {"card_id": "campaign_trail", "name_zh": "战役路线", "batch": 70, "index": 3, "reason": "temp_op_cost_and_end_turn_repair_not_implemented"},
    {"card_id": "expanded_us_research", "name_zh": "扩展美国研发", "batch": 70, "index": 4, "reason": "choice_not_implemented"},
    {"card_id": "us_military_research", "name_zh": "美国军事研发", "batch": 70, "index": 7, "reason": "choice_not_implemented"},
    {"card_id": "47th_infantry_regiment", "name_zh": "第 47 步兵团", "batch": 70, "index": 8, "reason": "turn_start_conditional_veteran_not_implemented"},
    {"card_id": "c47_skytrain", "name_zh": "C-47 空中列车", "batch": 70, "index": 10, "reason": "turn_end_random_token_not_implemented"},
]
VANILLA_BATCH_70 = {"4th_marines"}

# Batch 71: current raw CARD_INDEX 701-710.
BATCH_71 = {
    # 701 usaaf_spitfire_ix: deploy draw-air not implemented -> skipped.
    # 702 56_jger_regiment: pincer modifier not implemented -> skipped.
    # 703 81_infantry_regiment: vs-guard/HQ combat modifier not implemented -> skipped.
    "pak_40": [
        Effect(op="destroy", target="specified", trigger="deploy", condition={"target_cost_le": 2, "target_is_enemy": True}),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="deploy", condition={"target_cost_le": 2, "target_is_enemy": True, "target_is_tank": True}),
    ],
    # 705 pz_befehlswagen_35t: front-capture hand trigger not implemented -> skipped.
    # 706 stug_iii_g_schrzen: pincer modifier not implemented -> skipped.
    # 707 entrapment: countermeasure not implemented -> skipped.
    # 708 u16: retreat + deck-top navy draw not implemented -> skipped.
    "lion_for_a_day": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_attack_at_least_4": True}),
    ],
    # 710 6th_alpini_regiment: vanilla.
}

SKIPPED_BATCH_71 = [
    {"card_id": "usaaf_spitfire_ix", "name_zh": "USAAF 喷火 IX", "batch": 71, "index": 1, "reason": "deploy_draw_air_not_implemented"},
    {"card_id": "56_jger_regiment", "name_zh": "第 56 猎兵团", "batch": 71, "index": 2, "reason": "pincer_modifier_not_implemented"},
    {"card_id": "81_infantry_regiment", "name_zh": "第 81 步兵团", "batch": 71, "index": 3, "reason": "vs_guard_hq_combat_modifier_not_implemented"},
    {"card_id": "pz_befehlswagen_35t", "name_zh": "35(t) 指挥车", "batch": 71, "index": 5, "reason": "front_capture_hand_trigger_not_implemented"},
    {"card_id": "stug_iii_g_schrzen", "name_zh": "三号突击炮 G 型 裙甲型", "batch": 71, "index": 6, "reason": "pincer_modifier_not_implemented"},
    {"card_id": "entrapment", "name_zh": "圈套", "batch": 71, "index": 7, "reason": "countermeasure_not_implemented"},
    {"card_id": "u16", "name_zh": "U-16", "batch": 71, "index": 8, "reason": "retreat_and_deck_top_navy_draw_not_implemented"},
]
VANILLA_BATCH_71 = {"6th_alpini_regiment"}

# Batch 72: current raw CARD_INDEX 711-720.
BATCH_72 = {
    # 711 fiat_g_50: damage-trigger HQ heal not implemented -> skipped.
    # 712 greater_purpose: grant death-draw not implemented -> skipped.
    # 713 ijn_yamato: hand+deck+field grant not implemented -> skipped.
    # 714 outmaneuver: temp op-cost + smoke buff not implemented -> skipped.
    # 715 take_initiative: draw + enemy-hand card not implemented -> skipped.
    # 716 ki100_goshikisen: friendly-turn immune not implemented -> skipped.
    # 717 kawanishi_h6k: friendly-order damage bonus not implemented -> skipped.
    # 718 mikawa_regiment: hand-cost modifier not implemented -> skipped.
    # 719 wakamatsu_regiment: death trigger destroy-all-same not implemented -> skipped.
    "by_the_sword": [
        Effect(op="draw", target="owner", params={"amount_from": "enemy_unit_count"}, trigger="order"),
    ],
}

SKIPPED_BATCH_72 = [
    {"card_id": "fiat_g_50", "name_zh": "菲亚特 G.50", "batch": 72, "index": 1, "reason": "damage_trigger_hq_heal_not_implemented"},
    {"card_id": "greater_purpose", "name_zh": "远大目标", "batch": 72, "index": 2, "reason": "grant_death_draw_not_implemented"},
    {"card_id": "ijn_yamato", "name_zh": "IJN 大和号", "batch": 72, "index": 3, "reason": "hand_deck_field_grant_not_implemented"},
    {"card_id": "outmaneuver", "name_zh": "以智取胜", "batch": 72, "index": 4, "reason": "temp_op_cost_and_smoke_buff_not_implemented"},
    {"card_id": "take_initiative", "name_zh": "先发制人", "batch": 72, "index": 5, "reason": "draw_and_enemy_hand_card_not_implemented"},
    {"card_id": "ki100_goshikisen", "name_zh": "Ki-100 五式战", "batch": 72, "index": 6, "reason": "friendly_turn_immune_not_implemented"},
    {"card_id": "kawanishi_h6k", "name_zh": "H6K 九七大艇", "batch": 72, "index": 7, "reason": "friendly_order_damage_bonus_not_implemented"},
    {"card_id": "mikawa_regiment", "name_zh": "丰桥联队", "batch": 72, "index": 8, "reason": "hand_cost_modifier_not_implemented"},
    {"card_id": "wakamatsu_regiment", "name_zh": "马坦尼考守备队", "batch": 72, "index": 9, "reason": "death_trigger_destroy_all_same_not_implemented"},
]
VANILLA_BATCH_72: set[str] = set()

# Batch 73: current raw CARD_INDEX 721-730.
BATCH_73 = {
    # 721 128th_rifles: pincer ambush not implemented -> skipped.
    # 722 222nd_guard_rifles: pincer end-turn repair not implemented -> skipped.
    # 723 yak_7: turn-start trigger not implemented -> skipped.
    # 724 active_sonar: suppress-all + hand-cost not implemented -> skipped.
    # 725 advanced_us_research: choice not implemented -> skipped.
    # 726 toyama_regiment: vanilla.
    # 727 type_92_105mm_field_gun: friendly-infantry aura not implemented -> skipped.
    # 728 type_97_shinhoto: vanilla.
    # 729 utsunomiya_regiment: enemy-order trigger not implemented -> skipped.
    # 730 lesser_of_two_evils: draw + discard-choice not implemented -> skipped.
}

SKIPPED_BATCH_73 = [
    {"card_id": "128th_rifles", "name_zh": "步兵第 128 团", "batch": 73, "index": 1, "reason": "pincer_ambush_not_implemented"},
    {"card_id": "222nd_guard_rifles", "name_zh": "近卫步兵第 222 团", "batch": 73, "index": 2, "reason": "pincer_end_turn_repair_not_implemented"},
    {"card_id": "yak_7", "name_zh": "雅克-7", "batch": 73, "index": 3, "reason": "turn_start_trigger_not_implemented"},
    {"card_id": "active_sonar", "name_zh": "主动声呐", "batch": 73, "index": 4, "reason": "suppress_all_and_hand_cost_not_implemented"},
    {"card_id": "advanced_us_research", "name_zh": "高级美国研发", "batch": 73, "index": 5, "reason": "choice_not_implemented"},
    {"card_id": "type_92_105mm_field_gun", "name_zh": "九二式野战炮", "batch": 73, "index": 7, "reason": "friendly_infantry_aura_not_implemented"},
    {"card_id": "utsunomiya_regiment", "name_zh": "宇都宫联队", "batch": 73, "index": 9, "reason": "enemy_order_trigger_not_implemented"},
    {"card_id": "lesser_of_two_evils", "name_zh": "权衡", "batch": 73, "index": 10, "reason": "draw_and_discard_choice_not_implemented"},
]
VANILLA_BATCH_73 = {"toyama_regiment", "type_97_shinhoto"}

# Batch 74: current raw CARD_INDEX 731-740.
BATCH_74 = {
    # 731 minority_recruits: control not implemented -> skipped.
    # 732 reckless_assault: buff + grant self-damage not implemented -> skipped.
    # 733 spy_ring: random not implemented -> skipped.
    # 734 25th_infantry_regiment: end-turn token trigger not implemented -> skipped.
    # 735 cruiser_mk_iii: pincer modifier not implemented -> skipped.
    # 736 irish_guards: pincer modifier not implemented -> skipped.
    # 737 raf_ground_crew: friendly-spitfire cost + deploy buff not implemented -> skipped.
    # 738 royal_scots: always-random-target not implemented -> skipped.
    # 739 sunderland_mk_v: end-turn draw-navy not implemented -> skipped.
    # 740 wellington: hand cost trigger not implemented -> skipped.
}

SKIPPED_BATCH_74 = [
    {"card_id": "minority_recruits", "name_zh": "小国成员", "batch": 74, "index": 1, "reason": "control_not_implemented"},
    {"card_id": "reckless_assault", "name_zh": "鲁莽攻击", "batch": 74, "index": 2, "reason": "buff_and_grant_self_damage_not_implemented"},
    {"card_id": "spy_ring", "name_zh": "间谍组织", "batch": 74, "index": 3, "reason": "random_not_implemented"},
    {"card_id": "25th_infantry_regiment", "name_zh": "步兵第 25 团", "batch": 74, "index": 4, "reason": "end_turn_token_trigger_not_implemented"},
    {"card_id": "cruiser_mk_iii", "name_zh": "巡航坦克 Mk III", "batch": 74, "index": 5, "reason": "pincer_modifier_not_implemented"},
    {"card_id": "irish_guards", "name_zh": "爱尔兰卫队", "batch": 74, "index": 6, "reason": "pincer_modifier_not_implemented"},
    {"card_id": "raf_ground_crew", "name_zh": "皇家空军地勤", "batch": 74, "index": 7, "reason": "friendly_spitfire_cost_and_deploy_buff_not_implemented"},
    {"card_id": "royal_scots", "name_zh": "皇家苏格兰团", "batch": 74, "index": 8, "reason": "always_random_target_not_implemented"},
    {"card_id": "sunderland_mk_v", "name_zh": "桑德兰 Mk V", "batch": 74, "index": 9, "reason": "end_turn_draw_navy_not_implemented"},
    {"card_id": "wellington", "name_zh": "威灵顿", "batch": 74, "index": 10, "reason": "hand_cost_trigger_not_implemented"},
]
VANILLA_BATCH_74: set[str] = set()

# Batch 75: current raw CARD_INDEX 741-750.
BATCH_75 = {
    # 741 73e_rgiment_dinfanterie: HQ-heal trigger not implemented -> skipped.
    # 742 potez_63_11: mobilize deploy trigger not implemented -> skipped.
    # 743 phoney_war: draw-to-8 both not implemented -> skipped.
    # 744 experimental_flight: discard + random not implemented -> skipped.
    "bolster_the_ranks": [
        Effect(op="buff", target="specified", params={"attack_from": "target_operation_cost", "defense_from": "target_operation_cost"}, trigger="order"),
        Effect(op="set_operation_cost", target="specified", params={"amount": 0}, trigger="order"),
    ],
    # 746 costly_victory: destroy + remove deck-top by attack not implemented -> skipped.
    "spitfire_mk_iia": [
        Effect(op="buff", target="source", params={"attack": 2, "defense": 2}, trigger="deploy", condition={"enemy_air": True}),
        Effect(op="grant", target="source", params={"ability": "vigor"}, trigger="deploy", condition={"enemy_air": False}),
    ],
    "defend_in_depth": [
        Effect(op="damage", target="specified", params={"amount_from": "enemy_hand_count"}, trigger="order"),
    ],
    "rally": [
        Effect(op="add_temporary_buff", target="own_unit", params={"attack": 1}, trigger="order"),
        Effect(op="unpin", target="own_unit", trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    # 750 5_panzergrenadier: pincer trigger not implemented -> skipped.
}

SKIPPED_BATCH_75 = [
    {"card_id": "73e_rgiment_dinfanterie", "name_zh": "第 73 团", "batch": 75, "index": 1, "reason": "hq_heal_trigger_not_implemented"},
    {"card_id": "potez_63_11", "name_zh": "波泰 63.11", "batch": 75, "index": 2, "reason": "mobilize_deploy_trigger_not_implemented"},
    {"card_id": "phoney_war", "name_zh": "假战", "batch": 75, "index": 3, "reason": "draw_to_eight_both_not_implemented"},
    {"card_id": "experimental_flight", "name_zh": "试验飞行", "batch": 75, "index": 4, "reason": "discard_and_random_not_implemented"},
    {"card_id": "costly_victory", "name_zh": "惨胜", "batch": 75, "index": 6, "reason": "destroy_and_remove_deck_top_by_attack_not_implemented"},
    {"card_id": "5_panzergrenadier", "name_zh": "第 5 装甲掷弹兵团", "batch": 75, "index": 10, "reason": "pincer_trigger_not_implemented"},
]
VANILLA_BATCH_75: set[str] = set()

# Batch 76: current raw CARD_INDEX 751-760.
BATCH_76 = {
    "fw_190_jagdbomber": [
        Effect(op="return_to_hand", target="specified", trigger="deploy", condition={"target_is_enemy": True, "target_is_ground": True}),
    ],
    # 752 panzer_iiif: friendly-German-tank aura + deploy buff not implemented -> skipped.
    "mare_nostrum": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="order", condition={"own_hq_gt_enemy": False}),
        Effect(op="damage", target="specified", params={"amount": 3}, trigger="order", condition={"own_hq_gt_enemy": True}),
    ],
    # 754 reorganize: shuffle hand card + draw not implemented -> skipped.
    # 755 sneak_attack: destroy + remove copies not implemented -> skipped.
    # 756 35th_mountain_rifles: replacement not implemented -> skipped.
    # 757 456th_rifle_regiment: HQ-damage trigger not implemented -> skipped.
    # 758 zis2: pincer not implemented -> skipped.
    # 759 petlyakov_pe2ft: deploy-suppress aura not implemented -> skipped.
    # 760 t28: pincer death return not implemented -> skipped.
}

SKIPPED_BATCH_76 = [
    {"card_id": "panzer_iiif", "name_zh": "三号坦克 F 型", "batch": 76, "index": 2, "reason": "friendly_german_tank_aura_and_deploy_buff_not_implemented"},
    {"card_id": "reorganize", "name_zh": "调整", "batch": 76, "index": 4, "reason": "shuffle_hand_card_and_draw_not_implemented"},
    {"card_id": "sneak_attack", "name_zh": "潜行突击", "batch": 76, "index": 5, "reason": "destroy_and_remove_copies_not_implemented"},
    {"card_id": "35th_mountain_rifles", "name_zh": "山地步兵第 35 团", "batch": 76, "index": 6, "reason": "replacement_not_implemented"},
    {"card_id": "456th_rifle_regiment", "name_zh": "步兵第 456 团", "batch": 76, "index": 7, "reason": "hq_damage_trigger_not_implemented"},
    {"card_id": "zis2", "name_zh": "ZiS-2", "batch": 76, "index": 8, "reason": "pincer_not_implemented"},
    {"card_id": "petlyakov_pe2ft", "name_zh": "佩-2 FT", "batch": 76, "index": 9, "reason": "deploy_suppress_aura_not_implemented"},
    {"card_id": "t28", "name_zh": "T-28", "batch": 76, "index": 10, "reason": "pincer_death_return_not_implemented"},
]
VANILLA_BATCH_76: set[str] = set()

# Batch 77: current raw CARD_INDEX 761-770.
BATCH_77 = {
    # 761 depth_charges: extra slot + temp HQ smoke not implemented -> skipped.
    # 762 overcast: weather + both-HQ + slots + draw not implemented -> skipped.
    # 763 pressurized_cabin: add card + random destroy not implemented -> skipped.
    # 764 sniped: countermeasure not implemented -> skipped.
    # 765 special_assignment: hand unit to board not implemented -> skipped.
    # 766 120mm_m1_gun: choice not implemented -> skipped.
    # 767 32nd_infantry_regiment: deploy draw-specific not implemented -> skipped.
    "75th_rangers": [
        Effect(op="set_operation_cost", target="specified", params={"amount": 0}, trigger="deploy"),
    ],
    # 769 pby_catalina: turn-start trigger not implemented -> skipped.
    # 770 advanced_royal_research: choice not implemented -> skipped.
}

SKIPPED_BATCH_77 = [
    {"card_id": "depth_charges", "name_zh": "深水炸弹", "batch": 77, "index": 1, "reason": "extra_slot_and_temp_hq_smoke_not_implemented"},
    {"card_id": "overcast", "name_zh": "阴云密布", "batch": 77, "index": 2, "reason": "weather_and_both_hq_slots_draw_not_implemented"},
    {"card_id": "pressurized_cabin", "name_zh": "加压舱", "batch": 77, "index": 3, "reason": "add_card_and_random_destroy_not_implemented"},
    {"card_id": "sniped", "name_zh": "阻击", "batch": 77, "index": 4, "reason": "countermeasure_not_implemented"},
    {"card_id": "special_assignment", "name_zh": "特别任务", "batch": 77, "index": 5, "reason": "hand_unit_to_board_not_implemented"},
    {"card_id": "120mm_m1_gun", "name_zh": "120 毫米高射炮", "batch": 77, "index": 6, "reason": "choice_not_implemented"},
    {"card_id": "32nd_infantry_regiment", "name_zh": "第 32 步兵团", "batch": 77, "index": 7, "reason": "deploy_draw_specific_not_implemented"},
    {"card_id": "pby_catalina", "name_zh": "PBY 卡特琳娜", "batch": 77, "index": 9, "reason": "turn_start_trigger_not_implemented"},
    {"card_id": "advanced_royal_research", "name_zh": "高级皇家研发", "batch": 77, "index": 10, "reason": "choice_not_implemented"},
]
VANILLA_BATCH_77: set[str] = set()

# Batch 78: current raw CARD_INDEX 771-780.
BATCH_78 = {
    # 771 airdrop: retreat + conditional token not implemented -> skipped.
    # 772 bletchley_park: return hand+field to deck not implemented -> skipped.
    "critical_damage": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="order", condition={"target_no_adjacent": False}),
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order", condition={"target_no_adjacent": True}),
    ],
    # 774 evasive_action: countermeasure not implemented -> skipped.
    # 775 expanded_royal_research: choice not implemented -> skipped.
    "radar": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
        Effect(op="heal_hq", target="own_hq", params={"amount": 4, "self": True}, trigger="order"),
    ],
    # 777 royal_research: choice not implemented -> skipped.
    # 778 sea_patrol: per-friendly-air discount not implemented -> skipped.
    "synthetic_rubber": [
        Effect(op="buff", target="specified", params={"attack": 0, "defense": 4}, trigger="order"),
        Effect(op="set_attack", target="specified", params={"from_defense": True}, trigger="order"),
    ],
    # 780 2nd_parachute: vanilla.
}

SKIPPED_BATCH_78 = [
    {"card_id": "airdrop", "name_zh": "空降", "batch": 78, "index": 1, "reason": "retreat_and_conditional_token_not_implemented"},
    {"card_id": "bletchley_park", "name_zh": "布莱切利庄园", "batch": 78, "index": 2, "reason": "return_hand_field_to_deck_not_implemented"},
    {"card_id": "evasive_action", "name_zh": "规避动作", "batch": 78, "index": 4, "reason": "countermeasure_not_implemented"},
    {"card_id": "expanded_royal_research", "name_zh": "扩展皇家研发", "batch": 78, "index": 5, "reason": "choice_not_implemented"},
    {"card_id": "royal_research", "name_zh": "皇家研发", "batch": 78, "index": 7, "reason": "choice_not_implemented"},
    {"card_id": "sea_patrol", "name_zh": "海上巡逻", "batch": 78, "index": 8, "reason": "per_friendly_air_discount_not_implemented"},
]
VANILLA_BATCH_78 = {"2nd_parachute"}

# Batch 79: current raw CARD_INDEX 781-790.
BATCH_79 = {
    # 781 avro_anson: friendly-spitfire attack trigger not implemented -> skipped.
    # 782 winter_offensive: all-target damage ambiguous (incl. HQ?) not implemented -> skipped.
    # 783 71st_zhytomyr: friendly-ambush damage doubling not implemented -> skipped.
    # 784 t60: death trigger add card not implemented -> skipped.
    # 785 shore_bombardment: choice not implemented -> skipped.
    # 786 60th_infantry_regiment: full-heal trigger not implemented -> skipped.
    # 787 b17f: cannot be targeted by enemy orders not implemented -> skipped.
    # 788 dowding_system: countermeasure not implemented -> skipped.
    # 789 no_3_commando: attack ban (atk>=4) not implemented -> skipped.
    # 790 spitfire_mk_ii: guarded conditional attack bonus not implemented -> skipped.
}

SKIPPED_BATCH_79 = [
    {"card_id": "avro_anson", "name_zh": "安森", "batch": 79, "index": 1, "reason": "friendly_spitfire_attack_trigger_not_implemented"},
    {"card_id": "winter_offensive", "name_zh": "冬季攻势", "batch": 79, "index": 2, "reason": "all_target_damage_ambiguous"},
    {"card_id": "71st_zhytomyr", "name_zh": "日托米尔第 71 团", "batch": 79, "index": 3, "reason": "friendly_ambush_damage_doubling_not_implemented"},
    {"card_id": "t60", "name_zh": "T-60", "batch": 79, "index": 4, "reason": "death_trigger_add_card_not_implemented"},
    {"card_id": "shore_bombardment", "name_zh": "对岸轰炸", "batch": 79, "index": 5, "reason": "choice_not_implemented"},
    {"card_id": "60th_infantry_regiment", "name_zh": "第 60 步兵团", "batch": 79, "index": 6, "reason": "full_heal_trigger_not_implemented"},
    {"card_id": "b17f", "name_zh": "B-17F", "batch": 79, "index": 7, "reason": "cannot_be_targeted_by_enemy_orders_not_implemented"},
    {"card_id": "dowding_system", "name_zh": "道丁系统", "batch": 79, "index": 8, "reason": "countermeasure_not_implemented"},
    {"card_id": "no_3_commando", "name_zh": "第 3 突击队", "batch": 79, "index": 9, "reason": "attack_ban_not_implemented"},
    {"card_id": "spitfire_mk_ii", "name_zh": "喷火 Mk II", "batch": 79, "index": 10, "reason": "guarded_conditional_attack_bonus_not_implemented"},
]
VANILLA_BATCH_79: set[str] = set()

# Batch 80: current raw CARD_INDEX 791-800.
BATCH_80 = {
    "la_decima": [
        Effect(op="destroy", target="specified", trigger="deploy", condition={"target_is_enemy": True, "target_is_support": True}),
    ],
    # 792 ki46_dinah_iii: deploy draw-specific units not implemented -> skipped.
    # 793 yamagata_regiment: conditional ambush/blitz/vigor not implemented -> skipped.
    # 794 at_all_cost: destroy friendly + all-target damage not implemented -> skipped.
    # 795 allied_research_effort: choice/random not implemented -> skipped.
    # 796 ats: HQ-grant trigger not implemented -> skipped.
    # 797 resourcefulness: draw-commando not implemented -> skipped.
    # 798 timely_supplies: draw with temp -2 cost not implemented -> skipped.
    # 799 against_the_odds: countermeasure not implemented -> skipped.
    # 800 double_strength: random not implemented -> skipped.
}

SKIPPED_BATCH_80 = [
    {"card_id": "ki46_dinah_iii", "name_zh": "Ki-46 百式司侦", "batch": 80, "index": 2, "reason": "deploy_draw_specific_units_not_implemented"},
    {"card_id": "yamagata_regiment", "name_zh": "山形联队", "batch": 80, "index": 3, "reason": "conditional_ambush_blitz_vigor_not_implemented"},
    {"card_id": "at_all_cost", "name_zh": "不惜代价", "batch": 80, "index": 4, "reason": "destroy_friendly_and_all_target_damage_not_implemented"},
    {"card_id": "allied_research_effort", "name_zh": "盟军研发成果", "batch": 80, "index": 5, "reason": "choice_and_random_not_implemented"},
    {"card_id": "ats", "name_zh": "女子辅助军", "batch": 80, "index": 6, "reason": "hq_grant_trigger_not_implemented"},
    {"card_id": "resourcefulness", "name_zh": "足智多谋", "batch": 80, "index": 7, "reason": "draw_commando_not_implemented"},
    {"card_id": "timely_supplies", "name_zh": "及时补给", "batch": 80, "index": 8, "reason": "draw_with_temp_cost_reduction_not_implemented"},
    {"card_id": "against_the_odds", "name_zh": "迎难而上", "batch": 80, "index": 9, "reason": "countermeasure_not_implemented"},
    {"card_id": "double_strength", "name_zh": "双倍力量", "batch": 80, "index": 10, "reason": "random_not_implemented"},
]
VANILLA_BATCH_80: set[str] = set()

# Batch 81: current raw CARD_INDEX 801-810.
BATCH_81 = {
    # 801 emergency_measures: discard spitfire + add card not implemented -> skipped.
    # 802 1st_gurkha_rifles: friendly-order trigger not implemented -> skipped.
    # 803 5th_parachute_brigade: vanilla.
    # 804 beaufighter_tf_mk_x: on-attack retaliation not implemented -> skipped.
    # 805 raf_buffalo_mk_i: combat-survive buff not implemented -> skipped.
    "m3_grant": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 2}, trigger="deploy", condition={"own_hq_defense_gt_20": True}),
    ],
    "barracuda": [
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="deploy"),
        Effect(op="suppress", target="specified", trigger="deploy", condition={"target_is_unit": True}),
    ],
    "cross_of_lorraine": [
        Effect(op="damage", target="specified", params={"amount": 3}, trigger="order"),
    ],
    "4e_brigade": [
        Effect(op="buff", target="source", params={"attack_from": "friendly_non_french_unit_count", "defense": 0}, trigger="deploy"),
    ],
    # 810 gathering_storm: draw-specific-types not implemented -> skipped.
}

SKIPPED_BATCH_81 = [
    {"card_id": "emergency_measures", "name_zh": "紧急措施", "batch": 81, "index": 1, "reason": "discard_spitfire_and_add_card_not_implemented"},
    {"card_id": "1st_gurkha_rifles", "name_zh": "第 1 廓尔喀团", "batch": 81, "index": 2, "reason": "friendly_order_trigger_not_implemented"},
    {"card_id": "beaufighter_tf_mk_x", "name_zh": "英俊战士 TF Mk X", "batch": 81, "index": 4, "reason": "on_attack_retaliation_not_implemented"},
    {"card_id": "raf_buffalo_mk_i", "name_zh": "RAF 水牛 Mk I", "batch": 81, "index": 5, "reason": "combat_survive_buff_not_implemented"},
    {"card_id": "gathering_storm", "name_zh": "风暴前夕", "batch": 81, "index": 10, "reason": "draw_specific_types_not_implemented"},
]
VANILLA_BATCH_81 = {"5th_parachute_brigade"}

# Batch 82: current raw CARD_INDEX 811-820.
BATCH_82 = {
    # 811 bloch_mb_152: first-deploy draw not implemented -> skipped.
    # 812 ride_of_the_valkyries: HQ-grant trigger not implemented -> skipped.
    # 813 lost_convoy: countermeasure not implemented -> skipped.
    "enemy_sighted": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_cost_le": 3}),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order", condition={"target_cost_le": 3}),
    ],
    # 815 propaganda: discard countermeasure + HQ damage not implemented -> skipped.
    "104_panzergrenadier": [
        Effect(op="add_operation_cost", target="source", params={"amount": -1}, trigger="deploy", condition={"own_tank": True}),
    ],
    # 817 136_gebirgsjger: vanilla.
    # 818 ju_88_g6: kill trigger add copy not implemented -> skipped.
    "bf_109e7_trop": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="deploy", condition={"own_tank_xor_infantry": True}),
        Effect(op="buff", target="source", params={"attack": 3, "defense": 3}, trigger="deploy", condition={"own_tank_and_infantry": True}),
    ],
    "1097_volksgrenadier": [
        Effect(op="grant", target="source", params={"ability": "guard"}, trigger="deploy", condition={"enemy_blitz": True}),
        Effect(op="buff", target="source", params={"attack": 0, "defense": 2}, trigger="deploy", condition={"enemy_blitz": True}),
    ],
}

SKIPPED_BATCH_82 = [
    {"card_id": "bloch_mb_152", "name_zh": "布洛克 MB.152", "batch": 82, "index": 1, "reason": "first_deploy_draw_not_implemented"},
    {"card_id": "ride_of_the_valkyries", "name_zh": "女武神的骑行", "batch": 82, "index": 2, "reason": "hq_grant_trigger_not_implemented"},
    {"card_id": "lost_convoy", "name_zh": "护航覆灭", "batch": 82, "index": 3, "reason": "countermeasure_not_implemented"},
    {"card_id": "propaganda", "name_zh": "战争宣传", "batch": 82, "index": 5, "reason": "discard_countermeasure_and_hq_damage_not_implemented"},
    {"card_id": "ju_88_g6", "name_zh": "Ju 88 G-6", "batch": 82, "index": 8, "reason": "kill_trigger_add_copy_not_implemented"},
]
VANILLA_BATCH_82 = {"136_gebirgsjger"}

# Batch 83: current raw CARD_INDEX 821-830.
BATCH_83 = {
    # 821 28_jger_regiment: move-to-front ambush not implemented -> skipped.
    # 822 7tp: first-combat-survive draw not implemented -> skipped.
    # 823 pzl_p_11: hand-exile cost reduction not implemented -> skipped.
    # 824 pzl_p_7: enemy-move-to-front retreat not implemented -> skipped.
    # 825 16th_tarnow_regiment: friendly-intel trigger not implemented -> skipped.
    # 826 37mm_bofors_gun: enemy-move-to-front damage not implemented -> skipped.
    # 827 battle_mk_i_pl: friendly-exile-deploy buff not implemented -> skipped.
    # 828 legions: friendly-intel trigger not implemented -> skipped.
    # 829 pzl_23_karas: end-turn add card not implemented -> skipped.
    "spitfire_mk_v_pl": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 1}, trigger="deploy", condition={"target_is_ground": True, "target_is_enemy": False}),
        Effect(op="grant", target="specified", params={"ability": "guard"}, trigger="deploy", condition={"target_is_ground": True, "target_is_enemy": False}),
    ],
}

SKIPPED_BATCH_83 = [
    {"card_id": "28_jger_regiment", "name_zh": "第 28 猎兵团", "batch": 83, "index": 1, "reason": "move_to_front_ambush_not_implemented"},
    {"card_id": "7tp", "name_zh": "7TP", "batch": 83, "index": 2, "reason": "first_combat_survive_draw_not_implemented"},
    {"card_id": "pzl_p_11", "name_zh": "PZL P.11", "batch": 83, "index": 3, "reason": "hand_exile_cost_reduction_not_implemented"},
    {"card_id": "pzl_p_7", "name_zh": "PZL P.7", "batch": 83, "index": 4, "reason": "enemy_move_to_front_retreat_not_implemented"},
    {"card_id": "16th_tarnow_regiment", "name_zh": "塔尔努夫第 16 步兵团", "batch": 83, "index": 5, "reason": "friendly_intel_trigger_not_implemented"},
    {"card_id": "37mm_bofors_gun", "name_zh": "博福斯 37 毫米炮", "batch": 83, "index": 6, "reason": "enemy_move_to_front_damage_not_implemented"},
    {"card_id": "battle_mk_i_pl", "name_zh": "巴特尔 Mk I PL", "batch": 83, "index": 7, "reason": "friendly_exile_deploy_buff_not_implemented"},
    {"card_id": "legions", "name_zh": "军团", "batch": 83, "index": 8, "reason": "friendly_intel_trigger_not_implemented"},
    {"card_id": "pzl_23_karas", "name_zh": "PZL.23 卡拉斯", "batch": 83, "index": 9, "reason": "end_turn_add_card_not_implemented"},
]
VANILLA_BATCH_83: set[str] = set()

# Batch 84: current raw CARD_INDEX 831-840.
BATCH_84 = {
    # 831 il2m_pl: heavy-armor combat-survive buff not implemented -> skipped.
    # 832 tks: vanilla.
    # 833 t34_76_pl: vanilla.
    # 834 zaza_division: damage-received draw not implemented -> skipped.
    "promotion": [
        # Draw 1 unit from the local pool, marked to gain +2+2 on deploy.
        Effect(op="mark_card_deploy_buff", target="owner", params={"is_unit": True, "count": 1, "attack": 2, "defense": 2}, trigger="order"),
    ],
    # 836 road_to_berlin: HQ-grant trigger not implemented -> skipped.
    # 837 red_dawn: choice not implemented -> skipped.
    # 838 deep_operation: add cards + blitz not implemented -> skipped.
    "five_year_plan": [
        Effect(op="draw", target="owner", params={"amount": 5}, trigger="order"),
        Effect(op="damage_hq", target="own_hq", params={"amount": 5, "self": True}, trigger="order"),
    ],
    # 840 partisans: control + end-turn return not implemented -> skipped.
}

SKIPPED_BATCH_84 = [
    {"card_id": "il2m_pl", "name_zh": "伊尔-2M PL", "batch": 84, "index": 1, "reason": "heavy_armor_combat_survive_buff_not_implemented"},
    {"card_id": "zaza_division", "name_zh": "扎扎师", "batch": 84, "index": 4, "reason": "damage_received_draw_not_implemented"},
    {"card_id": "road_to_berlin", "name_zh": "柏林之路", "batch": 84, "index": 6, "reason": "hq_grant_trigger_not_implemented"},
    {"card_id": "red_dawn", "name_zh": "赤色黎明", "batch": 84, "index": 7, "reason": "choice_not_implemented"},
    {"card_id": "deep_operation", "name_zh": "大纵深作战", "batch": 84, "index": 8, "reason": "add_cards_and_blitz_not_implemented"},
    {"card_id": "partisans", "name_zh": "游击队", "batch": 84, "index": 10, "reason": "control_and_end_turn_return_not_implemented"},
]
VANILLA_BATCH_84 = {"tks", "t34_76_pl"}

# Batch 85: current raw CARD_INDEX 841-850.
BATCH_85 = {
    # 841 125th_rifle_regiment: enemy-draw HQ damage trigger not implemented -> skipped.
    # 842 152mm_howitzer_gun: death all-target damage ambiguous -> skipped.
    # 843 272nd_guards: death trigger add IS-2 not implemented -> skipped.
    # 844 2nd_marines_battalion: combat-damage doubling not implemented -> skipped.
    # 845 461st_rifles: damage-received HQ defense not implemented -> skipped.
    # 846 214th_amur: friendly-T34 armor/cost aura not implemented -> skipped.
    # 847 heinkel_he_115: attack-after add card not implemented -> skipped.
    # 848 decisive_defense: countermeasure not implemented -> skipped.
    # 849 cannone_da_47: end-turn conditional self-damage not implemented -> skipped.
    "diversion": [
        Effect(op="grant", target="specified", params={"ability": "smoke"}, trigger="order", condition={"target_is_support": True, "target_is_ground": True, "target_is_guard": False}),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
}

SKIPPED_BATCH_85 = [
    {"card_id": "125th_rifle_regiment", "name_zh": "步兵第 125 团", "batch": 85, "index": 1, "reason": "enemy_draw_hq_damage_trigger_not_implemented"},
    {"card_id": "152mm_howitzer_gun", "name_zh": "152 毫米榴弹炮", "batch": 85, "index": 2, "reason": "death_all_target_damage_ambiguous"},
    {"card_id": "272nd_guards", "name_zh": "近卫步兵第 272 团", "batch": 85, "index": 3, "reason": "death_trigger_add_is2_not_implemented"},
    {"card_id": "2nd_marines_battalion", "name_zh": "海军陆战队第 2 营", "batch": 85, "index": 4, "reason": "combat_damage_doubling_not_implemented"},
    {"card_id": "461st_rifles", "name_zh": "步兵第 461 团", "batch": 85, "index": 5, "reason": "damage_received_hq_defense_not_implemented"},
    {"card_id": "214th_amur", "name_zh": "阿穆尔第 214 团", "batch": 85, "index": 6, "reason": "friendly_t34_armor_cost_aura_not_implemented"},
    {"card_id": "heinkel_he_115", "name_zh": "He 115", "batch": 85, "index": 7, "reason": "attack_after_add_card_not_implemented"},
    {"card_id": "decisive_defense", "name_zh": "关键防御", "batch": 85, "index": 8, "reason": "countermeasure_not_implemented"},
    {"card_id": "cannone_da_47", "name_zh": "47 毫米反坦克炮", "batch": 85, "index": 9, "reason": "end_turn_conditional_self_damage_not_implemented"},
]
VANILLA_BATCH_85: set[str] = set()

# Batch 86: current raw CARD_INDEX 851-860.
BATCH_86 = {
    # 851 dawn_operations: friendly-air op cost 0 + lose slot not implemented -> skipped.
    # 852 rule_the_skies: HQ-grant trigger not implemented -> skipped.
    # 853 redeployment: shuffle-hand + draw not implemented -> skipped.
    # 854 shock_attack: smoke-loss trigger not implemented -> skipped.
    # 855 calm_before_the_storm: end-turn op not implemented -> skipped.
    # 856 54th_infantry_regiment: vanilla.
    # 857 b7a2_ryusei: cannot-attack-HQ constraint not implemented -> skipped.
    # 858 kikka: death trigger shuffle cards not implemented -> skipped.
    # 859 ki43iib_otsu: friendly-turn no-enemy-air attack bonus not implemented -> skipped.
    # 860 nara_regiment: ignore-cannot-attack-HQ aura not implemented -> skipped.
}

SKIPPED_BATCH_86 = [
    {"card_id": "dawn_operations", "name_zh": "拂晓行动", "batch": 86, "index": 1, "reason": "friendly_air_op_cost_zero_and_lose_slot_not_implemented"},
    {"card_id": "rule_the_skies", "name_zh": "统治天空", "batch": 86, "index": 2, "reason": "hq_grant_trigger_not_implemented"},
    {"card_id": "redeployment", "name_zh": "重新部署", "batch": 86, "index": 3, "reason": "shuffle_hand_and_draw_not_implemented"},
    {"card_id": "shock_attack", "name_zh": "震慑冲击", "batch": 86, "index": 4, "reason": "smoke_loss_trigger_not_implemented"},
    {"card_id": "calm_before_the_storm", "name_zh": "暴风雨前的宁静", "batch": 86, "index": 5, "reason": "end_turn_op_not_implemented"},
    {"card_id": "b7a2_ryusei", "name_zh": "B7A2 流星改", "batch": 86, "index": 7, "reason": "cannot_attack_hq_constraint_not_implemented"},
    {"card_id": "kikka", "name_zh": "试制橘花", "batch": 86, "index": 8, "reason": "death_trigger_shuffle_cards_not_implemented"},
    {"card_id": "ki43iib_otsu", "name_zh": "Ki-43 一式战二型乙", "batch": 86, "index": 9, "reason": "friendly_turn_no_enemy_air_attack_bonus_not_implemented"},
    {"card_id": "nara_regiment", "name_zh": "关岛守备队", "batch": 86, "index": 10, "reason": "ignore_cannot_attack_hq_aura_not_implemented"},
]
VANILLA_BATCH_86 = {"54th_infantry_regiment"}

# Batch 87: current raw CARD_INDEX 861-870.
BATCH_87 = {
    # 861 p1y1_model_11: friendly-smoke-loss trigger not implemented -> skipped.
    # 862 agency_africa: random not implemented -> skipped.
    # 863 daring_strike: per-friendly-exile cost discount not implemented -> skipped.
    # 864 first_to_fight: grant combat trigger not implemented -> skipped.
    # 865 plan_west: add units to support line not implemented -> skipped.
    "section_ii": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    # 867 stubborn_defense: countermeasure not implemented -> skipped.
    # 868 underground_state: retreat + add unit not implemented -> skipped.
    # 869 5th_legions_regiment: combat-survive trigger not implemented -> skipped.
    # 870 fresh_recruits: countermeasure not implemented -> skipped.
}

SKIPPED_BATCH_87 = [
    {"card_id": "p1y1_model_11", "name_zh": "P1Y1 银河一一型", "batch": 87, "index": 1, "reason": "friendly_smoke_loss_trigger_not_implemented"},
    {"card_id": "agency_africa", "name_zh": "非洲情报局", "batch": 87, "index": 2, "reason": "random_not_implemented"},
    {"card_id": "daring_strike", "name_zh": "英勇一击", "batch": 87, "index": 3, "reason": "per_friendly_exile_cost_discount_not_implemented"},
    {"card_id": "first_to_fight", "name_zh": "冲锋在前", "batch": 87, "index": 4, "reason": "grant_combat_trigger_not_implemented"},
    {"card_id": "plan_west", "name_zh": "西线计划", "batch": 87, "index": 5, "reason": "add_units_to_support_line_not_implemented"},
    {"card_id": "stubborn_defense", "name_zh": "殊死防守", "batch": 87, "index": 7, "reason": "countermeasure_not_implemented"},
    {"card_id": "underground_state", "name_zh": "地下国", "batch": 87, "index": 8, "reason": "retreat_and_add_unit_not_implemented"},
    {"card_id": "5th_legions_regiment", "name_zh": "第 5 军团步兵团", "batch": 87, "index": 9, "reason": "combat_survive_trigger_not_implemented"},
    {"card_id": "fresh_recruits", "name_zh": "新兵入伍", "batch": 87, "index": 10, "reason": "countermeasure_not_implemented"},
]
VANILLA_BATCH_87: set[str] = set()

# Batch 88: current raw CARD_INDEX 871-880.
BATCH_88 = {
    "in_hour_of_need": [
        Effect(op="add_extra_slots", target="own_hq", params={"amount": 2}, trigger="order"),
    ],
    # 872 island_hopping: HQ-grant trigger not implemented -> skipped.
    "united_we_stand": [
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order"),
        Effect(op="add_extra_slots", target="own_hq", params={"amount": 1}, trigger="order", condition={"target_defense_le_0": True}),
        Effect(op="add_extra_slots", target="enemy_hq", params={"amount": 1}, trigger="order", condition={"target_defense_le_0": True}),
    ],
    "stars_stripes": [
        Effect(op="damage", target="enemy_support_units", params={"amount_from": "enemy_support_unit_count"}, trigger="order"),
    ],
    # 875 1st_texas_infantry: slot-gain trigger not implemented -> skipped.
    # 876 26th_infantry_regiment: per-adjacent attack bonus not implemented -> skipped.
    # 877 37mm_m1_aa_gun: attack reset not implemented -> skipped.
    # 878 507th_pir: end-turn random buff not implemented -> skipped.
    # 879 pb4y2_privateer: target/attack cost not implemented -> skipped.
    # 880 observer_corps: hand cost reduction not implemented -> skipped.
}

SKIPPED_BATCH_88 = [
    {"card_id": "island_hopping", "name_zh": "跳岛战术", "batch": 88, "index": 2, "reason": "hq_grant_trigger_not_implemented"},
    {"card_id": "1st_texas_infantry", "name_zh": "德州第 1 步兵团", "batch": 88, "index": 5, "reason": "slot_gain_trigger_not_implemented"},
    {"card_id": "26th_infantry_regiment", "name_zh": "第 26 步兵团", "batch": 88, "index": 6, "reason": "per_adjacent_attack_bonus_not_implemented"},
    {"card_id": "37mm_m1_aa_gun", "name_zh": "37 毫米 M1 高射炮", "batch": 88, "index": 7, "reason": "attack_reset_not_implemented"},
    {"card_id": "507th_pir", "name_zh": "第 507 空降步兵团", "batch": 88, "index": 8, "reason": "end_turn_random_buff_not_implemented"},
    {"card_id": "pb4y2_privateer", "name_zh": "PB4Y-2 私掠船", "batch": 88, "index": 9, "reason": "target_attack_cost_not_implemented"},
    {"card_id": "observer_corps", "name_zh": "观察团", "batch": 88, "index": 10, "reason": "hand_cost_reduction_not_implemented"},
]
VANILLA_BATCH_88: set[str] = set()

# Batch 89: current raw CARD_INDEX 881-890.
BATCH_89 = {
    # 881 1st_london_brigade: friendly-British-ground attack aura not implemented -> skipped.
    # 882 2nd_para_c: pincer kill trigger not implemented -> skipped.
    # 883 rnzaf_kittyhawk: unit-deploy trigger not implemented -> skipped.
    # 884 2e_rima: end-turn mobilize trigger not implemented -> skipped.
    # 885 commandos_kieffer: HQ-heal trigger not implemented -> skipped.
    "bypass": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount_from": "front_german_tank_cost_sum"}, trigger="order"),
    ],
    # 887 eagle_day: hand-air to board + blitz not implemented -> skipped.
    "989_infantry_regiment": [
        Effect(op="buff", target="source", params={"attack": 2, "defense": 2}, trigger="deploy", condition={"own_units_count_le_1": True}),
    ],
    # 889 heinkel_he_111: attack-after HQ damage not implemented -> skipped.
    # 890 king_tiger: deploy/action K gain not implemented -> skipped.
}

SKIPPED_BATCH_89 = [
    {"card_id": "1st_london_brigade", "name_zh": "第 1 伦敦旅", "batch": 89, "index": 1, "reason": "friendly_british_ground_attack_aura_not_implemented"},
    {"card_id": "2nd_para_c", "name_zh": "第 2 伞兵营 C 连", "batch": 89, "index": 2, "reason": "pincer_kill_trigger_not_implemented"},
    {"card_id": "rnzaf_kittyhawk", "name_zh": "RNZAF 小鹰", "batch": 89, "index": 3, "reason": "unit_deploy_trigger_not_implemented"},
    {"card_id": "2e_rima", "name_zh": "第 2 陆战团", "batch": 89, "index": 4, "reason": "end_turn_mobilize_trigger_not_implemented"},
    {"card_id": "commandos_kieffer", "name_zh": "基弗突击队", "batch": 89, "index": 5, "reason": "hq_heal_trigger_not_implemented"},
    {"card_id": "eagle_day", "name_zh": "鹰日计划", "batch": 89, "index": 7, "reason": "hand_air_to_board_and_blitz_not_implemented"},
    {"card_id": "heinkel_he_111", "name_zh": "He 111", "batch": 89, "index": 9, "reason": "attack_after_hq_damage_not_implemented"},
    {"card_id": "king_tiger", "name_zh": "虎王坦克", "batch": 89, "index": 10, "reason": "deploy_action_k_gain_not_implemented"},
]
VANILLA_BATCH_89: set[str] = set()

# Batch 90: current raw CARD_INDEX 891-900.
BATCH_90 = {
    # 891 bf_110_c_zerstrer: attack-after op cost not implemented -> skipped.
    "attack_in_the_colonies": [
        Effect(op="damage", target="specified", params={"amount": 3}, trigger="order"),
        Effect(op="heal_hq", target="own_hq", params={"amount": 5, "self": True}, trigger="order"),
    ],
    # 893 edge_of_the_empire: shuffle-hand + end-turn draw not implemented -> skipped.
    "56th_recon": [
        Effect(op="damage", target="enemy_unit", params={"amount": 1}, trigger="death"),
    ],
    # 896 114th_infantry_regiment: double death trigger not implemented -> skipped.
    "sakura_regiment": [
        Effect(op="buff", target="source", params={"attack": 2, "defense": 0}, trigger="deploy", condition={"own_hand_lt_enemy": True}),
    ],
    "sunrise_division": [
        Effect(op="buff", target="source", params={"attack": 6, "defense": 6}, trigger="deploy", condition={"own_hq_defense_le_10": True}),
    ],
    # 899 orp_byskawica: random copy not implemented -> skipped.
    # 900 lysander_pl: enemy-intel trigger not implemented -> skipped.
}

SKIPPED_BATCH_90 = [
    {"card_id": "bf_110_c_zerstrer", "name_zh": "Bf 110 C", "batch": 90, "index": 1, "reason": "attack_after_op_cost_not_implemented"},
    {"card_id": "edge_of_the_empire", "name_zh": "帝国边境", "batch": 90, "index": 3, "reason": "shuffle_hand_and_end_turn_draw_not_implemented"},
    {"card_id": "114th_infantry_regiment", "name_zh": "步兵第百十四联队", "batch": 90, "index": 6, "reason": "double_death_trigger_not_implemented"},
    {"card_id": "orp_byskawica", "name_zh": "ORP 闪电号", "batch": 90, "index": 9, "reason": "random_copy_not_implemented"},
    {"card_id": "lysander_pl", "name_zh": "莱桑德 PL", "batch": 90, "index": 10, "reason": "enemy_intel_trigger_not_implemented"},
]
VANILLA_BATCH_90: set[str] = set()

# Batch 91: current raw CARD_INDEX 901-910.
BATCH_91 = {
    # 901 machines_of_war: deck-top Soviet infantry not implemented -> skipped.
    # 902 monastyr: destroy keyword-count<=1 not implemented -> skipped.
    "surazh_gate": [
        Effect(op="suppress", target="specified", trigger="order"),
        Effect(op="damage", target="specified", params={"amount": 0, "adjacent_splash": 2}, trigger="order"),
    ],
    "52k": [
        Effect(op="damage", target="specified", params={"amount": 4}, trigger="deploy", condition={"target_is_air": True, "target_is_enemy": True}),
    ],
    # 905 60th_cavalry_regiment: per-turn order limit not implemented -> skipped.
    # 906 p40_k: friendly-bomber-destroyed trigger not implemented -> skipped.
    # 907 sb2c_helldiver: slot-gain trigger not implemented -> skipped.
    "polikarpov_po2ii": [
        Effect(op="add_to_hand", target="owner", params={"id": "from_the_people", "name": "来自人民", "type": "order"}, trigger="death"),
    ],
    # 909 overrun: attack-as-defense damage not implemented -> skipped.
    "churchill_mk_iii_avre": [
        Effect(op="retreat", target="enemy_ground", trigger="deploy"),
    ],
}

SKIPPED_BATCH_91 = [
    {"card_id": "machines_of_war", "name_zh": "全民参战", "batch": 91, "index": 1, "reason": "deck_top_soviet_infantry_not_implemented"},
    {"card_id": "monastyr", "name_zh": "修道院行动", "batch": 91, "index": 2, "reason": "destroy_keyword_count_not_implemented"},
    {"card_id": "60th_cavalry_regiment", "name_zh": "骑兵第 60 团", "batch": 91, "index": 5, "reason": "per_turn_order_limit_not_implemented"},
    {"card_id": "p40_k", "name_zh": "P-40 K", "batch": 91, "index": 6, "reason": "friendly_bomber_destroyed_trigger_not_implemented"},
    {"card_id": "sb2c_helldiver", "name_zh": "SB2C 地狱俯冲者", "batch": 91, "index": 7, "reason": "slot_gain_trigger_not_implemented"},
    {"card_id": "overrun", "name_zh": "横扫千军", "batch": 91, "index": 9, "reason": "attack_as_defense_damage_not_implemented"},
]
VANILLA_BATCH_91: set[str] = set()

# Batch 92: current raw CARD_INDEX 911-920.
BATCH_92 = {
    # 911 inniskilling_fusiliers: friendly-intel random trigger not implemented -> skipped.
    # 912 envelop: countermeasure not implemented -> skipped.
    "through_the_breach": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="order", condition={"target_is_support": False}),
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order", condition={"target_is_support": True}),
    ],
    # 914 gebirgspionier_95: turn-start K gain not implemented -> skipped.
    # 915 banzai: destroy attack<=4 + end turn not implemented -> skipped.
    # 916 new_doctrine: ignore cannot-attack-HQ not implemented -> skipped.
    # 917 matsue_regiment: deploy discard + attack not implemented -> skipped.
    # 918 hel: legion +6 def + HQ immune not implemented -> skipped.
    # 919 orp_orze: enemy-intel +2 cost not implemented -> skipped.
    # 920 uprising: per-destroyed-Polish damage not implemented -> skipped.
}

SKIPPED_BATCH_92 = [
    {"card_id": "inniskilling_fusiliers", "name_zh": "因尼斯基林燧发枪兵团", "batch": 92, "index": 1, "reason": "friendly_intel_random_trigger_not_implemented"},
    {"card_id": "envelop", "name_zh": "合围", "batch": 92, "index": 2, "reason": "countermeasure_not_implemented"},
    {"card_id": "gebirgspionier_95", "name_zh": "第 95 山地工兵营", "batch": 92, "index": 4, "reason": "turn_start_k_gain_not_implemented"},
    {"card_id": "banzai", "name_zh": "万岁冲锋", "batch": 92, "index": 5, "reason": "destroy_attack_le_4_and_end_turn_not_implemented"},
    {"card_id": "new_doctrine", "name_zh": "新式战法", "batch": 92, "index": 6, "reason": "ignore_cannot_attack_hq_not_implemented"},
    {"card_id": "matsue_regiment", "name_zh": "松江联队", "batch": 92, "index": 7, "reason": "deploy_discard_and_attack_not_implemented"},
    {"card_id": "hel", "name_zh": "海尔要塞", "batch": 92, "index": 8, "reason": "legion_buff_and_hq_immune_not_implemented"},
    {"card_id": "orp_orze", "name_zh": "ORP 鹰号", "batch": 92, "index": 9, "reason": "enemy_intel_cost_not_implemented"},
    {"card_id": "uprising", "name_zh": "起义", "batch": 92, "index": 10, "reason": "per_destroyed_polish_damage_not_implemented"},
]
VANILLA_BATCH_92: set[str] = set()

# Batch 93: current raw CARD_INDEX 921-930.
BATCH_93 = {
    # 921 74th_silesian_regiment: enemy-move-to-front suppress not implemented -> skipped.
    # 922 hurricane_pl: deploy exile-unit buff not implemented -> skipped.
    # 923 m4_sherman_pl: conditional blitz/op0 not implemented -> skipped.
    # 924 upgrade: destroy friendly tank + random not implemented -> skipped.
    # 925 173rd_guard_rifles: HQ-damage trigger not implemented -> skipped.
    # 926 175th_motorized: death trigger cost reduction not implemented -> skipped.
    # 927 mass_deployment: random not implemented -> skipped.
    # 928 2nd_california: combat damage cap not implemented -> skipped.
    # 929 red_devils: target/attack cost not implemented -> skipped.
    "monsoon_rot": [
        Effect(op="set_defense", target="enemy_unit", params={"amount": 1}, trigger="order"),
    ],
}

SKIPPED_BATCH_93 = [
    {"card_id": "74th_silesian_regiment", "name_zh": "西里西亚第 74 步兵团", "batch": 93, "index": 1, "reason": "enemy_move_to_front_suppress_not_implemented"},
    {"card_id": "hurricane_pl", "name_zh": "飓风 PL", "batch": 93, "index": 2, "reason": "deploy_exile_unit_buff_not_implemented"},
    {"card_id": "m4_sherman_pl", "name_zh": "M4 谢尔曼 PL", "batch": 93, "index": 3, "reason": "conditional_blitz_and_op_zero_not_implemented"},
    {"card_id": "upgrade", "name_zh": "改装", "batch": 93, "index": 4, "reason": "destroy_friendly_tank_and_random_not_implemented"},
    {"card_id": "173rd_guard_rifles", "name_zh": "近卫步兵第 173 团", "batch": 93, "index": 5, "reason": "hq_damage_trigger_not_implemented"},
    {"card_id": "175th_motorized", "name_zh": "摩托化步兵第 175 团", "batch": 93, "index": 6, "reason": "death_trigger_cost_reduction_not_implemented"},
    {"card_id": "mass_deployment", "name_zh": "大规模部署", "batch": 93, "index": 7, "reason": "random_not_implemented"},
    {"card_id": "2nd_california", "name_zh": "加州第 2 步兵团", "batch": 93, "index": 8, "reason": "combat_damage_cap_not_implemented"},
    {"card_id": "red_devils", "name_zh": "红魔空降步兵团", "batch": 93, "index": 9, "reason": "target_attack_cost_not_implemented"},
]
VANILLA_BATCH_93: set[str] = set()

# Batch 94: current raw CARD_INDEX 931-940.
BATCH_94 = {
    # 931 bryansk_irregulars: death revenge trigger not implemented -> skipped.
    # 932 battery: overflow damage to HQ not implemented -> skipped.
    # 933 112th_infantry_regiment: per-adjacent attack aura not implemented -> skipped.
    # 934 442nd_infantry_regiment: death enemy-turn copy not implemented -> skipped.
    # 935 m4a2: deploy add unit to support line not implemented -> skipped.
    # 936 5th_medical_battalion: friendly attack aura + repair not implemented -> skipped.
    # 937 chasing_shadows: move-to-front op not implemented -> skipped.
    # 938 p47d25re: random destroy not implemented -> skipped.
    # 939 fieseler_fi_156: end-turn random counter activation not implemented -> skipped.
    "24th_cavalry_regiment": [
        Effect(op="add_to_hand", target="owner", params={"id": "24th_cavalry_regiment", "name": "骑兵第二十四联队", "type": "infantry"}, trigger="death"),
    ],
}

SKIPPED_BATCH_94 = [
    {"card_id": "bryansk_irregulars", "name_zh": "布良斯克游击队", "batch": 94, "index": 1, "reason": "death_revenge_trigger_not_implemented"},
    {"card_id": "battery", "name_zh": "炮火支援", "batch": 94, "index": 2, "reason": "overflow_damage_to_hq_not_implemented"},
    {"card_id": "112th_infantry_regiment", "name_zh": "第 112 步兵团", "batch": 94, "index": 3, "reason": "per_adjacent_attack_aura_not_implemented"},
    {"card_id": "442nd_infantry_regiment", "name_zh": "第 442 步兵团", "batch": 94, "index": 4, "reason": "death_enemy_turn_copy_not_implemented"},
    {"card_id": "m4a2", "name_zh": "M4A2", "batch": 94, "index": 5, "reason": "deploy_add_unit_to_support_line_not_implemented"},
    {"card_id": "5th_medical_battalion", "name_zh": "第 5 医疗营", "batch": 94, "index": 6, "reason": "friendly_attack_aura_and_repair_not_implemented"},
    {"card_id": "chasing_shadows", "name_zh": "捕风捉影", "batch": 94, "index": 7, "reason": "move_to_front_op_not_implemented"},
    {"card_id": "p47d25re", "name_zh": "P-47D-25-RE", "batch": 94, "index": 8, "reason": "random_destroy_not_implemented"},
    {"card_id": "fieseler_fi_156", "name_zh": "Fi 156 鹳式", "batch": 94, "index": 9, "reason": "end_turn_random_counter_activation_not_implemented"},
]
VANILLA_BATCH_94: set[str] = set()

# Batch 95: current raw CARD_INDEX 941-950.
BATCH_95 = {
    # 941 hold_the_line: countermeasure not implemented -> skipped.
    # 942 hasty_reinforcements: random deploy/join buff not implemented -> skipped.
    # 943 supply_shortage: grant owner-turn damage not implemented -> skipped.
    "frappe": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_defense_le_3": True, "own_mobilize": True}),
    ],
    # 945 case_yellow: single damage + buff + random discard ambiguous -> skipped.
    # 946 hurricane_mk_iic_trop: combat-survive veteran not implemented -> skipped.
    # 947 green_howards: veteran trigger draw not implemented -> skipped.
    # 948 blenheim_mk_i: no-front double damage not implemented -> skipped.
    # 949 6th_airlanding_brigade: combat damage conversion not implemented -> skipped.
    # 950 185th_brigade: HQ-damage bonus not implemented -> skipped.
}

SKIPPED_BATCH_95 = [
    {"card_id": "hold_the_line", "name_zh": "坚守阵线", "batch": 95, "index": 1, "reason": "countermeasure_not_implemented"},
    {"card_id": "hasty_reinforcements", "name_zh": "急速增援", "batch": 95, "index": 2, "reason": "random_deploy_join_buff_not_implemented"},
    {"card_id": "supply_shortage", "name_zh": "物资短缺", "batch": 95, "index": 3, "reason": "grant_owner_turn_damage_not_implemented"},
    {"card_id": "case_yellow", "name_zh": "黄色方案", "batch": 95, "index": 5, "reason": "single_damage_buff_random_discard_ambiguous"},
    {"card_id": "hurricane_mk_iic_trop", "name_zh": "飓风 Mk IIc 热带型", "batch": 95, "index": 6, "reason": "combat_survive_veteran_not_implemented"},
    {"card_id": "green_howards", "name_zh": "绿色霍华德团", "batch": 95, "index": 7, "reason": "veteran_trigger_draw_not_implemented"},
    {"card_id": "blenheim_mk_i", "name_zh": "布伦亨 Mk I", "batch": 95, "index": 8, "reason": "no_front_double_damage_not_implemented"},
    {"card_id": "6th_airlanding_brigade", "name_zh": "第 6 空降旅", "batch": 95, "index": 9, "reason": "combat_damage_conversion_not_implemented"},
    {"card_id": "185th_brigade", "name_zh": "第 185 步兵旅", "batch": 95, "index": 10, "reason": "hq_damage_bonus_not_implemented"},
]
VANILLA_BATCH_95: set[str] = set()

# Batch 96: current raw CARD_INDEX 951-960.
BATCH_96 = {
    # 951 plan_d: choice not implemented -> skipped.
    "fiery_ambush": [
        Effect(op="damage", target="specified", params={"amount": 3}, trigger="order"),
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 3}, trigger="order", condition={"no_enemy_unit": True}),
    ],
    # 953 farman_f_222: HQ-damage draw trigger not implemented -> skipped.
    # 954 31e_algriens: adjacent non-French attack aura not implemented -> skipped.
    "1re_bfl": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount_from": "friendly_non_french_unit_count"}, trigger="deploy"),
    ],
    # 956 rout: transform cost<=2 unit not implemented -> skipped.
    # 957 protect_the_pocket: draw 4 + pincer end-turn not implemented -> skipped.
    # 958 momentum: no-enemy-front add units not implemented -> skipped.
    "maelstrom": [
        Effect(op="damage", target="non_veteran_units", params={"amount": 4}, trigger="order"),
    ],
    # 960 support_column: grant adjacent aura not implemented -> skipped.
}

SKIPPED_BATCH_96 = [
    {"card_id": "plan_d", "name_zh": "迪勒计划", "batch": 96, "index": 1, "reason": "choice_not_implemented"},
    {"card_id": "farman_f_222", "name_zh": "法尔芒 F.222", "batch": 96, "index": 3, "reason": "hq_damage_draw_trigger_not_implemented"},
    {"card_id": "31e_algriens", "name_zh": "阿尔及利亚第 31 散兵团", "batch": 96, "index": 4, "reason": "adjacent_non_french_attack_aura_not_implemented"},
    {"card_id": "rout", "name_zh": "溃敌", "batch": 96, "index": 6, "reason": "transform_cost_le_2_not_implemented"},
    {"card_id": "protect_the_pocket", "name_zh": "困兽犹斗", "batch": 96, "index": 7, "reason": "draw_four_and_pincer_end_turn_not_implemented"},
    {"card_id": "momentum", "name_zh": "破竹之势", "batch": 96, "index": 8, "reason": "no_enemy_front_add_units_not_implemented"},
    {"card_id": "support_column", "name_zh": "支援纵队", "batch": 96, "index": 10, "reason": "grant_adjacent_aura_not_implemented"},
]
VANILLA_BATCH_96: set[str] = set()

# Batch 97: current raw CARD_INDEX 961-970.
BATCH_97 = {
    # 961 stuka_87g: enemy-ground destroyed veteran not implemented -> skipped.
    # 962 panzer_ib: HQ-damage veteran not implemented -> skipped.
    "me_bf_110_e": [
        Effect(op="grant", target="source", params={"ability": "blitz"}, trigger="deploy", condition={"own_front": True}),
    ],
    # 964 me_bf_109_g: pincer attack-destroy reward not implemented -> skipped.
    "list_regiment": [
        Effect(op="retreat", target="specified", trigger="deploy", condition={"own_front": True}),
    ],
    # 966 7_schtzen: attack-destroy veteran not implemented -> skipped.
    # 967 50_infantry_regiment: move-to-front veteran not implemented -> skipped.
    # 968 39_panzergrenadier: front attack aura + swap not implemented -> skipped.
    # 969 35_grenadier: own-119 veteran not implemented -> skipped.
    # 970 119_grenadier: own-35 veteran not implemented -> skipped.
}

SKIPPED_BATCH_97 = [
    {"card_id": "stuka_87g", "name_zh": "Ju 87 G 斯图卡", "batch": 97, "index": 1, "reason": "enemy_ground_destroyed_veteran_not_implemented"},
    {"card_id": "panzer_ib", "name_zh": "一号坦克 B 型", "batch": 97, "index": 2, "reason": "hq_damage_veteran_not_implemented"},
    {"card_id": "me_bf_109_g", "name_zh": "Bf 109 G", "batch": 97, "index": 4, "reason": "pincer_attack_destroy_reward_not_implemented"},
    {"card_id": "7_schtzen", "name_zh": "第 7 步枪兵团", "batch": 97, "index": 6, "reason": "attack_destroy_veteran_not_implemented"},
    {"card_id": "50_infantry_regiment", "name_zh": "第 50 步兵团", "batch": 97, "index": 7, "reason": "move_to_front_veteran_not_implemented"},
    {"card_id": "39_panzergrenadier", "name_zh": "第 39 装甲掷弹兵团", "batch": 97, "index": 8, "reason": "front_attack_aura_and_swap_not_implemented"},
    {"card_id": "35_grenadier", "name_zh": "第 35 掷弹兵团", "batch": 97, "index": 9, "reason": "own_119_veteran_not_implemented"},
    {"card_id": "119_grenadier", "name_zh": "第 119 掷弹兵团", "batch": 97, "index": 10, "reason": "own_35_veteran_not_implemented"},
]
VANILLA_BATCH_97: set[str] = set()

# Batch 98: current raw CARD_INDEX 971-980.
BATCH_98 = {
    # 971 101_infantry_regiment: pincer attack buff not implemented -> skipped.
    # 972 oxford: guard deploy/join buff not implemented -> skipped.
    # 973 7th_alpini_regiment: damage-to-HQ-heal not implemented -> skipped.
    # 974 audacity: random add unit + random damage not implemented -> skipped.
    # 975 5th_rangers: deploy choice not implemented -> skipped.
    # 976 pzl_37_o: Polish-air destroyed random exile not implemented -> skipped.
    # 977 43e_rgiment_motoris: lose-mobilize repair not implemented -> skipped.
    # 978 scatter_tactics: countermeasure not implemented -> skipped.
    # 979 3rd_yokosuka: per-adjacent-Japanese attack not implemented -> skipped.
    # 980 seagull: HQ cumulative damage cap not implemented -> skipped.
}

SKIPPED_BATCH_98 = [
    {"card_id": "101_infantry_regiment", "name_zh": "第 101 步兵团", "batch": 98, "index": 1, "reason": "pincer_attack_buff_not_implemented"},
    {"card_id": "oxford", "name_zh": "牛津", "batch": 98, "index": 2, "reason": "guard_deploy_join_buff_not_implemented"},
    {"card_id": "7th_alpini_regiment", "name_zh": "第 7 山地团", "batch": 98, "index": 3, "reason": "damage_to_hq_heal_not_implemented"},
    {"card_id": "audacity", "name_zh": "无所畏惧", "batch": 98, "index": 4, "reason": "random_add_unit_and_random_damage_not_implemented"},
    {"card_id": "5th_rangers", "name_zh": "第 5 游骑兵营", "batch": 98, "index": 5, "reason": "deploy_choice_not_implemented"},
    {"card_id": "pzl_37_o", "name_zh": "PZL.37 麋鹿", "batch": 98, "index": 6, "reason": "polish_air_destroyed_random_exile_not_implemented"},
    {"card_id": "43e_rgiment_motoris", "name_zh": "第 43 摩托化步兵团", "batch": 98, "index": 7, "reason": "lose_mobilize_repair_not_implemented"},
    {"card_id": "scatter_tactics", "name_zh": "分散战术", "batch": 98, "index": 8, "reason": "countermeasure_not_implemented"},
    {"card_id": "3rd_yokosuka", "name_zh": "横镇第三特别陆战队", "batch": 98, "index": 9, "reason": "per_adjacent_japanese_attack_not_implemented"},
    {"card_id": "seagull", "name_zh": "SO3C 海鸥", "batch": 98, "index": 10, "reason": "hq_cumulative_damage_cap_not_implemented"},
]
VANILLA_BATCH_98: set[str] = set()

# Batch 99: current raw CARD_INDEX 981-990.
BATCH_99 = {
    # 981 39th_rifle_regiment: deploy control enemy unit not implemented -> skipped.
    "76th_napoli": [
        Effect(op="buff", target="source", params={"attack_from": "own_hq_defense_gt_enemy_diff", "defense": 0}, trigger="deploy"),
    ],
    # 983 firewall: grant cannot-attack-HQ not implemented -> skipped.
    # 984 strong_bond: grant guard + trigger not implemented -> skipped.
    "stiff_upper_lip": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order", condition={"own_guard": True}),
    ],
    "sincerely_yours": [
        Effect(op="heal_hq", target="owner", params={"amount": 6}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="order"),
    ],
    # 987 partnership: random not implemented -> skipped.
    # 988 hms_hermes: add units until full not implemented -> skipped.
    # 989 escort_group: choice not implemented -> skipped.
    # 990 desert_raid: global combat damage=1 not implemented -> skipped.
}

SKIPPED_BATCH_99 = [
    {"card_id": "39th_rifle_regiment", "name_zh": "步兵第 39 团", "batch": 99, "index": 1, "reason": "deploy_control_enemy_unit_not_implemented"},
    {"card_id": "firewall", "name_zh": "防火墙", "batch": 99, "index": 3, "reason": "grant_cannot_attack_hq_not_implemented"},
    {"card_id": "strong_bond", "name_zh": "戮力同心", "batch": 99, "index": 4, "reason": "grant_guard_and_trigger_not_implemented"},
    {"card_id": "partnership", "name_zh": "合作关系", "batch": 99, "index": 7, "reason": "random_not_implemented"},
    {"card_id": "hms_hermes", "name_zh": "HMS 竞技神号", "batch": 99, "index": 8, "reason": "add_units_until_full_not_implemented"},
    {"card_id": "escort_group", "name_zh": "护航船队", "batch": 99, "index": 9, "reason": "choice_not_implemented"},
    {"card_id": "desert_raid", "name_zh": "沙漠突袭", "batch": 99, "index": 10, "reason": "global_combat_damage_one_not_implemented"},
]
VANILLA_BATCH_99: set[str] = set()

# Batch 100: current raw CARD_INDEX 991-1000.
BATCH_100 = {
    # 991 committed_crew: all-Spitfire cost 0 + deploy buff not implemented -> skipped.
    # 992 close_call: countermeasure not implemented -> skipped.
    # 993 vildebeest: friendly-1-combat-damage HQ trigger not implemented -> skipped.
    # 994 kings_own_scottish: pincer damage redirection not implemented -> skipped.
    "naval_engagement": [
        Effect(op="heal", target="friendly_support_units", params={"amount": 99}, trigger="order"),
        Effect(op="destroy", target="enemy_support_units", trigger="order"),
    ],
    "brute_force": [
        Effect(op="damage", target="specified", params={"amount_from": "own_control_minus_enemy_control"}, trigger="order"),
    ],
    # 997 fiat_c_r_32: HQ-gain random repair trigger not implemented -> skipped.
    # 998 80th_pasubio: damage-to-HQ-heal trigger not implemented -> skipped.
    # 999 under_fire: enemy+adjacent damage+suppress ambiguous -> skipped.
    # 1000 stealth_mission: grant turn-start trigger not implemented -> skipped.
}

SKIPPED_BATCH_100 = [
    {"card_id": "committed_crew", "name_zh": "恪尽职守", "batch": 100, "index": 1, "reason": "all_spitfire_cost_zero_deploy_buff_not_implemented"},
    {"card_id": "close_call", "name_zh": "千钧一发", "batch": 100, "index": 2, "reason": "countermeasure_not_implemented"},
    {"card_id": "vildebeest", "name_zh": "牛羚", "batch": 100, "index": 3, "reason": "friendly_one_combat_damage_hq_trigger_not_implemented"},
    {"card_id": "kings_own_scottish", "name_zh": "英王直属苏格兰边民团", "batch": 100, "index": 4, "reason": "pincer_damage_redirection_not_implemented"},
    {"card_id": "fiat_c_r_32", "name_zh": "菲亚特 C.R.32", "batch": 100, "index": 7, "reason": "hq_gain_random_repair_trigger_not_implemented"},
    {"card_id": "80th_pasubio", "name_zh": "帕苏比奥第 80 团", "batch": 100, "index": 8, "reason": "damage_to_hq_heal_trigger_not_implemented"},
    {"card_id": "under_fire", "name_zh": "枪林弹雨", "batch": 100, "index": 9, "reason": "enemy_and_adjacent_damage_suppress_ambiguous"},
    {"card_id": "stealth_mission", "name_zh": "潜行任务", "batch": 100, "index": 10, "reason": "grant_turn_start_trigger_not_implemented"},
]
VANILLA_BATCH_100: set[str] = set()

# Batch 101: current raw CARD_INDEX 1001-1010.
BATCH_101 = {
    # 1001 ijn_shinano: random distribution not implemented -> skipped.
    # 1002 on_the_horizon: grant immune + cannot-attack-HQ not implemented -> skipped.
    # 1003 jungle_warfare: grant death + trigger death not implemented -> skipped.
    # 1004 duty_is_a_mountain: extra death trigger not implemented -> skipped.
    # 1005 14th_guard_rifles: third-turn veteran not implemented -> skipped.
    # 1006 1357th_rifles: damage/repair attack trigger not implemented -> skipped.
    # 1007 night_bombing: destroy undamaged + shuffle not implemented -> skipped.
    # 1008 manpower: repair + add-copy-to-support-line not implemented -> skipped.
    # 1009 fortunes_of_war: trigger death + remove death not implemented -> skipped.
    # 1010 field_hospital: repair-all + draw-per-repaired not implemented -> skipped.
}

SKIPPED_BATCH_101 = [
    {"card_id": "ijn_shinano", "name_zh": "IJN 信浓号", "batch": 101, "index": 1, "reason": "random_distribution_not_implemented"},
    {"card_id": "on_the_horizon", "name_zh": "海平面", "batch": 101, "index": 2, "reason": "grant_immune_and_cannot_attack_hq_not_implemented"},
    {"card_id": "jungle_warfare", "name_zh": "丛林战", "batch": 101, "index": 3, "reason": "grant_death_and_trigger_death_not_implemented"},
    {"card_id": "duty_is_a_mountain", "name_zh": "义重如山", "batch": 101, "index": 4, "reason": "extra_death_trigger_not_implemented"},
    {"card_id": "14th_guard_rifles", "name_zh": "近卫步兵第 14 团", "batch": 101, "index": 5, "reason": "third_turn_veteran_not_implemented"},
    {"card_id": "1357th_rifles", "name_zh": "步兵第 1357 团", "batch": 101, "index": 6, "reason": "damage_repair_attack_trigger_not_implemented"},
    {"card_id": "night_bombing", "name_zh": "夜间轰炸", "batch": 101, "index": 7, "reason": "destroy_undamaged_and_shuffle_not_implemented"},
    {"card_id": "manpower", "name_zh": "人力", "batch": 101, "index": 8, "reason": "repair_and_add_copy_to_support_line_not_implemented"},
    {"card_id": "fortunes_of_war", "name_zh": "战争财", "batch": 101, "index": 9, "reason": "trigger_death_and_remove_death_not_implemented"},
    {"card_id": "field_hospital", "name_zh": "野战医院", "batch": 101, "index": 10, "reason": "repair_all_and_draw_per_repaired_not_implemented"},
]
VANILLA_BATCH_101: set[str] = set()

# Batch 102: current raw CARD_INDEX 1011-1020.
BATCH_102 = {
    # 1011 battle_valor: veteran grant + buff not implemented -> skipped.
    "attrition": [
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order"),
        Effect(op="retreat", target="specified", trigger="order", condition={"target_is_veteran": True}),
    ],
    # 1013 asw_patrol: extra slots + random enemy destroy not implemented -> skipped.
    # 1014 seabees: friendly-repaired trigger not implemented -> skipped.
    "p51_b": [
        Effect(op="buff", target="own_unit", params={"attack": 2, "defense": 2}, trigger="death"),
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="death"),
    ],
    # 1016 8th_marines: adjacent damage+attack ambiguous -> skipped.
    # 1017 the_regulars: repaired veteran not implemented -> skipped.
    # 1018 48th_armored_infantry: per-adjacent damage reduction not implemented -> skipped.
    # 1019 3inch_m5: per-front-friendly attack aura not implemented -> skipped.
    # 1020 327th_pathfinders: damage + destroyed-veteran not implemented -> skipped.
}

SKIPPED_BATCH_102 = [
    {"card_id": "battle_valor", "name_zh": "勇气迸发", "batch": 102, "index": 1, "reason": "veteran_grant_and_buff_not_implemented"},
    {"card_id": "asw_patrol", "name_zh": "反潜巡逻", "batch": 102, "index": 3, "reason": "extra_slots_and_random_enemy_destroy_not_implemented"},
    {"card_id": "seabees", "name_zh": "海蜂队", "batch": 102, "index": 4, "reason": "friendly_repaired_trigger_not_implemented"},
    {"card_id": "8th_marines", "name_zh": "第 8 陆战团", "batch": 102, "index": 6, "reason": "adjacent_damage_and_attack_ambiguous"},
    {"card_id": "the_regulars", "name_zh": "正规军装甲步兵团", "batch": 102, "index": 7, "reason": "repaired_veteran_not_implemented"},
    {"card_id": "48th_armored_infantry", "name_zh": "第 48 装甲步兵团", "batch": 102, "index": 8, "reason": "per_adjacent_damage_reduction_not_implemented"},
    {"card_id": "3inch_m5", "name_zh": "M5 3 英寸反坦克炮", "batch": 102, "index": 9, "reason": "per_front_friendly_attack_aura_not_implemented"},
    {"card_id": "327th_pathfinders", "name_zh": "第 327 探路者步兵团", "batch": 102, "index": 10, "reason": "damage_and_destroyed_veteran_not_implemented"},
]
VANILLA_BATCH_102: set[str] = set()

# Batch 103: current raw CARD_INDEX 1021-1030.
BATCH_103 = {
    # 1021 179th_tomahawks: death add-copy-to-support + veteran not implemented -> skipped.
    # 1022 158th_bushmasters: repaired random damage not implemented -> skipped.
    # 1023 refit: choice not implemented -> skipped.
    # 1024 macchi_c_205: vs-air damage bonus not implemented -> skipped.
    "the_glamour_boys": [
        Effect(op="heal_hq", target="owner", params={"amount": 4}, trigger="deploy"),
    ],
    # 1026 raf_mitchell: guarded confiscate not implemented -> skipped.
    "ox_and_bucks": [
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="deploy", condition={"target_is_enemy": True}),
    ],
    # 1028 halifax_b_mk_i: friendly-bomber-deploy random damage not implemented -> skipped.
    # 1029 sdf: per-own-guard attack aura not implemented -> skipped.
    # 1030 3rd_canadian_division: confiscated cost reduction not implemented -> skipped.
}

SKIPPED_BATCH_103 = [
    {"card_id": "179th_tomahawks", "name_zh": "第 179 战斧步兵团", "batch": 103, "index": 1, "reason": "death_add_copy_to_support_and_veteran_not_implemented"},
    {"card_id": "158th_bushmasters", "name_zh": "第 158 蝮蛇步兵团", "batch": 103, "index": 2, "reason": "repaired_random_damage_not_implemented"},
    {"card_id": "refit", "name_zh": "整修", "batch": 103, "index": 3, "reason": "choice_not_implemented"},
    {"card_id": "macchi_c_205", "name_zh": "马基 C.205", "batch": 103, "index": 4, "reason": "vs_air_damage_bonus_not_implemented"},
    {"card_id": "raf_mitchell", "name_zh": "RAF 米切尔", "batch": 103, "index": 6, "reason": "guarded_confiscate_not_implemented"},
    {"card_id": "halifax_b_mk_i", "name_zh": "哈利法克斯 B Mk I", "batch": 103, "index": 8, "reason": "friendly_bomber_deploy_random_damage_not_implemented"},
    {"card_id": "sdf", "name_zh": "苏丹防卫军", "batch": 103, "index": 9, "reason": "per_own_guard_attack_aura_not_implemented"},
    {"card_id": "3rd_canadian_division", "name_zh": "第 3 加拿大师", "batch": 103, "index": 10, "reason": "confiscated_cost_reduction_not_implemented"},
]
VANILLA_BATCH_103: set[str] = set()

# Batch 104: current raw CARD_INDEX 1031-1040.
BATCH_104 = {
    "island_defense": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order", condition={"own_hq_defense_le_10": True}),
        Effect(op="heal_hq", target="owner", params={"amount": 8}, trigger="order"),
    ],
    # 1032 diplomatic_attach: per-prior-use damage not implemented -> skipped.
    # 1033 kokuras_sword: death enemy-turn random not implemented -> skipped.
    # 1034 tottori_regiment: no-heal global not implemented -> skipped.
    # 1035 matsumoto_regiment: death-trigger HQ damage not implemented -> skipped.
    "ki49_storm_dragon": [
        Effect(op="destroy", target="all_units", trigger="death"),
    ],
    # 1037 ki45_dragon_slayer: first-deploy veteran not implemented -> skipped.
    # 1038 66th_independent: destroy adjacent-to-2-unit not implemented -> skipped.
    # 1039 rapid_response: per-enemy-front add legion not implemented -> skipped.
    # 1040 act_on_the_intel: per-enemy-intel damage not implemented -> skipped.
}

SKIPPED_BATCH_104 = [
    {"card_id": "diplomatic_attach", "name_zh": "外交专员", "batch": 104, "index": 2, "reason": "per_prior_use_damage_not_implemented"},
    {"card_id": "kokuras_sword", "name_zh": "剑兵团", "batch": 104, "index": 3, "reason": "death_enemy_turn_random_not_implemented"},
    {"card_id": "tottori_regiment", "name_zh": "鸟取联队", "batch": 104, "index": 4, "reason": "no_heal_global_not_implemented"},
    {"card_id": "matsumoto_regiment", "name_zh": "松本联队", "batch": 104, "index": 5, "reason": "death_trigger_hq_damage_not_implemented"},
    {"card_id": "ki45_dragon_slayer", "name_zh": "Ki-45 二式复战 屠龙", "batch": 104, "index": 7, "reason": "first_deploy_veteran_not_implemented"},
    {"card_id": "66th_independent", "name_zh": "独立第六十六步兵团", "batch": 104, "index": 8, "reason": "destroy_adjacent_to_two_unit_not_implemented"},
    {"card_id": "rapid_response", "name_zh": "迅速响应", "batch": 104, "index": 9, "reason": "per_enemy_front_add_legion_not_implemented"},
    {"card_id": "act_on_the_intel", "name_zh": "见机行事", "batch": 104, "index": 10, "reason": "per_enemy_intel_damage_not_implemented"},
]
VANILLA_BATCH_104: set[str] = set()

# Batch 105: current raw CARD_INDEX 1041-1050.
BATCH_105 = {
    # 1041 yak_9_pl: exile-blitz aura not implemented -> skipped.
    # 1042 35th_infantry_regiment: enemy-move-to-front trigger not implemented -> skipped.
    # 1043 urban_fighting: set op cost + adjacent destroy not implemented -> skipped.
    "the_mighty_fall": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_is_veteran": True}),
    ],
    # 1045 stand_together: random tank add + blitz not implemented -> skipped.
    # 1046 spearhead: destroy and count-based buff not implemented -> skipped.
    # 1047 gambit: highest-cost units to support not implemented -> skipped.
    "enemy_at_the_gates": [
        Effect(op="buff", target="all_units", params={"attack": 2, "defense": 0}, trigger="order"),
        Effect(op="damage", target="all_units", params={"amount": 2}, trigger="order"),
    ],
    # 1049 ancestral_call: per-same-line-unit attack not implemented -> skipped.
    # 1050 bm13n_us6: before-damage retreat trigger not implemented -> skipped.
}

SKIPPED_BATCH_105 = [
    {"card_id": "yak_9_pl", "name_zh": "雅克-9 PL", "batch": 105, "index": 1, "reason": "exile_blitz_aura_not_implemented"},
    {"card_id": "35th_infantry_regiment", "name_zh": "第 35 步兵团", "batch": 105, "index": 2, "reason": "enemy_move_to_front_trigger_not_implemented"},
    {"card_id": "urban_fighting", "name_zh": "巷战", "batch": 105, "index": 3, "reason": "set_op_cost_and_adjacent_destroy_not_implemented"},
    {"card_id": "stand_together", "name_zh": "同仇敌忾", "batch": 105, "index": 5, "reason": "random_tank_add_and_blitz_not_implemented"},
    {"card_id": "spearhead", "name_zh": "先锋", "batch": 105, "index": 6, "reason": "destroy_and_count_based_buff_not_implemented"},
    {"card_id": "gambit", "name_zh": "博弈", "batch": 105, "index": 7, "reason": "highest_cost_units_to_support_not_implemented"},
    {"card_id": "ancestral_call", "name_zh": "卫国英烈", "batch": 105, "index": 9, "reason": "per_same_line_unit_attack_not_implemented"},
    {"card_id": "bm13n_us6", "name_zh": "BM-13N US6", "batch": 105, "index": 10, "reason": "before_damage_retreat_trigger_not_implemented"},
]
VANILLA_BATCH_105: set[str] = set()

# Batch 106: current raw CARD_INDEX 1051-1060.
BATCH_106 = {
    # 1051 tupolev_sb2: pincer target cost not implemented -> skipped.
    # 1052 bt7_1937: fourth-turn veteran not implemented -> skipped.
    # 1053 beriev_be4: friendly cost aura + deploy retreat not implemented -> skipped.
    # 1054 91st_astrakhan: pincer-bonus buff not implemented -> skipped.
    # 1055 49th_karachev: enemy-veteran damage trigger not implemented -> skipped.
    # 1056 266th_guard_rifles: no-enemy-veteran veteran not implemented -> skipped.
    # 1057 welch_regiment: vanilla (empty description).
    "entrenched": [
        Effect(op="buff", target="specified", params={"attack": 3, "defense": 0}, trigger="order", condition={"target_is_guard": True, "target_is_enemy": False}),
        Effect(op="grant", target="specified", params={"ability": "fury"}, trigger="order", condition={"target_is_guard": True, "target_is_enemy": False}),
        Effect(op="grant", target="specified", params={"ability": "confiscate"}, trigger="order", condition={"target_is_guard": True, "target_is_enemy": False}),
    ],
    # 1058 ingenuity: develop bomber not implemented -> skipped.
    "enemy_contact": [
        Effect(op="suppress", target="specified", trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
}

SKIPPED_BATCH_106 = [
    {"card_id": "tupolev_sb2", "name_zh": "斯勃-2", "batch": 106, "index": 1, "reason": "pincer_target_cost_not_implemented"},
    {"card_id": "bt7_1937", "name_zh": "BT-7 1937", "batch": 106, "index": 2, "reason": "fourth_turn_veteran_not_implemented"},
    {"card_id": "beriev_be4", "name_zh": "别-4", "batch": 106, "index": 3, "reason": "friendly_cost_aura_and_deploy_retreat_not_implemented"},
    {"card_id": "91st_astrakhan", "name_zh": "阿斯特拉罕第 91 团", "batch": 106, "index": 4, "reason": "pincer_bonus_buff_not_implemented"},
    {"card_id": "49th_karachev", "name_zh": "卡拉切夫第 49 团", "batch": 106, "index": 5, "reason": "enemy_veteran_damage_trigger_not_implemented"},
    {"card_id": "266th_guard_rifles", "name_zh": "近卫步兵第 266 团", "batch": 106, "index": 6, "reason": "no_enemy_veteran_veteran_not_implemented"},
    {"card_id": "ingenuity", "name_zh": "革新", "batch": 106, "index": 8, "reason": "develop_bomber_not_implemented"},
]
VANILLA_BATCH_106: set[str] = {"welch_regiment"}

# Batch 107: current raw CARD_INDEX 1061-1070.
BATCH_107 = {
    # 1061 cobelligerents: shuffle enemy unit into deck not implemented -> skipped.
    "bomber_run": [
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order", condition={"own_bomber_atk_ge_5": False}),
        Effect(op="damage", target="specified", params={"amount": 5}, trigger="order", condition={"own_bomber_atk_ge_5": True}),
    ],
    # 1063 sissiosasto_5_d: enemy-join/deploy/destroy trigger not implemented -> skipped.
    # 1064 fiat_g_50_fi: vs-higher-attack bonus not implemented -> skipped.
    # 1065 jger_battalion_2: deploy add-partisan not implemented -> skipped.
    # 1066 i_stridsgruppen: vs-higher-attack bonus not implemented -> skipped.
    # 1067 mountain_offensive: random add mountains not implemented -> skipped.
    # 1068 jet_prototype: deck-top removal cost reduction not implemented -> skipped.
    # 1069 focused_attack: per-type buff not implemented -> skipped.
    # 1070 alpenfestung: set HQ defense + deck-top removal not implemented -> skipped.
}

SKIPPED_BATCH_107 = [
    {"card_id": "cobelligerents", "name_zh": "战时盟国", "batch": 107, "index": 1, "reason": "shuffle_enemy_unit_into_deck_not_implemented"},
    {"card_id": "sissiosasto_5_d", "name_zh": "第 5 师独立游击支队", "batch": 107, "index": 3, "reason": "enemy_join_deploy_destroy_trigger_not_implemented"},
    {"card_id": "fiat_g_50_fi", "name_zh": "菲亚特 G.50 FI", "batch": 107, "index": 4, "reason": "vs_higher_attack_bonus_not_implemented"},
    {"card_id": "jger_battalion_2", "name_zh": "第 2 猎兵营", "batch": 107, "index": 5, "reason": "deploy_add_partisan_not_implemented"},
    {"card_id": "i_stridsgruppen", "name_zh": "第 1 战斗群", "batch": 107, "index": 6, "reason": "vs_higher_attack_bonus_not_implemented"},
    {"card_id": "mountain_offensive", "name_zh": "山地攻势", "batch": 107, "index": 7, "reason": "random_add_mountains_not_implemented"},
    {"card_id": "jet_prototype", "name_zh": "喷气机原型机", "batch": 107, "index": 8, "reason": "deck_top_removal_cost_reduction_not_implemented"},
    {"card_id": "focused_attack", "name_zh": "集中攻击", "batch": 107, "index": 9, "reason": "per_type_buff_not_implemented"},
    {"card_id": "alpenfestung", "name_zh": "阿尔卑斯要塞", "batch": 107, "index": 10, "reason": "set_hq_defense_and_deck_top_removal_not_implemented"},
]
VANILLA_BATCH_107: set[str] = set()

# Batch 108: current raw CARD_INDEX 1071-1080.
BATCH_108 = {
    # 1071 fiat_br_20: deploy add 2 mountain units not implemented -> skipped.
    # 1072 vanguard: grant blitz + damage-trigger not implemented -> skipped.
    # 1073 a6m221_zero: first-enemy-card double cost not implemented -> skipped.
    # 1074 winter_regiment: confiscate-repair trigger not implemented -> skipped.
    # 1075 type_94_tk_early: HQ-damage attack trigger not implemented -> skipped.
    "tsuruga_regiment": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount_from": "source_attack"}, trigger="death"),
    ],
    # 1077 3rd_maizuru_snlf: friendly-mountain-join random not implemented -> skipped.
    # 1078 20th_infantry_regiment: vanilla (empty description).
    # 1079 118th_mixed_regiment: vanilla (empty description).
    # 1080 take_liberty: shuffle hands + draw 4 not implemented -> skipped.
}

SKIPPED_BATCH_108 = [
    {"card_id": "fiat_br_20", "name_zh": "菲亚特 BR.20", "batch": 108, "index": 1, "reason": "deploy_add_two_mountain_units_not_implemented"},
    {"card_id": "vanguard", "name_zh": "先峰", "batch": 108, "index": 2, "reason": "grant_blitz_and_damage_trigger_not_implemented"},
    {"card_id": "a6m221_zero", "name_zh": "A6M2 零战二一型", "batch": 108, "index": 3, "reason": "first_enemy_card_double_cost_not_implemented"},
    {"card_id": "winter_regiment", "name_zh": "冬联队", "batch": 108, "index": 4, "reason": "confiscate_repair_trigger_not_implemented"},
    {"card_id": "type_94_tk_early", "name_zh": "九四式轻装甲车早期型", "batch": 108, "index": 5, "reason": "hq_damage_attack_trigger_not_implemented"},
    {"card_id": "3rd_maizuru_snlf", "name_zh": "舞镇第三特别陆战队", "batch": 108, "index": 7, "reason": "friendly_mountain_join_random_not_implemented"},
    {"card_id": "take_liberty", "name_zh": "池鱼笼鸟", "batch": 108, "index": 10, "reason": "shuffle_hands_and_draw_four_not_implemented"},
]
VANILLA_BATCH_108: set[str] = {"20th_infantry_regiment", "118th_mixed_regiment"}

# Batch 109: current raw CARD_INDEX 1081-1090.
BATCH_109 = {
    # 1081 out_of_the_mist: damage + confiscate if destroyed not implemented -> skipped.
    # 1082 on_the_ascent: destroy+confiscate lowest-attack not implemented -> skipped.
    # 1083 forced_surrender: suppress + extend-suppress not implemented -> skipped.
    # 1084 distant_front: remove + return next turn not implemented -> skipped.
    "78th_steel_regiment": [
        Effect(op="buff", target="source", params={"attack_from": "enemy_front_count_x2", "defense_from": "enemy_front_count_x2"}, trigger="deploy"),
    ],
    # 1086 hammer_home: add exile copy + buff not implemented -> skipped.
    "t35": [
        Effect(op="damage_hq", target="owner", params={"amount": 1, "self": True}, trigger="turn_end"),
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 1}, trigger="turn_end"),
    ],
    # 1088 t3485_1944: conditional blitz+guard not implemented -> skipped.
    # 1089 67th_baranovichi: light-infantry mountain aura not implemented -> skipped.
    # 1090 334th_mountain_rifles: vanilla (empty description).
}

SKIPPED_BATCH_109 = [
    {"card_id": "out_of_the_mist", "name_zh": "穿云破雾", "batch": 109, "index": 1, "reason": "damage_and_confiscate_if_destroyed_not_implemented"},
    {"card_id": "on_the_ascent", "name_zh": "如日方升", "batch": 109, "index": 2, "reason": "destroy_confiscate_lowest_attack_not_implemented"},
    {"card_id": "forced_surrender", "name_zh": "逼迫投降", "batch": 109, "index": 3, "reason": "suppress_and_extend_suppress_not_implemented"},
    {"card_id": "distant_front", "name_zh": "鞭长莫及", "batch": 109, "index": 4, "reason": "remove_and_return_next_turn_not_implemented"},
    {"card_id": "hammer_home", "name_zh": "捷报传乡", "batch": 109, "index": 6, "reason": "add_exile_copy_and_buff_not_implemented"},
    {"card_id": "t3485_1944", "name_zh": "T-34-85 1944", "batch": 109, "index": 8, "reason": "conditional_blitz_and_guard_not_implemented"},
    {"card_id": "67th_baranovichi", "name_zh": "巴拉诺维奇第 67 团", "batch": 109, "index": 9, "reason": "light_infantry_mountain_aura_not_implemented"},
]
VANILLA_BATCH_109: set[str] = {"334th_mountain_rifles"}

# Batch 110: current raw CARD_INDEX 1091-1100.
BATCH_110 = {
    # 1091 252nd_rifles: HQ-damage attack/veteran trigger not implemented -> skipped.
    "146th_infantry_regiment": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 2}, trigger="deploy", condition={"own_units_count_ge_3": True}),
    ],
    # 1093 infantry_regiment_61: friendly-confiscated-deploy trigger not implemented -> skipped.
    # 1094 t26_fi: vs-higher-attack bonus not implemented -> skipped.
    "infantry_regiment_13": [
        Effect(op="buff", target="source", params={"attack_from": "enemy_unit_count", "defense_from": "enemy_unit_count"}, trigger="deploy"),
    ],
    # 1096 infantry_regiment_11: vanilla (empty description).
    # 1097 pak_36_fi: attack random damage not implemented -> skipped.
    "detached_battalion_4": [
        Effect(op="destroy", target="specified", trigger="deploy", condition={"target_cost_le": 2, "target_is_enemy": True}),
    ],
    # 1099 the_white_death: suppress all enemy + add partisan not implemented -> skipped.
    # 1100 strike_from_the_woods: suppress + add partisan not implemented -> skipped.
}

SKIPPED_BATCH_110 = [
    {"card_id": "252nd_rifles", "name_zh": "步兵第 252 团", "batch": 110, "index": 1, "reason": "hq_damage_attack_veteran_trigger_not_implemented"},
    {"card_id": "infantry_regiment_61", "name_zh": "第 61 步兵团", "batch": 110, "index": 3, "reason": "friendly_confiscated_deploy_trigger_not_implemented"},
    {"card_id": "t26_fi", "name_zh": "T-26 FI", "batch": 110, "index": 4, "reason": "vs_higher_attack_bonus_not_implemented"},
    {"card_id": "pak_36_fi", "name_zh": "Pak 36 反坦克炮 FI", "batch": 110, "index": 7, "reason": "attack_random_damage_not_implemented"},
    {"card_id": "the_white_death", "name_zh": "白色死神", "batch": 110, "index": 9, "reason": "suppress_all_enemy_and_add_partisan_not_implemented"},
    {"card_id": "strike_from_the_woods", "name_zh": "林间袭击", "batch": 110, "index": 10, "reason": "suppress_and_add_partisan_not_implemented"},
]
VANILLA_BATCH_110: set[str] = {"infantry_regiment_11"}

# Batch 111: current raw CARD_INDEX 1101-1110.
BATCH_111 = {
    # 1101 scrap_metal: discard unit + confiscated K not implemented -> skipped.
    # 1102 motti_tactic: destroy + add copy not implemented -> skipped.
    # 1103 through_the_ice: same-name damage not implemented -> skipped.
    "lotta_svrd": [
        Effect(op="buff", target="own_unit", params={"attack": 0, "defense": 1}, trigger="order"),
        Effect(op="add_operation_cost", target="own_unit", params={"amount": -1}, trigger="order"),
    ],
    # 1105 sisu: countermeasure not implemented -> skipped.
    # 1106 frozen_assets: add partisan adjacent not implemented -> skipped.
    # 1107 cold_trap: countermeasure not implemented -> skipped.
    "breaking_point": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_is_suppressed_or_inhibited": True}),
    ],
    "1er_hussards": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="turn_end", condition={"no_enemy_unit": True}),
    ],
    # 1110 honor_and_loyalty: shuffle unit + draw 2 not implemented -> skipped.
}

SKIPPED_BATCH_111 = [
    {"card_id": "scrap_metal", "name_zh": "金属废料", "batch": 111, "index": 1, "reason": "discard_unit_and_confiscated_k_not_implemented"},
    {"card_id": "motti_tactic", "name_zh": "柴堆战术", "batch": 111, "index": 2, "reason": "destroy_and_add_copy_not_implemented"},
    {"card_id": "through_the_ice", "name_zh": "步履薄冰", "batch": 111, "index": 3, "reason": "same_name_damage_not_implemented"},
    {"card_id": "sisu", "name_zh": "西苏精神", "batch": 111, "index": 5, "reason": "countermeasure_not_implemented"},
    {"card_id": "frozen_assets", "name_zh": "强制冻结", "batch": 111, "index": 6, "reason": "add_partisan_adjacent_not_implemented"},
    {"card_id": "cold_trap", "name_zh": "极寒陷阱", "batch": 111, "index": 7, "reason": "countermeasure_not_implemented"},
    {"card_id": "honor_and_loyalty", "name_zh": "荣誉与忠诚", "batch": 111, "index": 10, "reason": "shuffle_unit_and_draw_two_not_implemented"},
]
VANILLA_BATCH_111: set[str] = set()

# Batch 112: current raw CARD_INDEX 1111-1120.
BATCH_112 = {
    # 1111 panther_d: attack HQ splash not implemented -> skipped.
    # 1112 h39_swg: inhibit-attacked trigger not implemented -> skipped.
    # 1113 64_panzergrenadier: turn-start front veteran not implemented -> skipped.
    # 1114 432_infantry_regiment: vanilla (empty description).
    "20_panzergrenadier": [
        Effect(op="add_to_hand", target="owner", params={"id": "pz_35t_tank", "name": "35(t) 坦克", "type": "tank"}, trigger="deploy"),
        Effect(op="add_to_hand", target="owner", params={"id": "combined_operations", "name": "协同作战", "type": "order"}, trigger="deploy"),
    ],
    # 1116 13_gebirgsjger: friendly-mountain-join buff not implemented -> skipped.
    # 1117 139_gebirgsjger: friendly-mountain-join HQ damage not implemented -> skipped.
    "pummel": [
        Effect(op="suppress", target="specified", trigger="order"),
        Effect(op="destroy", target="specified", trigger="order", condition={"target_cost_le": 3}),
    ],
    # 1119 122nd_korsun: per-own-unit cost reduction not implemented -> skipped.
    # 1120 line_of_engagement: add light infantry to field not implemented -> skipped.
}

SKIPPED_BATCH_112 = [
    {"card_id": "panther_d", "name_zh": "豹式坦克 D 型", "batch": 112, "index": 1, "reason": "attack_hq_splash_not_implemented"},
    {"card_id": "h39_swg", "name_zh": "H39 sWG", "batch": 112, "index": 2, "reason": "inhibit_attacked_trigger_not_implemented"},
    {"card_id": "64_panzergrenadier", "name_zh": "第 64 装甲掷弹兵团", "batch": 112, "index": 3, "reason": "turn_start_front_veteran_not_implemented"},
    {"card_id": "13_gebirgsjger", "name_zh": "第 13 山地猎兵团", "batch": 112, "index": 6, "reason": "friendly_mountain_join_buff_not_implemented"},
    {"card_id": "139_gebirgsjger", "name_zh": "第 139 山地猎兵团", "batch": 112, "index": 7, "reason": "friendly_mountain_join_hq_damage_not_implemented"},
    {"card_id": "122nd_korsun", "name_zh": "科尔孙第 122 团", "batch": 112, "index": 9, "reason": "per_own_unit_cost_reduction_not_implemented"},
    {"card_id": "line_of_engagement", "name_zh": "交战线", "batch": 112, "index": 10, "reason": "add_light_infantry_to_field_not_implemented"},
]
VANILLA_BATCH_112: set[str] = {"432_infantry_regiment"}

# Batch 113: current raw CARD_INDEX 1121-1130.
BATCH_113 = {
    # 1121 snowstorm: temporary all-op-4 not implemented -> skipped.
    # 1122 push: HQ damage tracking not implemented -> skipped.
    # 1123 special_reinforcements: last-destroyed copy not implemented -> skipped.
    # 1124 depths_of_winter: remove all + add light infantry not implemented -> skipped.
    "m10a1": [
        Effect(op="inhibit", target="specified", trigger="deploy", condition={"target_is_enemy": True}),
    ],
    # 1126 les_terribles: friendly-op>=3-deploy draw not implemented -> skipped.
    "devils_brigade": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="deploy", condition={"target_is_enemy": True}),
        Effect(op="destroy", target="specified", trigger="deploy", condition={"target_is_mountain": True, "target_is_enemy": True}),
    ],
    # 1128 142nd_infantry_regiment: destroy-own-kill HQ heal not implemented -> skipped.
    # 1129 7th_scottish_borderers: per-intel-overflow HQ damage not implemented -> skipped.
    "10th_para_battalion": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="deploy", condition={"own_order_used_this_turn": True}),
        Effect(op="grant", target="source", params={"ability": "blitz"}, trigger="deploy", condition={"own_order_used_this_turn": True}),
    ],
}

SKIPPED_BATCH_113 = [
    {"card_id": "snowstorm", "name_zh": "暴风雪", "batch": 113, "index": 1, "reason": "temporary_all_op_four_not_implemented"},
    {"card_id": "push", "name_zh": "推进！", "batch": 113, "index": 2, "reason": "hq_damage_tracking_not_implemented"},
    {"card_id": "special_reinforcements", "name_zh": "特殊增援", "batch": 113, "index": 3, "reason": "last_destroyed_copy_not_implemented"},
    {"card_id": "depths_of_winter", "name_zh": "严冬", "batch": 113, "index": 4, "reason": "remove_all_and_add_light_infantry_not_implemented"},
    {"card_id": "les_terribles", "name_zh": "骇人步兵团", "batch": 113, "index": 6, "reason": "friendly_op_ge_3_deploy_draw_not_implemented"},
    {"card_id": "142nd_infantry_regiment", "name_zh": "第 142 步兵团", "batch": 113, "index": 8, "reason": "destroy_own_kill_hq_heal_not_implemented"},
    {"card_id": "7th_scottish_borderers", "name_zh": "苏格兰边民团第 7 营", "batch": 113, "index": 9, "reason": "per_intel_overflow_hq_damage_not_implemented"},
]
VANILLA_BATCH_113: set[str] = set()

# Batch 114: current raw CARD_INDEX 1131-1140.
BATCH_114 = {
    # 1131 15th_recce: deploy target-damage trigger not implemented -> skipped.
    # 1132 friendly_fire: countermeasure not implemented -> skipped.
    # 1133 depot_raid: return enemy + confiscated copy not implemented -> skipped.
    # 1134 infantry_regiment_2: friendly-confiscated-kill trigger not implemented -> skipped.
    # 1135 compromise: choice not implemented -> skipped.
    # 1136 5e_chasseurs: deploy move-to-front not implemented -> skipped.
    # 1137 51e_rgiment: deploy choice not implemented -> skipped.
    "tip_of_the_spear": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_cost_le": 3}),
    ],
    # 1139 shifting_attack: return-to-hand + cost-zero not implemented -> skipped.
    "recuperation": [
        Effect(op="buff", target="specified", params={"attack": 2, "defense": 0}, trigger="order", condition={"target_is_pinned": False}),
        Effect(op="buff", target="specified", params={"attack": 4, "defense": 0}, trigger="order", condition={"target_is_pinned": True}),
        Effect(op="unpin", target="specified", trigger="order", condition={"target_is_pinned": True}),
    ],
}

SKIPPED_BATCH_114 = [
    {"card_id": "15th_recce", "name_zh": "第 15 侦察团", "batch": 114, "index": 1, "reason": "deploy_target_damage_trigger_not_implemented"},
    {"card_id": "friendly_fire", "name_zh": "误伤", "batch": 114, "index": 2, "reason": "countermeasure_not_implemented"},
    {"card_id": "depot_raid", "name_zh": "劫营", "batch": 114, "index": 3, "reason": "return_enemy_and_confiscated_copy_not_implemented"},
    {"card_id": "infantry_regiment_2", "name_zh": "第 2 步兵团", "batch": 114, "index": 4, "reason": "friendly_confiscated_kill_trigger_not_implemented"},
    {"card_id": "compromise", "name_zh": "妥协", "batch": 114, "index": 5, "reason": "choice_not_implemented"},
    {"card_id": "5e_chasseurs", "name_zh": "第 5 猎兵营", "batch": 114, "index": 6, "reason": "deploy_move_to_front_not_implemented"},
    {"card_id": "51e_rgiment", "name_zh": "第 51 团", "batch": 114, "index": 7, "reason": "deploy_choice_not_implemented"},
    {"card_id": "shifting_attack", "name_zh": "转变攻击", "batch": 114, "index": 9, "reason": "return_to_hand_and_cost_zero_not_implemented"},
]
VANILLA_BATCH_114: set[str] = set()

# Batch 115: current raw CARD_INDEX 1141-1150.
BATCH_115 = {
    # 1141 hit_the_drop_point: countermeasure not implemented -> skipped.
    # 1142 foiled_plans: countermeasure not implemented -> skipped.
    # 1143 a_bridge_too_far: countermeasure not implemented -> skipped.
    # 1144 blitz_doctrine: develop + add card not implemented -> skipped.
    # 1145 sturmbrigade_rhodos: in-hand counter trigger not implemented -> skipped.
    # 1146 kurmark_aufklrung: deploy select counter + activate not implemented -> skipped.
    # 1147 dornier_do_18g: other-deploy move-to-front trigger not implemented -> skipped.
    # 1148 96_infantry_regiment: other-deploy destroy trigger not implemented -> skipped.
    # 1149 738_jger_regiment: deploy target-destroyed draw trigger not implemented -> skipped.
    # 1150 342_fsiliers: move-to-front buff trigger not implemented -> skipped.
}

SKIPPED_BATCH_115 = [
    {"card_id": "hit_the_drop_point", "name_zh": "袭击落点", "batch": 115, "index": 1, "reason": "countermeasure_not_implemented"},
    {"card_id": "foiled_plans", "name_zh": "轻虑浅谋", "batch": 115, "index": 2, "reason": "countermeasure_not_implemented"},
    {"card_id": "a_bridge_too_far", "name_zh": "遥远的桥", "batch": 115, "index": 3, "reason": "countermeasure_not_implemented"},
    {"card_id": "blitz_doctrine", "name_zh": "闪击战法", "batch": 115, "index": 4, "reason": "develop_and_add_card_not_implemented"},
    {"card_id": "sturmbrigade_rhodos", "name_zh": "罗得突击旅", "batch": 115, "index": 5, "reason": "in_hand_counter_trigger_not_implemented"},
    {"card_id": "kurmark_aufklrung", "name_zh": "库尔马克侦察营", "batch": 115, "index": 6, "reason": "deploy_select_counter_and_activate_not_implemented"},
    {"card_id": "dornier_do_18g", "name_zh": "Do 18 G", "batch": 115, "index": 7, "reason": "other_deploy_move_to_front_trigger_not_implemented"},
    {"card_id": "96_infantry_regiment", "name_zh": "第 96 步兵团", "batch": 115, "index": 8, "reason": "other_deploy_destroy_trigger_not_implemented"},
    {"card_id": "738_jger_regiment", "name_zh": "第 738 猎兵团", "batch": 115, "index": 9, "reason": "deploy_target_destroyed_draw_trigger_not_implemented"},
    {"card_id": "342_fsiliers", "name_zh": "第 342 燧发枪兵营", "batch": 115, "index": 10, "reason": "move_to_front_buff_trigger_not_implemented"},
]
VANILLA_BATCH_115: set[str] = set()

# Batch 116: current raw CARD_INDEX 1151-1160.
BATCH_116 = {
    # 1151 171_infantry_regiment: unique-friendly attack passive not implemented -> skipped.
    # 1152 15_aufklrung: deploy develop counter not implemented -> skipped.
    # 1153 the_dagger_strikes: suppress + unique-highest destroy not implemented -> skipped.
    # 1154 convoy_attack: random 0-2 damage not implemented -> skipped.
    # 1155 13th_engineers_battalion: friendly-op>=3-deploy slot trigger not implemented -> skipped.
    # 1156 104th_infantry_regiment: vanilla (empty description).
    # 1157 victory_march: all-op-zero + HQ heal sum not implemented -> skipped.
    # 1158 vicious_salvo: damage + adjacent inhibit not implemented -> skipped.
    # 1159 supply_priorities: choice not implemented -> skipped.
    # 1160 production_order: choice not implemented -> skipped.
}

SKIPPED_BATCH_116 = [
    {"card_id": "171_infantry_regiment", "name_zh": "第 171 步兵团", "batch": 116, "index": 1, "reason": "unique_friendly_attack_passive_not_implemented"},
    {"card_id": "15_aufklrung", "name_zh": "第 15 侦察营", "batch": 116, "index": 2, "reason": "deploy_develop_counter_not_implemented"},
    {"card_id": "the_dagger_strikes", "name_zh": "单刀直入", "batch": 116, "index": 3, "reason": "suppress_and_unique_highest_destroy_not_implemented"},
    {"card_id": "convoy_attack", "name_zh": "护航攻击", "batch": 116, "index": 4, "reason": "random_zero_to_two_damage_not_implemented"},
    {"card_id": "13th_engineers_battalion", "name_zh": "第 13 工兵营", "batch": 116, "index": 5, "reason": "friendly_op_ge_3_deploy_slot_trigger_not_implemented"},
    {"card_id": "victory_march", "name_zh": "胜利进军", "batch": 116, "index": 7, "reason": "all_op_zero_and_hq_heal_sum_not_implemented"},
    {"card_id": "vicious_salvo", "name_zh": "激烈齐射", "batch": 116, "index": 8, "reason": "damage_and_adjacent_inhibit_not_implemented"},
    {"card_id": "supply_priorities", "name_zh": "补给优先", "batch": 116, "index": 9, "reason": "choice_not_implemented"},
    {"card_id": "production_order", "name_zh": "生产令", "batch": 116, "index": 10, "reason": "choice_not_implemented"},
]
VANILLA_BATCH_116: set[str] = {"104th_infantry_regiment"}

# Batch 117: current raw CARD_INDEX 1161-1170.
BATCH_117 = {
    # 1161 grim_day: enemy-target/attack cost global not implemented -> skipped.
    "duress": [
        Effect(op="inhibit", target="specified", trigger="order"),
    ],
    # 1163 claim_the_skies: random highest-attack-air buff + fight not implemented -> skipped.
    # 1164 wave_after_wave: second-order damage not implemented -> skipped.
    # 1165 sea_embargo: buff + develop air not implemented -> skipped.
    # 1166 lure: countermeasure not implemented -> skipped.
    # 1167 infiltrate: per-commando random damage not implemented -> skipped.
    # 1168 hms_talbot: countermeasure not implemented -> skipped.
    # 1169 first_responders: countermeasure not implemented -> skipped.
    # 1170 baker_street_irregulars: develop not implemented -> skipped.
}

SKIPPED_BATCH_117 = [
    {"card_id": "grim_day", "name_zh": "朝不保夕", "batch": 117, "index": 1, "reason": "enemy_target_attack_cost_global_not_implemented"},
    {"card_id": "claim_the_skies", "name_zh": "夺取制空", "batch": 117, "index": 3, "reason": "random_highest_attack_air_buff_and_fight_not_implemented"},
    {"card_id": "wave_after_wave", "name_zh": "高潮迭起", "batch": 117, "index": 4, "reason": "second_order_damage_not_implemented"},
    {"card_id": "sea_embargo", "name_zh": "海运禁令", "batch": 117, "index": 5, "reason": "buff_and_develop_air_not_implemented"},
    {"card_id": "lure", "name_zh": "诱敌", "batch": 117, "index": 6, "reason": "countermeasure_not_implemented"},
    {"card_id": "infiltrate", "name_zh": "渗透", "batch": 117, "index": 7, "reason": "per_commando_random_damage_not_implemented"},
    {"card_id": "hms_talbot", "name_zh": "HMS 塔尔伯特", "batch": 117, "index": 8, "reason": "countermeasure_not_implemented"},
    {"card_id": "first_responders", "name_zh": "第一响应", "batch": 117, "index": 9, "reason": "countermeasure_not_implemented"},
    {"card_id": "baker_street_irregulars", "name_zh": "贝克街分队", "batch": 117, "index": 10, "reason": "develop_not_implemented"},
]
VANILLA_BATCH_117: set[str] = set()

# Batch 118: current raw CARD_INDEX 1171-1180.
BATCH_118 = {
    # 1171 commando_raid: damage + add commandos not implemented -> skipped.
    "shark_mk_iii": [
        Effect(op="damage", target="specified", params={"amount_from": "other_friendly_air_count"}, trigger="deploy", condition={"target_is_enemy": True}),
    ],
    "no_9_commando": [
        Effect(op="set_defense", target="specified", params={"amount": 1}, trigger="deploy", condition={"target_is_enemy": True}),
    ],
    # 1174 cameronians: second-order draw trigger not implemented -> skipped.
    # 1175 beaufighter_vi_f: other-British-air-deploy buff not implemented -> skipped.
    # 1176 185th_folgore: first-turn cost passive not implemented -> skipped.
    # 1177 one_roof: draw + lost-slot K not implemented -> skipped.
    # 1178 the_great_expanse: equalize slots + buff not implemented -> skipped.
    # 1179 grand_plans: discard + draw-higher not implemented -> skipped.
}

SKIPPED_BATCH_118 = [
    {"card_id": "commando_raid", "name_zh": "突击队突击", "batch": 118, "index": 1, "reason": "damage_and_add_commandos_not_implemented"},
    {"card_id": "cameronians", "name_zh": "卡梅伦团", "batch": 118, "index": 4, "reason": "second_order_draw_trigger_not_implemented"},
    {"card_id": "beaufighter_vi_f", "name_zh": "英俊战士 Mk VI F", "batch": 118, "index": 5, "reason": "other_british_air_deploy_buff_not_implemented"},
    {"card_id": "185th_folgore", "name_zh": "第 185 雷电伞兵团", "batch": 118, "index": 6, "reason": "first_turn_cost_passive_not_implemented"},
    {"card_id": "one_roof", "name_zh": "虚妄之梦", "batch": 118, "index": 7, "reason": "draw_and_lost_slot_k_not_implemented"},
    {"card_id": "the_great_expanse", "name_zh": "阔土", "batch": 118, "index": 8, "reason": "equalize_slots_and_buff_not_implemented"},
    {"card_id": "grand_plans", "name_zh": "好高骛远", "batch": 118, "index": 9, "reason": "discard_and_draw_higher_not_implemented"},
]
VANILLA_BATCH_118: set[str] = set()

# Batch 119: current raw CARD_INDEX 1181-1190.
BATCH_119 = {
    # 1181 carrier_battle: damage + add enemy card buff not implemented -> skipped.
    # 1182 air_land_sea: develop + lose slot not implemented -> skipped.
    # 1183 tsu_regiment: deploy target + death destroy not implemented -> skipped.
    "shoge_detachment": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="death"),
    ],
    # 1185 kurume_regiment: death end-turn not implemented -> skipped.
    # 1186 hidden_plans: choice not implemented -> skipped.
    "furor": [
        Effect(op="heal", target="specified", params={"amount": 99}, trigger="order", condition={"target_is_wounded": True}),
        Effect(op="add_to_hand", target="owner", params={"id": "fury_card", "name": "激怒", "type": "order"}, trigger="order"),
    ],
    # 1188 firebomb: damage + random overflow not implemented -> skipped.
    # 1189 bomber_mafia: develop + conditional damage not implemented -> skipped.
    "america_at_war": [
        Effect(op="add_extra_slots", target="owner", params={"amount": 1}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order", condition={"own_k_ge_2": True}),
    ],
}

SKIPPED_BATCH_119 = [
    {"card_id": "carrier_battle", "name_zh": "航母战", "batch": 119, "index": 1, "reason": "damage_and_add_enemy_card_buff_not_implemented"},
    {"card_id": "air_land_sea", "name_zh": "海陆空", "batch": 119, "index": 2, "reason": "develop_and_lose_slot_not_implemented"},
    {"card_id": "tsu_regiment", "name_zh": "津联队", "batch": 119, "index": 3, "reason": "deploy_target_and_death_destroy_not_implemented"},
    {"card_id": "kurume_regiment", "name_zh": "久留米联队", "batch": 119, "index": 5, "reason": "death_end_turn_not_implemented"},
    {"card_id": "hidden_plans", "name_zh": "保密计划", "batch": 119, "index": 6, "reason": "choice_not_implemented"},
    {"card_id": "firebomb", "name_zh": "燃烧弹", "batch": 119, "index": 8, "reason": "damage_and_random_overflow_not_implemented"},
    {"card_id": "bomber_mafia", "name_zh": "轰炸机黑手党", "batch": 119, "index": 9, "reason": "develop_and_conditional_damage_not_implemented"},
]
VANILLA_BATCH_119: set[str] = set()

# Batch 120: current raw CARD_INDEX 1191-1200.
BATCH_120 = {
    # 1191 the_deuce: friendly-hidden cost passive not implemented -> skipped.
    # 1192 m20_scout_car: deploy target + death buff not implemented -> skipped.
    # 1193 394th_infantry_regiment: reveal trigger not implemented -> skipped.
    # 1194 133rd_ironman: reveal trigger not implemented -> skipped.
    "121st_infantry_regiment": [
        Effect(op="add_to_hand", target="owner", params={"id": "fury_card", "name": "激怒", "type": "order"}, trigger="death"),
    ],
    # 1196 103rd_cavalry_recon: reveal trigger not implemented -> skipped.
    # 1197 blue_and_gray: friendly-destroyed add-fury trigger not implemented -> skipped.
    # 1198 kangaroo_transport: grant blitz + heavy armor not implemented -> skipped.
    # 1199 entanglement: countermeasure not implemented -> skipped.
    # 1200 desert_dust: suppress + add garrisons not implemented -> skipped.
}

SKIPPED_BATCH_120 = [
    {"card_id": "the_deuce", "name_zh": "杜斯团", "batch": 120, "index": 1, "reason": "friendly_hidden_cost_passive_not_implemented"},
    {"card_id": "m20_scout_car", "name_zh": "M20 侦察车", "batch": 120, "index": 2, "reason": "deploy_target_and_death_buff_not_implemented"},
    {"card_id": "394th_infantry_regiment", "name_zh": "第 394 步兵团", "batch": 120, "index": 3, "reason": "reveal_trigger_not_implemented"},
    {"card_id": "133rd_ironman", "name_zh": "第 133 铁人步兵团", "batch": 120, "index": 4, "reason": "reveal_trigger_not_implemented"},
    {"card_id": "103rd_cavalry_recon", "name_zh": "第 103 骑兵侦察小队", "batch": 120, "index": 6, "reason": "reveal_trigger_not_implemented"},
    {"card_id": "blue_and_gray", "name_zh": "蓝灰师", "batch": 120, "index": 7, "reason": "friendly_destroyed_add_fury_trigger_not_implemented"},
    {"card_id": "kangaroo_transport", "name_zh": "袋鼠运输", "batch": 120, "index": 8, "reason": "grant_blitz_and_heavy_armor_not_implemented"},
    {"card_id": "entanglement", "name_zh": "障碍", "batch": 120, "index": 9, "reason": "countermeasure_not_implemented"},
    {"card_id": "desert_dust", "name_zh": "沙尘满目", "batch": 120, "index": 10, "reason": "suppress_and_add_garrisons_not_implemented"},
]
VANILLA_BATCH_120: set[str] = set()

# Batch 121: current raw CARD_INDEX 1201-1210.
BATCH_121 = {
    # 1201 echelon: all-friendly-buff-when-other-attacked aura not implemented -> skipped.
    # 1202 creeping_barrage: suppress + retreat-on-unpin not implemented -> skipped.
    # 1203 breakout: veteran grant fury+shock not implemented -> skipped.
    # 1204 the_rangers: friendly non-battle damage +1 aura not implemented -> skipped.
    "frontier_force": [
        Effect(op="add_to_hand", target="owner", params={"id": "garrison_card", "name": "卫戍", "type": "infantry"}, trigger="deploy"),
    ],
    # 1206 cheshire_regiment: turn-start-not-attacked HQ damage not implemented -> skipped.
    # 1207 70th_brigade: turn-start-not-attacked draw+heal not implemented -> skipped.
    # 1208 humber_mk_iv: vanilla (empty description).
    # 1209 grumman_goose: reveal trigger not implemented -> skipped.
    # 1210 e13a_jake: friendly-lost-slot buff trigger not implemented -> skipped.
}

SKIPPED_BATCH_121 = [
    {"card_id": "echelon", "name_zh": "梯队", "batch": 121, "index": 1, "reason": "all_friendly_buff_when_other_attacked_aura_not_implemented"},
    {"card_id": "creeping_barrage", "name_zh": "徐进弹幕", "batch": 121, "index": 2, "reason": "suppress_and_retreat_on_unpin_not_implemented"},
    {"card_id": "breakout", "name_zh": "突围", "batch": 121, "index": 3, "reason": "veteran_grant_fury_and_shock_not_implemented"},
    {"card_id": "the_rangers", "name_zh": "游骑兵营", "batch": 121, "index": 4, "reason": "friendly_non_battle_damage_plus_one_aura_not_implemented"},
    {"card_id": "cheshire_regiment", "name_zh": "柴郡团", "batch": 121, "index": 6, "reason": "turn_start_not_attacked_hq_damage_not_implemented"},
    {"card_id": "70th_brigade", "name_zh": "第 70 步兵旅", "batch": 121, "index": 7, "reason": "turn_start_not_attacked_draw_and_heal_not_implemented"},
    {"card_id": "grumman_goose", "name_zh": "G-21 鹅式", "batch": 121, "index": 9, "reason": "reveal_trigger_not_implemented"},
    {"card_id": "e13a_jake", "name_zh": "E13A 零式水侦", "batch": 121, "index": 10, "reason": "friendly_lost_slot_buff_trigger_not_implemented"},
]
VANILLA_BATCH_121: set[str] = {"humber_mk_iv"}

# Batch 122: current raw CARD_INDEX 1211-1220.
BATCH_122 = {
    # 1211 5th_regiment: friendly-lost-slot passive not implemented -> skipped.
    # 1212 51st_recon: enemy-hq-defense-gain attack trigger not implemented -> skipped.
    # 1213 40th_cavalry_regiment: deploy lose slot + death hand cost not implemented -> skipped.
    # 1214 174th_independent: attack-HQ-after trigger not implemented -> skipped.
    # 1215 stretch_the_line: add legion + intel not implemented -> skipped.
    # 1216 punish: random discard not implemented -> skipped.
    # 1217 lublin_rxiii: intel aura + deploy reveal not implemented -> skipped.
    "turmoil": [
        Effect(op="damage", target="specified", params={"amount_from": "wounded_4_else_2"}, trigger="order"),
    ],
    # 1219 strategic_focus: choice not implemented -> skipped.
    "respite": [
        Effect(op="buff", target="own_unit", params={"attack": 1, "defense": 3}, trigger="order"),
        Effect(op="heal_hq", target="opponent", params={"amount": 5, "self": False}, trigger="order"),
    ],
}

SKIPPED_BATCH_122 = [
    {"card_id": "5th_regiment", "name_zh": "步兵第五联队", "batch": 122, "index": 1, "reason": "friendly_lost_slot_passive_not_implemented"},
    {"card_id": "51st_recon", "name_zh": "搜索第五十一联队", "batch": 122, "index": 2, "reason": "enemy_hq_defense_gain_attack_trigger_not_implemented"},
    {"card_id": "40th_cavalry_regiment", "name_zh": "骑兵第四十联队", "batch": 122, "index": 3, "reason": "deploy_lose_slot_and_death_hand_cost_not_implemented"},
    {"card_id": "174th_independent", "name_zh": "独立步兵第百七十四大队", "batch": 122, "index": 4, "reason": "attack_hq_after_trigger_not_implemented"},
    {"card_id": "stretch_the_line", "name_zh": "延长战线", "batch": 122, "index": 5, "reason": "add_legion_and_intel_not_implemented"},
    {"card_id": "punish", "name_zh": "严惩", "batch": 122, "index": 6, "reason": "random_discard_not_implemented"},
    {"card_id": "lublin_rxiii", "name_zh": "卢布林 R-XIII", "batch": 122, "index": 7, "reason": "intel_aura_and_deploy_reveal_not_implemented"},
    {"card_id": "strategic_focus", "name_zh": "战略重心", "batch": 122, "index": 9, "reason": "choice_not_implemented"},
]
VANILLA_BATCH_122: set[str] = set()

# Batch 123: current raw CARD_INDEX 1221-1230.
BATCH_123 = {
    # 1221 field_recon: per-hidden buff infantry/tank not implemented -> skipped.
    # 1222 covert_operation: deck-top hidden + copy not implemented -> skipped.
    # 1223 katalina: enemy-counter-trigger buff not implemented -> skipped.
    # 1224 97th_rifles: death shuffle-deck + draw not implemented -> skipped.
    # 1225 36th_cavalry: deploy buff + death copy not implemented -> skipped.
    # 1226 392nd_rifles: other-deploy trigger not implemented -> skipped.
    # 1227 38th_guard_rifles: reveal trigger not implemented -> skipped.
    # 1228 92nd_naval_brigade: reveal trigger not implemented -> skipped.
    # 1229 186th_recon_company: reveal trigger not implemented -> skipped.
    # 1230 115th_separate_btn: reveal trigger not implemented -> skipped.
}

SKIPPED_BATCH_123 = [
    {"card_id": "field_recon", "name_zh": "野外侦察", "batch": 123, "index": 1, "reason": "per_hidden_buff_infantry_tank_not_implemented"},
    {"card_id": "covert_operation", "name_zh": "秘密行动", "batch": 123, "index": 2, "reason": "deck_top_hidden_and_copy_not_implemented"},
    {"card_id": "katalina", "name_zh": "卡特琳娜", "batch": 123, "index": 3, "reason": "enemy_counter_trigger_buff_not_implemented"},
    {"card_id": "97th_rifles", "name_zh": "步兵第 97 团", "batch": 123, "index": 4, "reason": "death_shuffle_deck_and_draw_not_implemented"},
    {"card_id": "36th_cavalry", "name_zh": "骑兵第 36 师", "batch": 123, "index": 5, "reason": "deploy_buff_and_death_copy_not_implemented"},
    {"card_id": "392nd_rifles", "name_zh": "步兵第 392 团", "batch": 123, "index": 6, "reason": "other_deploy_trigger_not_implemented"},
    {"card_id": "38th_guard_rifles", "name_zh": "近卫步兵第 38 团", "batch": 123, "index": 7, "reason": "reveal_trigger_not_implemented"},
    {"card_id": "92nd_naval_brigade", "name_zh": "海军步兵第 92 旅", "batch": 123, "index": 8, "reason": "reveal_trigger_not_implemented"},
    {"card_id": "186th_recon_company", "name_zh": "侦察第 186 连", "batch": 123, "index": 9, "reason": "reveal_trigger_not_implemented"},
    {"card_id": "115th_separate_btn", "name_zh": "独立第 115 营", "batch": 123, "index": 10, "reason": "reveal_trigger_not_implemented"},
]
VANILLA_BATCH_123: set[str] = set()

# Batch 124: current raw CARD_INDEX 1231-1240.
BATCH_124 = {
    # 1231 101st_bezhitsa: turn-start trigger not implemented -> skipped.
    # 1232 su100: wounded attack passive not implemented -> skipped.
    # 1233 yank: hq-persistent develop ability not implemented -> skipped.
    # 1234 mayhem: swap unit not implemented -> skipped.
    "black_prince": [
        Effect(op="retreat", target="front_units", trigger="deploy"),
    ],
    # 1236 order_of_the_day: add guerrillas + grant ability not implemented -> skipped.
    # 1237 infantry_regiment_56: deploy add guerrilla + grant not implemented -> skipped.
    # 1238 sturmi: enemy-target-cost passive not implemented -> skipped.
    # 1239 free_french_navy: draw-op-3-unit + HQ heal not implemented -> skipped.
    # 1240 152e_rgiment: deploy requires slots>=6 not implemented -> skipped.
}

SKIPPED_BATCH_124 = [
    {"card_id": "101st_bezhitsa", "name_zh": "别日察第 101 团", "batch": 124, "index": 1, "reason": "turn_start_trigger_not_implemented"},
    {"card_id": "su100", "name_zh": "SU-100", "batch": 124, "index": 2, "reason": "wounded_attack_passive_not_implemented"},
    {"card_id": "yank", "name_zh": "洋基周刊", "batch": 124, "index": 3, "reason": "hq_persistent_develop_ability_not_implemented"},
    {"card_id": "mayhem", "name_zh": "骚乱", "batch": 124, "index": 4, "reason": "swap_unit_not_implemented"},
    {"card_id": "order_of_the_day", "name_zh": "动员令", "batch": 124, "index": 6, "reason": "add_guerrillas_and_grant_ability_not_implemented"},
    {"card_id": "infantry_regiment_56", "name_zh": "第 56 步兵团", "batch": 124, "index": 7, "reason": "deploy_add_guerrilla_and_grant_not_implemented"},
    {"card_id": "sturmi", "name_zh": "三号突击炮 FI", "batch": 124, "index": 8, "reason": "enemy_target_cost_passive_not_implemented"},
    {"card_id": "free_french_navy", "name_zh": "自由法国海军", "batch": 124, "index": 9, "reason": "draw_op_three_unit_and_hq_heal_not_implemented"},
    {"card_id": "152e_rgiment", "name_zh": "第 152 团", "batch": 124, "index": 10, "reason": "deploy_requires_slots_ge_6_not_implemented"},
]
VANILLA_BATCH_124: set[str] = set()

# Batch 125: current raw CARD_INDEX 1241-1250.
BATCH_125 = {
    # 1241 8e_marocains: other-deploy HQ-heal trigger not implemented -> skipped.
    # 1242 run_the_battlefield: random trigger not implemented -> skipped.
    "buzz_bomb": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order", condition={"target_is_hq": True}),
    ],
    # 1244 crossfire: repeat-on-destroy not implemented -> skipped.
    # 1245 type_4_chito: friendly-shock attack aura not implemented -> skipped.
    # 1246 fukuoka_regiment: death enemy +1 slot not implemented -> skipped.
    # 1247 58th_infantry_regiment: shock attack passive not implemented -> skipped.
    # 1248 77th_regiment: destroy-then-add not implemented -> skipped.
    "zamo_uprising": [
        Effect(op="retreat", target="specified", trigger="order"),
    ],
    # 1250 1st_grenadier_regiment: destroy-damaging-others not implemented -> skipped.
}

SKIPPED_BATCH_125 = [
    {"card_id": "8e_marocains", "name_zh": "摩洛哥第 8 散兵团", "batch": 125, "index": 1, "reason": "other_deploy_hq_heal_trigger_not_implemented"},
    {"card_id": "run_the_battlefield", "name_zh": "掌控战场", "batch": 125, "index": 2, "reason": "random_trigger_not_implemented"},
    {"card_id": "crossfire", "name_zh": "交叉火力", "batch": 125, "index": 4, "reason": "repeat_on_destroy_not_implemented"},
    {"card_id": "type_4_chito", "name_zh": "四式中战车", "batch": 125, "index": 5, "reason": "friendly_shock_attack_aura_not_implemented"},
    {"card_id": "fukuoka_regiment", "name_zh": "福冈联队", "batch": 125, "index": 6, "reason": "death_enemy_plus_one_slot_not_implemented"},
    {"card_id": "58th_infantry_regiment", "name_zh": "步兵第五十八联队", "batch": 125, "index": 7, "reason": "shock_attack_passive_not_implemented"},
    {"card_id": "77th_regiment", "name_zh": "步兵第七十七联队", "batch": 125, "index": 8, "reason": "destroy_then_add_not_implemented"},
    {"card_id": "1st_grenadier_regiment", "name_zh": "第 1 掷弹兵团", "batch": 125, "index": 10, "reason": "destroy_damaging_others_not_implemented"},
]
VANILLA_BATCH_125: set[str] = set()

# Batch 126: current raw CARD_INDEX 1251-1260.
BATCH_126 = {
    # 1256 front_formation「使友方总部获得：友方回合开始时，受到 1 点伤害，召集 1 个“T-34 1942”。回合结束时，将其消灭。」
    "front_formation": [
        Effect(op="grant_hq_effects", target="own_hq", params={"effects": [
            {"op": "damage_hq", "target": "own_hq", "params": {"amount": 1, "self": True}, "trigger": "turn_start"},
            {"op": "add_token", "target": "owner", "params": {"card": {"id": "t34_1942_b-1", "name": "T-34 1942", "type": "tank", "cost": 5, "attack": 5, "defense": 5}, "add_to_board": True, "line": "friendly_support", "slot_auto": True, "record_key": "front_formation_t34"}, "trigger": "turn_start"},
            {"op": "destroy_recorded", "target": "owner", "params": {"record_key": "front_formation_t34"}, "trigger": "turn_end"},
        ]}, trigger="deploy"),
    ],
}

SKIPPED_BATCH_126 = [
    {"card_id": "m4_firefly_pl", "name_zh": "M4 萤火虫 PL", "batch": 126, "index": 1, "reason": "friendly_attacked_buff_trigger_not_implemented"},
    {"card_id": "vystrel_course", "name_zh": "高级步兵战术进修", "batch": 126, "index": 2, "reason": "target_and_delayed_buff_not_implemented"},
    {"card_id": "turning_point", "name_zh": "转折点", "batch": 126, "index": 3, "reason": "t34_op_zero_and_overflow_not_implemented"},
    {"card_id": "iron_victory", "name_zh": "百炼成钢", "batch": 126, "index": 4, "reason": "discard_and_add_t34_not_implemented"},
    {"card_id": "hull_down", "name_zh": "车体隐蔽", "batch": 126, "index": 5, "reason": "select_hand_tank_and_random_fight_not_implemented"},
    {"card_id": "front_formation", "name_zh": "方面军", "batch": 126, "index": 6, "reason": "hq_persistent_ability_not_implemented"},
    {"card_id": "shock_tactics", "name_zh": "突击战术", "batch": 126, "index": 7, "reason": "choice_not_implemented"},
    {"card_id": "269th_rifles", "name_zh": "步兵第 269 团", "batch": 126, "index": 8, "reason": "friendly_tank_atk_ge_4_deploy_veteran_trigger_not_implemented"},
    {"card_id": "57th_rifles", "name_zh": "步兵第 57 旅", "batch": 126, "index": 9, "reason": "friendly_t34_deploy_random_fight_trigger_not_implemented"},
    {"card_id": "4th_guards_rifles", "name_zh": "近卫步兵第 4 团", "batch": 126, "index": 10, "reason": "in_hand_cost_passive_not_implemented"},
]
VANILLA_BATCH_126: set[str] = set()

# Batch 127: current raw CARD_INDEX 1261-1270.
BATCH_127 = {
    # 1261 190th_guard_rifles: cannot-attack + veteran trigger not implemented -> skipped.
    # 1262 204th_guards: battle-kill gain shock trigger not implemented -> skipped.
    "pontoon_bridge": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 2}, trigger="order"),
        Effect(op="set_operation_cost", target="specified", params={"amount": 0}, trigger="order", condition={"target_attack_ge_4": True}),
    ],
    # 1264 forward_observers: all-enemy-damage + conditional draw not implemented -> skipped.
    # 1265 bocage_warfare: support-unit move-front buff not implemented -> skipped.
    # 1266 case_blue: per-friendly-atk>=4 damage not implemented -> skipped.
    # 1267 aunt_frieda: buff infantry + add card not implemented -> skipped.
    # 1268 glide_bombing: set-attack-zero-until-turn not implemented -> skipped.
    # 1269 panzer_ivh: deploy fight not implemented -> skipped.
    # 1270 panzer_iiij_late: hq-damage veteran trigger not implemented -> skipped.
}

SKIPPED_BATCH_127 = [
    {"card_id": "190th_guard_rifles", "name_zh": "近卫步兵第 190 团", "batch": 127, "index": 1, "reason": "cannot_attack_and_veteran_trigger_not_implemented"},
    {"card_id": "204th_guards", "name_zh": "近卫步兵第 204 团", "batch": 127, "index": 2, "reason": "battle_kill_gain_shock_trigger_not_implemented"},
    {"card_id": "forward_observers", "name_zh": "前进观察员", "batch": 127, "index": 4, "reason": "all_enemy_damage_and_conditional_draw_not_implemented"},
    {"card_id": "bocage_warfare", "name_zh": "篱墙之战", "batch": 127, "index": 5, "reason": "support_unit_move_front_buff_not_implemented"},
    {"card_id": "case_blue", "name_zh": "蓝色方案", "batch": 127, "index": 6, "reason": "per_friendly_atk_ge_4_damage_not_implemented"},
    {"card_id": "aunt_frieda", "name_zh": "弗里达阿姨手册", "batch": 127, "index": 7, "reason": "buff_infantry_and_add_card_not_implemented"},
    {"card_id": "glide_bombing", "name_zh": "滑翔轰炸", "batch": 127, "index": 8, "reason": "set_attack_zero_until_turn_not_implemented"},
    {"card_id": "panzer_ivh", "name_zh": "四号坦克 H 型", "batch": 127, "index": 9, "reason": "deploy_fight_not_implemented"},
    {"card_id": "panzer_iiij_late", "name_zh": "三号坦克 J 型 晚期型", "batch": 127, "index": 10, "reason": "hq_damage_veteran_trigger_not_implemented"},
]
VANILLA_BATCH_127: set[str] = set()

# Batch 128: current raw CARD_INDEX 1271-1280.
BATCH_128 = {
    # 1271 maus: deploy destroy-cost<=3 + per-kill damage not implemented -> skipped.
    # 1272 304_panzergrenadier: deploy enemy-hq-damaged buff not implemented -> skipped.
    # 1273 113_schtzen: deploy fight not implemented -> skipped.
    # 1274 panzer_i_dak: move-front shock trigger not implemented -> skipped.
    # 1275 feldherrnhalle_rifles: one-per-turn deploy K trigger not implemented -> skipped.
    "62_infantry_regiment": [
        Effect(op="add_operation_cost", target="specified", params={"amount": -1}, trigger="deploy"),
    ],
    # 1277 110_panzergrenadier: friendly-ground-damage aura not implemented -> skipped.
    # 1278 spring_offensive: draw + per-unit K not implemented -> skipped.
    # 1279 trento_division: deploy conditional destroy not implemented -> skipped.
    "49th_infantry_regiment": [
        Effect(op="heal_hq", target="owner", params={"amount": 4, "self": True}, trigger="deploy", condition={"other_own_attack_ge_4": True}),
    ],
}

SKIPPED_BATCH_128 = [
    {"card_id": "maus", "name_zh": "鼠式坦克", "batch": 128, "index": 1, "reason": "deploy_destroy_cost_le_3_and_per_kill_damage_not_implemented"},
    {"card_id": "304_panzergrenadier", "name_zh": "第 304 装甲掷弹兵团", "batch": 128, "index": 2, "reason": "deploy_enemy_hq_damaged_buff_not_implemented"},
    {"card_id": "113_schtzen", "name_zh": "第 113 步枪兵团", "batch": 128, "index": 3, "reason": "deploy_fight_not_implemented"},
    {"card_id": "panzer_i_dak", "name_zh": "一号坦克 DAK", "batch": 128, "index": 4, "reason": "move_front_shock_trigger_not_implemented"},
    {"card_id": "feldherrnhalle_rifles", "name_zh": "统帅堂装甲掷弹兵师", "batch": 128, "index": 5, "reason": "one_per_turn_deploy_k_trigger_not_implemented"},
    {"card_id": "110_panzergrenadier", "name_zh": "第 110 装甲掷弹兵团", "batch": 128, "index": 7, "reason": "friendly_ground_damage_aura_not_implemented"},
    {"card_id": "spring_offensive", "name_zh": "春季攻势", "batch": 128, "index": 8, "reason": "draw_and_per_unit_k_not_implemented"},
    {"card_id": "trento_division", "name_zh": "特伦托师", "batch": 128, "index": 9, "reason": "deploy_conditional_destroy_not_implemented"},
]
VANILLA_BATCH_128: set[str] = set()

# Batch 129: current raw CARD_INDEX 1281-1290.
BATCH_129 = {
    # 1281 duty_bound: per-used buff not implemented -> skipped.
    "command_failure": [
        Effect(op="destroy", target="specified", trigger="order", condition={"target_attack_lt_defense": True}),
    ],
    # 1283 shadow_strike: gain shock + smoke not implemented -> skipped.
    # 1284 seek_and_destroy: hq-attack draw trigger not implemented -> skipped.
    # 1285 exhaust_all_options: suppress + adjacent not implemented -> skipped.
    # 1286 defeat_in_detail: hq-damage buff trigger not implemented -> skipped.
    # 1287 type_92_jyushokosha: hq-damage attack trigger not implemented -> skipped.
    # 1288 hirosaki_brigade: lose-smoke trigger not implemented -> skipped.
    # 1289 cedar_division: slots<=4 veteran passive not implemented -> skipped.
    "388th_independent": [
        Effect(op="draw", target="opponent", params={"amount": 1}, trigger="death"),
    ],
}

SKIPPED_BATCH_129 = [
    {"card_id": "duty_bound", "name_zh": "责无旁贷", "batch": 129, "index": 1, "reason": "per_used_buff_not_implemented"},
    {"card_id": "shadow_strike", "name_zh": "暗影袭击", "batch": 129, "index": 3, "reason": "gain_shock_and_smoke_not_implemented"},
    {"card_id": "seek_and_destroy", "name_zh": "穷追猛打", "batch": 129, "index": 4, "reason": "hq_attack_draw_trigger_not_implemented"},
    {"card_id": "exhaust_all_options", "name_zh": "竭尽全力", "batch": 129, "index": 5, "reason": "suppress_and_adjacent_not_implemented"},
    {"card_id": "defeat_in_detail", "name_zh": "逐个击破", "batch": 129, "index": 6, "reason": "hq_damage_buff_trigger_not_implemented"},
    {"card_id": "type_92_jyushokosha", "name_zh": "九二式重装甲车", "batch": 129, "index": 7, "reason": "hq_damage_attack_trigger_not_implemented"},
    {"card_id": "hirosaki_brigade", "name_zh": "弘前旅团", "batch": 129, "index": 8, "reason": "lose_smoke_trigger_not_implemented"},
    {"card_id": "cedar_division", "name_zh": "杉兵团", "batch": 129, "index": 9, "reason": "slots_le_4_veteran_passive_not_implemented"},
]
VANILLA_BATCH_129: set[str] = set()

# Batch 130: current raw CARD_INDEX 1291-1300.
BATCH_130 = {
    # 1291 women_at_work: select-hand-US-unit cost reduction not implemented -> skipped.
    "air_corps_ferrying": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 1}, trigger="order", condition={"own_k_ge_5": False}),
        Effect(op="buff", target="own_unit", params={"attack": 1, "defense": 1}, trigger="order", condition={"own_k_ge_5": True}),
    ],
    # 1293 big_red_one: friendly-hand-cost-4 aura not implemented -> skipped.
    # 1294 62nd_armored_infantry: deploy sherman buff/add not implemented -> skipped.
    "306th_regiment": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="deploy", condition={"other_own_attack_ge_4": True}),
    ],
    # 1296 2nd_michigan: friendly-op>=3 move/attack K trigger not implemented -> skipped.
    # 1297 1st_cavalry_troop: other-deploy attack trigger not implemented -> skipped.
    # 1298 m6: hq-damage-reduction aura not implemented -> skipped.
    # 1299 cyclone_division: deploy add + cumulative veteran not implemented -> skipped.
    # 1300 prolonged_siege: draw + discard not implemented -> skipped.
}

SKIPPED_BATCH_130 = [
    {"card_id": "women_at_work", "name_zh": "半边天", "batch": 130, "index": 1, "reason": "select_hand_us_unit_cost_reduction_not_implemented"},
    {"card_id": "big_red_one", "name_zh": "大红一师", "batch": 130, "index": 3, "reason": "friendly_hand_cost_four_aura_not_implemented"},
    {"card_id": "62nd_armored_infantry", "name_zh": "第 62 装甲步兵团", "batch": 130, "index": 4, "reason": "deploy_sherman_buff_or_add_not_implemented"},
    {"card_id": "2nd_michigan", "name_zh": "第 2 密歇根州步兵团", "batch": 130, "index": 6, "reason": "friendly_op_ge_3_move_attack_k_trigger_not_implemented"},
    {"card_id": "1st_cavalry_troop", "name_zh": "第 1 骑兵侦察小队", "batch": 130, "index": 7, "reason": "other_deploy_attack_trigger_not_implemented"},
    {"card_id": "m6", "name_zh": "M6", "batch": 130, "index": 8, "reason": "hq_damage_reduction_aura_not_implemented"},
    {"card_id": "cyclone_division", "name_zh": "龙卷师", "batch": 130, "index": 9, "reason": "deploy_add_and_cumulative_veteran_not_implemented"},
    {"card_id": "prolonged_siege", "name_zh": "长久围困", "batch": 130, "index": 10, "reason": "draw_and_discard_not_implemented"},
]
VANILLA_BATCH_130: set[str] = set()

# Batch 131: current raw CARD_INDEX 1301-1310.
BATCH_131 = {
    # 131-10 13e_dragons: 本回合部署过单位则无法被部署
    "13e_dragons": [
        Effect(op="unknown", target="source", trigger="deploy_restriction", condition={"own_deployed_this_turn": True}),
    ],
    # 1301 molotov_cocktail: damage + random discard + self-discard not implemented -> skipped.
    # 1302 dark_deeds: add guerrilla + draw + discard not implemented -> skipped.
    # 1303 infantry_regiment_36: deploy draw + delayed discard not implemented -> skipped.
    # 1304 finnish_boys: friendly-hand-undiscardable aura not implemented -> skipped.
    # 1305 saar_offensive: damage + first-order add card not implemented -> skipped.
    # 1306 escaut_plan: move-front + first-order ambush not implemented -> skipped.
    # 1307 somua_s35: first-deploy-per-turn buff trigger not implemented -> skipped.
    # 1308 5e_cuirassiers: first-deploy add card trigger not implemented -> skipped.
    # 1309 18e_rgiment: turn-end unique-deploy op-zero not implemented -> skipped.
    # 1310 13e_dragons: deployed-this-turn cannot deploy not implemented -> skipped.
}

SKIPPED_BATCH_131 = [
    {"card_id": "molotov_cocktail", "name_zh": "莫洛托夫鸡尾酒", "batch": 131, "index": 1, "reason": "damage_and_random_discard_and_self_discard_not_implemented"},
    {"card_id": "dark_deeds", "name_zh": "阴谋", "batch": 131, "index": 2, "reason": "add_guerrilla_and_draw_and_discard_not_implemented"},
    {"card_id": "infantry_regiment_36", "name_zh": "第 36 步兵团", "batch": 131, "index": 3, "reason": "deploy_draw_and_delayed_discard_not_implemented"},
    {"card_id": "finnish_boys", "name_zh": "芬兰男孩步兵团", "batch": 131, "index": 4, "reason": "friendly_hand_undiscardable_aura_not_implemented"},
    {"card_id": "saar_offensive", "name_zh": "萨尔攻势", "batch": 131, "index": 5, "reason": "damage_and_first_order_add_card_not_implemented"},
    {"card_id": "escaut_plan", "name_zh": "埃斯科计划", "batch": 131, "index": 6, "reason": "move_front_and_first_order_ambush_not_implemented"},
    {"card_id": "somua_s35", "name_zh": "索玛 S35", "batch": 131, "index": 7, "reason": "first_deploy_per_turn_buff_trigger_not_implemented"},
    {"card_id": "5e_cuirassiers", "name_zh": "第 5 胸甲骑兵团", "batch": 131, "index": 8, "reason": "first_deploy_add_card_trigger_not_implemented"},
    {"card_id": "18e_rgiment", "name_zh": "第 18 团", "batch": 131, "index": 9, "reason": "turn_end_unique_deploy_op_zero_not_implemented"},

]
VANILLA_BATCH_131: set[str] = set()

# Batch 132: current raw CARD_INDEX 1311-1320.
BATCH_132 = {
    "regia_aeronautica": [
        Effect(op="damage", target="enemy_all_units", params={"amount_from": "friendly_air_count"}, trigger="order"),
    ],
    # 1312 24th_uan: turn-end no-kill self-damage trigger not implemented -> skipped.
    # 1313 air_escort: trigger all non-targeted deploys not implemented -> skipped.
    # 1314 4tp: attack-HQ self-destroy trigger not implemented -> skipped.
    # 1315 511th_airborne: shock-after op-cost trigger not implemented -> skipped.
    # 1316 l4_grasshopper: friendly-sherman cost+blitz aura not implemented -> skipped.
    # 1317 calliope: deploy target+adjacent random damage not implemented -> skipped.
    # 1318 slashers: friendly-battle-survive add-garrison trigger not implemented -> skipped.
    # 1319 bloody_eleventh: battle-survive buff trigger not implemented -> skipped.
    # 1320 matilda_mk_iv: shock-after veteran trigger not implemented -> skipped.
}

SKIPPED_BATCH_132 = [
    {"card_id": "24th_uan", "name_zh": "第 24 乌兰骑兵团", "batch": 132, "index": 2, "reason": "turn_end_no_kill_self_damage_trigger_not_implemented"},
    {"card_id": "air_escort", "name_zh": "空中护航", "batch": 132, "index": 3, "reason": "trigger_all_non_targeted_deploys_not_implemented"},
    {"card_id": "4tp", "name_zh": "4TP", "batch": 132, "index": 4, "reason": "attack_hq_self_destroy_trigger_not_implemented"},
    {"card_id": "511th_airborne", "name_zh": "第 511 空降步兵团", "batch": 132, "index": 5, "reason": "shock_after_op_cost_trigger_not_implemented"},
    {"card_id": "l4_grasshopper", "name_zh": "L-4 蚱蜢", "batch": 132, "index": 6, "reason": "friendly_sherman_cost_and_blitz_aura_not_implemented"},
    {"card_id": "calliope", "name_zh": "T34 风琴", "batch": 132, "index": 7, "reason": "deploy_target_and_adjacent_random_damage_not_implemented"},
    {"card_id": "slashers", "name_zh": "砍杀者团", "batch": 132, "index": 8, "reason": "friendly_battle_survive_add_garrison_trigger_not_implemented"},
    {"card_id": "bloody_eleventh", "name_zh": "血腥第十一团", "batch": 132, "index": 9, "reason": "battle_survive_buff_trigger_not_implemented"},
    {"card_id": "matilda_mk_iv", "name_zh": "玛蒂尔达 Mk IV", "batch": 132, "index": 10, "reason": "shock_after_veteran_trigger_not_implemented"},
]
VANILLA_BATCH_132: set[str] = set()

# Batch 133: current raw CARD_INDEX 1331-1340.
BATCH_133 = {
    # 1331 wolves_of_tuscany: front-friendly-air attack aura not implemented -> skipped.
    "macchi_c_200": [
        Effect(op="buff", target="source", params={"attack_from": "other_friendly_air_count", "defense_from": "other_friendly_air_count"}, trigger="deploy"),
    ],
    "125th_la_spezia": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="deploy", condition={"own_air_exists": True}),
    ],
    # 654th_rifles (current raw index 1322): deploy add T-70 token + grant shock.
    "654th_rifles": [
        Effect(op="add_token", target="owner", params={"id": "t70_card", "name": "T-70", "type": "tank", "cost": 2, "attack": 2, "defense": 2, "add_to_board": True, "line": "friendly_support"}, trigger="deploy"),
        Effect(op="grant", target="own_unit", params={"ability": "shock", "only_cards_in": ["t70_card"]}, trigger="deploy"),
    ],
    # 1334 dilemma: swap attack/op-cost not implemented -> skipped.
    # 1335 chain_home: set attack=defense + random fight not implemented -> skipped.
    # 1336 air_cover: add F2A buffalo not implemented -> skipped.
    # 1337 strike_group: draw air + buff not implemented -> skipped.
    # 1338 night_patrol: draw + return to deck-top not implemented -> skipped.
    # 1339 semper_fi: convert deck-top cards not implemented -> skipped.
    # 1340 uss_archerfish: random destroy + repeat not implemented -> skipped.
}

SKIPPED_BATCH_133 = [
    {"card_id": "wolves_of_tuscany", "name_zh": "托斯卡纳之狼步兵师", "batch": 133, "index": 1, "reason": "front_friendly_air_attack_aura_not_implemented"},
    {"card_id": "dilemma", "name_zh": "两难困境", "batch": 133, "index": 4, "reason": "swap_attack_op_cost_not_implemented"},
    {"card_id": "chain_home", "name_zh": "本土链", "batch": 133, "index": 5, "reason": "set_attack_equals_defense_and_random_fight_not_implemented"},
    {"card_id": "air_cover", "name_zh": "空中掩护", "batch": 133, "index": 6, "reason": "add_f2a_buffalo_not_implemented"},
    {"card_id": "strike_group", "name_zh": "航母打击群", "batch": 133, "index": 7, "reason": "draw_air_and_buff_not_implemented"},
    {"card_id": "night_patrol", "name_zh": "黑夜巡视", "batch": 133, "index": 8, "reason": "draw_and_return_to_deck_top_not_implemented"},
    {"card_id": "semper_fi", "name_zh": "永远忠诚", "batch": 133, "index": 9, "reason": "convert_deck_top_cards_not_implemented"},
    {"card_id": "uss_archerfish", "name_zh": "USS 射水鱼号", "batch": 133, "index": 10, "reason": "random_destroy_and_repeat_not_implemented"},
    # Backfilled from old remaining (external reorder moved them into main-file range). Registered=False there.
    {"card_id": "12th_guards_mechanised", "name_zh": "近卫机械化第 12 旅", "batch": 133, "index": 11, "reason": "friendly_tank_deploy_atk_ge_4_veteran_trigger_not_implemented"},
    {"card_id": "t3476d", "name_zh": "T-34-76D", "batch": 133, "index": 12, "reason": "death_draw_t34_and_cost_reduce_not_implemented"},
    {"card_id": "t3485_1945", "name_zh": "T-34-85 1945", "batch": 133, "index": 13, "reason": "cannot_be_suppressed_or_lose_shock_passive_not_implemented"},
    {"card_id": "ki30_ann", "name_zh": "Ki-30 九七轻爆", "batch": 133, "index": 14, "reason": "attack_hq_damage_trigger_not_implemented"},
    {"card_id": "hell_on_wheels", "name_zh": "地狱之轮", "batch": 133, "index": 15, "reason": "copy_friendly_tank_and_cost_reduce_and_conditional_sherman_not_implemented"},
    {"card_id": "danuta", "name_zh": "达努塔装甲列车", "batch": 133, "index": 16, "reason": "turn_start_add_4tp_and_turn_end_destroy_trigger_not_implemented"},
    {"card_id": "iron_division", "name_zh": "钢铁师", "batch": 133, "index": 17, "reason": "turn_start_draw_and_third_self_destroy_trigger_not_implemented"},
    {"card_id": "frontal_defense", "name_zh": "正面防御", "batch": 133, "index": 18, "reason": "grant_turn_end_all_damage_passive_not_implemented"},
    {"card_id": "romanian_bridgehead", "name_zh": "罗马尼亚桥头堡", "batch": 133, "index": 19, "reason": "buff_blitz_and_delayed_destroy_not_implemented"},
]
VANILLA_BATCH_133: set[str] = set()

# Batch 134: current raw CARD_INDEX 1341-1350.
BATCH_134 = {
    "sherwood_foresters": [
        Effect(op="add_to_deck_top", target="specified", trigger="deploy"),
    ],
    # 1342 royal_fusiliers: after-order swap attack/op not implemented -> skipped.
    "queens_own": [
        Effect(op="add_to_deck_top", target="specified", trigger="deploy"),
    ],
    # 1344 mosquito_b_mk_iv: turn-end transform not implemented -> skipped.
    # 1345 lovat_scouts: deck-top-navy aura not implemented -> skipped.
    # 1346 gordon_highlanders: select-order-to-deck-top not implemented -> skipped.
    # 1347 buffs: targeted-buff trigger not implemented -> skipped.
    # 1348 40_royal_marine: deploy fight + death deck-top not implemented -> skipped.
    # 1349 heartland_defense: countermeasure not implemented -> skipped.
    # 1350 ryhm_susi: turn-start trigger not implemented -> skipped.
}

SKIPPED_BATCH_134 = [
    {"card_id": "royal_fusiliers", "name_zh": "皇家燧发枪兵团", "batch": 134, "index": 2, "reason": "after_order_swap_attack_op_not_implemented"},
    {"card_id": "mosquito_b_mk_iv", "name_zh": "蚊式 B Mk IV", "batch": 134, "index": 4, "reason": "turn_end_transform_not_implemented"},
    {"card_id": "lovat_scouts", "name_zh": "洛瓦特侦察兵团", "batch": 134, "index": 5, "reason": "deck_top_navy_aura_not_implemented"},
    {"card_id": "gordon_highlanders", "name_zh": "戈登高地人团", "batch": 134, "index": 6, "reason": "select_order_to_deck_top_not_implemented"},
    {"card_id": "buffs", "name_zh": "米色团", "batch": 134, "index": 7, "reason": "targeted_buff_trigger_not_implemented"},
    {"card_id": "40_royal_marine", "name_zh": "第 40 突击队", "batch": 134, "index": 8, "reason": "deploy_fight_and_death_deck_top_not_implemented"},
    {"card_id": "heartland_defense", "name_zh": "腹地防御", "batch": 134, "index": 9, "reason": "countermeasure_not_implemented"},
    {"card_id": "ryhm_susi", "name_zh": "苏西战斗群", "batch": 134, "index": 10, "reason": "turn_start_trigger_not_implemented"},
]
VANILLA_BATCH_134: set[str] = set()

# Batch 135: current raw CARD_INDEX 1351-1360.
BATCH_135 = {
    # 1351 light_detachment_15: higher-attack-deploy trigger not implemented -> skipped.
    # 1352 defend_the_nation: draw-non-french + shuffle not implemented -> skipped.
    # 1353 me_bf_109_g_fi: attack-HQ draw-enemy trigger not implemented -> skipped.
    "breda_ba_65": [
        Effect(op="damage", target="enemy_all_units", params={"amount": 1}, trigger="deploy"),
    ],
    # 1355 175th_infantry_regiment: deploy select-hand-return not implemented -> skipped.
    # 1356 22nd_marines: navy-card veteran trigger not implemented -> skipped.
    # 1357 4th_alabama: draw-trigger buff not implemented -> skipped.
    # 1358 sykes_regulars: move-front draw trigger not implemented -> skipped.
    # 1359 the_american_guard: deploy convert-deck-top not implemented -> skipped.
    # 1360 la_division_leclerc: friendly-shuffle trigger not implemented -> skipped.
}

SKIPPED_BATCH_135 = [
    {"card_id": "light_detachment_15", "name_zh": "第 15 轻步兵支队", "batch": 135, "index": 1, "reason": "higher_attack_deploy_trigger_not_implemented"},
    {"card_id": "defend_the_nation", "name_zh": "保家卫国", "batch": 135, "index": 2, "reason": "draw_non_french_and_shuffle_not_implemented"},
    {"card_id": "me_bf_109_g_fi", "name_zh": "Bf 109 G FI", "batch": 135, "index": 3, "reason": "attack_hq_draw_enemy_trigger_not_implemented"},
    {"card_id": "175th_infantry_regiment", "name_zh": "第 175 步兵团", "batch": 135, "index": 5, "reason": "deploy_select_hand_return_not_implemented"},
    {"card_id": "22nd_marines", "name_zh": "第 22 陆战团", "batch": 135, "index": 6, "reason": "navy_card_veteran_trigger_not_implemented"},
    {"card_id": "4th_alabama", "name_zh": "第 4 阿拉巴马州步兵团", "batch": 135, "index": 7, "reason": "draw_trigger_buff_not_implemented"},
    {"card_id": "sykes_regulars", "name_zh": "赛克斯正规军", "batch": 135, "index": 8, "reason": "move_front_draw_trigger_not_implemented"},
    {"card_id": "the_american_guard", "name_zh": "美国人卫队", "batch": 135, "index": 9, "reason": "deploy_convert_deck_top_not_implemented"},
    {"card_id": "la_division_leclerc", "name_zh": "勒克莱尔师", "batch": 135, "index": 10, "reason": "friendly_shuffle_trigger_not_implemented"},
]
VANILLA_BATCH_135: set[str] = set()

# Batch 136: current raw CARD_INDEX 1361-1370.
BATCH_136 = {
    # 1361 110e_rgiment_motoris: friendly-shuffle trigger not implemented -> skipped.
    # 1362 220th_rifles: per-wounded attack passive not implemented -> skipped.
    # 1363 336th_guards_naval: deploy select-hand-copy not implemented -> skipped.
    # 1364 ilyushin_il2: deploy select-hand-to-field not implemented -> skipped.
    # 1365 312th_novgorod: friendly-transform trigger not implemented -> skipped.
    # 1366 51st_rifle_brigade: friendly-transform trigger not implemented -> skipped.
    # 1367 676th_regiment: damaged-buff trigger not implemented -> skipped.
    # 1368 6th_motor_rifles: deploy draw + convert not implemented -> skipped.
    # 1369 99th_kholm: deploy delayed-lose-K not implemented -> skipped.
    # 1370 10th_recon: deploy select-hand-shuffle+draw not implemented -> skipped.
}

SKIPPED_BATCH_136 = [
    {"card_id": "110e_rgiment_motoris", "name_zh": "第 110 摩托化步兵团", "batch": 136, "index": 1, "reason": "friendly_shuffle_trigger_not_implemented"},
    {"card_id": "220th_rifles", "name_zh": "步兵第 220 团", "batch": 136, "index": 2, "reason": "per_wounded_attack_passive_not_implemented"},
    {"card_id": "336th_guards_naval", "name_zh": "近卫海军步兵第 336 旅", "batch": 136, "index": 3, "reason": "deploy_select_hand_copy_not_implemented"},
    {"card_id": "ilyushin_il2", "name_zh": "伊尔-2", "batch": 136, "index": 4, "reason": "deploy_select_hand_to_field_not_implemented"},
    {"card_id": "312th_novgorod", "name_zh": "诺夫哥罗德第 312 团", "batch": 136, "index": 5, "reason": "friendly_transform_trigger_not_implemented"},
    {"card_id": "51st_rifle_brigade", "name_zh": "步兵第 51 旅", "batch": 136, "index": 6, "reason": "friendly_transform_trigger_not_implemented"},
    {"card_id": "676th_regiment", "name_zh": "步兵第 676 团", "batch": 136, "index": 7, "reason": "damaged_buff_trigger_not_implemented"},
    {"card_id": "6th_motor_rifles", "name_zh": "摩托化步兵第 6 团", "batch": 136, "index": 8, "reason": "deploy_draw_and_convert_not_implemented"},
    {"card_id": "99th_kholm", "name_zh": "霍尔姆第 99 团", "batch": 136, "index": 9, "reason": "deploy_delayed_lose_k_not_implemented"},
    {"card_id": "10th_recon", "name_zh": "搜索第十联队", "batch": 136, "index": 10, "reason": "deploy_select_hand_shuffle_and_draw_not_implemented"},
]
VANILLA_BATCH_136: set[str] = set()

# Batch 137: current raw CARD_INDEX 1371-1380.
BATCH_137 = {
    # 1371 3rd_kure_snlf: friendly-shuffle op-cost trigger not implemented -> skipped.
    # 1372 3rd_mixed_regiment: one-per-turn shuffle HQ damage trigger not implemented -> skipped.
    # 1373 5th_sasebo_snlf: navy-card trigger + death shuffle not implemented -> skipped.
    # 1374 京都联队「部署：移除 1 个敌方单位，直到本单位离开战场。」（同 sendai_regiment）
    "kyoto_regiment": [
        Effect(op="exile_until_source_leaves", target="specified", trigger="deploy"),
    ],
    # 1375 gifu_regiment: one-per-turn navy-card trigger not implemented -> skipped.
    # 1376 sabae_regiment: one-per-turn shuffle random damage not implemented -> skipped.
    # 1377 yokosuka_e14y: deploy forecast + k0 draw not implemented -> skipped.
    # 1378 the_tide_turns: shuffle-hand + damage not implemented -> skipped.
    # 1379 shifting_doctrine: random hand shuffle + draw not implemented -> skipped.
    # 1380 ijn_akagi: shuffle-hand + draw + cost not implemented -> skipped.
}

SKIPPED_BATCH_137 = [
    {"card_id": "3rd_kure_snlf", "name_zh": "吴镇第三特别陆战队", "batch": 137, "index": 1, "reason": "friendly_shuffle_op_cost_trigger_not_implemented"},
    {"card_id": "3rd_mixed_regiment", "name_zh": "混成第三联队", "batch": 137, "index": 2, "reason": "one_per_turn_shuffle_hq_damage_trigger_not_implemented"},
    {"card_id": "5th_sasebo_snlf", "name_zh": "佐镇第五特别陆战队", "batch": 137, "index": 3, "reason": "navy_card_trigger_and_death_shuffle_not_implemented"},
    {"card_id": "kyoto_regiment", "name_zh": "京都联队", "batch": 137, "index": 4, "reason": "deploy_remove_enemy_unit_not_implemented", "registered": True, "note": "已补注册 exile_until_source_leaves（同 sendai_regiment）"},
    {"card_id": "gifu_regiment", "name_zh": "岐阜联队", "batch": 137, "index": 5, "reason": "one_per_turn_navy_card_trigger_not_implemented"},
    {"card_id": "sabae_regiment", "name_zh": "鲭江联队", "batch": 137, "index": 6, "reason": "one_per_turn_shuffle_random_damage_not_implemented"},
    {"card_id": "yokosuka_e14y", "name_zh": "E14Y 零式小型水侦", "batch": 137, "index": 7, "reason": "deploy_forecast_and_k0_draw_not_implemented"},
    {"card_id": "the_tide_turns", "name_zh": "潮起潮落", "batch": 137, "index": 8, "reason": "shuffle_hand_and_damage_not_implemented"},
    {"card_id": "shifting_doctrine", "name_zh": "转变战法", "batch": 137, "index": 9, "reason": "random_hand_shuffle_and_draw_not_implemented"},
    {"card_id": "ijn_akagi", "name_zh": "IJN 赤城号", "batch": 137, "index": 10, "reason": "shuffle_hand_and_draw_and_cost_not_implemented"},
]
VANILLA_BATCH_137: set[str] = set()

# Batch 138: current raw CARD_INDEX 1381-1390.
BATCH_138 = {
    # 1381 dug_in: damage + shuffle-in-card not implemented -> skipped.
    # 1382 protected_convoy: add production/plan not implemented -> skipped.
    # 1383 hms_sceptre: countermeasure not implemented -> skipped.
    # 1384 hms_formidable: set-attack=defense + random fight not implemented -> skipped.
    # 1385 hms_belfast: return-deck-top + conditional shuffle not implemented -> skipped.
    # 1386 bpf: develop not implemented -> skipped.
    # 1387 uss_missouri: destroy-front + adjacent retreat not implemented -> skipped.
    # 1388 kv85: deploy convert-hand + delayed lose-K not implemented -> skipped.
    # 1389 old_hares: temporary attack buff not implemented -> skipped.
    # 1390 happy_time: select-enemy-hand + convert not implemented -> skipped.
}

SKIPPED_BATCH_138 = [
    {"card_id": "dug_in", "name_zh": "深挖", "batch": 138, "index": 1, "reason": "damage_and_shuffle_in_card_not_implemented"},
    {"card_id": "protected_convoy", "name_zh": "护送航运", "batch": 138, "index": 2, "reason": "add_production_and_plan_not_implemented"},
    {"card_id": "hms_sceptre", "name_zh": "HMS 权杖号", "batch": 138, "index": 3, "reason": "countermeasure_not_implemented"},
    {"card_id": "hms_formidable", "name_zh": "HMS 可畏号", "batch": 138, "index": 4, "reason": "set_attack_equals_defense_and_random_fight_not_implemented"},
    {"card_id": "hms_belfast", "name_zh": "HMS 贝尔法斯特号", "batch": 138, "index": 5, "reason": "return_deck_top_and_conditional_shuffle_not_implemented"},
    {"card_id": "bpf", "name_zh": "英国太平洋舰队", "batch": 138, "index": 6, "reason": "develop_not_implemented"},
    {"card_id": "uss_missouri", "name_zh": "USS 密苏里号", "batch": 138, "index": 7, "reason": "destroy_front_and_adjacent_retreat_not_implemented"},
    {"card_id": "kv85", "name_zh": "KV-85", "batch": 138, "index": 8, "reason": "deploy_convert_hand_and_delayed_lose_k_not_implemented"},
    {"card_id": "old_hares", "name_zh": "老兔子", "batch": 138, "index": 9, "reason": "temporary_attack_buff_not_implemented"},
    {"card_id": "happy_time", "name_zh": "美好时光", "batch": 138, "index": 10, "reason": "select_enemy_hand_and_convert_not_implemented"},
]
VANILLA_BATCH_138: set[str] = set()

# Batch 139: current raw CARD_INDEX 1391-1400.
BATCH_139 = {
    "temp_cyclone_1": [
        Effect(op="retreat", target="all_units", trigger="order"),
    ],
    "temp_deluge_1": [
        Effect(op="inhibit", target="specified", trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    "temp_deluge_2": [
        Effect(op="buff", target="enemy_all_units", params={"attack": -1, "defense": 0}, trigger="order"),
    ],
    # 1395 temp_heatwave_1: temporary buff+op not implemented -> skipped.
    # 1396 temp_heatwave_2: deploy random-damage trigger not implemented -> skipped.
    # 1397 temp_jungle_fever_1: deploy buff+blitz trigger not implemented -> skipped.
    # 1398 temp_jungle_fever_2: add-copy + suppress not implemented -> skipped.
    # 1399 temp_monsoon_rain_1: set-all-2 not implemented -> skipped.
    # 1400 temp_monsoon_rain_2: infantry buff + re-activate not implemented -> skipped.
}

SKIPPED_BATCH_139 = [
    {"card_id": "temp_heatwave_1", "name_zh": "热浪", "batch": 139, "index": 5, "reason": "temporary_buff_and_op_not_implemented"},
    {"card_id": "temp_heatwave_2", "name_zh": "热浪", "batch": 139, "index": 6, "reason": "deploy_random_damage_trigger_not_implemented"},
    {"card_id": "temp_jungle_fever_1", "name_zh": "丛林热", "batch": 139, "index": 7, "reason": "deploy_buff_and_blitz_trigger_not_implemented"},
    {"card_id": "temp_jungle_fever_2", "name_zh": "丛林热", "batch": 139, "index": 8, "reason": "add_copy_and_suppress_not_implemented"},
    {"card_id": "temp_monsoon_rain_1", "name_zh": "季风雨", "batch": 139, "index": 9, "reason": "set_all_to_two_not_implemented"},
    {"card_id": "temp_monsoon_rain_2", "name_zh": "季风雨", "batch": 139, "index": 10, "reason": "infantry_buff_and_reactivate_not_implemented"},
]
VANILLA_BATCH_139: set[str] = set()

# Batch 140: current raw CARD_INDEX 1401-1410.
BATCH_140 = {
    "temp_scorching_sun_1": [
        Effect(op="buff", target="own_unit", params={"attack": 3, "defense": 2}, trigger="order"),
    ],
    # temp_cyclone_2 (current raw index 1392): damage 6 + adjacent splash 2.
    "temp_cyclone_2": [
        Effect(op="damage", target="specified", params={"amount": 6, "adjacent_splash": 2}, trigger="order"),
    ],
    # 1402 temp_scorching_sun_2: air-op-zero + HQ splash trigger not implemented -> skipped.
    # 1403 temp_thunderstorm_1: random hand cost changes not implemented -> skipped.
    # 1404 temp_thunderstorm_2: random enemy damage not implemented -> skipped.
    "temp_torrential_rain_1": [
        Effect(op="suppress", target="enemy_all_units", trigger="order"),
    ],
    # 1406 temp_torrential_rain_2: draw + select-discard not implemented -> skipped.
    # 1407 temp_tropical_storm_1: damage + random repeat not implemented -> skipped.
    # 1408 temp_tropical_storm_2: random retreat + random destroy not implemented -> skipped.
    # 1409 atlantic_command: random navy to deck-top not implemented -> skipped.
    # 1410 capitulation: convert all enemy not implemented -> skipped.
}

SKIPPED_BATCH_140 = [
    {"card_id": "temp_scorching_sun_2", "name_zh": "骄阳", "batch": 140, "index": 2, "reason": "air_op_zero_and_hq_splash_trigger_not_implemented"},
    {"card_id": "temp_thunderstorm_1", "name_zh": "雷暴", "batch": 140, "index": 3, "reason": "random_hand_cost_changes_not_implemented"},
    {"card_id": "temp_thunderstorm_2", "name_zh": "雷暴", "batch": 140, "index": 4, "reason": "random_enemy_damage_not_implemented"},
    {"card_id": "temp_torrential_rain_2", "name_zh": "骤雨", "batch": 140, "index": 6, "reason": "draw_and_select_discard_not_implemented"},
    {"card_id": "temp_tropical_storm_1", "name_zh": "热带风暴", "batch": 140, "index": 7, "reason": "damage_and_random_repeat_not_implemented"},
    {"card_id": "temp_tropical_storm_2", "name_zh": "热带风暴", "batch": 140, "index": 8, "reason": "random_retreat_and_random_destroy_not_implemented"},
    {"card_id": "atlantic_command", "name_zh": "大西洋航空指挥部", "batch": 140, "index": 9, "reason": "random_navy_to_deck_top_not_implemented"},
    {"card_id": "capitulation", "name_zh": "一触即溃", "batch": 140, "index": 10, "reason": "convert_all_enemy_not_implemented"},
]
VANILLA_BATCH_140: set[str] = set()

# Batch 141: current raw CARD_INDEX 1411-1420.
BATCH_141 = {
    # 1411 extended_barrage: damage + delayed lose-K not implemented -> skipped.
    # 1412 honorifics: convert-to-last-destroyed not implemented -> skipped.
    # 1413 orders_from_above: target-friendly/enemy conditional not implemented -> skipped.
    # 1414 rush: friendly damage + random enemy damage not implemented -> skipped.
    # 1415 victory_banners: convert-all-owner not implemented -> skipped.
    # 1416 jagdpanzer_iv: friendly-kill random-enemy-hand convert trigger not implemented -> skipped.
    # 1417 fw_190_f9: enemy-turn-end no-deploy HQ damage trigger not implemented -> skipped.
    # 1418 fw_189: one-per-turn navy-card add-production trigger not implemented -> skipped.
    # 1419 bergmann_battalion: one-per-turn transform draw trigger not implemented -> skipped.
    "957_volksgrenadier": [
        Effect(op="add_to_hand", target="owner", params={"id": "production_card", "name": "生产", "type": "order"}, trigger="deploy"),
    ],
}

SKIPPED_BATCH_141 = [
    {"card_id": "extended_barrage", "name_zh": "持续弹幕", "batch": 141, "index": 1, "reason": "damage_and_delayed_lose_k_not_implemented"},
    {"card_id": "honorifics", "name_zh": "荣誉称号", "batch": 141, "index": 2, "reason": "convert_to_last_destroyed_not_implemented"},
    {"card_id": "orders_from_above", "name_zh": "上级指令", "batch": 141, "index": 3, "reason": "target_friendly_enemy_conditional_not_implemented"},
    {"card_id": "rush", "name_zh": "强袭", "batch": 141, "index": 4, "reason": "friendly_damage_and_random_enemy_damage_not_implemented"},
    {"card_id": "victory_banners", "name_zh": "胜利旗帜", "batch": 141, "index": 5, "reason": "convert_all_owner_not_implemented"},
    {"card_id": "jagdpanzer_iv", "name_zh": "四号坦克歼击车", "batch": 141, "index": 6, "reason": "friendly_kill_random_enemy_hand_convert_trigger_not_implemented"},
    {"card_id": "fw_190_f9", "name_zh": "Fw 190 F-9", "batch": 141, "index": 7, "reason": "enemy_turn_end_no_deploy_hq_damage_trigger_not_implemented"},
    {"card_id": "fw_189", "name_zh": "Fw 189 鸮鹰", "batch": 141, "index": 8, "reason": "one_per_turn_navy_card_add_production_trigger_not_implemented"},
    {"card_id": "bergmann_battalion", "name_zh": "山地人营", "batch": 141, "index": 9, "reason": "one_per_turn_transform_draw_trigger_not_implemented"},
]
VANILLA_BATCH_141: set[str] = set()

# Batch 142: current raw CARD_INDEX 1421-1430.
BATCH_142 = {
    # 1421 4_fallschirmjger: deploy select-hand-op-zero not implemented -> skipped.
    # 1422 2_marine_division: one-per-turn navy-card HQ damage trigger not implemented -> skipped.
    # 1423 108_panzergrenadier: deploy convert+retreat not implemented -> skipped.
    # 1424 betasom: develop navy + deck-top-navy not implemented -> skipped.
    # 1425 15th_wolves_regiment: deploy convert not implemented -> skipped.
    # 1426 1st_san_marco: deploy deck-top-navy buff not implemented (navy detection missing) -> skipped.
    # 1427 km_tirpitz: hq damage + no-deploy not implemented -> skipped.
    # 1428 km_prinz_eugen: countermeasure not implemented -> skipped.
    # 1429 orp_general_haller: convert+adjacent not implemented -> skipped.
    # 1430 123s: deploy transform trigger not implemented -> skipped.
}

SKIPPED_BATCH_142 = [
    {"card_id": "4_fallschirmjger", "name_zh": "第 4 空降猎兵团", "batch": 142, "index": 1, "reason": "deploy_select_hand_op_zero_not_implemented"},
    {"card_id": "2_marine_division", "name_zh": "第 2 海军步兵师", "batch": 142, "index": 2, "reason": "one_per_turn_navy_card_hq_damage_trigger_not_implemented"},
    {"card_id": "108_panzergrenadier", "name_zh": "第 108 装甲掷弹兵团", "batch": 142, "index": 3, "reason": "deploy_convert_and_retreat_not_implemented"},
    {"card_id": "betasom", "name_zh": "波尔多潜艇指挥部", "batch": 142, "index": 4, "reason": "develop_navy_and_deck_top_navy_not_implemented"},
    {"card_id": "15th_wolves_regiment", "name_zh": "第 15 狼步兵团", "batch": 142, "index": 5, "reason": "deploy_convert_not_implemented"},
    {"card_id": "1st_san_marco", "name_zh": "圣马可第 1 团", "batch": 142, "index": 6, "reason": "deploy_deck_top_navy_buff_not_implemented"},
    {"card_id": "km_tirpitz", "name_zh": "KM 提尔皮茨号", "batch": 142, "index": 7, "reason": "hq_damage_and_no_deploy_not_implemented"},
    {"card_id": "km_prinz_eugen", "name_zh": "KM 欧根亲王号", "batch": 142, "index": 8, "reason": "countermeasure_not_implemented"},
    {"card_id": "orp_general_haller", "name_zh": "ORP 哈勒将军号", "batch": 142, "index": 9, "reason": "convert_and_adjacent_not_implemented"},
    {"card_id": "123s", "name_zh": "第 123 步兵团", "batch": 142, "index": 10, "reason": "deploy_transform_trigger_not_implemented"},
]
VANILLA_BATCH_142: set[str] = set()

# Batch 143: current raw CARD_INDEX 1431-1440.
BATCH_143 = {
    # 1431 surveil: select-hand-convert-to-unit not implemented -> skipped.
    # 1432 3rd_carpathian: deploy convert-friendly not implemented -> skipped.
    # 1433 pb2y_coronado: draw-add-F2A + fighter aura not implemented -> skipped.
    # 1434 uss_fitch: all-friendly buff conditional deck-top-navy not implemented -> skipped.
    # 1435 uss_yorktown: add-4-F2A not implemented -> skipped.
    # 1436 nakajima_b5n2: friendly-intel-card trigger not implemented -> skipped.
    # 1437 rm_roma: enemy damage + deck-top-navy not implemented -> skipped.
    # 1438 engage_at_range: enemy damage + convert-on-return not implemented -> skipped.
    # 1439 sd_kfz_10_pak_38: attack-increase trigger not implemented -> skipped.
    # 1440 thunder_division: one-per-turn intel-card trigger not implemented -> skipped.
}

SKIPPED_BATCH_143 = [
    {"card_id": "surveil", "name_zh": "监视", "batch": 143, "index": 1, "reason": "select_hand_convert_to_unit_not_implemented"},
    {"card_id": "3rd_carpathian", "name_zh": "喀尔巴阡第 3 步兵营", "batch": 143, "index": 2, "reason": "deploy_convert_friendly_not_implemented"},
    {"card_id": "pb2y_coronado", "name_zh": "PB2Y 科罗纳多", "batch": 143, "index": 3, "reason": "draw_add_f2a_and_fighter_aura_not_implemented"},
    {"card_id": "uss_fitch", "name_zh": "USS 菲奇号", "batch": 143, "index": 4, "reason": "all_friendly_buff_conditional_deck_top_navy_not_implemented"},
    {"card_id": "uss_yorktown", "name_zh": "USS 约克城号", "batch": 143, "index": 5, "reason": "add_four_f2a_not_implemented"},
    {"card_id": "nakajima_b5n2", "name_zh": "B5N2 九七舰攻", "batch": 143, "index": 6, "reason": "friendly_intel_card_trigger_not_implemented"},
    {"card_id": "rm_roma", "name_zh": "RM 罗马号", "batch": 143, "index": 7, "reason": "enemy_damage_and_deck_top_navy_not_implemented"},
    {"card_id": "engage_at_range", "name_zh": "远距离交战", "batch": 143, "index": 8, "reason": "enemy_damage_and_convert_on_return_not_implemented"},
    {"card_id": "sd_kfz_10_pak_38", "name_zh": "Sd Kfz 10 PaK 38", "batch": 143, "index": 9, "reason": "attack_increase_trigger_not_implemented"},
    {"card_id": "thunder_division", "name_zh": "雷兵团", "batch": 143, "index": 10, "reason": "one_per_turn_intel_card_trigger_not_implemented"},
]
VANILLA_BATCH_143: set[str] = set()

# Batch 144: current raw CARD_INDEX 1441-1450.
BATCH_144 = {
    # 144-3 tigercat: 友方回合结束时，召集 1 个"SBD 3 无畏"（场满不召集）
    "tigercat": [
        Effect(op="add_token", target="owner", params={"count": 1, "card": {"id": "sbd_3_dauntless", "name": "SBD 3 无畏", "type": "bomber", "rarity": None, "token": True, "cost": 3, "attack": 3, "defense": 2, "abilities": ["重甲 1"]}, "add_to_board": True, "line": FRIENDLY_SUPPORT, "slot_auto": True}, trigger="turn_end"),
    ],
    # 1441 ijn_mikura: suppress + turn-end draw not implemented -> skipped.
    # 1442 screening_force: cost reduction + add SBD not implemented -> skipped.
    # 1443 tigercat: turn-end add SBD not implemented -> skipped.
    # 1444 seahawk: damage-reduction aura not implemented -> skipped.
    # 1445 whirlwind: enemy-target/attack HQ damage trigger not implemented -> skipped.
    # 1446 tiger_moth: deploy buff + set-attack-equals-defense not implemented -> skipped.
    # 1447 swift_response: countermeasure not implemented -> skipped.
    # 1448 red_bull: turn-start attack-double trigger not implemented -> skipped.
    # 1449 1st_florida: death random buff not implemented -> skipped.
    # 1450 magnificent_seventh: attack trigger not implemented -> skipped.
}

SKIPPED_BATCH_144 = [
    {"card_id": "ijn_mikura", "name_zh": "IJN 御藏号", "batch": 144, "index": 1, "reason": "suppress_and_turn_end_draw_not_implemented"},
    {"card_id": "screening_force", "name_zh": "掩护部队", "batch": 144, "index": 2, "reason": "cost_reduction_and_add_sbd_not_implemented"},

    {"card_id": "seahawk", "name_zh": "SC 海鹰", "batch": 144, "index": 4, "reason": "damage_reduction_aura_not_implemented"},
    {"card_id": "whirlwind", "name_zh": "旋风", "batch": 144, "index": 5, "reason": "enemy_target_attack_hq_damage_trigger_not_implemented"},
    {"card_id": "tiger_moth", "name_zh": "虎蛾", "batch": 144, "index": 6, "reason": "deploy_buff_and_set_attack_equals_defense_not_implemented"},
    {"card_id": "swift_response", "name_zh": "快速响应", "batch": 144, "index": 7, "reason": "countermeasure_not_implemented"},
    {"card_id": "red_bull", "name_zh": "红牛师", "batch": 144, "index": 8, "reason": "turn_start_attack_double_trigger_not_implemented"},
    {"card_id": "1st_florida", "name_zh": "第 1 佛罗里达州步兵团", "batch": 144, "index": 9, "reason": "death_random_buff_not_implemented"},
    {"card_id": "magnificent_seventh", "name_zh": "第 7 陆战团", "batch": 144, "index": 10, "reason": "attack_trigger_not_implemented"},
]
VANILLA_BATCH_144: set[str] = set()

# Batch 145: current raw CARD_INDEX 1451-1460.
BATCH_145 = {
    # 145-5 uss_the_sullivans: 1 个单位 +1+1，卡组顶的单位 +1+1，抽 1 张牌
    "uss_the_sullivans": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 1}, trigger="order"),
        Effect(op="buff", target="own_deck_top_unit", params={"attack": 1, "defense": 1, "buff_deck_card": True}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    # 1451 p38h_lightning: death trigger buff deck-top not implemented -> skipped.
    # 1452 spars: choice not implemented -> skipped.
    # 1453 rationing: choice not implemented -> skipped.
    "the_big_three": [
        Effect(op="buff", target="own_unit", params={"attack_from": "own_distinct_nation_count", "defense_from": "own_distinct_nation_count"}, trigger="order"),
    ],
    # 1455 uss_the_sullivans: buff unit+deck-top + draw not implemented -> skipped.
    # 1456 victory_garden: grant-death-trigger-all-america not implemented -> skipped.
    # 1457 41st_infantry_regiment: deploy develop not implemented -> skipped.
    # 1458 f6f5_hellcat: attack trigger buff self+deck-top not implemented -> skipped.
    # 1459 m3_lee: move-front buff all-deck not implemented -> skipped.
    # 1460 the_professionals: death buff all-deck not implemented -> skipped.
}

SKIPPED_BATCH_145 = [
    {"card_id": "p38h_lightning", "name_zh": "P-38H 闪电", "batch": 145, "index": 1, "reason": "death_trigger_buff_deck_top_not_implemented"},
    {"card_id": "spars", "name_zh": "妇女预备队", "batch": 145, "index": 2, "reason": "choice_not_implemented"},
    {"card_id": "rationing", "name_zh": "配给制", "batch": 145, "index": 3, "reason": "choice_not_implemented"},

    {"card_id": "victory_garden", "name_zh": "胜利花园", "batch": 145, "index": 6, "reason": "grant_death_trigger_all_america_not_implemented"},
    {"card_id": "41st_infantry_regiment", "name_zh": "第 41 步兵团", "batch": 145, "index": 7, "reason": "deploy_develop_not_implemented"},
    {"card_id": "f6f5_hellcat", "name_zh": "F6F-5 地狱猫", "batch": 145, "index": 8, "reason": "attack_trigger_buff_self_and_deck_top_not_implemented"},
    {"card_id": "m3_lee", "name_zh": "M3 李", "batch": 145, "index": 9, "reason": "move_front_buff_all_deck_not_implemented"},
    {"card_id": "the_professionals", "name_zh": "专家步兵团", "batch": 145, "index": 10, "reason": "death_buff_all_deck_not_implemented"},
]
VANILLA_BATCH_145: set[str] = set()

# Batch 146: current raw CARD_INDEX 1461-1470.
BATCH_146 = {
    # 146-4 sally 出动: 指向 1 个单位，按类型分派
    "sally": [
        Effect(op="suppress", target="specified", trigger="order", condition={"target_type_in": ["tank"]}),
        Effect(op="inhibit", target="specified", trigger="order", condition={"target_type_in": ["infantry"]}),
        Effect(op="destroy", target="specified", trigger="order", condition={"target_type_in": ["artillery"]}),
        Effect(op="retreat", target="specified", trigger="order", condition={"target_type_in": ["fighter", "bomber"]}),
    ],
    # 1461 thunderbolt: deploy draw-2 + select-return not implemented -> skipped.
    "pound": [
        Effect(op="damage", target="specified", params={"amount_from": "friendly_air_attack_sum"}, trigger="order", condition={"target_is_ground": True}),
    ],
    "fokker_d_xxi": [
        Effect(op="inhibit", target="specified", trigger="deploy", condition={"target_is_enemy": True}),
    ],
    # 1464 sally: pointer type-dispatch not implemented -> skipped.
    # 1465 out_with_the_old: trigger-death + convert not implemented -> skipped.
    # 1466 ilyushin_il10: death add-last-destroyed not implemented -> skipped.
    # 1467 little_cobra: deploy random-destroy-friendly not implemented -> skipped.
    # 1468 salamander: attack-after remove until next turn not implemented -> skipped.
    # 1469 henschel_hs_129: vs-land+HQ attack passive + deploy fight not implemented -> skipped.
    # 1470 harass: return-hand + random convert not implemented -> skipped.
}

SKIPPED_BATCH_146 = [
    {"card_id": "thunderbolt", "name_zh": "霹雳师", "batch": 146, "index": 1, "reason": "deploy_draw_2_and_select_return_not_implemented"},

    {"card_id": "out_with_the_old", "name_zh": "推陈出新", "batch": 146, "index": 5, "reason": "trigger_death_and_convert_not_implemented"},
    {"card_id": "ilyushin_il10", "name_zh": "伊尔-10", "batch": 146, "index": 6, "reason": "death_add_last_destroyed_not_implemented"},
    {"card_id": "little_cobra", "name_zh": "P-39 小蛇", "batch": 146, "index": 7, "reason": "deploy_random_destroy_friendly_not_implemented"},
    {"card_id": "salamander", "name_zh": "He 162 蝾螈", "batch": 146, "index": 8, "reason": "attack_after_remove_until_next_turn_not_implemented"},
    {"card_id": "henschel_hs_129", "name_zh": "Hs 129", "batch": 146, "index": 9, "reason": "vs_land_hq_attack_passive_and_deploy_fight_not_implemented"},
    {"card_id": "harass", "name_zh": "侵扰", "batch": 146, "index": 10, "reason": "return_hand_and_random_convert_not_implemented"},
]
VANILLA_BATCH_146: set[str] = set()

# Batch 147: current raw CARD_INDEX 1471-1480.
BATCH_147 = {
    # 1471 air_strips: add-breda-hand + rm-roma-deck-top not implemented -> skipped.
    # 1472 pilot_escape: develop + cost reduction not implemented -> skipped.
    # 1473 flight_to_oblivion: remove-deck-top-air + random damage not implemented -> skipped.
    # 1474 n1k1_kyofu: deploy shuffle-IJN-into-deck not implemented -> skipped.
    # 1475 kyushu_j7w3: undamaged passive +2+fury not implemented -> skipped.
    # 1476 valentine_mk_ii: deploy conditional-blitz last-turn not implemented -> skipped.
    # 1477 the_pompadours: in-hand trigger not implemented -> skipped.
    # 1478 hampshire_regiment: deploy develop not implemented -> skipped.
    # 1479 the_polar_bears: deploy conditional-buff last-turn not implemented -> skipped.
    # 1480 baltimore_mk_iii: deploy conditional-damage last-turn not implemented -> skipped.
}

SKIPPED_BATCH_147 = [
    {"card_id": "air_strips", "name_zh": "跑道", "batch": 147, "index": 1, "reason": "add_breda_hand_and_rm_roma_deck_top_not_implemented"},
    {"card_id": "pilot_escape", "name_zh": "异乡之翼", "batch": 147, "index": 2, "reason": "develop_and_cost_reduction_not_implemented"},
    {"card_id": "flight_to_oblivion", "name_zh": "终焉之行", "batch": 147, "index": 3, "reason": "remove_deck_top_air_and_random_damage_not_implemented"},
    {"card_id": "n1k1_kyofu", "name_zh": "N1K1 强风一一型", "batch": 147, "index": 4, "reason": "deploy_shuffle_ijn_into_deck_not_implemented"},
    {"card_id": "kyushu_j7w3", "name_zh": "J7W3 震电局地战", "batch": 147, "index": 5, "reason": "undamaged_passive_plus_two_fury_not_implemented"},
    {"card_id": "valentine_mk_ii", "name_zh": "瓦伦丁 Mk II", "batch": 147, "index": 6, "reason": "deploy_conditional_blitz_last_turn_not_implemented"},
    {"card_id": "the_pompadours", "name_zh": "蓬帕杜团", "batch": 147, "index": 7, "reason": "in_hand_trigger_not_implemented"},
    {"card_id": "hampshire_regiment", "name_zh": "汉普郡团", "batch": 147, "index": 8, "reason": "deploy_develop_not_implemented"},
    {"card_id": "the_polar_bears", "name_zh": "北极熊师", "batch": 147, "index": 9, "reason": "deploy_conditional_buff_last_turn_not_implemented"},
    {"card_id": "baltimore_mk_iii", "name_zh": "巴尔的摩 Mk III", "batch": 147, "index": 10, "reason": "deploy_conditional_damage_last_turn_not_implemented"},
]
VANILLA_BATCH_147: set[str] = set()

# Batch 148: current raw CARD_INDEX 1481-1490.
BATCH_148 = {
    # 1481 national_service: deck-wide Britain buff/cost not implemented -> skipped.
    # 1482 layforce: non-British cost passive + targeted trigger not implemented -> skipped.
    # 1483 raf_mustang: non-British cost passive + targeted trigger not implemented -> skipped.
    "middlesex_regiment": [
        Effect(op="add_to_hand", target="owner", params={"id": "garrison_card", "name": "卫戍", "type": "unit"}, trigger="deploy"),
    ],
    # 1485 london_irish_rifles: friendly-coop-card HQ damage trigger not implemented -> skipped.
    # 1486 dornier_do_17z: one-per-turn non-destroy-return trigger not implemented -> skipped.
    # 1487 second_front: remove-German-army + delayed return not implemented -> skipped.
    # 1488 front_and_homeland: turn-4 draw + deck cost reduction not implemented -> skipped.
    # 1489 panzer_ivj: attack-after +1 op cost trigger not implemented -> skipped.
    # 1490 sd_kfz_2509: draw trigger +2 attack not implemented -> skipped.
}

SKIPPED_BATCH_148 = [
    {"card_id": "national_service", "name_zh": "国民服役", "batch": 148, "index": 1, "reason": "deck_wide_britain_buff_and_cost_not_implemented"},
    {"card_id": "layforce", "name_zh": "莱福斯突击队", "batch": 148, "index": 2, "reason": "non_british_cost_passive_and_targeted_trigger_not_implemented"},
    {"card_id": "raf_mustang", "name_zh": "RAF 野马", "batch": 148, "index": 3, "reason": "non_british_cost_passive_and_targeted_trigger_not_implemented"},
    {"card_id": "london_irish_rifles", "name_zh": "伦敦爱尔兰步枪兵团", "batch": 148, "index": 5, "reason": "friendly_coop_card_hq_damage_trigger_not_implemented"},
    {"card_id": "dornier_do_17z", "name_zh": "Do 17 Z", "batch": 148, "index": 6, "reason": "one_per_turn_non_destroy_return_trigger_not_implemented"},
    {"card_id": "second_front", "name_zh": "第二战线", "batch": 148, "index": 7, "reason": "remove_german_army_and_delayed_return_not_implemented"},
    {"card_id": "front_and_homeland", "name_zh": "前线与家乡", "batch": 148, "index": 8, "reason": "turn_4_draw_and_deck_cost_reduction_not_implemented"},
    {"card_id": "panzer_ivj", "name_zh": "四号坦克 J 型", "batch": 148, "index": 9, "reason": "attack_after_plus_one_op_cost_trigger_not_implemented"},
    {"card_id": "sd_kfz_2509", "name_zh": "Sd Kfz 250/9", "batch": 148, "index": 10, "reason": "draw_trigger_plus_two_attack_not_implemented"},
]
VANILLA_BATCH_148: set[str] = set()

# Batch 149: current raw CARD_INDEX 1491-1500.
BATCH_149 = {
    # 1491 ace_of_spades: deploy damage + turn-start veteran trigger not implemented -> skipped.
    # 1492 92_infantry_regiment: deploy develop not implemented -> skipped.
    # 1493 74_panzergrenadier: deploy return-friendly + conditional buff not implemented -> skipped.
    # 1494 43_infantry_regiment: turn-end deck-top-even draw trigger not implemented -> skipped.
    # 1495 40_panzergrenadier: deploy return + conditional draw not implemented -> skipped.
    # 1496 27_fsiliers: german-added-hand cost trigger not implemented -> skipped.
    # 1497 169_grenadiers: enemy-order random-discard trigger not implemented -> skipped.
    # 1498 tactical_retreat: countermeasure not implemented -> skipped.
    # 1499 night_attack: remove-return-buff trigger not implemented -> skipped.
    # 1500 kettenkrad: return + all-german-buff not implemented -> skipped.
}

SKIPPED_BATCH_149 = [
    {"card_id": "ace_of_spades", "name_zh": "黑桃 A 师", "batch": 149, "index": 1, "reason": "deploy_damage_and_turn_start_veteran_trigger_not_implemented"},
    {"card_id": "92_infantry_regiment", "name_zh": "第 92 步兵团", "batch": 149, "index": 2, "reason": "deploy_develop_not_implemented"},
    {"card_id": "74_panzergrenadier", "name_zh": "第 74 装甲掷弹兵团", "batch": 149, "index": 3, "reason": "deploy_return_friendly_and_conditional_buff_not_implemented"},
    {"card_id": "43_infantry_regiment", "name_zh": "第 43 步兵团", "batch": 149, "index": 4, "reason": "turn_end_deck_top_even_draw_trigger_not_implemented"},
    {"card_id": "40_panzergrenadier", "name_zh": "第 40 装甲掷弹兵团", "batch": 149, "index": 5, "reason": "deploy_return_and_conditional_draw_not_implemented"},
    {"card_id": "27_fsiliers", "name_zh": "第 27 燧发枪兵团", "batch": 149, "index": 6, "reason": "german_added_hand_cost_trigger_not_implemented"},
    {"card_id": "169_grenadiers", "name_zh": "第 169 掷弹兵团", "batch": 149, "index": 7, "reason": "enemy_order_random_discard_trigger_not_implemented"},
    {"card_id": "tactical_retreat", "name_zh": "暂避锋芒", "batch": 149, "index": 8, "reason": "countermeasure_not_implemented"},
    {"card_id": "night_attack", "name_zh": "夜间攻击", "batch": 149, "index": 9, "reason": "remove_return_buff_trigger_not_implemented"},
    {"card_id": "kettenkrad", "name_zh": "轻型履带摩托车", "batch": 149, "index": 10, "reason": "return_and_all_german_buff_not_implemented"},
]
VANILLA_BATCH_149: set[str] = set()

# Batch 150: current raw CARD_INDEX 1501-1510.
BATCH_150 = {
    # 1501 exiled_forces: add-copy + delayed destroy not implemented -> skipped.
    # 1502 2nd_infantry_regiment: deploy copy-keywords not implemented -> skipped.
    # 1503 5th_wilno_brigade: deploy convert-self not implemented -> skipped.
    # 1504 9th_bersaglieri: death shuffle-18th trigger not implemented -> skipped.
    # 1505 5th_bersaglieri: death shuffle-18th trigger not implemented -> skipped.
    # 1506 rm_bersagliere: draw-off-deck + HQ defense by cost not implemented -> skipped.
    # 1507 drive_into_the_sea: remove + delayed return-hand not implemented -> skipped.
    # 1508 ijn_shirakumo: suppress-conditional remove + HQ buff not implemented -> skipped.
    # 1509 overpower: destroy-attack-le-2 + same-name not implemented -> skipped.
    # 1510 volunteer_corps: remove until turn-end not implemented -> skipped.
}

SKIPPED_BATCH_150 = [
    {"card_id": "exiled_forces", "name_zh": "流亡部队", "batch": 150, "index": 1, "reason": "add_copy_and_delayed_destroy_not_implemented"},
    {"card_id": "2nd_infantry_regiment", "name_zh": "步兵第 2 团", "batch": 150, "index": 2, "reason": "deploy_copy_keywords_not_implemented"},
    {"card_id": "5th_wilno_brigade", "name_zh": "维尔纽斯第 5 步兵旅", "batch": 150, "index": 3, "reason": "deploy_convert_self_not_implemented"},
    {"card_id": "9th_bersaglieri", "name_zh": "第 9 神射手团", "batch": 150, "index": 4, "reason": "death_shuffle_18th_trigger_not_implemented"},
    {"card_id": "5th_bersaglieri", "name_zh": "第 5 神射手团", "batch": 150, "index": 5, "reason": "death_shuffle_18th_trigger_not_implemented"},
    {"card_id": "rm_bersagliere", "name_zh": "RM 神射手号", "batch": 150, "index": 6, "reason": "draw_off_deck_and_hq_defense_by_cost_not_implemented"},
    {"card_id": "drive_into_the_sea", "name_zh": "驱敌入海", "batch": 150, "index": 7, "reason": "remove_and_delayed_return_hand_not_implemented"},
    {"card_id": "ijn_shirakumo", "name_zh": "IJN 白云号", "batch": 150, "index": 8, "reason": "suppress_conditional_remove_and_hq_buff_not_implemented"},
    {"card_id": "overpower", "name_zh": "摧枯拉朽", "batch": 150, "index": 9, "reason": "destroy_attack_le_2_and_same_name_not_implemented"},
    {"card_id": "volunteer_corps", "name_zh": "国民义勇队", "batch": 150, "index": 10, "reason": "remove_until_turn_end_not_implemented"},
]
VANILLA_BATCH_150: set[str] = set()

# Batch 151: current raw CARD_INDEX 1511-1520.
BATCH_151 = {
    # 1511 way_of_subjects: deck-wide Japan coop trigger not implemented -> skipped.
    # 1512 kings_african_rifles: deploy select-hand conditional buff not implemented -> skipped.
    "the_land_girls": [
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="order"),
    ],
    "home_guard": [
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order"),
        Effect(op="add_to_hand", target="owner", params={"id": "garrison_card", "name": "卫戍", "type": "unit"}, trigger="order"),
    ],
    "combined_chiefs_of_staff": [
        Effect(op="buff", target="own_unit", params={"attack": 2, "defense": 3, "only_nations_in": ["Britain", "America"]}, trigger="order"),
    ],
    # 1516 infantry_regiment_25: friendly-keyword-ge-2 attack trigger not implemented -> skipped.
    # 1517 coastal_battalion_7: friendly-deploy per-keyword buff trigger not implemented -> skipped.
    # 1518 decoy_tactics: grant-ambush-fury-trigger not implemented -> skipped.
    # 1519 27e_dia: enemy-draw-resistance HQ damage trigger not implemented -> skipped.
    # 1520 1er_bcp: enemy-draw-resistance friendly draw trigger not implemented -> skipped.
}

SKIPPED_BATCH_151 = [
    {"card_id": "way_of_subjects", "name_zh": "臣民之道", "batch": 151, "index": 1, "reason": "deck_wide_japan_coop_trigger_not_implemented"},
    {"card_id": "kings_african_rifles", "name_zh": "英王非洲步枪兵团", "batch": 151, "index": 2, "reason": "deploy_select_hand_conditional_buff_not_implemented"},
    {"card_id": "infantry_regiment_25", "name_zh": "第 25 步兵团", "batch": 151, "index": 6, "reason": "friendly_keyword_ge_2_attack_trigger_not_implemented"},
    {"card_id": "coastal_battalion_7", "name_zh": "第 7 海岸步兵营", "batch": 151, "index": 7, "reason": "friendly_deploy_per_keyword_buff_trigger_not_implemented"},
    {"card_id": "decoy_tactics", "name_zh": "诱饵战术", "batch": 151, "index": 8, "reason": "grant_ambush_fury_trigger_not_implemented"},
    {"card_id": "27e_dia", "name_zh": "阿尔卑斯第 27 师", "batch": 151, "index": 9, "reason": "enemy_draw_resistance_hq_damage_trigger_not_implemented"},
    {"card_id": "1er_bcp", "name_zh": "第 1 猎兵营", "batch": 151, "index": 10, "reason": "enemy_draw_resistance_friendly_draw_trigger_not_implemented"},
]
VANILLA_BATCH_151: set[str] = set()

# Batch 152: current raw CARD_INDEX 1521-1530.
BATCH_152 = {
    # 1521 resistance_council: suppress + hq damage + enemy-deck-add not implemented -> skipped.
    "aid_to_the_front": [
        Effect(op="buff", target="specified", params={"attack": 2, "defense": 2}, trigger="order", condition={"keyword_count_ge_2": True}),
    ],
    # 1523 exposed: cost-reduction + no-keyword damage not implemented -> skipped.
    # 1524 motherland_calls: deck-death-unit to support not implemented -> skipped.
    # 1525 178th_guard_rifles: death add-89th trigger not implemented -> skipped.
    # 1526 199th_rifle_regiment: friendly-britain-america-deploy trigger not implemented -> skipped.
    # 1527 289th_gatchina: death draw + hq defense trigger not implemented -> skipped.
    # 1528 573rd_rifles: death add-2x16th trigger not implemented -> skipped.
    # 1529 is_ii_1944_early: death add-2x42nd trigger not implemented -> skipped.
    # 1530 kv1s: per-keyword other-friendly passive not implemented -> skipped.
}

SKIPPED_BATCH_152 = [
    {"card_id": "resistance_council", "name_zh": "全国抵抗委员会", "batch": 152, "index": 1, "reason": "suppress_and_hq_damage_and_enemy_deck_add_not_implemented"},
    {"card_id": "exposed", "name_zh": "暴露无遗", "batch": 152, "index": 3, "reason": "cost_reduction_and_no_keyword_damage_not_implemented"},
    {"card_id": "motherland_calls", "name_zh": "祖国在召唤！", "batch": 152, "index": 4, "reason": "deck_death_unit_to_support_not_implemented"},
    {"card_id": "178th_guard_rifles", "name_zh": "近卫步兵第 178 团", "batch": 152, "index": 5, "reason": "death_add_89th_trigger_not_implemented"},
    {"card_id": "199th_rifle_regiment", "name_zh": "步兵第 199 团", "batch": 152, "index": 6, "reason": "friendly_britain_america_deploy_trigger_not_implemented"},
    {"card_id": "289th_gatchina", "name_zh": "加特契纳第 289 团", "batch": 152, "index": 7, "reason": "death_draw_and_hq_defense_trigger_not_implemented"},
    {"card_id": "573rd_rifles", "name_zh": "步兵第 573 团", "batch": 152, "index": 8, "reason": "death_add_2x16th_trigger_not_implemented"},
    {"card_id": "is_ii_1944_early", "name_zh": "IS-2 1944 早期型", "batch": 152, "index": 9, "reason": "death_add_2x42nd_trigger_not_implemented"},
    {"card_id": "kv1s", "name_zh": "KV-1S", "batch": 152, "index": 10, "reason": "per_keyword_other_friendly_passive_not_implemented"},
]
VANILLA_BATCH_152: set[str] = set()

# Batch 153: current raw CARD_INDEX 1531-1540.
BATCH_153 = {
    # 1531 forged_in_fire: grant random keyword + conditional draw not implemented -> skipped.
    # 1532 persian_corridor: grant death trigger not implemented -> skipped.
    "44th_silesia": [
        Effect(op="draw", target="owner", params={"amount_from": "friendly_keyword_ge_2_count"}, trigger="deploy"),
    ],
    # 1535 740th_rifle_regiment: deploy develop not implemented -> skipped.
    # 1536 77th_guards: friendly-deploy random keyword trigger not implemented -> skipped.
    # 1537 106th_infantry_regiment: deploy damage + death conditional copy not implemented -> skipped.
    # 1539 9th_guards_regiment: death HQ damage + friendly HQ buff not implemented -> skipped.
    # 1540 ki61itei: death HQ damage + friendly HQ buff not implemented -> skipped.
}

SKIPPED_BATCH_153 = [
    {"card_id": "forged_in_fire", "name_zh": "千锤百炼", "batch": 153, "index": 1, "reason": "grant_random_keyword_and_conditional_draw_not_implemented"},
    {"card_id": "persian_corridor", "name_zh": "波斯走廊", "batch": 153, "index": 2, "reason": "grant_death_trigger_not_implemented"},
    {"card_id": "740th_rifle_regiment", "name_zh": "步兵第 740 团", "batch": 153, "index": 5, "reason": "deploy_develop_not_implemented"},
    {"card_id": "77th_guards", "name_zh": "近卫步兵第 77 团", "batch": 153, "index": 6, "reason": "friendly_deploy_random_keyword_trigger_not_implemented"},
    {"card_id": "106th_infantry_regiment", "name_zh": "步兵第百六联队", "batch": 153, "index": 7, "reason": "deploy_damage_and_death_conditional_copy_not_implemented"},
    {"card_id": "9th_guards_regiment", "name_zh": "近卫步兵第九联队", "batch": 153, "index": 9, "reason": "death_hq_damage_and_friendly_hq_buff_not_implemented"},
    {"card_id": "ki61itei", "name_zh": "Ki-61-I 三式战一型丁 飞燕", "batch": 153, "index": 10, "reason": "death_hq_damage_and_friendly_hq_buff_not_implemented"},
]
VANILLA_BATCH_153: set[str] = {"61st_kirkenes", "211th_tokyo"}

# Batch 154: current raw CARD_INDEX 1541-1550.
BATCH_154 = {
    # 1541 kfu_regiment: death HQ damage + friendly HQ buff not implemented -> skipped.
    # 1542 151st_infantry_regiment: deploy develop not implemented -> skipped.
    # 1543 sapporo_regiment: unit-not-destroy-return trigger not implemented -> skipped.
    # 1544 ki67_peggy: deploy remove-enemy-atk-le-3 not implemented (no banish op) -> skipped.
    # 1545 kanazawa_regiment: unit-not-destroy-return trigger not implemented -> skipped.
    # 1546 storm_division: friendly-japan attack aura not implemented -> skipped.
    # 1547 15th_engineers: deploy K-slots + all-friendly buff not implemented -> skipped.
    # 1548 your_courage: hand coop cost + all-coop buff not implemented -> skipped.
    # 1549 caproni_ca_133: friendly-deploy HQ defense trigger not implemented -> skipped.
    # 1550 the_silent_seventh: one-per-turn leftmost-hand trigger not implemented -> skipped.
}

SKIPPED_BATCH_154 = [
    {"card_id": "kfu_regiment", "name_zh": "甲府联队", "batch": 154, "index": 1, "reason": "death_hq_damage_and_friendly_hq_buff_not_implemented"},
    {"card_id": "151st_infantry_regiment", "name_zh": "步兵第百五十一联队", "batch": 154, "index": 2, "reason": "deploy_develop_not_implemented"},
    {"card_id": "sapporo_regiment", "name_zh": "札幌联队", "batch": 154, "index": 3, "reason": "unit_not_destroy_return_trigger_not_implemented"},
    {"card_id": "ki67_peggy", "name_zh": "Ki-67 四式重爆 飞龙", "batch": 154, "index": 4, "reason": "deploy_remove_enemy_atk_le_3_no_banish_op_not_implemented"},
    {"card_id": "kanazawa_regiment", "name_zh": "金泽联队", "batch": 154, "index": 5, "reason": "unit_not_destroy_return_trigger_not_implemented"},
    {"card_id": "storm_division", "name_zh": "岚兵团", "batch": 154, "index": 6, "reason": "friendly_japan_attack_aura_not_implemented"},
    {"card_id": "15th_engineers", "name_zh": "第 15 工兵营", "batch": 154, "index": 7, "reason": "deploy_k_slots_and_all_friendly_buff_not_implemented"},
    {"card_id": "your_courage", "name_zh": "你的勇气", "batch": 154, "index": 8, "reason": "hand_coop_cost_and_all_coop_buff_not_implemented"},
    {"card_id": "caproni_ca_133", "name_zh": "卡普罗尼 Ca.133", "batch": 154, "index": 9, "reason": "friendly_deploy_hq_defense_trigger_not_implemented"},
    {"card_id": "the_silent_seventh", "name_zh": "沉默七师", "batch": 154, "index": 10, "reason": "one_per_turn_leftmost_hand_trigger_not_implemented"},
]
VANILLA_BATCH_154: set[str] = set()

# Batch 155: current raw CARD_INDEX 1551-1560.
BATCH_155 = {
    # 1551 maori_battalion: friendly-veteran trigger not implemented -> skipped.
    # 1552 matilda_frog: double-damage-vs-infantry-HQ + aura not implemented -> skipped.
    # 1553 dingo: attack-HQ trigger not implemented -> skipped.
    # 1554 coastwatchers: friendly-weather-cost + forecast not implemented -> skipped.
    # 1555 surging_power: deck-top-4-units-buff not implemented -> skipped.
    "1st_defense_battalion": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 0}, trigger="deploy", condition={"own_front_america_unit": True}),
    ],
    # 1557 the_bleeders: friendly-coop trigger not implemented -> skipped.
    # 1558 defiant_mk_i: conditional last-turn british-infantry passive not implemented -> skipped.
    # 1559 25_pounder_mk_i: turn-start buff self+adjacent not implemented -> skipped.
    # 1560 white_guard: destroy-damaged-by-self trigger not implemented -> skipped.
}

SKIPPED_BATCH_155 = [
    {"card_id": "maori_battalion", "name_zh": "毛利营", "batch": 155, "index": 1, "reason": "friendly_veteran_trigger_not_implemented"},
    {"card_id": "matilda_frog", "name_zh": "玛蒂尔达 蛙式", "batch": 155, "index": 2, "reason": "double_damage_vs_infantry_hq_and_aura_not_implemented"},
    {"card_id": "dingo", "name_zh": "丁格犬侦察车", "batch": 155, "index": 3, "reason": "attack_hq_trigger_not_implemented"},
    {"card_id": "coastwatchers", "name_zh": "海岸观察员", "batch": 155, "index": 4, "reason": "friendly_weather_cost_and_forecast_not_implemented"},
    {"card_id": "surging_power", "name_zh": "澎湃力量", "batch": 155, "index": 5, "reason": "deck_top_4_units_buff_not_implemented"},
    {"card_id": "the_bleeders", "name_zh": "流血者团", "batch": 155, "index": 7, "reason": "friendly_coop_trigger_not_implemented"},
    {"card_id": "defiant_mk_i", "name_zh": "无畏 Mk I", "batch": 155, "index": 8, "reason": "conditional_last_turn_british_infantry_passive_not_implemented"},
    {"card_id": "25_pounder_mk_i", "name_zh": "25 磅炮 Mk I", "batch": 155, "index": 9, "reason": "turn_start_buff_self_and_adjacent_not_implemented"},
    {"card_id": "white_guard", "name_zh": "白卫队", "batch": 155, "index": 10, "reason": "destroy_damaged_by_self_trigger_not_implemented"},
]
VANILLA_BATCH_155: set[str] = set()

# Batch 156: current raw CARD_INDEX 1561-1570.
BATCH_156 = {
    # 156-1 maginot_line: 1 个陆军 +3+4，且"无法撤退或被抑制"（单体撤退/抑制不能指向它，群体对其无效）
    "maginot_line": [
        Effect(op="buff", target="specified", params={"attack": 3, "defense": 4}, trigger="order", condition={"target_type_in": ["infantry", "tank", "artillery"]}),
        Effect(op="grant", target="specified", params={"ability": "无法撤退或被抑制"}, trigger="order", condition={"target_type_in": ["infantry", "tank", "artillery"]}),
    ],
    # 1561 maginot_line: buff + grant-no-retreat-inhibit not implemented -> skipped.
    # 1562 the_peoples_army: add-light-infantry until full not implemented -> skipped.
    "132nd_omsk": [
        Effect(op="buff", target="source", params={"attack_from": "friendly_keyword_ge_2_count", "defense_from": "friendly_keyword_ge_2_count"}, trigger="deploy"),
    ],
    # 1564 55th_rifles: death delayed-K trigger not implemented -> skipped.
    # 1565 tupolev_tb3: deploy add-2x-i16-adjacent not implemented -> skipped.
    "panzer_ia": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="deploy", condition={"own_infantry_exists": True}),
    ],
    # 1567 30_infantry_regiment: friendly-german-action op-cost trigger not implemented -> skipped.
    # 1568 18_infantry_regiment: deploy move-front not implemented -> skipped.
    "conquest": [
        Effect(op="draw", target="owner", params={"amount_from": "own_distinct_unit_type_count"}, trigger="order"),
    ],
}

SKIPPED_BATCH_156 = [

    {"card_id": "the_peoples_army", "name_zh": "人民军", "batch": 156, "index": 2, "reason": "add_light_infantry_until_full_not_implemented"},
    {"card_id": "55th_rifles", "name_zh": "步兵第 55 团", "batch": 156, "index": 4, "reason": "death_delayed_k_trigger_not_implemented"},
    {"card_id": "tupolev_tb3", "name_zh": "特勃-3", "batch": 156, "index": 5, "reason": "deploy_add_2x_i16_adjacent_not_implemented"},
    {"card_id": "30_infantry_regiment", "name_zh": "第 30 步兵团", "batch": 156, "index": 7, "reason": "friendly_german_action_op_cost_trigger_not_implemented"},
    {"card_id": "18_infantry_regiment", "name_zh": "第 18 步兵团", "batch": 156, "index": 8, "reason": "deploy_move_front_not_implemented"},
]
VANILLA_BATCH_156: set[str] = {"12th_uan"}

# Batch 157: current raw CARD_INDEX 1571-1580.
BATCH_157 = {
    # 1571 swift_victory: damage + enemy-deck-all-buff not implemented -> skipped.
    # 1572 73rd_infantry_regiment: deploy trigger-destroyed-death not implemented -> skipped.
    # 1573 kawasaki_ki10: friendly-japan-attack-after trigger not implemented -> skipped.
    # 1574 36_kradschtzen: friendly-german-move-front trigger not implemented -> skipped.
    # 1575 ita_regiment: death-trigger buff not implemented -> skipped.
    # 1576 raaf_hurricane_trop: deploy conditional-rightmost not implemented -> skipped.
    # 1577 6th_brigade_nz: deploy conditional-rightmost veteran not implemented -> skipped.
    # 1578 22nd_pioneers: friendly-forecast buff trigger not implemented -> skipped.
    # 1579 27th_mg_battalion: friendly-leftmost/rightmost-deploy trigger not implemented -> skipped.
    # 1580 17th_infantry_brigade: deploy damage + conditional-leftmost draw not implemented -> skipped.
}

SKIPPED_BATCH_157 = [
    {"card_id": "swift_victory", "name_zh": "快速胜利", "batch": 157, "index": 1, "reason": "damage_and_enemy_deck_all_buff_not_implemented"},
    {"card_id": "73rd_infantry_regiment", "name_zh": "步兵第七十三联队", "batch": 157, "index": 2, "reason": "deploy_trigger_destroyed_death_not_implemented"},
    {"card_id": "kawasaki_ki10", "name_zh": "Ki-10 九五战", "batch": 157, "index": 3, "reason": "friendly_japan_attack_after_trigger_not_implemented"},
    {"card_id": "36_kradschtzen", "name_zh": "第 36 摩托化步兵营", "batch": 157, "index": 4, "reason": "friendly_german_move_front_trigger_not_implemented"},
    {"card_id": "ita_regiment", "name_zh": "大分联队", "batch": 157, "index": 5, "reason": "death_trigger_buff_not_implemented"},
    {"card_id": "raaf_hurricane_trop", "name_zh": "RAAF 飓风 热带型", "batch": 157, "index": 6, "reason": "deploy_conditional_rightmost_not_implemented"},
    {"card_id": "6th_brigade_nz", "name_zh": "新西兰第 6 旅", "batch": 157, "index": 7, "reason": "deploy_conditional_rightmost_veteran_not_implemented"},
    {"card_id": "22nd_pioneers", "name_zh": "第 2/2 先锋营", "batch": 157, "index": 8, "reason": "friendly_forecast_buff_trigger_not_implemented"},
    {"card_id": "27th_mg_battalion", "name_zh": "第 27 机枪营", "batch": 157, "index": 9, "reason": "friendly_leftmost_rightmost_deploy_trigger_not_implemented"},
    {"card_id": "17th_infantry_brigade", "name_zh": "第 17 步兵旅", "batch": 157, "index": 10, "reason": "deploy_damage_and_conditional_leftmost_draw_not_implemented"},
]
VANILLA_BATCH_157: set[str] = set()

# Batch 158: current raw CARD_INDEX 1581-1590.
BATCH_158 = {
    # 1581 16th_infantry_brigade: friendly-weather veteran trigger not implemented -> skipped.
    # 1582 14th_brigade_nz: deploy conditional-leftmost K-slot not implemented -> skipped.
    # 1583 z_special_unit: damage + conditional-leftmost HQ buff not implemented -> skipped.
    # 1584 the_double_sunrise: random friendly buff not implemented -> skipped.
    # 1585 task_force_44: forecast + conditional damage not implemented -> skipped.
    # 1586 6th_marine_regiment: weather-used blitz/op0 not implemented -> skipped.
    # 1587 wolfhounds: friendly-infantry-deploy trigger not implemented -> skipped.
    # 1588 universal_carrier: friendly-plan cost + trigger not implemented -> skipped.
    # 1589 stirling_mk_iii: deploy shuffle-carpet-bombing not implemented -> skipped.
    # 1590 royal_sussex_regiment: blast/plan/production aura not implemented -> skipped.
}

SKIPPED_BATCH_158 = [
    {"card_id": "16th_infantry_brigade", "name_zh": "第 16 步兵旅", "batch": 158, "index": 1, "reason": "friendly_weather_veteran_trigger_not_implemented"},
    {"card_id": "14th_brigade_nz", "name_zh": "新西兰第 14 旅", "batch": 158, "index": 2, "reason": "deploy_conditional_leftmost_k_slot_not_implemented"},
    {"card_id": "z_special_unit", "name_zh": "Z 队", "batch": 158, "index": 3, "reason": "damage_and_conditional_leftmost_hq_buff_not_implemented"},
    {"card_id": "the_double_sunrise", "name_zh": "双日出航线", "batch": 158, "index": 4, "reason": "random_friendly_buff_not_implemented"},
    {"card_id": "task_force_44", "name_zh": "第 44 特混舰队", "batch": 158, "index": 5, "reason": "forecast_and_conditional_damage_not_implemented"},
    {"card_id": "6th_marine_regiment", "name_zh": "第 6 陆战团", "batch": 158, "index": 6, "reason": "weather_used_blitz_and_op0_not_implemented"},
    {"card_id": "wolfhounds", "name_zh": "猎狼犬团", "batch": 158, "index": 7, "reason": "friendly_infantry_deploy_trigger_not_implemented"},
    {"card_id": "universal_carrier", "name_zh": "通用载具", "batch": 158, "index": 8, "reason": "friendly_plan_cost_and_trigger_not_implemented"},
    {"card_id": "stirling_mk_iii", "name_zh": "斯特林 Mk III", "batch": 158, "index": 9, "reason": "deploy_shuffle_carpet_bombing_not_implemented"},
    {"card_id": "royal_sussex_regiment", "name_zh": "皇家萨塞克斯团", "batch": 158, "index": 10, "reason": "blast_plan_production_aura_not_implemented"},
]
VANILLA_BATCH_158: set[str] = set()

# Batch 159: current raw CARD_INDEX 1591-1600.
BATCH_159 = {
    "no_46_commando": [
        Effect(op="add_to_hand", target="owner", params={"id": "blast_card", "name": "爆破", "type": "order"}, trigger="deploy"),
        Effect(op="add_to_hand", target="owner", params={"id": "plan_card", "name": "计划", "type": "order"}, trigger="deploy"),
    ],
    # 1592 meteor: attack-after remove+copy trigger not implemented -> skipped.
    # 1593 46th_indian_brigade: deploy draw-off-deck conditional not implemented -> skipped.
    # 1594 seac: draw-off-deck + copy not implemented -> skipped.
    # 1595 planned_attack: choice not implemented -> skipped.
    # 1596 colossus: random deck-instruction copy not implemented -> skipped.
    # 1597 area_bombardment: add-lancaster + turn-end shuffle not implemented -> skipped.
    # 1598 uusimaa_regiment: guerrilla aura + turn-end add not implemented -> skipped.
    "salpa_line": [
        Effect(op="add_token", target="owner", params={"id": "guerrilla_card", "name": "游击队员", "type": "infantry", "cost": 0, "attack": 1, "defense": 1, "add_to_board": True, "line": "friendly_support"}, trigger="order"),
        Effect(op="buff", target="own_unit", params={"attack": 0, "defense": 3, "only_cards_in": ["guerrilla_card"]}, trigger="order"),
    ],
    # 1600 2e_zouaves: 进军时（上前线），获得 +2+2
    "2e_zouaves": [
        Effect(op="buff", target="source", params={"attack": 2, "defense": 2}, trigger="move", condition={"line": FRONT}),
    ],
}

SKIPPED_BATCH_159 = [
    {"card_id": "meteor", "name_zh": "流星", "batch": 159, "index": 2, "reason": "attack_after_remove_and_copy_trigger_not_implemented"},
    {"card_id": "46th_indian_brigade", "name_zh": "第 46 印度旅", "batch": 159, "index": 3, "reason": "deploy_draw_off_deck_conditional_not_implemented"},
    {"card_id": "seac", "name_zh": "东南亚司令部", "batch": 159, "index": 4, "reason": "draw_off_deck_and_copy_not_implemented"},
    {"card_id": "planned_attack", "name_zh": "预定攻势", "batch": 159, "index": 5, "reason": "choice_not_implemented"},
    {"card_id": "colossus", "name_zh": "巨人计算机", "batch": 159, "index": 6, "reason": "random_deck_instruction_copy_not_implemented"},
    {"card_id": "area_bombardment", "name_zh": "区域轰炸", "batch": 159, "index": 7, "reason": "add_lancaster_and_turn_end_shuffle_not_implemented"},
    {"card_id": "uusimaa_regiment", "name_zh": "新地团", "batch": 159, "index": 8, "reason": "guerrilla_aura_and_turn_end_add_not_implemented"},
    {"card_id": "2e_zouaves", "name_zh": "第 2 佐阿夫团", "batch": 159, "index": 10, "reason": "move_front_trigger_not_implemented"},
]
VANILLA_BATCH_159: set[str] = set()

# Batch 160: current raw CARD_INDEX 1601-1610.
BATCH_160 = {
    # 1601 provence_landing: this-turn friendly-deploy-move-front trigger not implemented -> skipped.
    # 1602 do_or_die: this-turn friendly-destroy trigger not implemented -> skipped.
    # 1603 form_battle_line: choice not implemented -> skipped.
    # 1604 irregular_recruits: random add not implemented -> skipped.
    # 1605 soviet_military_research: choice not implemented -> skipped.
    # 1606 1081st_smolensk: friendly-blast random damage trigger not implemented -> skipped.
    # 1607 hmas_warramunga: select-hand-move-leftmost not implemented -> skipped.
    # 1608 guerilla_warfare_school: conditional-cost + random retreat not implemented -> skipped.
    "the_anzac_spirit": [
        Effect(op="damage", target="enemy_all_units", params={"amount": 2}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="order"),
        Effect(op="add_extra_slots", target="owner", params={"amount": 2}, trigger="order"),
    ],
    "nzans": [
        Effect(op="heal_hq", target="owner", params={"amount": 3}, trigger="order"),
        Effect(op="add_extra_slots", target="owner", params={"amount": 1}, trigger="order"),
    ],
}

SKIPPED_BATCH_160 = [
    {"card_id": "provence_landing", "name_zh": "普罗旺斯登陆", "batch": 160, "index": 1, "reason": "this_turn_friendly_deploy_move_front_trigger_not_implemented"},
    {"card_id": "do_or_die", "name_zh": "拼死一搏", "batch": 160, "index": 2, "reason": "this_turn_friendly_destroy_trigger_not_implemented"},
    {"card_id": "form_battle_line", "name_zh": "形成战线", "batch": 160, "index": 3, "reason": "choice_not_implemented"},
    {"card_id": "irregular_recruits", "name_zh": "非常规兵员", "batch": 160, "index": 4, "reason": "random_add_not_implemented"},
    {"card_id": "soviet_military_research", "name_zh": "苏联军事研发", "batch": 160, "index": 5, "reason": "choice_not_implemented"},
    {"card_id": "1081st_smolensk", "name_zh": "斯摩棱斯克第 1081 团", "batch": 160, "index": 6, "reason": "friendly_blast_random_damage_trigger_not_implemented"},
    {"card_id": "hmas_warramunga", "name_zh": "HMAS 瓦拉孟加号", "batch": 160, "index": 7, "reason": "select_hand_move_leftmost_not_implemented"},
    {"card_id": "guerilla_warfare_school", "name_zh": "游击战学校", "batch": 160, "index": 8, "reason": "conditional_cost_and_random_retreat_not_implemented"},
]
VANILLA_BATCH_160: set[str] = set()

# Batch 161: current raw CARD_INDEX 1611-1620.
BATCH_161 = {
    # 161-2 duck J2F 鸭式: 友方回合中，进军时 +1+1（预报另走交互流程）
    "duck": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="move", condition={"line": FRONT, "own_turn": True}),
    ],
    # 1611 us_weather_bureau: choice not implemented -> skipped.
    # 1612 duck: friendly-turn move-front trigger not implemented -> skipped.
    # 1613 kingfisher: attack-HQ-after forecast trigger not implemented -> skipped.
    # 1614 naval_battle: choice not implemented -> skipped.
    "quinine": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 2}, trigger="order", condition={"target_type_in": ["infantry"]}),
        Effect(op="add_operation_cost", target="specified", params={"amount": -1}, trigger="order", condition={"target_type_in": ["infantry"]}),
    ],
    # 1616 surprise_engagement: conditional cost + random destroy not implemented -> skipped.
    # 1617 162nd_regiment: friendly-infantry-damage-cap + weather repair not implemented -> skipped.
    # 1618 retribution_j: grant death copy not implemented -> skipped.
    # 1619 216th_guards: turn-start HQ damage + draw trigger not implemented -> skipped.
    # 1620 511th_regiment: defense-floor + damage-veteran passive not implemented -> skipped.
}

SKIPPED_BATCH_161 = [
    {"card_id": "us_weather_bureau", "name_zh": "美国气象局", "batch": 161, "index": 1, "reason": "choice_not_implemented"},

    {"card_id": "kingfisher", "name_zh": "OS2U 翠鸟", "batch": 161, "index": 3, "reason": "attack_hq_after_forecast_trigger_not_implemented"},
    {"card_id": "naval_battle", "name_zh": "海战", "batch": 161, "index": 4, "reason": "choice_not_implemented"},
    {"card_id": "surprise_engagement", "name_zh": "突发交战", "batch": 161, "index": 6, "reason": "conditional_cost_and_random_destroy_not_implemented"},
    {"card_id": "162nd_regiment", "name_zh": "第 162 步兵团", "batch": 161, "index": 7, "reason": "friendly_infantry_damage_cap_and_weather_repair_not_implemented"},
    {"card_id": "retribution_j", "name_zh": "惩戒", "batch": 161, "index": 8, "reason": "grant_death_copy_not_implemented"},
    {"card_id": "216th_guards", "name_zh": "近卫步兵第 216 团", "batch": 161, "index": 9, "reason": "turn_start_hq_damage_and_draw_trigger_not_implemented"},
    {"card_id": "511th_regiment", "name_zh": "步兵第 511 团", "batch": 161, "index": 10, "reason": "defense_floor_and_damage_veteran_passive_not_implemented"},
]
VANILLA_BATCH_161: set[str] = set()

# Batch 162: current raw CARD_INDEX 1621-1630.
BATCH_162 = {
    # 1621 641st_rifles: turn-start wounded-veteran trigger not implemented -> skipped.
    # 1622 866th_rifles: death add-2x-blast trigger not implemented -> skipped.
    # 1623 909th_roslavl: friendly-infantry-blitz aura not implemented -> skipped.
    # 1624 windhund_division: attack-kill reactivate trigger not implemented -> skipped.
    # 1625 katzmann_regiment: friendly-card-use op trigger not implemented -> skipped.
    # 1626 heinkel_he_59: friendly-veteran draw+K trigger not implemented -> skipped.
    # 1627 fw_ta_152: attack-kill veteran trigger not implemented -> skipped.
    # 1628 the_biscuit_boys: friendly-neutral HQ defense trigger not implemented -> skipped.
    "3rd_morskoi_pekhoty": [
        Effect(op="add_token", target="owner", params={"id": "light_infantry_card", "name": "轻步兵", "type": "infantry", "cost": 0, "attack": 1, "defense": 1, "add_to_board": True, "line": "friendly_support"}, trigger="deploy"),
        Effect(op="add_to_hand", target="owner", params={"id": "blast_card", "name": "爆破", "type": "order"}, trigger="deploy"),
    ],
    # 1630 the_silent_seventh_vet: friendly-leftmost-hand cost aura not implemented -> skipped.
}

SKIPPED_BATCH_162 = [
    {"card_id": "641st_rifles", "name_zh": "步兵第 641 团", "batch": 162, "index": 1, "reason": "turn_start_wounded_veteran_trigger_not_implemented"},
    {"card_id": "866th_rifles", "name_zh": "步兵第 866 团", "batch": 162, "index": 2, "reason": "death_add_2x_blast_trigger_not_implemented"},
    {"card_id": "909th_roslavl", "name_zh": "罗斯拉夫尔第 909 团", "batch": 162, "index": 3, "reason": "friendly_infantry_blitz_aura_not_implemented"},
    {"card_id": "windhund_division", "name_zh": "灰猎犬师", "batch": 162, "index": 4, "reason": "attack_kill_reactivate_trigger_not_implemented"},
    {"card_id": "katzmann_regiment", "name_zh": "卡茨曼团", "batch": 162, "index": 5, "reason": "friendly_card_use_op_trigger_not_implemented"},
    {"card_id": "heinkel_he_59", "name_zh": "He 59", "batch": 162, "index": 6, "reason": "friendly_veteran_draw_and_k_trigger_not_implemented"},
    {"card_id": "fw_ta_152", "name_zh": "Ta 152", "batch": 162, "index": 7, "reason": "attack_kill_veteran_trigger_not_implemented"},
    {"card_id": "the_biscuit_boys", "name_zh": "饼干男孩步兵团", "batch": 162, "index": 8, "reason": "friendly_neutral_hq_defense_trigger_not_implemented"},
    {"card_id": "the_silent_seventh_vet", "name_zh": "沉默七师", "batch": 162, "index": 10, "reason": "friendly_leftmost_hand_cost_aura_not_implemented"},
]
VANILLA_BATCH_162: set[str] = set()

# Batch 163: current raw CARD_INDEX 1631-1640.
BATCH_163 = {
    # 1631 raaf_walrus_vet: left-units-op aura not implemented -> skipped.
    # 1632 6th_brigade_nz_vet: friendly-veteran random damage trigger not implemented -> skipped.
    # 1633 16th_infantry_brigade_vet: friendly-weather buff trigger not implemented -> skipped.
    "retribution": [
        Effect(op="damage", target="specified", params={"amount": 5}, trigger="order"),
    ],
    "retribution_b": [
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order"),
    ],
    # 1636 retribution_c: friendly-attack random distributed damage not implemented -> skipped.
    "retribution_d": [
        Effect(op="buff", target="specified", params={"attack": 2, "defense": 2}, trigger="order", condition={"target_is_enemy": False}),
        Effect(op="grant", target="specified", params={"ability": "blitz"}, trigger="order", condition={"target_is_enemy": False}),
    ],
    "retribution_e": [
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    "retribution_f": [
        Effect(op="damage", target="specified", params={"amount": 4}, trigger="order", condition={"target_is_support": True, "target_is_enemy": True}),
        Effect(op="heal_hq", target="owner", params={"amount": 2}, trigger="order"),
    ],
    # 1640 retribution_g: develop-2-retribution not implemented -> skipped.
}

SKIPPED_BATCH_163 = [
    {"card_id": "raaf_walrus_vet", "name_zh": "RAAF 海象", "batch": 163, "index": 1, "reason": "left_units_op_aura_not_implemented"},
    {"card_id": "6th_brigade_nz_vet", "name_zh": "新西兰第 6 旅", "batch": 163, "index": 2, "reason": "friendly_veteran_random_damage_trigger_not_implemented"},
    {"card_id": "16th_infantry_brigade_vet", "name_zh": "第 16 步兵旅", "batch": 163, "index": 3, "reason": "friendly_weather_buff_trigger_not_implemented"},
    {"card_id": "retribution_c", "name_zh": "惩戒", "batch": 163, "index": 6, "reason": "friendly_attack_random_distributed_damage_not_implemented"},
    {"card_id": "retribution_g", "name_zh": "惩戒", "batch": 163, "index": 10, "reason": "develop_2_retribution_not_implemented"},
]
VANILLA_BATCH_163: set[str] = set()

# Batch 164: current raw CARD_INDEX 1641-1650.
BATCH_164 = {
    "retribution_h": [
        Effect(op="damage", target="enemy_all_units", params={"amount": 2}, trigger="order"),
    ],
    "retribution_i": [
        Effect(op="damage", target="specified", params={"amount": 3}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 3}, trigger="order"),
        Effect(op="add_extra_slots", target="owner", params={"amount": 3}, trigger="order"),
        Effect(op="buff", target="own_unit", params={"attack": 3, "defense": 3}, trigger="order"),
    ],
    # 1643 3_panzergrenadier: friendly-german-action trigger not implemented -> skipped.
    # 1644 182_landwehr: friendly-cumulative-3-action veteran trigger not implemented -> skipped.
    # 1645 102_grenadier: after-action veteran trigger not implemented -> skipped.
    # 1646 blue_legion: friendly-action-per-op-cost buff trigger not implemented -> skipped.
    # 1647 sustained_pressure: damage = this-turn-unit-op-cost not implemented -> skipped.
    # 1648 counterattack: all-friendly-veteran buff + random fight not implemented -> skipped.
    # 1649 detailed_recon: cost reduction + draw + reduce not implemented -> skipped.
    # 1650 claim_objective: this-turn-per-op-cost buff trigger not implemented -> skipped.
}

SKIPPED_BATCH_164 = [
    {"card_id": "3_panzergrenadier", "name_zh": "第 3 装甲掷弹兵团", "batch": 164, "index": 3, "reason": "friendly_german_action_trigger_not_implemented"},
    {"card_id": "182_landwehr", "name_zh": "第 182 国土防卫团", "batch": 164, "index": 4, "reason": "friendly_cumulative_3_action_veteran_trigger_not_implemented"},
    {"card_id": "102_grenadier", "name_zh": "第 102 掷弹兵团", "batch": 164, "index": 5, "reason": "after_action_veteran_trigger_not_implemented"},
    {"card_id": "blue_legion", "name_zh": "蓝色军团", "batch": 164, "index": 6, "reason": "friendly_action_per_op_cost_buff_trigger_not_implemented"},
    {"card_id": "sustained_pressure", "name_zh": "持续施压", "batch": 164, "index": 7, "reason": "damage_equals_this_turn_unit_op_cost_not_implemented"},
    {"card_id": "counterattack", "name_zh": "反击", "batch": 164, "index": 8, "reason": "all_friendly_veteran_buff_and_random_fight_not_implemented"},
    {"card_id": "detailed_recon", "name_zh": "周密侦察", "batch": 164, "index": 9, "reason": "cost_reduction_and_draw_and_reduce_not_implemented"},
    {"card_id": "claim_objective", "name_zh": "夺取目标", "batch": 164, "index": 10, "reason": "this_turn_per_op_cost_buff_trigger_not_implemented"},
]
VANILLA_BATCH_164: set[str] = set()

# Batch 165: current raw CARD_INDEX 1651-1660.
BATCH_165 = {
    "anders_army": [
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="order"),
        Effect(op="damage_hq", target="owner", params={"amount": 2, "self": True}, trigger="order"),
    ],
    "6th_infantry_brigade": [
        Effect(op="set_operation_cost", target="source", params={"amount": 0}, trigger="deploy"),
    ],
    # 1653 93rd_messina: off-deck-friendly cost aura not implemented -> skipped.
    # 1654 regia_marina: draw-highest-cost not implemented -> skipped.
    # 1655 cruiser_scouts: suppress + forecast + conditional intelligence not implemented -> skipped.
    # 1656 imperial_research: choice not implemented -> skipped.
    # 1657 out_of_the_sun: friendly-air op + conditional-weather attack not implemented -> skipped.
    # 1658 shinyo_motorboats: lose-slot + damage-per-lost-slot not implemented -> skipped.
    # 1659 special_attack: lose-slot + grant-death not implemented -> skipped.
    # 1660 238th_regiment: conditional-slot double-damage passive not implemented -> skipped.
}

SKIPPED_BATCH_165 = [
    {"card_id": "93rd_messina", "name_zh": "墨西拿第 93 团", "batch": 165, "index": 3, "reason": "off_deck_friendly_cost_aura_not_implemented"},
    {"card_id": "regia_marina", "name_zh": "意大利皇家海军", "batch": 165, "index": 4, "reason": "draw_highest_cost_not_implemented"},
    {"card_id": "cruiser_scouts", "name_zh": "巡洋舰侦察机", "batch": 165, "index": 5, "reason": "suppress_and_forecast_and_conditional_intelligence_not_implemented"},
    {"card_id": "imperial_research", "name_zh": "帝国研发", "batch": 165, "index": 6, "reason": "choice_not_implemented"},
    {"card_id": "out_of_the_sun", "name_zh": "逆光攻击", "batch": 165, "index": 7, "reason": "friendly_air_op_and_conditional_weather_attack_not_implemented"},
    {"card_id": "shinyo_motorboats", "name_zh": "震洋特攻摩托艇", "batch": 165, "index": 8, "reason": "lose_slot_and_damage_per_lost_slot_not_implemented"},
    {"card_id": "special_attack", "name_zh": "特攻", "batch": 165, "index": 9, "reason": "lose_slot_and_grant_death_not_implemented"},
    {"card_id": "238th_regiment", "name_zh": "步兵第二百三十八联队", "batch": 165, "index": 10, "reason": "conditional_slot_double_damage_passive_not_implemented"},
]
VANILLA_BATCH_165: set[str] = set()

# Batch 166: current raw CARD_INDEX 1661-1665 (raw ends at 1665).
BATCH_166 = {
    # 1661 38th_independent: cannot-attack/move + friendly-copy-count passive + K-loss copy trigger not implemented -> skipped.
    # 1662 78th_yongsan: enemy-K-slot-difference attack aura not implemented -> skipped.
    # 1663 kawanishi_h8k: friendly-forecast draw trigger + deploy forecast not implemented -> skipped.
    # 1664 murase_battalion: friendly-K-loss K-gain trigger not implemented -> skipped.
    # 1665 raaf_walrus: deploy forecast + turn-end veteran not implemented -> skipped.
}

SKIPPED_BATCH_166 = [
    {"card_id": "38th_independent", "name_zh": "独立混成第三十八旅团", "batch": 166, "index": 1, "reason": "cannot_attack_move_and_friendly_copy_count_passive_and_k_loss_copy_trigger_not_implemented"},
    {"card_id": "78th_yongsan", "name_zh": "步兵第七十八联队", "batch": 166, "index": 2, "reason": "enemy_k_slot_difference_attack_aura_not_implemented"},
    {"card_id": "kawanishi_h8k", "name_zh": "H8K 二式大艇", "batch": 166, "index": 3, "reason": "friendly_forecast_draw_trigger_and_deploy_forecast_not_implemented"},
    {"card_id": "murase_battalion", "name_zh": "村濑大队", "batch": 166, "index": 4, "reason": "friendly_k_loss_k_gain_trigger_not_implemented"},
    {"card_id": "raaf_walrus", "name_zh": "RAAF 海象", "batch": 166, "index": 5, "reason": "deploy_forecast_and_turn_end_veteran_not_implemented"},
]
VANILLA_BATCH_166: set[str] = set()

# Batch 167: first-100 补注册（此前被 skip 的有描述卡，现可用现有 op/condition 表达）。
BATCH_167 = {
    # 20 from_the_deep「敌方单位部署时，将其消灭。」反制指令
    "from_the_deep": [
        Effect(op="destroy", target="specified", trigger="deploy"),
    ],
    # 24 lurking_danger「抽 2 张反制。」
    "lurking_danger": [
        Effect(op="draw_filtered", target="owner", params={"card_type": "counterorder", "amount": 2}, trigger="order"),
    ],
    # 25 missing「单位进军时，将其消灭。」反制指令
    "missing": [
        Effect(op="destroy", target="specified", trigger="move"),
    ],
    # 28 retaliation「友方总部受到伤害后，对敌方总部造成同等伤害。」反制指令
    "retaliation": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount_from": "own_hq_damaged_amount"}, trigger="hq_defense_gain"),
    ],
    # 34 heinkel_he_219「部署：与 1 个敌方单位战斗。」
    "heinkel_he_219": [
        Effect(op="fight", target="specified", trigger="deploy"),
    ],
    # 39 eastern_front_bound「使所有友方山地单位获得 +1+1，抽 1 张山地单位。」
    "eastern_front_bound": [
        Effect(op="buff", target="friendly_alpine_units", params={"attack": 1, "defense": 1}, trigger="order"),
        Effect(op="draw_filtered", target="owner", params={"card_type": "infantry", "keyword": "alpine", "amount": 1}, trigger="order"),
    ],
    # 44 pact_of_steel「双方玩家抽 1 张牌，弃掉花费更低的那张，再重复三次。」
    "pact_of_steel": [
        Effect(op="both_players_twice", target="all", params={"draw": 1, "discard_lower_cost": True, "repeat": 3}, trigger="order"),
    ],
    # 45 soul_of_old_japan「从 3 张随机日本精英单位中选择 1 张加入手牌。」
    "soul_of_old_japan": [
        Effect(op="choose_random_card_to_hand", trigger="order",
               params={"nation": "Japan", "rarity": "elite", "count": 3, "pick": 1, "auto": True}),
    ],
    # 56 mito_regiment「亡计：对敌方总部造成 2 点伤害。」
    "mito_regiment": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 2}, trigger="death"),
    ],
    # 58 b5n_kate「友方弃 1 张牌时，对所有敌方目标造成 1 点伤害。」
    "b5n_kate": [
        Effect(op="damage", target="enemy_all_units", params={"amount": 1}, trigger="friendly_discard"),
    ],
    # 60 p1y_ginga「被弃掉时，对所有敌方目标造成 1 点伤害。部署：对所有敌方目标造成 1 点伤害。」
    "p1y_ginga": [
        Effect(op="damage", target="enemy_all_units", params={"amount": 1}, trigger="friendly_discard", condition={"discarded_self": True}),
        Effect(op="damage", target="enemy_all_units", params={"amount": 1}, trigger="deploy"),
    ],
    # 62 ki21_sally「被弃掉时，抽 2 张牌。」
    "ki21_sally": [
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="friendly_discard", condition={"discarded_self": True}),
    ],
    # 66 red_banner「消灭 1 个友方单位。随机召集 1 个花费高 2 点的相同国家单位。」
    "red_banner": [
        Effect(op="destroy", target="friendly_others", trigger="order"),
        Effect(op="add_token", trigger="order",
               params={"pool": {"nation": "{destroyed_nation}", "cost_offset": 2, "is_unit": True},
                       "add_to_board": True, "line": "friendly_support", "count": 1, "auto": True}),
    ],
    # 68 reserves「将 2 张轻步兵加入手牌，此前每使用过 1 张预备役，额外加入 1 张。」
    "reserves": [
        Effect(op="add_token", trigger="order",
               params={"card": {"id": "light_infantry", "name": "轻步兵", "type": "infantry",
                                "cost": 1, "attack": 1, "defense": 1},
                       "add_to_hand": True, "count": "{2+own_reserves_played}"}),
    ],
    # 69 scorched_earth「使所有单位的行动花费为 4。」
    "scorched_earth": [
        Effect(op="set_operation_cost", target="all_units", params={"amount": 4}, trigger="order"),
    ],
    # 70 siberian_transfer「召集 1 个 T-34 1942，友方回合结束时，将其消灭。」
    "siberian_transfer": [
        Effect(op="add_token", trigger="order",
               params={"card": {"id": "t34_1942", "name": "T-34 1942", "type": "tank",
                                "cost": 3, "attack": 3, "defense": 2},
                       "add_to_board": True, "line": "friendly_front", "count": 1,
                       "end_of_turn_destroy": "this"}),
    ],
    # 73 ural_factories「消灭 1 个友方单位。随机召集 1 个花费高 1 点的相同国家单位。」
    "ural_factories": [
        Effect(op="destroy", target="friendly_others", trigger="order"),
        Effect(op="add_token", trigger="order",
               params={"pool": {"nation": "{destroyed_nation}", "cost_offset": 1, "is_unit": True},
                       "add_to_board": True, "line": "friendly_support", "count": 1, "auto": True}),
    ],
    # 74 a20b「每有 1 个友方美国单位，具有 -1 花费。」静态光环
    "a20b": [
        Effect(op="cost_mod_aura", target="source", params={"amount": -1, "per": "friendly_usa_unit"}, trigger="static"),
    ],
    # 63 sendai_regiment「部署：移除 1 个敌方单位，直到本单位离开战场。」
    "sendai_regiment": [
        Effect(op="exile_until_source_leaves", target="specified", trigger="deploy"),
    ],
    # 75 bp43_armored_train「无法攻击。友方回合结束时，将 1 个轻步兵召集至同一阵线。」
    "bp43_armored_train": [
        Effect(op="grant", target="source", params={"ability": "cannot_attack"}, trigger="deploy"),
        Effect(op="add_token", trigger="turn_end",
               params={"card": {"id": "light_infantry", "name": "轻步兵", "type": "infantry",
                                "cost": 1, "attack": 1, "defense": 1},
                       "add_to_board": True, "line": "{source_line}", "count": 1}),
    ],
    # 76 b4_203mm_howitzer「使受到本单位伤害的单位具有 -3 攻击力，直到回合结束。」
    "b4_203mm_howitzer": [
        Effect(op="add_temporary_attack", target="damaged_by_source", params={"amount": -3}, trigger="damage_dealt"),
    ],
    # 80 iosef_stalin_ii「被返回手中时，召集 1 个复制。」
    "iosef_stalin_ii": [
        Effect(op="add_token", trigger="return_to_hand",
               params={"card": {"id": "iosef_stalin_ii", "name": "IS-2", "type": "tank",
                                "cost": 10, "attack": 8, "defense": 8},
                       "add_to_board": True, "line": "friendly_support", "count": 1}),
    ],
    "katyusha": [
        Effect(op="damage", target="attack_target", params={"amount_from": "random_0_1"}, trigger="attack"),
    ],
    # 91 111th_indian_brigade「友方总部获得防御力时，额外获得 1 点。」
    "111th_indian_brigade": [
        Effect(op="heal_hq", target="own_hq", params={"amount": 1}, trigger="hq_defense_gain"),
    ],
    # 92 17_pounder「部署：压制 1 个敌方单位。若是坦克，抽 1 张牌。」
    # 17_pounder 已在 BATCH_2 注册，此处不重复（否则部署双倍抽牌）
    "17_pounder": [],
}

SKIPPED_BATCH_167: list[dict] = []
VANILLA_BATCH_167: set[str] = set()

# Batch 200: 卡池顺序 101~200 段补注册（此前被 skip 的有描述卡，现可用现有 op/condition 表达）。
BATCH_200 = {
    # 101 matilda_mk_ii「压制受到本单位伤害的单位。」
    "matilda_mk_ii": [
        Effect(op="suppress", target="specified", trigger="damage_dealt", condition={"damaged_by_self": True}),
    ],
    # 102 french_75「每回合，友方部署第一个单位时，使其获得 +1+1。」
    "french_75": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 1}, trigger="friendly_deploy", condition={"first_deploy_this_turn": True}),
    ],
    # 103 hotchkiss_h35「友方非法国单位部署时，获得 +1 攻击力。」
    "hotchkiss_h35": [
        Effect(op="buff", target="source", params={"attack": 1}, trigger="friendly_deploy", condition={"deployed_not_france": True}),
    ],
    # 106 2e_rmt「友方回合开始时，使所有友方非法国单位获得 +1+1。」
    "2e_rmt": [
        Effect(op="buff", target="friendly_non_french_units", params={"attack": 1, "defense": 1}, trigger="turn_start"),
    ],
    # 109 km_admiral_hipper「将 1 个单位返回手牌。下个敌方回合开始时，敌方无法增加指挥点槽或抽牌。」
    "km_admiral_hipper": [
        Effect(op="return_to_hand", target="specified", trigger="order"),
        Effect(op="enemy_turn_lock", target="enemy", params={"no_draw": True, "no_k_slot": True}, trigger="order"),
    ],
    # 110 airstrike「敌方单位部署时，将其返回手牌。敌方随机弃 1 张牌。」反制指令
    "airstrike": [
        Effect(op="return_to_hand", target="specified", trigger="deploy"),
        Effect(op="random_discard", target="enemy", params={"count": 1}, trigger="deploy"),
    ],
    # 115 blitzkrieg「使前线所有友方单位获得 +3 攻击力和 -1 行动花费，直到回合结束。」
    "blitzkrieg": [
        Effect(op="add_temporary_buff", target="friendly_front_units", params={"attack": 3, "operation_cost": -1}, trigger="order"),
    ],
    # 116 breakthrough「对 1 个单位造成 3 点伤害。若其被消灭，使所有友方单位具有 -1 行动花费，直到回合结束。」
    "breakthrough": [
        Effect(op="damage", target="specified", params={"amount": 3}, trigger="order"),
        Effect(op="add_temporary_buff", target="friendly_units_except_infantry", params={"operation_cost": -1}, trigger="order", condition={"target_destroyed_by_this": True}),
    ],
    # 117 careless_talk「敌方单位部署时，对其造成 3 点伤害。」反制指令
    "careless_talk": [
        Effect(op="damage", target="specified", params={"amount": 3}, trigger="deploy"),
    ],
    # 118 combined_arms「友方单位每有一种单位类型，使 1 个友方坦克获得一次 +1+1。」
    "combined_arms": [
        Effect(op="buff", target="friendly_tanks_except_source", params={"attack_from": "own_distinct_type_count", "defense_from": "own_distinct_type_count"}, trigger="order"),
    ],
    # 119 dive_bombing「对 1 个敌方单位造成 1 点伤害。使其攻击力为 0，直到下个友方回合开始。」
    "dive_bombing": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="order"),
        Effect(op="set_attack", target="specified", params={"amount": 0}, trigger="order", condition={"damaged_by_this": True}),
    ],
    # 121 encirclement「召集前线 1 个花费不大于 3 的友方单位的复制，使其获得闪击。」
    "encirclement": [
        Effect(op="copy_friendly_front", target="specified", params={"max_cost": 3, "grant_abilities": ["blitz"]}, trigger="order"),
    ],
    # 122 enigma「抽数张牌，直到友方手牌数与敌方相同。」
    "enigma": [
        Effect(op="draw_until_hand_equal", target="owner", trigger="order"),
    ],
    # 123 arming_the_resistance「对 1 个单位造成 5 点伤害。将等同于溢出伤害的"抵抗"加入敌方卡组。」
    "arming_the_resistance": [
        Effect(op="damage", target="specified", params={"amount": 5}, trigger="order"),
        Effect(op="add_card_to_deck", target="opponent", params={"card": {"id": "resistance_b", "name": "抵抗", "type": "order", "rarity": None, "token": True, "cost": 0}, "count_from": "overflow_damage"}, trigger="order"),
    ],
    # 126 western_allies「将卡组顶的 1 张非法国单位加入支援阵线。」
    "western_allies": [
        Effect(op="deploy_deck_top", target="owner", params={"nation_exclude": "France", "line": "friendly_support"}, trigger="order"),
    ],
    # 128 sabotage「从敌方 3 张手牌中选择 1 张并弃掉，将 1 张复制加入友方手牌。」
    "sabotage": [
        Effect(op="discard_enemy_choice_copy", target="enemy_hand", params={"count": 3, "pick": 1}, trigger="order"),
    ],
    # 132 48e_rgiment_dinfanterie「本单位不具有动员时，具有守护。」
    "48e_rgiment_dinfanterie": [
        Effect(op="grant", target="source", params={"ability": "guard"}, trigger="static", condition={"source_lacks_mobilize": True}),
    ],
    # 133 b26_groupe_bretagne「每回合，友方使用的第一张指令会对敌方总部造成等同于其花费的伤害。」
    "b26_groupe_bretagne": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount_from": "order_cost"}, trigger="first_order", condition={"first_order_this_turn": True}),
    ],
    # 134 char_b1_bis「部署：若是本回合部署的第一个单位，获得闪击。」
    "char_b1_bis": [
        Effect(op="grant", target="source", params={"ability": "blitz"}, trigger="deploy", condition={"first_deploy_this_turn": True}),
    ],
    # 135 dewoitine_d_520「对空军造成的伤害 +2。」
    "dewoitine_d_520": [
        Effect(op="attack_bonus_vs", target="source", params={"vs": "air", "amount": 2}, trigger="attack"),
    ],
    # 143 reichsbank「下个友方回合，获得 5 个指挥点，无法使用指令。」
    "reichsbank": [
        Effect(op="next_turn_bonus", target="owner", params={"k": 5, "no_orders": True}, trigger="order"),
    ],
    # 147 141_gebirgsjger「无法被敌方指令指向。」
    "141_gebirgsjger": [
        Effect(op="grant", target="source", params={"ability": "无法被指向"}, trigger="static"),
    ],
    # 148 158_nachschub「一回合一次，友方回合中消灭敌方单位时，获得 2 个指挥点。」
    "158_nachschub": [
        Effect(op="add_k", target="owner", params={"amount": 2}, trigger="unit_destroyed", condition={"destroyed_by_friendly": True, "once_per_turn": True}),
    ],
    # 149 15_cm_autokanone「友方单位部署时，对敌方总部造成 1 点伤害。」
    "15_cm_autokanone": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 1}, trigger="friendly_deploy"),
    ],
    # 154 3_fallschirmjger「友方回合开始时，同一阵线每有 1 个坦克，获得一次 +1 攻击力。」
    "3_fallschirmjger": [
        Effect(op="buff", target="source", params={"attack_from": "same_line_tank_count"}, trigger="turn_start"),
    ],
    # 156 88_mm_flak「对空军和坦克造成双倍伤害。」
    "88_mm_flak": [
        Effect(op="double_damage_vs_tank", target="source", trigger="attack", condition={"target_is_tank": True}),
        Effect(op="attack_bonus_vs", target="source", params={"vs": "air", "amount_from": "attack"}, trigger="attack", condition={"target_is_air": True}),
    ],
    # 157 greif「其他友方坦克具有 -1 行动花费。」
    "greif": [
        Effect(op="add_operation_cost", target="friendly_tanks_except_source", params={"amount": -1}, trigger="static"),
    ],
    # 158 arado_ar_196「部署：若友方单位数不大于敌方单位，抽 1 张指令。」
    "arado_ar_196": [
        Effect(op="draw_filtered", target="owner", params={"card_type": "order", "amount": 1}, trigger="deploy", condition={"own_units_le_enemy": True}),
    ],
    # 160 dornier_do_217「本单位消灭 1 个单位时，敌方随机弃 1 张牌。」
    "dornier_do_217": [
        Effect(op="random_discard", target="enemy_hand", params={"amount": 1}, trigger="unit_destroyed", condition={"destroyed_by_self": True}),
    ],
    # 161 rush_production「本回合，友方德国单位部署时，使其获得 +2-1。」
    "rush_production": [
        Effect(op="buff", target="specified", params={"attack": 2, "defense": -1}, trigger="friendly_deploy", condition={"deployed_germany": True}),
    ],
    # 163 spoils_of_war「从卡组顶 3 张牌中选择 1 张并抽取，将其余 2 张置于卡组底。」
    "spoils_of_war": [
        Effect(op="draw_top_choice", target="owner", params={"count": 3, "pick": 1}, trigger="order"),
    ],
    # 164 stranglehold「敌方部署单位时，失去剩余指挥点。」反制指令
    "stranglehold": [
        Effect(op="set_k", target="enemy", params={"amount": 0}, trigger="deploy"),
    ],
    # 169 u48「下个敌方回合中，敌方无法部署单位。」
    "u48": [
        Effect(op="enemy_turn_lock", target="enemy", params={"no_deploy": True}, trigger="order"),
    ],
    # 171 exploit_the_gap「若前线有友方单位，从卡组顶 3 张单位中选择 1 张，使其获得闪击且花费为 0，将其余 2 张置于卡组底。」
    "exploit_the_gap": [
        Effect(op="draw_top_choice", target="owner", params={"count": 3, "pick": 1, "is_unit": True, "grant_abilities": ["blitz"], "set_cost": 0}, trigger="order", condition={"own_front_exists": True}),
    ],
    # 172 pursuit「使 1 个单位撤退。本回合，使所有友方单位具有 -1 行动花费。」
    "pursuit": [
        Effect(op="retreat", target="specified", trigger="order"),
        Effect(op="add_temporary_buff", target="own_unit", params={"operation_cost": -1}, trigger="order"),
    ],
    # 173 afrika_korps「从 3 张随机德军精英单位中选择 1 张加入手牌。」
    "afrika_korps": [
        Effect(op="choose_random_card_to_hand", trigger="order",
               params={"nation": "Germany", "rarity": "elite", "count": 3, "pick": 1, "auto": True}),
    ],
    # 182 henschel_hs_126「部署：指向 1 个友方坦克，同一阵线每有一种非坦克类型，使其获得一次 +1+1。」
    "henschel_hs_126": [
        Effect(op="buff", target="specified", params={"attack_from": "same_line_distinct_non_tank_types", "defense_from": "same_line_distinct_non_tank_types"}, trigger="deploy"),
    ],
    # 185 sd_kfz_222「相邻陆军具有 +1 攻击力。」
    "sd_kfz_222": [
        Effect(op="buff", target="adjacent_units", params={"attack": 1}, trigger="static"),
    ],
    # 187 stug_iiig「本单位的伤害无视重甲。」
    "stug_iiig": [
        Effect(op="ignore_heavy_armor", target="source", trigger="attack"),
    ],
    # 189 tiger_ih「无法被压制。」
    "tiger_ih": [
        Effect(op="grant", target="source", params={"ability": "无法被抑制"}, trigger="static"),
    ],
    # 190 tiger_ie「无法被敌方指令指向。」
    "tiger_ie": [
        Effect(op="grant", target="source", params={"ability": "无法被指向"}, trigger="static"),
    ],
    # 191 wirbelwind「本单位在前线时，敌方空军进入战场时会被压制。」
    "wirbelwind": [
        Effect(op="suppress", target="specified", trigger="enemy_deploy", condition={"target_is_air": True, "source_on_front": True}),
    ],
    # 193 panzer_iiig「钳击：无法被压制。」
    "panzer_iiig": [
        Effect(op="grant", target="source", params={"ability": "无法被抑制"}, trigger="static"),
    ],
    # 194 wespe「若有友方坦克，具有 +1 攻击力。」
    "wespe": [
        Effect(op="buff", target="source", params={"attack": 1}, trigger="static", condition={"own_tank_exists": True}),
    ],
    # 195 blohm_voss_bv_138「友方反制触发时，抽 1 张牌。」
    "blohm_voss_bv_138": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="counter_triggered"),
    ],
    # 199 ju_87_b_stuka「本单位对敌方总部造成伤害时，敌方随机弃 1 张牌。」
    "ju_87_b_stuka": [
        Effect(op="random_discard", target="enemy_hand", params={"amount": 1}, trigger="damage_dealt", condition={"target_is_hq": True, "damaged_by_self": True}),
    ],
    # 200 marder_iii_h「友方单位消灭 1 个敌方单位时，抽 1 张单位。」
    "marder_iii_h": [
        Effect(op="draw_filtered", target="owner", params={"card_type": "infantry", "type_in": ["infantry", "tank", "artillery", "fighter", "bomber"], "amount": 1}, trigger="unit_destroyed", condition={"destroyed_by_friendly": True}),
    ],
}

SKIPPED_BATCH_200: list[dict] = [
    {"card_id": "m_s_406", "name_zh": "莫拉纳-索尼耶 M.S.406", "batch": 200, "index": 7, "reason": "no_description"},
    {"card_id": "1_infantry_regiment", "name_zh": "第 1 步兵团", "batch": 200, "index": 50, "reason": "no_description"},
    {"card_id": "8_fallschirmjger", "name_zh": "第 8 空降猎兵团", "batch": 200, "index": 75, "reason": "no_description"},
    {"card_id": "3_7cm_flak_37", "name_zh": "自行高炮 37 型", "batch": 200, "index": 76, "reason": "no_description"},
    {"card_id": "980_volksgrenadier", "name_zh": "第 980 国民掷弹兵团", "batch": 200, "index": 79, "reason": "no_description"},
    {"card_id": "henschel_hs_123", "name_zh": "Hs 123", "batch": 200, "index": 81, "reason": "no_description"},
    {"card_id": "jagdpanther", "name_zh": "猎豹", "batch": 200, "index": 84, "reason": "no_description"},
    {"card_id": "junkers_ju_188_e", "name_zh": "Ju 188 E 复仇者", "batch": 200, "index": 96, "reason": "no_description"},
    {"card_id": "junkers_ju_88_a", "name_zh": "Ju 88 A", "batch": 200, "index": 97, "reason": "no_description"},
]

VANILLA_BATCH_200: set[str] = set()



# Batch 300: 卡池顺序 201~300 段补注册（此前被 skip 的有描述卡，现可用现有 op/condition 表达）。
BATCH_300 = {
    # 202 pak_36「敌方坦克部署时，对其造成 1 点伤害。」
    "pak_36": [
        Effect(op="damage", target="specified", params={"amount": 1}, trigger="enemy_deploy", condition={"deployed_is_tank": True}),
    ],
    # 204 panther_g「无法被敌方指令指向。」
    "panther_g": [
        Effect(op="grant", target="source", params={"ability": "无法被指向"}, trigger="static"),
    ],
    # 205 panther_a「进军时，下个敌方回合开始时，敌方无法抽牌。」
    "panther_a": [
        Effect(op="cancel_order", target="enemy", params={"no_draw": True}, trigger="move"),
    ],
    # 206 59_panzergrenadier「本单位能在同一回合移动并攻击。」
    "59_panzergrenadier": [
        Effect(op="grant", target="source", params={"ability": "blitz"}, trigger="static"),
    ],
    # 207 panzer_iiil「友方单位每有一种非坦克类型，具有 +1 攻击力。」
    "panzer_iiil": [
        Effect(op="buff", target="source", params={"attack_from": "own_distinct_non_tank_type_count"}, trigger="static"),
    ],
    # 209 panzer_iiih「部署：从卡组顶的 3 张牌中选择 1 张并抽取，将其余 2 张置于卡组底。」
    "panzer_iiih": [
        Effect(op="draw_top_choice", target="owner", params={"count": 3, "pick": 1}, trigger="deploy"),
    ],
    # 212 panzer_iiie「其他友方闪击坦克具有 +2 攻击力。」
    "panzer_iiie": [
        Effect(op="buff", target="friendly_tanks_except_source", params={"attack": 2}, trigger="static", condition={"target_is_blitz": True}),
    ],
    # 215 panzer_iic「友方单位升为老兵时，使其获得 +2+1。」
    "panzer_iic": [
        Effect(op="buff", target="specified", params={"attack": 2, "defense": 1}, trigger="veteran"),
    ],
    # 219 mediterranean_raid「对 1 个单位造成 2 点伤害。若友方单位数大于敌方单位，改为造成 4 点伤害。」
    "mediterranean_raid": [
        Effect(op="damage", target="specified", params={"amount": 4}, trigger="order", condition={"own_units_gt_enemy": True}),
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order", condition={"own_units_gt_enemy": False}),
    ],
    # 220 code_of_bushido「选择并弃 1 张空军，消灭 1 个攻击力不大于 5 的单位。」
    "code_of_bushido": [
        Effect(op="discard_filtered", target="owner_hand", params={"type_in": ["fighter", "bomber"], "amount": 1}, trigger="order"),
        Effect(op="destroy", target="specified", trigger="order", condition={"target_attack_le_5": True}),
    ],
    # 221 elusive_force「下个敌方回合中，敌方无法使用指令。」
    "elusive_force": [
        Effect(op="cancel_order", target="enemy", params={"no_orders": True}, trigger="order"),
    ],
    # 222 home_defense「友方总部防御力不大于 10 时，花费为 4。召集 1 个"三式中战车"和 1 个"D3A2 九九舰爆"。」
    "home_defense": [
        Effect(op="add_token", target="owner", params={"count": 1, "card": {"id": "type3_chi_nu", "name": "三式中战车", "type": "tank", "rarity": None, "token": True, "cost": 5, "attack": 5, "defense": 5}}, trigger="order"),
        Effect(op="add_token", target="owner", params={"count": 1, "card": {"id": "aichi_d3a2", "name": "D3A2 九九舰爆", "type": "bomber", "rarity": None, "token": True, "cost": 3, "attack": 3, "defense": 2}}, trigger="order"),
    ],
    # 223 honor「使 1 个友方单位获得 +4+4。回合结束时，将其消灭。」
    "honor": [
        Effect(op="buff", target="specified_friendly", params={"attack": 4, "defense": 4}, trigger="order"),
        Effect(op="destroy", target="last_buffed", trigger="turn_end"),
    ],
    # 224 imperial_decree「使本回合下个友方伤害指令造成的伤害 +1。」
    "imperial_decree": [
        Effect(op="next_damage_bonus", target="owner", params={"amount": 1, "orders_only": True}, trigger="order"),
    ],
    # 225 imperial_strength「弃掉双方所有激活的反制，对敌方总部造成 2 点伤害。」
    "imperial_strength": [
        Effect(op="cancel_order", target="all", params={"counters": True}, trigger="order"),
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 2}, trigger="order"),
    ],
    # 226 isolation「移除 1 个单位，下个友方回合开始时，将其返回战场。」
    "isolation": [
        Effect(op="exile_until_source_leaves", target="specified", trigger="order"),
    ],
    # 227 lightning_conquest「本回合，所有友方步兵具有免疫，且能在同一回合移动并攻击。」
    "lightning_conquest": [
        Effect(op="grant", target="friendly_infantry", params={"ability": "blitz"}, trigger="order"),
        Effect(op="immune_this_turn", target="friendly_infantry", trigger="order"),
    ],
    # 228 naval_supply_run「使所有友方单位获得 +2+1。下个友方回合开始时，随机弃 1 张牌。」
    "naval_supply_run": [
        Effect(op="buff", target="own_unit", params={"attack": 2, "defense": 1}, trigger="order"),
        Effect(op="random_discard", target="owner", params={"count": 1}, trigger="friendly_discard"),
    ],
    # 229 spirit_of_rome「友方总部防御力每大于敌方总部 1 点，使 1 个友方步兵获得一次 +1+1。」
    "spirit_of_rome": [
        Effect(op="buff", target="friendly_infantry", params={"attack_from": "own_hq_defense_gt_enemy_diff", "defense_from": "own_hq_defense_gt_enemy_diff"}, trigger="order"),
    ],
    # 232 186th_folgore「友方山地单位部署时，使其获得闪击。」
    "186th_folgore": [
        Effect(op="grant", target="specified", params={"ability": "blitz"}, trigger="friendly_deploy", condition={"deployed_is_alpine": True}),
    ],
    # 233 39th_bologna_regiment「若在手牌中，友方单位被消灭时，获得 +1 花费。」
    "39th_bologna_regiment": [
        Effect(op="hand_cost_mod", target="owner_hand_cards", params={"card_ids": ["39th_bologna_regiment"], "amount": 1}, trigger="unit_destroyed", condition={"friendly_destroyed": True}),
    ],
    # 235 savoia_cavalleria「也算作是坦克。」
    "savoia_cavalleria": [
        Effect(op="grant", target="source", params={"ability": "也算坦克"}, trigger="static"),
    ],
    # 236 obice_da_7513「所有友方山地单位能在同一回合中移动并攻击。」
    "obice_da_7513": [
        Effect(op="grant", target="friendly_alpine_units", params={"ability": "blitz"}, trigger="static"),
    ],
    # 237 savoiamarchetti_sm_79「部署：触发 1 个友方单位的非指向部署。」
    "savoiamarchetti_sm_79": [
        Effect(op="trigger_deploy", target="specified_friendly", trigger="deploy"),
    ],
    # 241 75mm_field_artillery「本单位攻击时，对相邻敌方目标造成 1 点伤害。」
    "75mm_field_artillery": [
        Effect(op="damage_adjacent_enemies", target="source", params={"amount": 1}, trigger="attack"),
    ],
    # 242 a6m3_zeke「所有敌方反制具有 +2 花费。」
    "a6m3_zeke": [
        Effect(op="hand_cost_mod", target="enemy_hand_cards", params={"counterorders": True, "amount": 2}, trigger="static"),
    ],
    # 243 aichi_d3a2「每有 1 个其他友方"D3A 九九舰爆"，具有 +2 攻击力。」
    "aichi_d3a2": [
        Effect(op="buff", target="source", params={"attack_from": "same_name_count_x2"}, trigger="static"),
    ],
    # 244 akita_regiment「亡计：随机对 1 个敌方目标造成 2 点伤害。」
    "akita_regiment": [
        Effect(op="damage", target="random_enemy", params={"amount": 2}, trigger="death"),
    ],
    # 245 c6n_saiun「在支援阵线时，无法被陆军攻击。双方反制无法触发。」
    "c6n_saiun": [
        Effect(op="grant", target="source", params={"ability": "无法被陆军攻击"}, trigger="static"),
        Effect(op="cancel_order", target="all", params={"counters": True}, trigger="static"),
    ],
    # 246 m6a1_seiran「友方指令造成的伤害 +1。」
    "m6a1_seiran": [
        Effect(op="add_temporary_buff", target="owner", params={"attack_bonus_orders": 1}, trigger="static"),
    ],
    # 247 g4m1_betty「被弃掉时，改为加入支援阵线。部署：随机弃 1 张牌。」
    "g4m1_betty": [
        Effect(op="discard_to_board", target="source", params={"line": "friendly_support"}, trigger="friendly_discard", condition={"discarded_self": True}),
        Effect(op="random_discard", target="enemy_hand", params={"amount": 1}, trigger="deploy"),
    ],
}

SKIPPED_BATCH_300: list[dict] = [
    {"card_id": "me_bf_109_e", "name_zh": "Bf 109 E", "batch": 300, "index": 1, "reason": "no_description"},
    {"card_id": "panzer_iiij", "name_zh": "三号坦克 J 型", "batch": 300, "index": 10, "reason": "no_description"},
    {"card_id": "panzer_iia", "name_zh": "二号坦克 A 型", "batch": 300, "index": 12, "reason": "no_description"},
    {"card_id": "panzer_ivg", "name_zh": "四号坦克 G 型", "batch": 300, "index": 14, "reason": "no_description"},
    {"card_id": "3rd_alpini_regiment", "name_zh": "第 3 山地团", "batch": 300, "index": 26, "reason": "no_description"},
    {"card_id": "41st_bicycle_regiment", "name_zh": "马来银轮部队", "batch": 300, "index": 30, "reason": "no_description"},
    {"card_id": "6th_infantry_regiment", "name_zh": "步兵第六联队", "batch": 300, "index": 31, "reason": "no_description"},
]

VANILLA_BATCH_300: set[str] = set()

# Batch 400: raw CARD_INDEX 301-400 (KARDS 基础包第 4 批).
BATCH_400 = {
    # 303 j1n1_gekko「友方指令造成的伤害 +1。」
    "j1n1_gekko": [
        Effect(op="order_damage_aura", target="owner", params={"amount": 1}, trigger="static"),
    ],
    # 305 kagoshima_regiment「双方总部无法获得防御力。」
    "kagoshima_regiment": [
        Effect(op="no_hq_gain", target="all", trigger="static"),
    ],
    # 313 1st_signal_regiment「其他友方单位被消灭时，对敌方总部造成 1 点伤害。」
    "1st_signal_regiment": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 1}, trigger="friendly_death",
               condition={"not_self": True}),
    ],
    # 322 f1m2_pete「在支援阵线时，无法被陆军攻击。」
    "f1m2_pete": [
        Effect(op="grant", target="source", params={"ability": "support_immune_infantry"}, trigger="static"),
    ],
    # 326 frontal_assault「使所有友方"轻步兵"获得 +1+2。若没有友方"轻步兵"，将 2 张"轻步兵"加入手牌。」
    "frontal_assault": [
        Effect(op="buff", target="own_name_units", params={"attack": 1, "defense": 2, "name": "轻步兵"}, trigger="order"),
        Effect(op="add_token", trigger="order",
               params={"card": {"id": "light_infantry", "name": "轻步兵", "type": "infantry",
                                "cost": 1, "attack": 1, "defense": 1},
                       "count": 2},
               condition={"own_light_infantry_exists": False}),
    ],
    # 327 barrage「抉择：本回合，使所有敌方单位具有 -4 攻击力 或 对 1 个陆军造成 2 点伤害。」
    "barrage": [
        Effect(op="add_temporary_attack", target="enemy_all_units", params={"amount": -4}, trigger="order", condition={"choice": 0}),
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="order", condition={"choice": 1, "target_is_ground": True}),
    ],
    # 332 juggernaut「使 1 个友方坦克或步兵获得 +2+1。回合结束时，若其当回合没有攻击，将其消灭。」
    "juggernaut": [
        Effect(op="buff", target="specified_friendly", params={"attack": 2, "defense": 1}, trigger="order",
               condition={"target_type_in": ["infantry", "tank"]}),
        Effect(op="destroy", target="last_buffed", trigger="turn_end",
               condition={"target_not_attacked": True}),
    ],
    # 335 final_push「使 1 个友方单位获得 +3 攻击力。友方回合结束时，将其消灭。」
    "final_push": [
        Effect(op="buff", target="specified_friendly", params={"attack": 3, "defense": 0}, trigger="order"),
        Effect(op="destroy", target="last_buffed", trigger="turn_end"),
    ],
    # 338 men_of_steel「抉择：使所有友方单位获得 +1 重甲 或 将 1 张"铁锤"加入手牌。」
    "men_of_steel": [
        Effect(op="grant", target="own_unit", params={"ability": "重甲"}, trigger="order", condition={"choice": 0}),
        Effect(op="add_token", trigger="order",
               params={"card": {"id": "the_hammer", "name": "铁锤", "type": "order",
                                "cost": 3, "attack": 0, "defense": 0},
                       "count": 1},
               condition={"choice": 1}),
    ],
    # 339 mobile_defense「召集 2 个"T-70"。下个友方回合结束时，将其消灭。」
    "mobile_defense": [
        Effect(op="add_token", trigger="order",
               params={"card": {"id": "t70_card", "name": "T-70", "type": "tank",
                                "cost": 2, "attack": 2, "defense": 2},
                       "add_to_board": True, "line": "friendly_front", "count": 2,
                       "end_of_turn_destroy": "next_friendly"}),
    ],
    # 340 mother_russia「将每张本回合被消灭的友方苏联单位的复制加入手牌。」
    "mother_russia": [
        Effect(op="copy_destroyed_to_hand", target="owner", params={"count": 1}, trigger="unit_destroyed",
               condition={"destroyed_friendly_soviet": True}),
    ],
    # 342 night_witches「将 3 张"波-2-II"加入手牌。」
    "night_witches": [
        Effect(op="add_token", trigger="order",
               params={"card": {"id": "polikarpov_po2ii", "name": "波-2-II", "type": "bomber",
                                "cost": 1, "attack": 1, "defense": 2},
                       "count": 3}),
    ],
    # 343 no_retreat「使 1 个单位获得："无法撤退或被抑制。"」
    "no_retreat": [
        Effect(op="grant", target="specified", params={"ability": "无法撤退或被抑制"}, trigger="order"),
    ],
    # 346 parade「抽 1 张单位，将 1 张复制加入手牌。」
    "parade": [
        Effect(op="draw_unit_copy", target="owner", params={"count": 1}, trigger="order"),
        Effect(op="copy_last_drawn_to_hand", target="owner", trigger="order"),
    ],
    # 347 shibata_regiment 已在 BATCH_35 注册，此处不重复（否则 3 倍伤害）
    "shibata_regiment": [],
    # 349 aichi_d3a1「亡计：若是敌方回合，召集 1 个"D3A2 九九舰爆"。」
    "aichi_d3a1": [
        Effect(op="add_token", trigger="death",
               params={"card": {"id": "aichi_d3a2", "name": "D3A2 九九舰爆", "type": "bomber",
                                "cost": 3, "attack": 3, "defense": 2},
                       "add_to_board": True, "line": "friendly_support", "count": 1},
               condition={"enemy_turn": True}),
    ],
    # 351 type_94_tk「部署：将 1 张"偷袭"加入手牌。」
    "type_94_tk": [
        Effect(op="add_token", trigger="deploy",
               params={"card": {"id": "surprise_attack", "name": "偷袭", "type": "order",
                                "cost": 1, "attack": 0, "defense": 0},
                       "count": 1}),
    ],
    # 353 type_1_chihe「友方回合中，具有 +4 攻击力。」
    "type_1_chihe": [
        Effect(op="buff", target="source", params={"attack": 4, "defense": 0}, trigger="static",
               condition={"own_turn": True}),
    ],
    # 354 type_3_chinu「在支援阵线时，具有伏击和守护。」
    "type_3_chinu": [
        Effect(op="grant", target="source", params={"ability": "伏击"}, trigger="static"),
        Effect(op="grant", target="source", params={"ability": "守护"}, trigger="static"),
    ],
    # 358 type_93「其他友方单位具有 +1 攻击力。」
    "type_93": [
        Effect(op="buff", target="friendly_others", params={"attack": 1, "defense": 0}, trigger="static"),
    ],
    # 359 type_95_hago「双方使用指令时，对其总部造成 1 点伤害。」
    "type_95_hago": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 1}, trigger="friendly_order"),
        Effect(op="damage_hq", target="own_hq", params={"amount": 1}, trigger="enemy_order"),
    ],
    # 360 type_96_aa_gun「敌方空军进入战场时，使其防御力为 1。亡计：抽 1 张牌。」
    "type_96_aa_gun": [
        Effect(op="set_defense", target="specified", params={"amount": 1}, trigger="enemy_deploy",
               condition={"deployed_is_air": True}),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="death"),
    ],
    # 361 type_97_chiha「所有友方步兵具有 +1 攻击力。」
    "type_97_chiha": [
        Effect(op="buff", target="friendly_infantry", params={"attack": 1, "defense": 0}, trigger="static"),
    ],
    # 362 type_98_keni「本回合，此前若有其他友方单位攻击过，具有 +1 攻击力。」
    "type_98_keni": [
        Effect(op="add_temporary_attack", target="source", params={"amount": 1}, trigger="attack",
               condition={"own_other_attacked_this_turn": True}),
    ],
    # 367 ki83「友方回合开始时，友方抽 1 张牌，敌方抽 2 张牌。」
    "ki83": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="turn_start"),
        Effect(op="draw", target="opponent", params={"amount": 2}, trigger="turn_start"),
    ],
    # 378 10th_guards_regiment「无法撤退或被抑制。」
    "10th_guards_regiment": [
        Effect(op="grant", target="source", params={"ability": "无法撤退或被抑制"}, trigger="static"),
    ],
    # 379 329th_engineer_battalion「其他友方单位被消灭时，使友方总部获得 +2 防御力。」
    "329th_engineer_battalion": [
        Effect(op="heal_hq", target="own_hq", params={"amount": 2}, trigger="unit_destroyed",
               condition={"friendly_destroyed": True, "not_self": True}),
    ],
    # 380 1271st_rifles「部署：将 1 张"预备役"加入手牌。」
    "1271st_rifles": [
        Effect(op="add_token", trigger="deploy",
               params={"card": {"id": "reserves", "name": "预备役", "type": "order",
                                "cost": 1, "attack": 0, "defense": 0},
                       "count": 1}),
    ],
    # 381 13th_rifle_regiment「亡计：随机将 1 张苏联步兵加入手牌。」
    "13th_rifle_regiment": [
        Effect(op="choose_random_card_to_hand", target="owner",
               params={"nation": "Soviet", "card_type": "infantry", "count": 1, "auto": True}, trigger="death"),
    ],
    # 384 321st_rifle_regiment「亡计：召集 1 个"轻步兵"。」
    "321st_rifle_regiment": [
        Effect(op="add_token", trigger="death",
               params={"card": {"id": "light_infantry", "name": "轻步兵", "type": "infantry",
                                "cost": 1, "attack": 1, "defense": 1},
                       "add_to_board": True, "line": "friendly_support", "count": 1}),
    ],
    # 391 6th_airborne「部署：召集 1 个"T-34 1942"，友方回合结束时，将其消灭。」
    "6th_airborne": [
        Effect(op="add_token", trigger="deploy",
               params={"card": {"id": "t34_1942", "name": "T-34 1942", "type": "tank",
                                "cost": 3, "attack": 3, "defense": 2},
                       "add_to_board": True, "line": "friendly_front", "count": 1,
                       "end_of_turn_destroy": "this"}),
    ],
    # 392 15th_motor_rifles「敌方回合中，友方总部具有免疫。」（引擎 damage/damage_hq 分支特判，无需注册）
    "jade_division": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="friendly_order",
               condition={"used_card_nation": "Japan"}),
        Effect(op="grant", target="source", params={"ability": "守护"}, trigger="friendly_order",
               condition={"used_card_nation": "Japan", "own_attack_ge": 10}),
    ],
    # 356 type_88_aa_gun「空军与本单位交战后，将其压制。」（引擎 attack_unit 特判，无需注册）
    # 357 type_89_chiro「总部获得防御力时，改为受到等量伤害。」（引擎 heal_hq/set_hq_defense 特判，无需注册）
    # 394 756th_regiment「本单位攻击并消灭 1 个单位后，溢出的伤害会转移到敌方总部。」（引擎 attack_unit 特判，无需注册）
}

SKIPPED_BATCH_400: list[dict] = [
    {"card_id": "ki61ii_tony", "name_zh": "Ki-61 三式战改 飞燕", "batch": 400, "index": 10, "reason": "enemy_end_turn_k_spend_deploy_not_implemented"},
    {"card_id": "144th_infantry_regiment", "name_zh": "步兵第百四十四联队", "batch": 400, "index": 11, "reason": "lost_friendly_k_slot_count_damage_not_implemented"},
    {"card_id": "counter_offensive", "name_zh": "反击攻势", "batch": 400, "index": 33, "reason": "wounded_count_buff_not_implemented"},
    {"card_id": "mud", "name_zh": "泥泞", "batch": 400, "index": 41, "reason": "next_enemy_turn_ground_attack_lockout_not_implemented"},
    {"card_id": "no_surrender", "name_zh": "决不投降", "batch": 400, "index": 44, "reason": "light_infantry_token_spawn_until_full_not_implemented"},
    {"card_id": "34th_guards", "name_zh": "近卫步兵第 34 团", "batch": 400, "index": 85, "reason": "hand_cost_reduction_on_friendly_hq_damage_not_implemented"},
    {"card_id": "35th_rifle_regiment", "name_zh": "步兵第 35 团", "batch": 400, "index": 86, "reason": "conditional_deploy_cost_zero_not_implemented"},
    {"card_id": "3rd_guards_regiment", "name_zh": "近卫步兵第 3 团", "batch": 400, "index": 87, "reason": "no_description"},
    {"card_id": "554th_rifle_regiment", "name_zh": "步兵第 554 团", "batch": 400, "index": 90, "reason": "no_description"},
]

VANILLA_BATCH_400: set[str] = set()

# Batch 500: raw CARD_INDEX 401-500 补注册（BATCH_41~50 已覆盖 18 张，此批补齐其余有描述卡）.
BATCH_500 = {
    # 401 1st_rifles「亡计：召集 1 个“摩托化步兵第 2 师”。」
    "1st_rifles": [
        Effect(op="add_token", trigger="death",
               params={"card": {"id": "2nd_rifles", "name": "摩托化步兵第 2 师", "type": "infantry",
                                "cost": 3, "attack": 3, "defense": 4},
                       "add_to_board": True, "line": "friendly_front", "count": 1}),
    ],
    # 403 veteran_pilots「抉择：使 1 个苏联空军获得 +1+2 或 在本回合具有免疫。」
    "veteran_pilots": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 2}, trigger="order",
               condition={"choice": 0}),
        Effect(op="immune_this_turn", target="specified", params={}, trigger="order",
               condition={"choice": 1}),
    ],
    # 406 workers_unite「弃掉所有“轻步兵”。每弃 1 张，获得 1 个指挥点并抽 1 张牌。」
    "workers_unite": [
        Effect(op="discard_name_cards", target="owner", params={"name": "轻步兵"}, trigger="order"),
        Effect(op="add_k", target="owner", params={"amount": "{discarded_count}"}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": "{discarded_count}"}, trigger="order"),
    ],
    # 408 conscripts「每有 1 个敌方单位，将 1 张“预备役”洗入卡组。抽 1 张牌。」
    "conscripts": [
        Effect(op="add_card_to_deck", target="owner",
               params={"card": {"id": "reserves", "name": "预备役", "type": "order",
                                "cost": 1}, "count": 1}, trigger="order"),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    # 409 heroes_of_the_soviet_union「从 3 张随机苏联精英单位中选择 1 张加入手牌。」
    "heroes_of_the_soviet_union": [
        Effect(op="choose_random_card_to_hand", target="owner",
               params={"nation": "Soviet", "rarity": "Elite", "card_type": "unit",
                       "count": 1, "auto": True}, trigger="order"),
    ],
    # 411 tractor_factories「召集 2 个“T-34 1942”。」
    "tractor_factories": [
        Effect(op="add_token", trigger="order",
               params={"card": {"id": "t34_1942", "name": "T-34 1942", "type": "tank",
                                "cost": 5, "attack": 5, "defense": 5},
                       "add_to_board": True, "line": "friendly_front", "count": 2}),
    ],
    # 412 ura「本回合，使所有友方苏联单位具有 +3 攻击力，溢出的伤害会转移到敌方总部。」
    "ura": [
        Effect(op="add_temporary_buff", target="friendly_nation_units",
               params={"attack": 3, "nation": "Soviet"}, trigger="order"),
        Effect(op="grant", target="friendly_nation_units",
               params={"ability": "overflow_damage_to_hq"}, trigger="order"),
    ],
    # 413 confusion「控制 1 个花费不大于 3 的敌方单位，直到回合结束。」
    "confusion": [
        Effect(op="grant", target="specified", params={"ability": "temp_control_this_turn"},
               trigger="order", condition={"target_cost_le": 3}),
    ],
    # 414 a20b「每有 1 个友方美国单位，具有 -1 费用。」
    "a20b": [
        Effect(op="hand_cost_mod", target="source",
               params={"amount": -1, "per_own_us_unit": True}, trigger="static"),
    ],
    # 415 bp43_armored_train「无法攻击。友方回合结束时，将 1 个“轻步兵”召集至同一阵线。」
    "bp43_armored_train": [
        Effect(op="add_token", trigger="turn_end",
               params={"card": {"id": "light_infantry", "name": "轻步兵", "type": "infantry",
                                "cost": 1, "attack": 1, "defense": 1},
                       "add_to_board": True, "line": "source_line", "count": 1},
               condition={"own_turn": True}),
    ],
    # 416 b4_203mm_howitzer「使受到本单位伤害的单位具有 -3 攻击力，直到回合结束。」
    "b4_203mm_howitzer": [
        Effect(op="add_temporary_attack", target="specified", params={"amount": -3},
               trigger="damage_dealt", condition={"damaged_by_self": True}),
    ],
    # 420 iosef_stalin_ii「被返回手中时，召集 1 个复制。」（引擎 return_to_hand 特判，无需注册）
    # 421 i15_chaika「亡计：召集 1 个“伊-16 毛驴”。」
    "i15_chaika": [
        Effect(op="add_token", trigger="death",
               params={"card": {"id": "i16_ishak", "name": "伊-16 毛驴", "type": "fighter",
                                "cost": 2, "attack": 2, "defense": 2},
                       "add_to_board": True, "line": "friendly_support", "count": 1}),
    ],
    # 423 katyusha「本单位攻击时，额外造成 0-1 点伤害。」
    "katyusha": [
        Effect(op="damage", target="specified", params={"amount": 1},
               trigger="attack", condition={"random_0_1": True}),
    ],
    # 424 503rd_motors「部署：使所有友方“轻步兵”获得 +1+1。」
    "503rd_motors": [
        Effect(op="buff", target="friendly_nation_units",
               params={"attack": 1, "defense": 1, "nation": "Soviet", "name": "轻步兵"},
               trigger="deploy"),
    ],
    # 426 kv1_1941「敌方每抽 1 张牌，对其总部造成 2 点伤害。」
    "kv1_1941": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 2}, trigger="enemy_draw"),
    ],
    # 427 kv2「友方单位的重甲也降低指令伤害。」
    "kv2": [
        Effect(op="grant", target="own_unit", params={"ability": "heavy_armor_reduces_order_damage"},
               trigger="static"),
    ],
    # 429 37_mm_antiaircraft_gun「所有敌方空军具有 +2 行动花费。」
    "37_mm_antiaircraft_gun": [
        Effect(op="add_temporary_buff", target="enemy_air", params={"operation_cost": 2},
               trigger="static"),
    ],
    # 431 mig_3「触发敌方反制时，若在手牌中，获得 -2 费用。」
    "mig_3": [
        Effect(op="hand_cost_mod", target="source", params={"amount": -2},
               trigger="enemy_counter"),
    ],
    # 435 shturmovik_il2m「本单位攻击并消灭 1 个单位后，溢出的伤害会转移到敌方总部。」
    "shturmovik_il2m": [
        Effect(op="grant", target="source", params={"ability": "overflow_damage_to_hq"},
               trigger="static"),
    ],
    # 438 su85「友方苏联坦克攻击时，使友方总部获得 +3 防御力。」
    "su85": [
        Effect(op="heal_hq", target="own_hq", params={"amount": 3}, trigger="friendly_attack",
               condition={"attacker_is_tank": True, "attacker_nation": "Soviet"}),
    ],
    # 440 t34_1942_b「回合结束时，消灭本单位。」
    # t34_1942_b-1（原 t34_1942_b）「回合结束时，消灭本单位。」——衍生牌
    "t34_1942_b-1": [
        Effect(op="destroy", target="source", params={"unsuppressable": True}, trigger="turn_end",
               condition={"own_turn": True}),
    ],
    # 441 t3485「被敌方指令指向时，抽 1 张牌。」
    "t3485": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="enemy_order",
               condition={"targeted_by_enemy_order": True}),
    ],
    # 442 ot34「对步兵和总部造成双倍伤害。」
    "ot34": [
        Effect(op="grant", target="source", params={"ability": "double_damage_vs_infantry_hq"},
               trigger="static"),
    ],
    # 444 t70_b-1（原 t70_b）「下个友方回合结束时，消灭本单位。」——衍生牌
    "t70_b-1": [
        Effect(op="destroy", target="source", params={"unsuppressable": True}, trigger="turn_end",
               condition={"own_turn": True, "next_friendly_turn_end": True}),
    ],
    # 448 1005th_rifles「被敌方指令指向时，抽 1 张牌。」
    "1005th_rifles": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="enemy_order",
               condition={"targeted_by_enemy_order": True}),
    ],
    # 451 retribution_l「友方单位被消灭时，随机消灭 1 个敌方单位。」
    "retribution_l": [
        Effect(op="destroy", target="random_enemy", params={}, trigger="unit_destroyed",
               condition={"friendly_destroyed": True, "not_self": True}),
    ],
    # 452 garrison「友方回合开始时，若上回合没有被攻击，对敌方总部造成 1 点伤害。」
    "garrison": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 1}, trigger="turn_start",
               condition={"own_turn": True, "not_attacked_last_turn": True}),
    ],
    # 453 outrage「开发 1 张“惩戒”。」
    "outrage": [
        Effect(op="forecast", target="owner",
               params={"card": {"id": "retribution_k", "name": "惩戒", "type": "order",
                                "cost": 1}}, trigger="order"),
    ],
    # 454 179th_tomahawks_vet「友方回合开始时，随机消灭 1 个敌方单位。」
    "179th_tomahawks_vet": [
        Effect(op="destroy", target="random_enemy", params={}, trigger="turn_start",
               condition={"own_turn": True}),
    ],
    # 455 22nd_marines_vet「若卡组顶是海军牌，造成双倍伤害。」
    "22nd_marines_vet": [
        Effect(op="grant", target="source", params={"ability": "double_damage_if_deck_top_navy"},
               trigger="static"),
    ],
    # 456 327th_pathfinders_vet「友方回合开始时，随机使 1 个敌方单位撤退。」
    "327th_pathfinders_vet": [
        Effect(op="retreat", target="random_enemy", params={}, trigger="turn_start",
               condition={"own_turn": True}),
    ],
    # 457 47th_infantry_regiment_vet「进军时，将 1 个复制召集至相邻处。」
    "47th_infantry_regiment_vet": [
        Effect(op="copy", target="source", params={"to_board": True, "adjacent": True},
               trigger="move"),
    ],
    # 458 the_regulars_vet「升为老兵时，将 1 张“团结就是力量”加入手牌。」
    "the_regulars_vet": [
        Effect(op="add_to_hand", target="owner",
               params={"card": {"id": "unity_is_strength", "name": "团结就是力量", "type": "order",
                                "cost": 2}}, trigger="veteran"),
    ],
    # 459 brewster_f2a「在前线时，具有 +1 攻击力。」
    "brewster_f2a": [
        Effect(op="buff", target="source", params={"attack": 1}, trigger="static",
               condition={"own_front": True}),
    ],
    # 460 b24d「若有行动花费不小于 3 的友方单位，具有 -3 费用。」
    "b24d": [
        Effect(op="hand_cost_mod", target="source",
               params={"amount": -3, "condition": "own_operation_cost_ge_3_exists"},
               trigger="static"),
    ],
    # 462 cyclone_division_vet「友方回合开始时，随机将 1 张谢尔曼加入手牌，使其获得闪击。」
    "cyclone_division_vet": [
        Effect(op="add_to_hand", target="owner",
               params={"card": {"id": "m4_sherman", "name": "M4 谢尔曼", "type": "tank",
                                "cost": 4, "attack": 4, "defense": 4},
                       "grant_abilities": ["blitz"]}, trigger="turn_start",
               condition={"own_turn": True}),
    ],
    # 463 wolfhounds_vet「一回合一次，友方部署或召集步兵后，使所有友方步兵获得 +1+2。」
    "wolfhounds_vet": [
        Effect(op="buff", target="friendly_infantry", params={"attack": 1, "defense": 2},
               trigger="friendly_deploy", condition={"deployed_is_infantry": True,
                                                     "once_per_turn": True}),
    ],
    # 464 mosquito_f_mk_ii「回合结束时，转换为“蚊式 B Mk IV”。」
    "mosquito_f_mk_ii": [
        Effect(op="transform", target="source",
               params={"card": {"id": "mosquito_b_mk_iv", "name": "蚊式 B Mk IV", "type": "bomber",
                                "cost": 4, "attack": 4, "defense": 3}},
               trigger="turn_end", condition={"own_turn": True}),
    ],
    # 465 matilda_mk_iv_vet「友方回合开始时，随机压制 1 个敌方单位。」
    "matilda_mk_iv_vet": [
        Effect(op="suppress", target="random_enemy", params={}, trigger="turn_start",
               condition={"own_turn": True}),
    ],
    # 467 tank_maneuver「使 1 个友方坦克获得 +2+1。将 1 张“空中支援”加入手中。」
    "tank_maneuver": [
        Effect(op="buff", target="specified", params={"attack": 2, "defense": 1},
               trigger="order", condition={"target_is_tank": True}),
        Effect(op="add_to_hand", target="owner",
               params={"card": {"id": "air_support", "name": "空中支援", "type": "order",
                                "cost": 3}}, trigger="order"),
    ],
    # 469 contest_doctrine「开发 1 张德国中型或重型坦克。使友方总部获得：“友方坦克部署时，使其获得 +1+1。”」
    "contest_doctrine": [
        Effect(op="choose_random_card_to_hand", target="owner",
               params={"nation": "Germany", "card_type": "tank", "count": 1, "auto": True},
               trigger="order"),
        Effect(op="grant", target="own_hq",
               params={"ability": "friendly_tank_deploy_buff_1_1"}, trigger="order"),
    ],
    # 470 22nd_guards_brigade_vet「升为老兵时，对所有敌方目标造成 3 点伤害。」
    "22nd_guards_brigade_vet": [
        Effect(op="damage", target="enemy_all_units", params={"amount": 3}, trigger="veteran"),
    ],
    # 471 materials「抽 4 张牌。若在卡组中的回合数不小于 4，改为抽 8 张牌。」
    "materials": [
        Effect(op="draw", target="owner", params={"amount": 8}, trigger="order",
               condition={"turns_in_deck_ge": 4}),
        Effect(op="draw", target="owner", params={"amount": 4}, trigger="order",
               condition={"turns_in_deck_lt": 4}),
    ],
    # 472 armaments「对 1 个目标造成 4 点伤害。若在卡组中的回合数不小于 4，改为造成 8 点伤害。」
    "armaments": [
        Effect(op="damage", target="specified", params={"amount": 8}, trigger="order",
               condition={"turns_in_deck_ge": 4}),
        Effect(op="damage", target="specified", params={"amount": 4}, trigger="order",
               condition={"turns_in_deck_lt": 4}),
    ],
    # 473 sissi「消灭受到本单位对战伤害的单位。」
    "sissi": [
        Effect(op="grant", target="source", params={"ability": "destroy_damaged_by_combat"},
               trigger="static"),
    ],
    # 474 resistance_b「抽取：使用。失去 1 个指挥点。对友方总部造成 1 点伤害。压制 1 个友方单位。抽 1 张牌。」
    "resistance_b": [
        Effect(op="add_k", target="owner", params={"amount": -1}, trigger="order"),
        Effect(op="damage_hq", target="own_hq", params={"amount": 1}, trigger="order"),
        Effect(op="suppress", target="specified", params={}, trigger="order",
               condition={"target_is_friendly": True}),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="order"),
    ],
    # 475 12th_guards_mechanised_vet「升为老兵时，抽 2 张牌。」
    "12th_guards_mechanised_vet": [
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="veteran"),
    ],
    # 477 190th_guard_rifles_vet「友方回合开始时，获得冲击。」
    "190th_guard_rifles_vet": [
        Effect(op="grant", target="source", params={"ability": "blitz"}, trigger="turn_start",
               condition={"own_turn": True}),
    ],
    # 478 252nd_rifles_vet「无法被压制或被抑制。对抗陆军时，受到的对战伤害 -1。」
    "252nd_rifles_vet": [
        Effect(op="grant", target="source", params={"ability": "cannot_be_suppressed_or_inhibited"},
               trigger="static"),
        Effect(op="grant", target="source", params={"ability": "damage_reduction_vs_ground_1"},
               trigger="static"),
    ],
    # 479 266th_guard_rifles_vet「友方部署单位时，若可能，使其升为老兵。」
    "266th_guard_rifles_vet": [
        Effect(op="veteran", target="specified", params={}, trigger="friendly_deploy",
               condition={"deployed_is_unit": True}),
    ],
    # 480 269th_rifles_vet「友方坦克具有 -1 行动花费。」
    "269th_rifles_vet": [
        Effect(op="add_temporary_buff", target="own_unit",
               params={"operation_cost": -1, "type": "tank"}, trigger="static"),
    ],
    # 481 392nd_rifles_vet「所有友方受伤单位具有 +2 攻击力。」
    "392nd_rifles_vet": [
        Effect(op="buff", target="friendly_wounded_nation_units",
               params={"attack": 2}, trigger="static"),
    ],
    # 482 414th_rifles「亡计：将 1 张“步兵第 97 团”洗入卡组。抽 3 张牌，对友方总部造成 3 点伤害。」
    "414th_rifles": [
        Effect(op="add_card_to_deck", target="owner",
               params={"card": {"id": "97th_rifles", "name": "步兵第 97 团", "type": "infantry",
                                "cost": 1}, "count": 1}, trigger="death"),
        Effect(op="draw", target="owner", params={"amount": 3}, trigger="death"),
        Effect(op="damage_hq", target="own_hq", params={"amount": 3}, trigger="death"),
    ],
    # 483 bt7_1937_vet「敌方每抽 1 张牌，对其总部造成 2 点伤害。」
    "bt7_1937_vet": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 2}, trigger="enemy_draw"),
    ],
    # 484 advanced_soviet_research「抉择：将 1 张“倾斜装甲” 或 3 张“斯大林管风琴”加入手中。」
    "advanced_soviet_research": [
        Effect(op="add_to_hand", target="owner",
               params={"card": {"id": "sloped_armor", "name": "倾斜装甲", "type": "order",
                                "cost": 0}}, trigger="order", condition={"choice": 0}),
        Effect(op="add_to_hand", target="owner",
               params={"card": {"id": "stalins_organ", "name": "斯大林管风琴", "type": "order",
                                "cost": 4}, "count": 3}, trigger="order", condition={"choice": 1}),
    ],
    # 485 aerosani「对 1 个敌方陆军或总部造成 2 点伤害，对其相邻目标造成 2 点伤害。」
    "aerosani": [
        Effect(op="damage", target="specified", params={"amount": 2, "adjacent": 2},
               trigger="order", condition={"target_is_ground": True}),
    ],
    # 486 expanded_soviet_research「抉择：将 1 张“标准弹药” 或 1 张“高级苏联研发”加入手中。」
    "expanded_soviet_research": [
        Effect(op="add_to_hand", target="owner",
               params={"card": {"id": "standard_ammo", "name": "标准弹药", "type": "order",
                                "cost": 0}}, trigger="order", condition={"choice": 0}),
        Effect(op="add_to_hand", target="owner",
               params={"card": {"id": "advanced_soviet_research", "name": "高级苏联研发",
                                "type": "order", "cost": 9}}, trigger="order",
               condition={"choice": 1}),
    ],
    # 487 sloped_armor「召集 1 个“IS-2”。使其与 1 个敌方单位战斗。回合结束时，将其返回手中。」
    "sloped_armor": [
        Effect(op="add_token", trigger="order",
               params={"card": {"id": "iosef_stalin_ii", "name": "IS-2", "type": "tank",
                                "cost": 10, "attack": 8, "defense": 8},
                       "add_to_board": True, "line": "friendly_front", "count": 1,
                       "fight_enemy": True, "return_to_hand_at_turn_end": True}),
    ],
    # 488 stalins_organ「造成 8 点伤害，随机分配至所有敌方目标。」
    "stalins_organ": [
        Effect(op="damage", target="random_enemy", params={"amount": 8, "split": True},
               trigger="order"),
    ],
    # 489 standard_ammo「使手中和卡组中所有友方单位获得 -1 费用和 -1 行动花费。」
    "standard_ammo": [
        Effect(op="hand_cost_mod", target="owner",
               params={"card_type": "unit", "amount": -1}, trigger="order"),
        Effect(op="hand_cost_mod", target="owner",
               params={"card_type": "unit", "operation_cost": -1}, trigger="order"),
    ],
    # 490 216th_guards_vet「升为老兵时，使其他友方单位和友方总部获得 +3 防御力。」
    "216th_guards_vet": [
        Effect(op="buff", target="friendly_others", params={"defense": 3}, trigger="veteran"),
        Effect(op="heal_hq", target="own_hq", params={"amount": 3}, trigger="veteran"),
    ],
    # 491 511th_regiment_vet「防御力为 1 的友方步兵具有 +2 攻击力。」
    "511th_regiment_vet": [
        Effect(op="buff", target="friendly_infantry", params={"attack": 2, "defense_eq": 1},
               trigger="static"),
    ],
    # 492 641st_rifles_vet「亡计：若本回合本单位消灭过敌方单位，抽 1 张牌。」
    "641st_rifles_vet": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="death",
               condition={"destroyed_enemy_this_turn": True}),
    ],
    # 493 tupolev_tu2「友方单位升为老兵时，抽 1 张单位。」
    "tupolev_tu2": [
        Effect(op="draw", target="owner", params={"amount": 1, "only_units": True},
               trigger="veteran", condition={"not_self": True}),
    ],
    # 494 monsoon_rain「双方移除手中和/或场上 2 张花费最高的卡牌。」
    "monsoon_rain": [
        Effect(op="destroy", target="all_units", params={"cost_top": 2, "hand_top": 2},
               trigger="order"),
    ],
    # 496 thunderstorm「造成 3 点伤害，随机分配至所有敌方目标。」
    "thunderstorm": [
        Effect(op="damage", target="random_enemy", params={"amount": 3, "split": True},
               trigger="order"),
    ],
    # 497 tropical_storm「双方将所有手牌洗入卡组，抽取等同于最大洗入数量的卡牌。」
    "tropical_storm": [
        Effect(op="random_hand_to_deck_top", target="all", params={}, trigger="order"),
    ],
}

SKIPPED_BATCH_500: list[dict] = [
    {"card_id": "iosef_stalin_ii", "name_zh": "IS-2", "batch": 500, "index": 20, "reason": "return_to_hand_spawn_copy_engine_handled"},
    {"card_id": "gale", "name_zh": "狂风", "batch": 500, "index": 95, "reason": "special_weather_direction_effect_engine_handled"},
    {"card_id": "blue_sky", "name_zh": "蓝天", "batch": 500, "index": 99, "reason": "special_weather_direction_effect_engine_handled"},
    {"card_id": "bt7", "name_zh": "BT-7", "batch": 500, "index": 17, "reason": "no_description"},
    {"card_id": "4th_kuban_cossacks", "name_zh": "库班哥萨克第 4 团", "batch": 500, "index": 18, "reason": "no_description"},
    {"card_id": "i16_ishak", "name_zh": "伊-16 毛驴", "batch": 500, "index": 22, "reason": "no_description"},
    {"card_id": "kv1_1939", "name_zh": "KV-1 1939", "batch": 500, "index": 25, "reason": "no_description"},
    {"card_id": "la5", "name_zh": "拉-5", "batch": 500, "index": 28, "reason": "no_description"},
    {"card_id": "light_infantry", "name_zh": "轻步兵", "batch": 500, "index": 30, "reason": "no_description"},
    {"card_id": "petlyakov_pe2", "name_zh": "佩-2", "batch": 500, "index": 32, "reason": "no_description"},
    {"card_id": "polikarpov_po2", "name_zh": "波-2", "batch": 500, "index": 33, "reason": "no_description"},
    {"card_id": "t34_1942", "name_zh": "T-34 1942", "batch": 500, "index": 39, "reason": "no_description"},
    {"card_id": "t70", "name_zh": "T-70", "batch": 500, "index": 43, "reason": "no_description"},
    {"card_id": "hurricane_mk_iic_trop_vet", "name_zh": "飓风 Mk IIc 热带型", "batch": 500, "index": 66, "reason": "no_description"},
    {"card_id": "14th_guard_rifles_vet", "name_zh": "近卫步兵第 14 团", "batch": 500, "index": 76, "reason": "no_description"},
]

VANILLA_BATCH_500: set[str] = set()

def register_per_card_effects(engine: KardsEngine) -> None:
    """Register explicit effects for written batches."""
    try:
        from kards_engine.per_card_effects_singles import register_singles_1, register_singles_2
        register_singles_1(engine)
        register_singles_2(engine)
    except ImportError:
        pass
    for batch in (BATCH_TURN_START, BATCH_MISC, BATCH_JAPAN_INFANTRY, BATCH_LIGHT_INFANTRY, BATCH_1, BATCH_2, BATCH_3, BATCH_4, BATCH_5, BATCH_6, BATCH_7, BATCH_8, BATCH_9, BATCH_10, BATCH_11, BATCH_12, BATCH_13, BATCH_14, BATCH_15, BATCH_16, BATCH_17, BATCH_18, BATCH_19, BATCH_20, BATCH_21, BATCH_22, BATCH_23, BATCH_24, BATCH_25, BATCH_26, BATCH_27, BATCH_28, BATCH_29, BATCH_30, BATCH_31, BATCH_32, BATCH_33, BATCH_34, BATCH_35, BATCH_36, BATCH_37, BATCH_38, BATCH_39, BATCH_40, BATCH_41, BATCH_42, BATCH_43, BATCH_44, BATCH_45, BATCH_46, BATCH_47, BATCH_48, BATCH_49, BATCH_50, BATCH_51, BATCH_52, BATCH_53, BATCH_54, BATCH_55, BATCH_56, BATCH_57, BATCH_58, BATCH_59, BATCH_60, BATCH_61, BATCH_62, BATCH_63, BATCH_64, BATCH_65, BATCH_66, BATCH_67, BATCH_68, BATCH_69, BATCH_70, BATCH_71, BATCH_72, BATCH_73, BATCH_74, BATCH_75, BATCH_76, BATCH_77, BATCH_78, BATCH_79, BATCH_80, BATCH_81, BATCH_82, BATCH_83, BATCH_84, BATCH_85, BATCH_86, BATCH_87, BATCH_88, BATCH_89, BATCH_90, BATCH_91, BATCH_92, BATCH_93, BATCH_94, BATCH_95, BATCH_96, BATCH_97, BATCH_98, BATCH_99, BATCH_100, BATCH_101, BATCH_102, BATCH_103, BATCH_104, BATCH_105, BATCH_106, BATCH_107, BATCH_108, BATCH_109, BATCH_110, BATCH_111, BATCH_112, BATCH_113, BATCH_114, BATCH_115, BATCH_116, BATCH_117, BATCH_118, BATCH_119, BATCH_120, BATCH_121, BATCH_122, BATCH_123, BATCH_124, BATCH_125, BATCH_126, BATCH_127, BATCH_128, BATCH_129, BATCH_130, BATCH_131, BATCH_132, BATCH_133, BATCH_134, BATCH_135, BATCH_136, BATCH_137, BATCH_138, BATCH_139, BATCH_140, BATCH_141, BATCH_142, BATCH_143, BATCH_144, BATCH_145, BATCH_146, BATCH_147, BATCH_148, BATCH_149, BATCH_150, BATCH_151, BATCH_152, BATCH_153, BATCH_154, BATCH_155, BATCH_156, BATCH_157, BATCH_158, BATCH_159, BATCH_160, BATCH_161, BATCH_162, BATCH_163, BATCH_164, BATCH_165, BATCH_166, BATCH_167, BATCH_200, BATCH_300, BATCH_400, BATCH_500, BATCH_600, BATCH_700, BATCH_701, BATCH_702, BATCH_703, BATCH_704, BATCH_705):
        for card_id, effects in batch.items():
            engine.register_card_effects(card_id, [dict(op=e.op, target=e.target, params=dict(e.params), trigger=e.trigger, priority=e.priority, order=e.order, explicit_order=e.explicit_order, condition=dict(e.condition)) for e in effects])
    # 条件：弃掉的牌就是自己（p1y_ginga / ki21_sally）
    engine.register_condition("discarded_self", lambda source, source_owner, target, event, context, expected=True: bool(context.get("discarded") and source is not None and context.get("discarded") == getattr(source, "card_id", None)) is bool(expected))
    engine.register_condition("target_is_tank", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.type == "tank") is bool(expected))
    engine.register_condition("target_is_elite", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and str(getattr(target, "rarity", "") or "").strip().lower() == "elite") is bool(expected))
    engine.register_condition("target_is_enemy", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.owner != source_owner) is bool(expected))
    engine.register_condition("target_nation", lambda source, source_owner, target, event, context, expected=None: bool(target is not None and str(target.nation).lower() == str(expected or "").lower()))
    engine.register_condition("target_nation_in", lambda source, source_owner, target, event, context, expected=None: bool(target is not None and str(target.nation).lower() in [str(x).lower() for x in (expected or [])]))
    engine.register_condition("target_nation_not_in", lambda source, source_owner, target, event, context, expected=None: bool(target is not None and str(target.nation).lower() not in [str(x).lower() for x in (expected or [])]))
    # 轻步兵判断（tuvan_peoples_army：轻步兵 = 1 费步兵，KARDS 里轻步兵是 1 成本单位）
    def _cond_deployed_is_light_infantry(source, source_owner, target, event, context, expected=True):
        deployed = None
        if isinstance(context, dict):
            deployed = context.get("deployed_unit")
        if deployed is None and target is not None:
            deployed = target
        if deployed is None:
            return not expected
        is_inf = str(getattr(deployed, "type", "")).lower() in ("infantry", "步兵")
        is_light = int(getattr(deployed, "operation_cost", 0) or 0) <= 1
        result = bool(is_inf and is_light)
        return result if expected else (not result)
    engine.register_condition("deployed_is_light_infantry", _cond_deployed_is_light_infantry)
    # 最左/最右卡判断（the_adelaide_rifles：使用手牌最左或最右的卡）
    def _cond_used_edge_hand_card(source, source_owner, target, event, context, expected=True):
        if not isinstance(context, dict):
            return not expected
        idx = context.get("hand_index")
        hand_size = context.get("hand_size")
        if idx is None or not hand_size:
            return not expected
        result = int(idx) == 0 or int(idx) == int(hand_size) - 1
        return result if expected else (not result)
    engine.register_condition("used_edge_hand_card", _cond_used_edge_hand_card)
    # 目标防御<=3（usaaf_spitfire_mk_v：防御 3 或以下的友方飞机具有闪击）
    def _cond_target_defense_le_3(source, source_owner, target, event, context, expected=True):
        if target is None:
            return not expected
        result = int(getattr(target, "defense", 0) or 0) <= 3
        return result if expected else (not result)
    engine.register_condition("target_defense_le_3", _cond_target_defense_le_3)
    # 友方伤害判断（172nd_rifle_regiment：友方总部受到友方伤害时）
        # 目标攻击力高于来源（infantry_regiment_23：攻击攻击力更高的单位时）
    def _cond_target_attack_gt_source(source, source_owner, target, event, context, expected=True):
        if source is None or target is None:
            return not expected
        result = int(getattr(target, "attack", 0) or 0) > int(getattr(source, "attack", 0) or 0)
        return result if expected else (not result)
        # 子兵种标签判断（subtypes_has：目标带指定子兵种）
    def _cond_subtypes_has(source, source_owner, target, event, context, expected=None):
        if target is None:
            return False
        want = [str(x) for x in (expected or [])]
        have = [str(x) for x in (getattr(target, "subtypes", []) or [])]
        return any(w in have for w in want) if expected else not any(w in have for w in want)
    engine.register_condition("subtypes_has", _cond_subtypes_has)
    engine.register_condition("target_subtypes_has", _cond_subtypes_has)
    engine.register_condition("target_attack_gt_source", _cond_target_attack_gt_source)
    engine.register_condition("damaged_by_friendly", lambda source, source_owner, target, event, context, expected=True: bool((context or {}).get("by_friendly", False)) if expected else not bool((context or {}).get("by_friendly", False)))
    engine.register_condition("keyword_count_ge_2", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and len(getattr(target, "abilities", []) or []) >= 2) is bool(expected))
    engine.register_condition("keyword_count_0", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and len(getattr(target, "abilities", []) or []) == 0) is bool(expected))
    engine.register_condition("own_front_america_unit", lambda source, source_owner, target, event, context, expected=True: bool(any(u.line == FRONT and u.nation == "America" for u in engine.own_units(source_owner))) is bool(expected))
    engine.register_condition("own_infantry_exists", lambda source, source_owner, target, event, context, expected=True: bool(any(u.type == "infantry" for u in engine.own_units(source_owner))) is bool(expected))
    engine.register_condition("target_is_air", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.type in ("fighter", "bomber")) is bool(expected))
    engine.register_condition("target_is_guard", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.guard) is bool(expected))
    engine.register_condition("target_operation_zero", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.operation_cost == 0) is bool(expected))
    engine.register_condition("target_is_ground", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.type in ("infantry", "tank", "artillery")) is bool(expected))
    engine.register_condition("target_type_in", lambda source, source_owner, target, event, context, expected=None: bool(target is not None and target.type in list(expected or [])))
    engine.register_condition("target_cost_le", lambda source, source_owner, target, event, context, expected=None: bool(target is not None and int(getattr(target, "kredits", 0) or 0) <= int(expected)))
    engine.register_condition("target_is_blitz", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.blitz) is bool(expected))
    engine.register_condition("target_is_pinned", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.suppressed) is bool(expected))
    engine.register_condition("target_is_wounded", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.defense < target.max_defense) is bool(expected))
    engine.register_condition("target_attacked_this_turn", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and getattr(target, "attacked", False)) is bool(expected))
    engine.register_condition("own_hq_less_enemy", lambda source, source_owner, target, event, context, expected=True: bool(engine.players[source_owner].hq_defense < engine.players[engine.other_player(source_owner)].hq_defense) is bool(expected))
    engine.register_condition("own_hq_ge_enemy_plus5", lambda source, source_owner, target, event, context, expected=True: bool(engine.players[source_owner].hq_defense - engine.players[engine.other_player(source_owner)].hq_defense >= 5) is bool(expected))
    engine.register_condition("own_hq_gt_enemy", lambda source, source_owner, target, event, context, expected=True: bool(engine.players[source_owner].hq_defense > engine.players[engine.other_player(source_owner)].hq_defense) is bool(expected))
    engine.register_condition("own_hq_defense_le_10", lambda source, source_owner, target, event, context, expected=True: bool(engine.players[source_owner].hq_defense <= 10) is bool(expected))
    engine.register_condition("own_infantry", lambda source, source_owner, target, event, context, expected=True: bool(any(u.owner == source_owner and u.type == "infantry" for u in engine.units)) is bool(expected))
    engine.register_condition("own_front_japan", lambda source, source_owner, target, event, context, expected=True: bool(any(u.owner == source_owner and u.line == FRONT and str(u.nation).lower() == "japan" for u in engine.units)) is bool(expected))
    engine.register_condition("own_units_gt_enemy", lambda source, source_owner, target, event, context, expected=True: bool(len(engine.own_units(source_owner)) > len(engine.enemy_units(source_owner))) is bool(expected))
    engine.register_condition("own_alpine_other", lambda source, source_owner, target, event, context, expected=True: bool(any(u.owner == source_owner and (source is None or u.id != source.id) and "alpine" in [str(a).lower() for a in u.abilities] for u in engine.units)) is bool(expected))
    engine.register_condition("friendly_non_soviet", lambda source, source_owner, target, event, context, expected=True: bool(any(u.owner == source_owner and str(u.nation).lower() != "soviet" for u in engine.units)) is bool(expected))
    engine.register_condition("own_tank", lambda source, source_owner, target, event, context, expected=True: bool(any(u.owner == source_owner and u.type == "tank" for u in engine.units)) is bool(expected))
    engine.register_condition("own_hand_units_gt_enemy", lambda source, source_owner, target, event, context, expected=True: bool(sum(1 for c in engine.players[source_owner or engine.current_player].hand if c.is_unit) > sum(1 for c in engine.players[engine.other_player(source_owner or engine.current_player)].hand if c.is_unit)) is bool(expected))
    engine.register_condition("enemy_hand_units_gt_own", lambda source, source_owner, target, event, context, expected=True: bool(sum(1 for c in engine.players[engine.other_player(source_owner or engine.current_player)].hand if c.is_unit) > sum(1 for c in engine.players[source_owner or engine.current_player].hand if c.is_unit)) is bool(expected))
    engine.register_condition("target_attack_at_most_2", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.attack <= 2) is bool(expected))
    engine.register_condition("target_attack_def_le_6", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.attack + target.defense <= 6) is bool(expected))
    engine.register_condition("target_attack_gt_own_slots", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.attack > engine.players[source_owner].slots) is bool(expected))
    engine.register_condition("target_defense_le_0", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.defense <= 0) is bool(expected))
    engine.register_condition("target_attack_at_least_4", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.attack >= 4) is bool(expected))
    engine.register_condition("enemy_air", lambda source, source_owner, target, event, context, expected=True: bool(any(u.owner != source_owner and u.type in ("fighter", "bomber") for u in engine.units)) is bool(expected))
    engine.register_condition("target_no_adjacent", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and isinstance(target, Unit) and not any(u != target and u.owner == target.owner and u.line == target.line and abs((u.slot if u.slot is not None else 0) - (target.slot if target.slot is not None else 0)) == 1 for u in engine.units)) is bool(expected))
    engine.register_condition("own_hq_defense_gt_20", lambda source, source_owner, target, event, context, expected=True: bool(engine.players[source_owner].hq_defense > 20) is bool(expected))
    engine.register_condition("target_is_unit", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and isinstance(target, Unit)) is bool(expected))
    engine.register_condition("own_tank_xor_infantry", lambda source, source_owner, target, event, context, expected=True: bool(any(u.owner == source_owner and u.type == "tank" for u in engine.units) != any(u.owner == source_owner and u.type == "infantry" for u in engine.units)) is bool(expected))
    engine.register_condition("own_tank_and_infantry", lambda source, source_owner, target, event, context, expected=True: bool(any(u.owner == source_owner and u.type == "tank" for u in engine.units) and any(u.owner == source_owner and u.type == "infantry" for u in engine.units)) is bool(expected))
    engine.register_condition("enemy_blitz", lambda source, source_owner, target, event, context, expected=True: bool(any(u.owner != source_owner and u.has("blitz") for u in engine.units)) is bool(expected))
    engine.register_condition("own_units_count_le_1", lambda source, source_owner, target, event, context, expected=True: bool(len(engine.own_units(source_owner)) <= 1) is bool(expected))
    engine.register_condition("own_hand_lt_enemy", lambda source, source_owner, target, event, context, expected=True: bool(len(engine.players[source_owner].hand) < len(engine.players[engine.other_player(source_owner)].hand)) is bool(expected))
    engine.register_condition("own_mobilize", lambda source, source_owner, target, event, context, expected=True: bool(any(u.owner == source_owner and (u.has("mobilize") or u.has("动员")) for u in engine.units)) is bool(expected))
    engine.register_condition("target_defense_le_3", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.defense <= 3) is bool(expected))
    engine.register_condition("no_enemy_unit", lambda source, source_owner, target, event, context, expected=True: bool(len(engine.enemy_units(source_owner)) == 0) is bool(expected))
    engine.register_condition("target_attack_at_most_3", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.attack <= 3) is bool(expected))
    engine.register_condition("attacker_attack_gt1", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.attack > 1) is bool(expected))
    engine.register_condition("target_kredits_at_most_1", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.kredits <= 1) is bool(expected))
    engine.register_condition("target_kredits_at_most_2", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.kredits <= 2) is bool(expected))
    engine.register_condition("own_air", lambda source, source_owner, target, event, context, expected=True: bool(any(u.owner == source_owner and u.type in ("fighter", "bomber") for u in engine.units)) is bool(expected))
    engine.register_condition("target_is_support", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.line in (FRIENDLY_SUPPORT, ENEMY_SUPPORT)) is bool(expected))
    engine.register_condition("target_is_mobilize", lambda source, source_owner, target, event, context, expected=True: bool(source is not None and source.has("mobilize")) is bool(expected))
    engine.register_condition("first_order", lambda source, source_owner, target, event, context, expected=True: bool((context or {}).get("first_order", False)) is bool(expected))
    engine.register_condition("own_front", lambda source, source_owner, target, event, context, expected=True: bool(any(u.owner == source_owner and u.line == FRONT for u in engine.units)) is bool(expected))
    engine.register_condition("own_front_us", lambda source, source_owner, target, event, context, expected=True: bool(any(u.owner == source_owner and u.line == FRONT and str(u.nation).lower() == "america" for u in engine.units)) is bool(expected))
    engine.register_condition("target_is_front", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.line == FRONT) is bool(expected))
    engine.register_condition("front_empty", lambda source, source_owner, target, event, context, expected=True: bool(not any(u.line == FRONT for u in engine.units)) is bool(expected))
    engine.register_condition("unit_turns_started_at_least", lambda source, source_owner, target, event, context, expected=True: bool(source is not None and engine.turn - source.deployed_turn + 1 >= int(expected if expected is not True else 3)))
    engine.register_condition("own_hq_defense_at_least_30", lambda source, source_owner, target, event, context, expected=True: bool(engine.players[source_owner].hq_defense >= 30) is bool(expected))
    engine.register_condition("own_guard", lambda source, source_owner, target, event, context, expected=True: bool(any(u.owner == source_owner and u.guard for u in engine.units)) is bool(expected))
    engine.register_condition("target_is_veteran", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and (target.has("veteran") or target.has("老兵"))) is bool(expected))
    engine.register_condition("own_bomber_atk_ge_5", lambda source, source_owner, target, event, context, expected=True: bool(any(u.owner == source_owner and u.type == "bomber" and u.attack >= 5 for u in engine.units)) is bool(expected))
    engine.register_condition("own_units_count_ge_3", lambda source, source_owner, target, event, context, expected=True: bool(len(engine.own_units(source_owner)) >= 3) is bool(expected))
    engine.register_condition("target_is_suppressed_or_inhibited", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and (target.suppressed or target.inhibited)) is bool(expected))
    engine.register_condition("target_is_mountain", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and (target.has("mountain") or target.has("山地") or target.has("alpine"))) is bool(expected))
    engine.register_condition("own_order_used_this_turn", lambda source, source_owner, target, event, context, expected=True: bool(engine.players[source_owner].first_order_used) is bool(expected))
    engine.register_condition("own_hq_defense_gt", lambda source, source_owner, target, event, context, expected=True: bool((engine.players[source_owner or engine.current_player].hq_defense if hasattr(engine.players[source_owner or engine.current_player], "hq_defense") else 0) > expected))
    engine.register_condition("own_light_infantry_exists", lambda source, source_owner, target, event, context, expected=True: bool([u for u in engine.own_units(source_owner or engine.current_player) if u.card_id == "light_infantry"]) is bool(expected))
    engine.register_condition("own_reserves_played_this_game", lambda source, source_owner, target, event, context, expected=True: bool(int(engine.global_state.get("reserves_played", 0))) is bool(expected))
    engine.register_condition("own_turn", lambda source, source_owner, target, event, context, expected=True: bool(engine.current_player == source_owner) is bool(expected))
    engine.register_condition("enemy_turn", lambda source, source_owner, target, event, context, expected=True: bool(engine.current_player != source_owner) is bool(expected))
    engine.register_condition("own_deployed_this_turn", lambda source, source_owner, target, event, context, expected=True: bool(int(getattr(engine.players[source_owner], "deployed_this_turn", 0) or 0) > 0) is bool(expected))
    engine.register_condition("own_k_ge_2", lambda source, source_owner, target, event, context, expected=True: bool(engine.players[source_owner].k >= 2) is bool(expected))
    engine.register_condition("target_is_hq", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target in engine.players.values()) is bool(expected))
    engine.register_condition("target_attack_ge_4", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.attack >= 4) is bool(expected))
    engine.register_condition("other_own_attack_ge_4", lambda source, source_owner, target, event, context, expected=True: bool(any(u.attack >= 4 for u in engine.own_units(source_owner) if source is None or u.id != source.id)) is bool(expected))
    engine.register_condition("target_attack_lt_defense", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.attack < target.defense) is bool(expected))
    engine.register_condition("own_k_ge_5", lambda source, source_owner, target, event, context, expected=True: bool(engine.players[source_owner].k >= 5) is bool(expected))
    engine.register_condition("own_air_exists", lambda source, source_owner, target, event, context, expected=True: bool(any(u.type in ("fighter", "bomber") for u in engine.own_units(source_owner))) is bool(expected))
    # ---- BATCH_200 / BATCH_300 条件 ----
    # 部署的单位是法国以外国家（hotchkiss_h35）/ 是德国（rush_production）
    def _deployed_unit(ctx):
        uid = ctx.get("deployed") or ctx.get("deployed_id")
        if not uid:
            return None
        try:
            return engine.get_unit(str(uid))
        except KeyError:
            return None
    engine.register_condition("deployed_not_france", lambda source, source_owner, target, event, context, expected=True: bool((lambda u: u is not None and str(u.nation).lower() != "france")(_deployed_unit(context or {}))) is bool(expected))
    engine.register_condition("deployed_germany", lambda source, source_owner, target, event, context, expected=True: bool((lambda u: u is not None and str(u.nation).lower() == "germany")(_deployed_unit(context or {}))) is bool(expected))
    engine.register_condition("deployed_is_tank", lambda source, source_owner, target, event, context, expected=True: bool((lambda u: u is not None and u.type == "tank")(_deployed_unit(context or {}))) is bool(expected))
    # 本回合第一个部署的单位
    engine.register_condition("first_deploy_this_turn", lambda source, source_owner, target, event, context, expected=True: bool(int(getattr(engine.players[source_owner], "deployed_this_turn", 0) or 0) <= 1) is bool(expected))
    # 本回合第一张指令（order 触发时 first_order_used 尚未置位 → 当前这张就是第一张）
    engine.register_condition("first_order_this_turn", lambda source, source_owner, target, event, context, expected=True: bool(not engine.players[source_owner].first_order_used) is bool(expected))
    # 伤害来源是自己（matilda_mk_ii / ju_87_b_stuka）
    engine.register_condition("damaged_by_self", lambda source, source_owner, target, event, context, expected=True: bool(source is not None and isinstance(target, Unit) and context.get("cause") in ("attack", "damage")) is bool(expected))
    engine.register_condition("damaged_by_this", lambda source, source_owner, target, event, context, expected=True: bool(source is not None and isinstance(target, Unit)) is bool(expected))
    # 伤害后目标被消灭（hudson_mk_iii：本单位消灭 1 个单位后）
    def _cond_killed_by_this(source, source_owner, target, event, context, expected=True):
        if not isinstance(context, dict):
            return not expected
        return bool(context.get("killed")) is bool(expected)
    engine.register_condition("killed_by_this", _cond_killed_by_this)
    # 目标被这次伤害消灭（breakthrough / dive_bombing）
    engine.register_condition("target_destroyed_by_this", lambda source, source_owner, target, event, context, expected=True: bool(isinstance(target, Unit) and (target.defense <= 0 or target.id not in [u.id for u in engine.units])) is bool(expected))
    # 消灭来源（dornier_do_217）/ 友方消灭（marder_iii_h / 158_nachschub）
    engine.register_condition("destroyed_by_self", lambda source, source_owner, target, event, context, expected=True: bool((context or {}).get("killer") is not None and getattr(context.get("killer"), "id", "") == getattr(source, "id", "")) is bool(expected))
    engine.register_condition("destroyed_by_friendly", lambda source, source_owner, target, event, context, expected=True: bool((context or {}).get("killer") is not None and getattr(context.get("killer"), "owner", "") == source_owner and (source is None or getattr(context.get("killer"), "id", "") != getattr(source, "id", ""))) is bool(expected))
    # 前线有友方单位（exploit_the_gap）
    engine.register_condition("own_front_exists", lambda source, source_owner, target, event, context, expected=True: bool(any(u.line == FRONT for u in engine.own_units(source_owner))) is bool(expected))
    # 有友方坦克（wespe）
    engine.register_condition("own_tank_exists", lambda source, source_owner, target, event, context, expected=True: bool(any(u.type == "tank" for u in engine.own_units(source_owner))) is bool(expected))
    # 友方单位数不大于敌方（arado_ar_196）
    engine.register_condition("own_units_le_enemy", lambda source, source_owner, target, event, context, expected=True: bool(len(engine.own_units(source_owner)) <= len(engine.enemy_units(source_owner))) is bool(expected))
    # 本身不具有动员（48e_rgiment_dinfanterie）
    engine.register_condition("source_lacks_mobilize", lambda source, source_owner, target, event, context, expected=True: bool(source is not None and not (source.has("mobilize") or source.has("动员"))) is bool(expected))
    # 山地单位（186th_folgore / obice_da_7513）
    engine.register_condition("deployed_is_alpine", lambda source, source_owner, target, event, context, expected=True: bool((lambda u: u is not None and (u.has("alpine") or "alpine" in (u.abilities or [])))(_deployed_unit(context or {}))) is bool(expected))
    engine.register_condition("target_is_alpine", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and isinstance(target, Unit) and (target.has("alpine") or "alpine" in (target.abilities or []))) is bool(expected))
    # 目标攻击力不大于 5（code_of_bushido）
    engine.register_condition("target_attack_le_5", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and isinstance(target, Unit) and int(getattr(target, "attack", 0) or 0) <= 5) is bool(expected))
    # 目标本回合被本效果加过 buff（honor 回合结束消灭）
    engine.register_condition("buffed_by_this", lambda source, source_owner, target, event, context, expected=True: bool(isinstance(target, Unit) and (str(getattr(target, "last_buff_by", "")) == str(getattr(source, "id", "")) or str((getattr(target, "extra", {}) or {}).get("last_buff_by_card", "")) == str(source.card_id if source else (context or {}).get("card_id", "")))) is bool(expected))
    # 被消灭的是友方单位（39th_bologna_regiment）
    engine.register_condition("friendly_destroyed", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and getattr(target, "owner", "") == source_owner) is bool(expected))
    # 每有 1 个其他友方同名单位（aichi_d3a2）
    engine.register_condition("same_name_count_x2", lambda source, source_owner, target, event, context, expected=True: bool(source is not None and sum(1 for u in engine.own_units(source_owner) if u.name == source.name and u.id != source.id) >= 1) is bool(expected))
    # 敌方部署的是空军（wirbelwind）
    engine.register_condition("target_is_air", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and isinstance(target, Unit) and target.type in ("fighter", "bomber")) is bool(expected))
    # ============ BATCH_400 新增条件 ============
    # 攻击者是空军（type_88_aa_gun 交战压制已在引擎特判，此处给条件用）
    engine.register_condition("attacker_is_air", lambda source, source_owner, target, event, context, expected=True: bool(isinstance(target, Unit) and target.type in ("fighter", "bomber")) is bool(expected))
    # 本回合其他友方单位攻击过（type_98_keni）
    engine.register_condition("own_other_attacked_this_turn", lambda source, source_owner, target, event, context, expected=True: bool(any(u.id != (source.id if source else "") and getattr(u, "attacked", False) for u in engine.own_units(source_owner))) is bool(expected))
    # 攻击力不小于 N（jade_division：>=10 获得守护）
    engine.register_condition("own_attack_ge", lambda source, source_owner, target, event, context, expected=10: bool(source is not None and int(getattr(source, "attack", 0) or 0) >= int(expected)) is bool(expected))
    # 友方使用的卡是国家（jade_division：日本牌）
    engine.register_condition("used_card_nation", lambda source, source_owner, target, event, context, expected=None: bool(str((context or {}).get("card", None) and getattr(context.get("card"), "nation", "") or "").lower() == str(expected or "").lower()))
    # 本回合被消灭的友方苏联单位（mother_russia：复制加入手牌）
    engine.register_condition("destroyed_friendly_soviet", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and getattr(target, "owner", "") == source_owner and str(getattr(target, "nation", "")).lower() == "soviet") is bool(expected))
    # 敌方部署的是空军（type_96_aa_gun：防御力为 1）
    engine.register_condition("deployed_is_air", lambda source, source_owner, target, event, context, expected=True: bool((lambda u: u is not None and isinstance(u, Unit) and u.type in ("fighter", "bomber"))(_deployed_unit(context or {}))) is bool(expected))
    # ============ BATCH_600 新增条件 ============
    # 手牌数不大于 N（cedar_division_vet：没有手牌时额外抽 2）
    engine.register_condition("own_hand_count_le", lambda source, source_owner, target, event, context, expected=0: bool(len(engine.players[source_owner].hand) <= int(expected if expected is not True else 0)))
    # 攻击力与防御力之和不大于 N（fifth_ohio）
    engine.register_condition("target_sum_le", lambda source, source_owner, target, event, context, expected=6: bool(target is not None and isinstance(target, Unit) and int(getattr(target, "attack", 0) or 0) + int(getattr(target, "defense", 0) or 0) <= int(expected)) is bool(expected))
    # ============ BATCH_500 新增条件 ============
    # 下个友方回合结束（t70_b：部署后经过的第一个友方回合结束）
    engine.register_condition("next_friendly_turn_end", lambda source, source_owner, target, event, context, expected=True: bool(source is not None and int(getattr(source, "deployed_turn", 0) or 0) < int(engine.turn) and engine.current_player == source_owner) is bool(expected))
    # ============ 补注册：每回合一次（158_nachschub 等用到但一直没注册，条件恒 False 导致卡死）
    if not hasattr(engine, "_once_per_turn_seen"):
        engine._once_per_turn_seen: set[tuple[str, int]] = set()

    def _cond_once_per_turn(source, source_owner, target, event, context, expected=True):
        if source is None:
            return not expected
        key = (str(getattr(source, "card_id", "") or id(source)), int(engine.turn))
        if key in engine._once_per_turn_seen:
            return not expected
        engine._once_per_turn_seen.add(key)
        return expected

    engine.register_condition("once_per_turn", _cond_once_per_turn)

    # ---- 补注册：卡面用到但引擎缺失的 17 个 condition（2026-12-13 比对修复）----
    # target_is_friendly（resistance_b：压制 1 个友方单位）
    engine.register_condition("target_is_friendly", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and target.owner == source_owner) is bool(expected))
    # attacker_is_tank / attacker_nation（su85：友方苏联坦克攻击时 HQ +3 防）
    engine.register_condition("attacker_is_tank", lambda source, source_owner, target, event, context, expected=True: bool(source is not None and source.type == "tank") is bool(expected))
    engine.register_condition("attacker_nation", lambda source, source_owner, target, event, context, expected=None: bool(source is not None and str(source.nation).lower() == str(expected or "").lower()))
    # deployed_is_infantry（wolfhounds_vet：部署或召集步兵后）
    def _cond_deployed_is_infantry(source, source_owner, target, event, context, expected=True):
        deployed = None
        if isinstance(context, dict):
            deployed = context.get("deployed_unit")
        if deployed is None and target is not None:
            deployed = target
        if deployed is None:
            return not expected
        result = str(getattr(deployed, "type", "")).lower() in ("infantry", "步兵")
        return result if expected else (not result)
    engine.register_condition("deployed_is_infantry", _cond_deployed_is_infantry)
    # deployed_is_guard（argyllshire_highlanders：友方守护单位部署或召集时）
    def _cond_deployed_is_guard(source, source_owner, target, event, context, expected=True):
        deployed = None
        if isinstance(context, dict):
            deployed = context.get("deployed_unit")
        if deployed is None and target is not None:
            deployed = target
        if deployed is None:
            return not expected
        result = bool(getattr(deployed, "has", None) and deployed.has("guard"))
        return result if expected else (not result)
    engine.register_condition("deployed_is_guard", _cond_deployed_is_guard)
    # 撤退的是陆军（typhoon_mk_ib：陆军撤退时抽 1 张牌）
    def _cond_retreating_is_ground(source, source_owner, target, event, context, expected=True):
        u = (context or {}).get("retreating_unit") or source or target
        t = str(getattr(u, "type", "")).lower()
        result = t in ("infantry", "tank", "artillery", "ground")
        return result if expected else (not result)
    engine.register_condition("retreating_is_ground", _cond_retreating_is_ground)
    # 本局对战中自己失去的槽数 >= 2（one_roof）
    engine.register_condition("own_lost_slots_ge_2",
        lambda source, source_owner, target, event, context, expected=True:
            bool(int(getattr(engine.players.get(source_owner or engine.current_player), "slots_lost", 0)) >= 2) is bool(expected))
    # 目标攻击力 > 友方槽数（ferocious_assault）
    def _cond_target_attack_gt_own_slots(source, source_owner, target, event, context, expected=True):
        if not isinstance(target, Unit):
            return not expected
        p = engine.players.get(source_owner or engine.current_player)
        result = int(target.attack) > int(p.slots if p else 0)
        return result if expected else (not result)
    engine.register_condition("target_attack_gt_own_slots", _cond_target_attack_gt_own_slots)
    # 目标攻击力 <= 友方槽数（commit_the_reserves）
    def _cond_target_attack_le_own_slots(source, source_owner, target, event, context, expected=True):
        if not isinstance(target, Unit):
            return not expected
        p = engine.players.get(source_owner or engine.current_player)
        result = int(target.attack) <= int(p.slots if p else 0)
        return result if expected else (not result)
    engine.register_condition("target_attack_le_own_slots", _cond_target_attack_le_own_slots)
    def _cond_friendly_name_exists(source, source_owner, target, event, context, expected=True):
        pid = source_owner or getattr(source, "owner", None) or engine.current_player
        return bool(any(str(expected) in str(u.name) for u in engine.own_units(pid)))
    engine.register_condition("friendly_name_exists", _cond_friendly_name_exists)
    # deployed_is_unit（266th_guard_rifles_vet：友方部署单位时）
    def _cond_deployed_is_unit(source, source_owner, target, event, context, expected=True):
        deployed = None
        if isinstance(context, dict):
            deployed = context.get("deployed_unit")
        if deployed is None and target is not None:
            deployed = target
        result = deployed is not None
        return result if expected else (not result)
    engine.register_condition("deployed_is_unit", _cond_deployed_is_unit)
    # destination_line（unexpected_resistance：单位进军到前线时）
    def _cond_destination_line(source, source_owner, target, event, context, expected=None):
        if not isinstance(context, dict):
            return not expected
        result = str(context.get("destination_line") or context.get("line") or "").lower() == str(expected or "").lower()
        return result if expected else (not result)
    engine.register_condition("destination_line", _cond_destination_line)
    # line（25_panzergrenadier 等：触发时所在线路）
    def _cond_line(source, source_owner, target, event, context, expected=None):
        if not isinstance(context, dict):
            return not expected
        result = str(context.get("line") or "").lower() == str(expected or "").lower()
        return result if expected else (not result)
    engine.register_condition("line", _cond_line)
    # not_self（1st_signal_regiment、retribution_l 等：触发来源不是自己）
    def _cond_not_self(source, source_owner, target, event, context, expected=True):
        ctx = context or {}
        destroyed = ctx.get("destroyed_unit") or ctx.get("unit_id") or ctx.get("returned")
        # unit_destroyed 场景：target 就是被消灭的单位
        if destroyed is None and target is not None:
            destroyed = target
        if source is None:
            return bool(expected)
        if destroyed is None:
            return bool(expected)
        if isinstance(destroyed, str):
            result = str(destroyed) != str(getattr(source, "id", "")) and str(destroyed) != str(getattr(source, "card_id", ""))
        else:
            result = destroyed is not source
        return result if expected else (not result)
    engine.register_condition("not_self", _cond_not_self)
    # random_0_1（katyusha：额外造成 0-1 点伤害）
    engine.register_condition("random_0_1", lambda source, source_owner, target, event, context, expected=True: bool(engine.rng.random() < 0.5) if expected else not bool(engine.rng.random() < 0.5))
    # source_on_front（wirbelwind：本单位在前线时）
    engine.register_condition("source_on_front", lambda source, source_owner, target, event, context, expected=True: bool(source is not None and str(getattr(source, "line", "")).lower() in ("front", "前线")) is bool(expected))
    # target_name_contains（refit：目标名字包含指定词之一）
    def _cond_target_name_contains(source, source_owner, target, event, context, expected=None):
        if target is None or not expected:
            return False
        name = str(getattr(target, "name", "") or "")
        result = any(str(w) in name for w in (expected if isinstance(expected, (list, tuple)) else [expected]))
        return result
    engine.register_condition("target_name_contains", _cond_target_name_contains)
    # target_not_attacked（juggernaut：目标当回合没有攻击）
    engine.register_condition("target_not_attacked", lambda source, source_owner, target, event, context, expected=True: bool(target is not None and not getattr(target, "attacked", False) and int(getattr(target, "attacks_this_turn", 0) or 0) == 0) is bool(expected))
    # targeted_by_enemy_order（t3485、1005th_rifles：被敌方指令指向）
    def _cond_targeted_by_enemy_order(source, source_owner, target, event, context, expected=True):
        # 本单位是指令目标，且指令来自敌方：event.target_id 含本单位的卡被敌方使用
        if source is None:
            return not expected
        ctx = context or {}
        used_by = str(ctx.get("used_by") or ctx.get("player") or ctx.get("source_player") or "")
        result = bool(used_by and used_by != source_owner and target is not None and getattr(target, "id", "") == getattr(source, "id", ""))
        return result if expected else (not result)
    engine.register_condition("targeted_by_enemy_order", _cond_targeted_by_enemy_order)
    # destroyed_enemy_this_turn（641st_rifles_vet：本回合本单位消灭过敌方单位）
    def _cond_destroyed_enemy_this_turn(source, source_owner, target, event, context, expected=True):
        if source is None:
            return not expected
        extra = getattr(source, "extra", {}) or {}
        killed = extra.get("killed_this_turn") or []
        result = any(str(k.get("owner", "")) != source_owner for k in killed if isinstance(k, dict)) or bool(killed)
        return result if expected else (not result)
    engine.register_condition("destroyed_enemy_this_turn", _cond_destroyed_enemy_this_turn)
    # not_attacked_last_turn（garrison、cheshire_regiment：上回合没有被攻击）
    def _cond_not_attacked_last_turn(source, source_owner, target, event, context, expected=True):
        if source is None:
            return not expected
        extra = getattr(source, "extra", {}) or {}
        last_attacked_turn = int(extra.get("last_attacked_turn", -1) or -1)
        result = last_attacked_turn < engine.turn - 1
        return result if expected else (not result)
    engine.register_condition("not_attacked_last_turn", _cond_not_attacked_last_turn)
    # turns_in_deck_ge / turns_in_deck_lt（materials、armaments：在卡组里的回合数）
    def _make_turns_in_deck(cmp):
        def _cond(source, source_owner, target, event, context, expected=4):
            ctx = context or {}
            n = int(ctx.get("turns_in_deck", 0) or 0)
            return cmp(n, int(expected))
        return _cond
    engine.register_condition("turns_in_deck_ge", _make_turns_in_deck(lambda a, b: a >= b))
    engine.register_condition("turns_in_deck_lt", _make_turns_in_deck(lambda a, b: a < b))
    # ---- 补注册结束 ----

    # deployed_* 条件（batch801 友方部署响应用；ctx 由 friendly_deploy 广播传入）
    def _cond_deployed_nation(source, source_owner, target, event, ctx, expected=""):
        card = (ctx or {}).get("deployed_card")
        return card is not None and str(getattr(card, "nation", "")).lower() == str(expected).lower()
    engine.register_condition("deployed_nation", _cond_deployed_nation)

    def _cond_deployed_subtype(source, source_owner, target, event, ctx, expected=""):
        unit = (ctx or {}).get("deployed_unit")
        if unit is None:
            return False
        want = str(expected).lower()
        subs = [str(s).lower() for s in (getattr(unit, "subtypes", []) or [])]
        return want in subs
    engine.register_condition("deployed_subtype", _cond_deployed_subtype)

    def _cond_deployed_cost_ge(source, source_owner, target, event, ctx, expected=0):
        card = (ctx or {}).get("deployed_card")
        return card is not None and int(getattr(card, "cost", 0) or 0) >= int(expected)
    engine.register_condition("deployed_cost_ge", _cond_deployed_cost_ge)

    def _cond_deployed_operation_cost_ge(source, source_owner, target, event, ctx, expected=0):
        unit = (ctx or {}).get("deployed_unit")
        return unit is not None and int(getattr(unit, "operation_cost", 0) or 0) >= int(expected)
    engine.register_condition("deployed_operation_cost_ge", _cond_deployed_operation_cost_ge)

    def _cond_deployed_is_exile(source, source_owner, target, event, ctx, expected=True):
        card = (ctx or {}).get("deployed_card")
        return card is not None and bool(getattr(card, "exile_nation", None)) == bool(expected)
    engine.register_condition("deployed_is_exile", _cond_deployed_is_exile)

    def _cond_deployed_is_air(source, source_owner, target, event, ctx, expected=True):
        card = (ctx or {}).get("deployed_card")
        return card is not None and (str(getattr(card, "type", "")).lower() in ("fighter", "bomber")) == bool(expected)
    engine.register_condition("deployed_is_air", _cond_deployed_is_air)

    def _cond_deployed_from_left(source, source_owner, target, event, ctx, expected=True):
        # 部署位置是否为手中最左侧（hand_index==0）
        return bool((ctx or {}).get("deployed_from_left", False)) == bool(expected)
    engine.register_condition("deployed_from_left", _cond_deployed_from_left)

    def _cond_deployed_from_right(source, source_owner, target, event, ctx, expected=True):
        return bool((ctx or {}).get("deployed_from_right", False)) == bool(expected)
    engine.register_condition("deployed_from_right", _cond_deployed_from_right)

    # Batch 800（2026-12-15）：缺失卡补注册
    for cid, effs in BATCH_800.items():
        engine.register_card_effects(cid, effs)
    # Batch 801（2026-12-15）：友方部署响应类
    for cid, effs in BATCH_801.items():
        engine.register_card_effects(cid, effs)


# Batch 600: raw CARD_INDEX 501-600 补注册（plan/production/balloon_bombs/long_lance/engage_up_close/blast/torrential_rain/fifth_ohio/ruffians/tank_wedge/ferocious_assault/116th_infantry_regiment 已在早期批次注册）.
BATCH_600 = {
    # 505 cedar_division_vet「友方回合开始时，若没有手牌，额外抽 2 张牌。」
    "cedar_division_vet": [
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="turn_start",
               condition={"own_turn": True, "own_hand_count_le": 0}),
    ],
    # 533 fifth_ohio「部署：消灭 1 个攻击力和防御力之和不大于 6 的敌方单位。」
    "fifth_ohio": [
        Effect(op="destroy", target="specified", params={}, trigger="deploy",
               condition={"target_sum_le": 6, "target_is_enemy": True}),
    ],
    # 553 102nd_rifles「友方回合开始时，升为老兵。亡计：抽 1 张牌。」
    "102nd_rifles": [
        Effect(op="veteran", target="source", params={}, trigger="turn_start",
               condition={"own_turn": True}),
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="death"),
    ],
    # 554 102nd_rifles_vet「升为老兵时，将 1 张“铁锤”加入手中。」
    "102nd_rifles_vet": [
        Effect(op="add_to_hand", target="owner",
               params={"card": {"id": "the_hammer", "name": "铁锤", "type": "order", "cost": 3},
                       "count": 1}, trigger="veteran"),
    ],
    # 585 panfilovs_division「友方回合结束时，对友方总部造成 1 点伤害。」
    "panfilovs_division": [
        Effect(op="damage_hq", target="own_hq", params={"amount": 1, "self": True}, trigger="turn_end",
               condition={"own_turn": True}),
    ],
    # 591 163rd_rifles「部署：召集 1 个“T-70”。」——衍生牌 t70_b-1（下个友方回合结束消灭）
    "163rd_rifles": [
        Effect(op="add_token", trigger="deploy",
               params={"card": {"id": "t70_b-1", "name": "T-70", "type": "tank",
                                "cost": 2, "attack": 3, "defense": 2,
                                "abilities": []},
                       "add_to_board": True, "line": "friendly_support", "count": 1}),
    ],
    # 569 metaxas_line「使 1 个守护或中立单位获得 +2+1。若是中立守护单位，改为获得 +4+2。」
    "metaxas_line": [
        Effect(op="buff", target="specified", params={"attack": 2, "defense": 1}, trigger="order",
               condition={"target_is_guard": True, "target_nation_not_in": ["Neutral"], "target_is_enemy": False}),
        Effect(op="buff", target="specified", params={"attack": 4, "defense": 2}, trigger="order",
               condition={"target_is_guard": True, "target_nation": "Neutral", "target_is_enemy": False}),
    ],
    # 572 y_service「对所有敌方目标造成 2 点伤害，每有 1 个友方喷火，造成的伤害 +1。」
    "y_service": [
        Effect(op="damage", target="all_enemy_units", params={"amount_from": "friendly_spitfire_count"}, trigger="order"),
    ],
    # 574 6th_gurkha_rifles「一回合一次，友方总部获得防御力时，使所有友方中立单位获得 +1+2。」
    "6th_gurkha_rifles": [
        Effect(op="buff", target="own_unit", params={"attack": 1, "defense": 2, "only_nations_in": ["Neutral"]},
               trigger="hq_defense_gain", condition={"once_per_turn": True}),
    ],
    # 575 essex_regiment「友方总部获得防御力后，使所有友方喷火获得 +1+1 和 -1 行动花费。」
    "essex_regiment": [
        Effect(op="buff", target="friendly_spitfires", params={"attack": 1, "defense": 1}, trigger="hq_defense_gain"),
        Effect(op="add_operation_cost", target="friendly_spitfires", params={"amount": -1}, trigger="hq_defense_gain"),
    ],
    # 576 saucy_sixth「一回合一次，友方总部获得防御力时，随机召集 1 个喷火。」
    "saucy_sixth": [
        Effect(op="add_token", target="owner", trigger="hq_defense_gain", condition={"once_per_turn": True},
               params={"pool": {"card_type": "fighter", "name_filter": "喷火", "exclude_ids": []}, "add_to_board": True,
                       "line": FRIENDLY_SUPPORT, "slot_auto": True}),
    ],
    # 577 t17e1_staghound「本单位造成伤害时，使友方总部获得同等防御力。」
    "t17e1_staghound": [
        Effect(op="heal_hq", target="own_hq", params={"amount_from": "damage_dealt"}, trigger="damage_dealt",
               condition={"damaged_by_this": True}),
    ],
    # 578 the_steelbacks「一回合一次，反制 1 个敌方指令。」
    "the_steelbacks": [
        Effect(op="cancel_order", target="order", trigger="counter", condition={"once_per_turn": True}),
    ],
    # 581 infantry_regiment_23「攻击攻击力更高的单位时，获得 3 个指挥点。」
    "infantry_regiment_23": [
        Effect(op="add_k", target="owner", params={"amount": 3}, trigger="attack",
               condition={"target_attack_gt_source": True}),
    ],
    # 583 13e_dble「所有友方中立单位具有 +1 攻击力和 -1 行动花费。」
    "13e_dble": [
        Effect(op="buff", target="own_neutral_units", params={"attack": 1}, trigger="static"),
        Effect(op="cost_mod_aura", target="own_neutral_units", params={"amount": -1, "per": "neutral_ops"}, trigger="static"),
    ],
    # 584 tuvan_peoples_army「友方部署或召集“轻步兵”时，使其获得 +1+2，对友方总部造成 1 点伤害。」
    "tuvan_peoples_army": [
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 2}, trigger="friendly_deploy",
               condition={"deployed_is_light_infantry": True}),
        Effect(op="damage_hq", target="own_hq", params={"amount": 1, "self": True}, trigger="friendly_deploy",
               condition={"deployed_is_light_infantry": True}),
    ],
    # 586 ob3_armored_train「无法攻击。友方回合结束时，获得动员。」
    "ob3_armored_train": [
        Effect(op="grant", target="source", params={"ability": "cannot_attack"}, trigger="deploy"),
        Effect(op="grant", target="source", params={"ability": "mobilize"}, trigger="turn_end",
               condition={"own_turn": True}),
    ],
    # 587 52nd_rifle_regiment「友方总部受到伤害时，获得 +1+1。部署：对 1 个单位和友方总部造成 2 点伤害。」
    "52nd_rifle_regiment": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="hq_damaged"),
        Effect(op="damage", target="specified", params={"amount": 2}, trigger="deploy"),
        Effect(op="damage_hq", target="own_hq", params={"amount": 2, "self": True}, trigger="deploy"),
    ],
    # 588 51st_voroshilov「部署：交换 2 个友方单位的属性值。」
    "51st_voroshilov": [
        Effect(op="swap_stats", target="specified", params={"count": 2}, trigger="deploy"),
    ],
    # 589 211th_basargino「友方单位召集时，使其获得 +1 攻击力和冲击。」
    "211th_basargino": [
        Effect(op="buff", target="specified", params={"attack": 1}, trigger="summon"),
        Effect(op="grant", target="specified", params={"ability": "blitz"}, trigger="summon"),
    ],
    # 590 172nd_rifle_regiment「造成等同于其防御力的对战伤害。友方总部受到友方伤害时，使友方总部和本单位获得 +1 防御力。」
    "172nd_rifle_regiment": [
        Effect(op="buff", target="own_hq", params={"defense": 1}, trigger="hq_damaged",
               condition={"damaged_by_friendly": True}),
        Effect(op="buff", target="source", params={"defense": 1}, trigger="hq_damaged",
               condition={"damaged_by_friendly": True}),
    ],
    # 594 whispering_death「召集 1 个“RAAF 英俊战士 Mk 21”，使其获得闪击。若不是最右侧手牌，结束回合。」
    "whispering_death": [
        Effect(op="add_token", target="owner", trigger="order",
               params={"card": {"id": "raaf_beaufighter_mk_21", "name": "RAAF 英俊战士 Mk 21", "type": "bomber",
                                "rarity": None, "token": True, "cost": 4, "attack": 3, "defense": 3},
                       "add_to_board": True, "line": FRIENDLY_SUPPORT, "slot_auto": True,
                       "grant_abilities": ["blitz"], "end_turn_if_not_rightmost": True}),
    ],
    # 595 raaf_beaufighter_mk_21「部署：若有友方战斗机，获得 +2+2。」
    "raaf_beaufighter_mk_21": [
        Effect(op="buff", target="source", params={"attack": 2, "defense": 2}, trigger="deploy",
               condition={"own_air_exists": True}),
    ],
    # 596 the_adelaide_rifles「友方使用最左侧或最右侧手牌时，使友方总部获得 +1 防御力。」
    "the_adelaide_rifles": [
        # 单位在场监听友方使用手牌：走 friendly_order（场上单位遍历路径），条件判断最左/最右手牌
        Effect(op="heal_hq", target="own_hq", params={"amount": 1}, trigger="friendly_order",
               condition={"used_edge_hand_card": True}),
    ],
    # 597 usaaf_spitfire_mk_v「防御力不小于 3 的友方空军具有闪击。」
    "usaaf_spitfire_mk_v": [
        Effect(op="grant", target="friendly_air", params={"ability": "blitz"}, trigger="static",
               condition={"target_defense_le_3": True}),
    ],
    # 598 thunderbird「部署：若可能，花费 4 点指挥点，将 1 张复制加入手中。」
    "thunderbird": [
        Effect(op="add_to_hand", target="owner", params={"copy_source": True, "k_cost": 4}, trigger="deploy"),
    ],
    # 599 the_lost_battalion「友方单位进军时，抽 1 张卡组顶的单位。」
    "the_lost_battalion": [
        Effect(op="draw", target="owner", params={"amount": 1, "only_units": True}, trigger="friendly_move"),
    ],
    # 600 sampaio_regiment「在前线时，具有 -3 行动花费。部署：使 2 个友方单位获得 +1+1 并进军。」
    "sampaio_regiment": [
        Effect(op="cost_mod_aura", target="source", params={"amount": -3, "per": "self_on_front"}, trigger="static"),
        Effect(op="buff", target="specified", params={"attack": 1, "defense": 1, "count": 2}, trigger="deploy"),
    ],
    # 601 rock_of_the_marne「进军时，若可能，花费 6 点指挥点，对所有敌方目标造成 3 点伤害。」
    "rock_of_the_marne": [
        Effect(op="damage", target="all_enemy_units", params={"amount": 3, "k_cost": 6}, trigger="move"),
    ],
}

SKIPPED_BATCH_600: list[dict] = [
    {"card_id": "ki45_dragon_slayer_vet", "name_zh": "Ki-45 二式复战 屠龙", "batch": 600, "index": 6, "reason": "no_description"},
    {"card_id": "102_grenadier_vet", "name_zh": "第 102 掷弹兵团", "batch": 600, "index": 15, "reason": "no_description"},
    {"card_id": "50_infantry_regiment_vet", "name_zh": "第 50 步兵团", "batch": 600, "index": 23, "reason": "no_description"},
    {"card_id": "routed_troops", "name_zh": "溃军", "batch": 600, "index": 26, "reason": "no_description"},
    {"card_id": "panzer_iiij_late_vet", "name_zh": "三号坦克 J 型 晚期型", "batch": 600, "index": 19, "reason": "no_description"},
]

VANILLA_BATCH_600: set[str] = set()

# ============ BATCH_700：按卡表顺序补注册（英国单位/指令） ============
BATCH_700 = {
    # 注：以下 6 张反制卡已在 per_card_effects_singles.py 用 register_counterorder 正确注册，
    # 不能再写进 BATCH dict（会覆盖 counter_condition/counter_effects，导致反制不触发）：
    # aerial_reconnaissance / interception / the_merchant_navy /
    # national_fire_service / secret_operatives / rescue_mission
    # 暴风 Mk V tempest_mk_v「敌方回合中，具有 +4 攻击力。」
    "tempest_mk_v": [
        Effect(op="buff", target="source", params={"attack": 4, "defense": 0},
               trigger="static", condition={"enemy_turn": True}),
    ],
    # 黑卫士兵团 black_watch「敌方指令具有 +2 花费。」
    "black_watch": [
        Effect(op="hand_cost_mod", target="enemy_hand_cards",
               params={"card_type": "order", "amount": 2}, trigger="static"),
    ],
    # A34 彗星 a34_comet「本单位对敌方总部造成伤害时，抽 1 张牌。」
    "a34_comet": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="attack_hq"),
    ],
    # 十字军 Mk II crusader_mk_ii「友方使用英国指令时，抽 1 张牌。」
    "crusader_mk_ii": [
        Effect(op="draw", target="owner", params={"amount": 1},
               trigger="friendly_order", condition={"nation": "Britain"}),
    ],
    # 第 1 突击队 no_1_commando「消灭受到本单位对战伤害的单位。」
    "no_1_commando": [
        Effect(op="destroy", target="unit", trigger="damage_dealt",
               condition={"damaged_by_this": True}),
    ],
}

VANILLA_BATCH_700: set[str] = set()


# ============ BATCH_701：英国/苏联单位补注册 ============
BATCH_701 = {
    # 阿盖尔和萨瑟兰高地人团 argyllshire_highlanders「友方守护单位部署或召集时，本单位获得 +1+1。」
    "argyllshire_highlanders": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1},
               trigger="friendly_deploy", condition={"deployed_is_guard": True}),
    ],
    # 9.2 英寸岸防炮 9_2_coastal_gun「本单位造成伤害时，使友方总部获得同等防御力。」
    "9_2_coastal_gun": [
        Effect(op="heal_hq", target="own_hq",
               params={"amount_from": "context_damage_amount"}, trigger="damage_dealt"),
    ],
    # 兰开斯特 B.III lancaster_b_iii「本单位对总部造成伤害时，使敌方手牌获得 +1 花费。」
    "lancaster_b_iii": [
        Effect(op="hand_cost_mod", target="enemy_hand_cards",
               params={"amount": 1}, trigger="attack_hq"),
    ],
    # 哈德逊 Mk III hudson_mk_iii「本单位消灭 1 个单位后，具有奋战，直到回合结束。」
    "hudson_mk_iii": [
        Effect(op="grant", target="source", params={"ability": "fury"},
               trigger="damage_dealt", condition={"killed_by_this": True}),
    ],
    # Ki-27 九七战 ki27_nate「亡计：随机将 1 张花费不大于 1 的日本单位加入手牌。」
    # 虚空生成：从卡池随机取牌（不是从牌库抽）
    "ki27_nate": [
        Effect(op="add_token", target="owner",
               params={"count": 1,
                       "pool": {"nation": "Japan", "is_unit": True, "max_cost": 1}},
               trigger="death"),
    ],
    # 144th_infantry_regiment「亡计：对敌方总部造成等同于本局对战友方失去的指挥点槽数的伤害。」
    # 引擎无槽位受损机制（natural_slots 只会递增），无法表达 -> 跳过
}

VANILLA_BATCH_701: set[str] = set()


SKIPPED_BATCH_701: list[dict] = [
    {"card_id": "144th_infantry_regiment", "name_zh": "步兵第百四十四联队", "batch": 701,
     "reason": "no_command_slot_loss_mechanic"},
]

# ============ BATCH_702：第三批（20 张） ============
BATCH_702 = {
    # 丛林热 jungle_fever「本回合，使所有单位获得 +3 攻击力。压制未攻击的友方单位。」
    "jungle_fever": [
        Effect(op="buff", target="all_units", params={"attack": 3, "defense": 0}, trigger="order"),
        Effect(op="suppress", target="own_all_units", params={"not_attacked_this_turn": True}, trigger="order"),
    ],
    # 反击攻势 counter_offensive「每有 1 个受伤单位，使 1 个步兵或坦克获得一次 +2+1。」
    "counter_offensive": [
        Effect(op="buff", target="specified",
               params={"attack_from": "wounded_unit_count_x2", "defense_from": "wounded_unit_count"},
               trigger="order"),
    ],
    # 第 35 掷弹兵团 35_grenadier_vet「友方回合结束时，对敌方总部造成 4 点伤害。」
    "35_grenadier_vet": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 4}, trigger="turn_end"),
    ],
    # 第 119 掷弹兵团 119_grenadier_vet「友方回合结束时，使所有敌方单位获得 -1-2。」
    "119_grenadier_vet": [
        Effect(op="buff", target="enemy_all_units", params={"attack": -1, "defense": -2}, trigger="turn_end"),
    ],
    # 黑桃 A 师 ace_of_spades_vet「友方回合开始时，将所有单位返回手牌。」
    "ace_of_spades_vet": [
        Effect(op="return_to_hand", target="all_units", trigger="turn_start"),
    ],
    # 四号坦克 H 型 panzer_ivh_vet「所有攻击力不小于 4 的友方陆军具有闪击。」
    "panzer_ivh_vet": [
        Effect(op="grant", target="own_all_units", params={"ability": "blitz"},
               trigger="static", condition={"target_attack_ge_4": True}),
    ],
    # 新西兰第 4 旅 4th_brigade_nz「部署：若手牌数小于 3，抽牌直至手牌数为 3。」
    "4th_brigade_nz": [
        Effect(op="draw", target="owner", params={"to_hand_size": 3}, trigger="deploy"),
    ],
    # 前沿基地 forward_base「弃掉最左侧手牌。对 1 个单位造成等同于其花费的伤害。」
    "forward_base": [
        Effect(op="discard", target="owner", params={"leftmost": True}, trigger="order"),
        Effect(op="damage", target="specified", params={"amount_from": "discarded_cost"}, trigger="order"),
    ],
    # 美国陆军航空队 usaaf「抽 1 张美国轰炸机和 1 张美国战斗机。」
    "usaaf": [
        Effect(op="draw_filtered", target="owner",
               params={"nation": "USA", "card_type": "bomber", "amount": 1}, trigger="order"),
        Effect(op="draw_filtered", target="owner",
               params={"nation": "USA", "card_type": "fighter", "amount": 1}, trigger="order"),
    ],
    # 伞降突袭 parachute_assault「召集数个第 506 空降步兵团，直到已满。使其获得闪击和冲击。」
    "parachute_assault": [
        Effect(op="add_token", target="owner",
               params={"count": "fill_line", "line": "front", "grant": ["blitz", "charge"],
                       "card": {"id": "506th_airborne_infantry", "name": "第 506 空降步兵团",
                                "type": "infantry", "nation": "USA", "rarity": None, "token": True,
                                "cost": 4, "attack": 4, "defense": 4, "abilities": ["airborne"]}},
               trigger="order"),
    ],
    # 击退进攻 repel_the_attack「使所有敌方单位撤退。若不是最右侧手牌，结束回合。」
    "repel_the_attack": [
        Effect(op="retreat", target="enemy_all_units", trigger="order"),
        Effect(op="force_end_turn", target="owner",
               params={"unless_rightmost_hand": True}, trigger="order"),
    ],
    # 3.7 英寸山地榴弹炮 3_7_inch_mountain_howitzer「本单位攻击时，也对被攻击目标左侧所有敌方目标造成伤害。」
    "3_7_inch_mountain_howitzer": [
        Effect(op="damage_adjacent_enemies", target="source", params={"amount": 1, "side": "left"},
               trigger="attack"),
    ],
    # 老虎团 the_tigers「友方使用构筑之外的牌时，获得 +1+1。」
    "the_tigers": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1},
               trigger="friendly_play", condition={"card_outside_deck": True}),
    ],
    # 台风 Mk Ib typhoon_mk_ib「陆军撤退时，抽 1 张牌。」
    "typhoon_mk_ib": [
        Effect(op="draw", target="owner", params={"amount": 1},
               trigger="retreat", condition={"retreating_is_ground": True}),
    ],
    # Ju 87 G 斯图卡 stuka_87g_vet「友方单位攻击并消灭 1 个陆军时，敌方随机弃 1 张牌。」
    "stuka_87g_vet": [
        Effect(op="random_discard", target="enemy", params={"count": 1},
               trigger="friendly_kill", condition={"victim_type": "ground"}),
    ],
    # Ta 152 fw_ta_152_vet「敌方单位行动或部署后，将其压制，直到回合结束。」
    "fw_ta_152_vet": [
        Effect(op="suppress", target="unit", trigger="enemy_deploy"),
        Effect(op="suppress", target="unit", trigger="enemy_move"),
    ],
}

VANILLA_BATCH_702: set[str] = set()

SKIPPED_BATCH_702: list[dict] = [
    {"card_id": "scorching_sun", "name_zh": "骄阳", "batch": 702,
     "reason": "deploy_all_hand_units_with_suppress_not_implemented"},
    {"card_id": "7075_aluminium", "name_zh": "7075 铝", "batch": 702,
     "reason": "token_custom_death_copy_cost_zero_not_implemented"},
    {"card_id": "corps_command", "name_zh": "军司令部", "batch": 702,
     "reason": "edge_hand_card_grant_ability_not_implemented"},
    {"card_id": "deluge", "name_zh": "暴雨", "batch": 702,
     "reason": "random_defense_distribution_not_implemented"},
]


# ============ BATCH_703：日本炸槽体系 ============
BATCH_703 = {
    # 亡命之计 desperate_measures「对所有敌方目标造成 2 点伤害。友方失去 1 个指挥点槽。」
    "desperate_measures": [
        # enemy_all_units 已含敌方总部，不额外加 damage_hq
        Effect(op="damage", target="enemy_all_units", params={"amount": 2}, trigger="order"),
        Effect(op="lose_slots", target="owner", params={"amount": 1}, trigger="order"),
    ],
    # 步兵第百四十四联队 144th_infantry_regiment「亡计：对敌方总部造成等同于本局对战友方失去的指挥点槽数的伤害。」
    "144th_infantry_regiment": [
        Effect(op="damage_hq", target="enemy_hq",
               params={"amount_from": "lost_command_slots"}, trigger="death"),
    ],
    # 猛袭 ferocious_assault「消灭 1 个步兵。若其攻击力大于友方指挥点槽数，失去 1 个指挥点槽。」
    "ferocious_assault": [
        Effect(op="destroy", target="specified", params={"type": "infantry"}, trigger="order"),
        Effect(op="lose_slots", target="owner", params={"amount": 1},
               trigger="order", condition={"target_attack_gt_own_slots": True}),
    ],
    # 最后一搏 last_ditch_force「消灭所有单位。双方失去 6 个指挥点槽。使双方卡组中的单位获得 +3 攻击力。」
    "last_ditch_force": [
        Effect(op="destroy", target="all_units", trigger="order"),
        Effect(op="lose_slots", target="all_players", params={"amount": 6}, trigger="order"),
        Effect(op="buff", target="both_decks_units", params={"attack": 3, "defense": 0}, trigger="order"),
    ],
    # 拂晓行动 dawn_operations「本回合，使所有友方的空军行动花费为 0。失去 1 个指挥点槽。」
    "dawn_operations": [
        Effect(op="set_operation_cost", target="friendly_air", params={"cost": 0}, trigger="order"),
        Effect(op="lose_slots", target="owner", params={"amount": 1}, trigger="order"),
    ],
    # 南进计划 southern_plan「额外获得 1 个指挥点槽。敌方失去 1 个指挥点槽。」
    "southern_plan": [
        Effect(op="add_extra_slots", target="owner", params={"amount": 1}, trigger="order"),
        Effect(op="lose_slots", target="opponent", params={"amount": 1}, trigger="order"),
    ],
    # 虚妄之梦 one_roof「抽 2 张牌。若本局对战友方失去的指挥点槽数不小于 2，获得 4 个指挥点。」
    "one_roof": [
        Effect(op="draw", target="owner", params={"amount": 2}, trigger="order"),
        Effect(op="add_k", target="owner", params={"amount": 4}, trigger="order",
               condition={"own_lost_slots_ge_2": True}),
    ],
    # 穷兵黩武 commit_the_reserves「消灭 1 个攻击力不大于友方指挥点槽数的单位。失去 1 个指挥点槽。」
    "commit_the_reserves": [
        Effect(op="destroy", target="specified", trigger="order",
               condition={"target_attack_le_own_slots": True}),
        Effect(op="lose_slots", target="owner", params={"amount": 1}, trigger="order"),
    ],
    # E13A 零式水侦 e13a_jake「友方失去 1 个指挥点槽时，使所有友方单位获得 +1+1。」
    "e13a_jake": [
        Effect(op="buff", target="own_all_units", params={"attack": 1, "defense": 1},
               trigger="lose_slots"),
    ],
    # 步兵第五联队 5th_regiment「友方失去 1 个指挥点槽时，若在场上，获得 +2+1，若在手中，获得 -2 花费。」
    "5th_regiment": [
        Effect(op="buff", target="source", params={"attack": 2, "defense": 1}, trigger="lose_slots"),
    ],
    # 骑兵第四十联队 40th_cavalry_regiment「部署：失去 1 个指挥点槽。亡计：使手牌获得 -1 花费。」
    "40th_cavalry_regiment": [
        Effect(op="lose_slots", target="owner", params={"amount": 1}, trigger="deploy"),
        Effect(op="hand_cost_mod", target="owner_hand_cards", params={"amount": -1}, trigger="death"),
    ],
    # 福冈联队 fukuoka_regiment「亡计：敌方额外获得 1 个指挥点槽。」
    "fukuoka_regiment": [
        Effect(op="add_extra_slots", target="opponent", params={"amount": 1}, trigger="death"),
    ],
    # 震洋特攻摩托艇 shinyo_motorboats「失去 1 个指挥点槽。对 1 个单位造成等同于本局对战友方失去的指挥点槽数 +1 的伤害。」
    "shinyo_motorboats": [
        Effect(op="lose_slots", target="owner", params={"amount": 1}, trigger="order"),
        Effect(op="damage", target="specified",
               params={"amount_from": "lost_command_slots_plus_1"}, trigger="order"),
    ],
    # 特攻 special_attack「失去 1 个指挥点槽。使所有友方单位获得：亡计：对敌方总部造成 1 点伤害。获得 1 个指挥点槽。」
    "special_attack": [
        Effect(op="lose_slots", target="owner", params={"amount": 1}, trigger="order"),
        Effect(op="grant", target="own_all_units", params={"ability": "special_attack_death"}, trigger="order"),
    ],
    # 步兵第七十八联队 78th_yongsan「敌方每比友方多 1 个指挥点槽，具有 +1 攻击力。」
    "78th_yongsan": [
        Effect(op="buff", target="source", params={"attack_from": "enemy_slot_diff"},
               trigger="static"),
    ],
    # 村濑大队 murase_battalion「一回合一次，友方失去指挥点槽时，获得 3 个指挥点。」
    "murase_battalion": [
        Effect(op="add_k", target="owner", params={"amount": 3},
               trigger="lose_slots", condition={"once_per_turn": True}),
    ],
}

VANILLA_BATCH_703: set[str] = set()

SKIPPED_BATCH_703: list[dict] = [
    {"card_id": "the_great_expanse", "name_zh": "阔土", "batch": 703,
     "reason": "slot_equalize_and_per_slot_buff_not_implemented"},
    {"card_id": "air_land_sea", "name_zh": "海陆空", "batch": 703,
     "reason": "develop_from_deck_not_implemented"},
    {"card_id": "238th_regiment", "name_zh": "步兵第二百三十八联队", "batch": 703,
     "reason": "conditional_slot_double_damage_passive_not_implemented"},
    {"card_id": "38th_independent", "name_zh": "独立混成第三十八旅团", "batch": 703,
     "reason": "self_copy_inhibit_and_summon_copy_not_implemented"},
]


# ============ BATCH_704：新兵升老兵条件（互为条件型） ============
BATCH_704 = {
    # 第 35 掷弹兵团（新兵）「若有友方"第 119 掷弹兵团"，升为老兵。」
    "35_grenadier": [
        # 部署时立刻判定 + 友方回合开始再判定（互为条件，后部署的那张在下回合补升）
        Effect(op="veteran", target="source", trigger="friendly_deploy",
               condition={"friendly_name_exists": "第 119 掷弹兵团"}),
        Effect(op="veteran", target="source", trigger="turn_start",
               condition={"friendly_name_exists": "第 119 掷弹兵团"}),
    ],
    # 第 119 掷弹兵团（新兵）「若有友方"第 35 掷弹兵团"，升为老兵。」
    "119_grenadier": [
        # 部署时立刻判定 + 友方回合开始再判定（互为条件，后部署的那张在下回合补升）
        Effect(op="veteran", target="source", trigger="friendly_deploy",
               condition={"friendly_name_exists": "第 35 掷弹兵团"}),
        Effect(op="veteran", target="source", trigger="turn_start",
               condition={"friendly_name_exists": "第 35 掷弹兵团"}),
    ],
}

VANILLA_BATCH_704: set[str] = set()

# ============ BATCH_705：Do 18 G 等其他单位部署时移至前线 ============
BATCH_705 = {
    # Do 18 G dornier_do_18g「其他友方单位部署时，使其移至前线。」
    "dornier_do_18g": [
        Effect(op="move_to_line", target="specified", params={"line": "front"},
               trigger="friendly_deploy"),
    ],
}

VANILLA_BATCH_705: set[str] = set()


# Batch 800: 缺失卡补注册（2026-12-15），模式1 HQ受伤响应 + 模式4 简单亡计
BATCH_800 = {
    # 友方总部受到伤害时响应（hq_damaged 已有全局广播）
    "173rd_guard_rifles": [
        Effect(op="buff", target="source", params={"attack": 1}, trigger="hq_damaged"),
    ],
    "252nd_rifles": [
        Effect(op="buff", target="source", params={"attack": 1}, trigger="hq_damaged"),
        Effect(op="veteran", target="source", trigger="hq_damaged", condition={"attack_at_least": 6}),
    ],
    "456th_rifle_regiment": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="hq_damaged"),
        Effect(op="grant", target="source", params={"ability": "guard"}, trigger="hq_damaged"),
    ],
    # 亡计简单效果（death 触发自身）
    "152mm_howitzer_gun": [
        Effect(op="damage", target="all_units", params={"amount": 1}, trigger="death"),
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 1}, trigger="death"),
        Effect(op="damage_hq", target="own_hq", params={"amount": 1, "self": True}, trigger="death"),
    ],
    "164th_infantry_regiment": [
        Effect(op="buff", target="random_friendly", params={"attack": 1, "defense": 1}, trigger="death"),
    ],
    "178th_guard_rifles": [
        Effect(op="add_token", target="owner", params={"card": {"id": "89th_rifle_regiment", "name": "步兵第 89 团", "type": "infantry", "cost": 2, "attack": 2, "defense": 2}, "add_to_board": True, "line": "friendly_support", "slot_auto": True}, trigger="death"),
    ],
    "272nd_guards": [
        Effect(op="add_token", target="owner", params={"card": {"id": "is_2", "name": "IS-2", "type": "tank", "cost": 5, "attack": 5, "defense": 5}, "add_to_board": True, "line": "friendly_support", "slot_auto": True}, trigger="death"),
    ],
    "289th_gatchina": [
        Effect(op="draw", target="owner", params={"amount": 1}, trigger="death"),
    ],
    "9th_guards_regiment": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 2}, trigger="death"),
        Effect(op="heal_hq", target="own_hq", params={"amount": 2}, trigger="death"),
    ],
    "573rd_rifles": [
        Effect(op="add_token", target="owner", params={"card": {"id": "16th_infantry_regiment", "name": "第 16 步兵团", "type": "infantry", "cost": 2, "attack": 2, "defense": 2}, "add_to_board": True, "line": "friendly_support", "slot_auto": True, "count": 2}, trigger="death"),
    ],
    "aichi_d3a1": [
        Effect(op="add_token", target="owner", params={"card": {"id": "d3a2", "name": "D3A2 九九舰爆", "type": "bomber", "cost": 3, "attack": 3, "defense": 2}, "add_to_board": True, "line": "friendly_support", "slot_auto": True}, trigger="death", condition={"enemy_turn": True}),
    ],
    "takasaki_regiment": [
        Effect(op="random_discard", target="enemy_hand", params={"amount": 1}, trigger="death"),
    ],
    "144th_infantry_regiment": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount_from": "lost_command_slots"}, trigger="death"),
    ],
    "1st_signal_regiment": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 1}, trigger="friendly_death"),
    ],
    "shibata_regiment": [
        Effect(op="damage_hq", target="enemy_hq", params={"amount": 1}, trigger="enemy_order"),
    ],
}


def register_batch800(engine) -> None:
    """注册批次800。"""
    for cid, effs in BATCH_800.items():
        engine.register_card_effects(cid, effs)


# Batch 801（2026-12-15）：友方部署响应类（需 friendly_deploy 广播）
BATCH_801 = {
    # 13_gebirgsjger「友方山地单位部署或召集时，获得 +1+1。」
    "13_gebirgsjger": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="friendly_deploy",
               condition={"deployed_subtype": "山地"}),
    ],
    # 13th_engineers_battalion「行动花费不小于 3 的友方单位部署时，额外获得 1 个指挥点槽。」
    "13th_engineers_battalion": [
        Effect(op="add_extra_slots", target="owner", params={"amount": 1}, trigger="friendly_deploy",
               condition={"deployed_operation_cost_ge": 3}),
    ],
    # 199th_rifle_regiment「友方英国或美国单位部署或召集时，本单位获得 +1+1。」
    "199th_rifle_regiment": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="friendly_deploy",
               condition={"deployed_nation": "Britain"}),
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="friendly_deploy",
               condition={"deployed_nation": "USA"}),
    ],
    # 1st_cavalry_troop「其他友方单位部署时，本单位获得等同于其行动花费的攻击力。」
    "1st_cavalry_troop": [
        Effect(op="buff", target="source", params={"attack_from": "deployed_operation_cost"}, trigger="friendly_deploy"),
    ],
    # 27th_mg_battalion「友方单位从手中最左侧部署时，使其获得闪击，从最右侧时，获得冲击。」
    "27th_mg_battalion": [
        Effect(op="grant", target="source", params={"ability": "blitz"}, trigger="friendly_deploy",
               condition={"deployed_from_left": True}),
        Effect(op="grant", target="source", params={"ability": "shock"}, trigger="friendly_deploy",
               condition={"deployed_from_right": True}),
    ],
    # 77th_guards「其他友方单位部署或召集时，使其获得 1 个随机对战词条。」
    "77th_guards": [
        Effect(op="grant_random_keyword", target="source", trigger="friendly_deploy"),
    ],
    # 8e_marocains「其他友方单位部署时，使友方总部获得等同于其行动花费的防御力。」
    "8e_marocains": [
        Effect(op="heal_hq", target="own_hq", params={"amount_from": "deployed_operation_cost"}, trigger="friendly_deploy"),
    ],
    # battle_mk_i_pl「其他友方流亡单位部署时，使其获得 +1+1。」
    "battle_mk_i_pl": [
        Effect(op="buff", target="source", params={"attack": 1, "defense": 1}, trigger="friendly_deploy",
               condition={"deployed_is_exile": True}),
    ],
    # beaufighter_vi_f「其他友方英国空军部署时，使其获得 +2+2。」
    "beaufighter_vi_f": [
        Effect(op="buff", target="source", params={"attack": 2, "defense": 2}, trigger="friendly_deploy",
               condition={"deployed_nation": "Britain", "deployed_is_air": True}),
    ],
    # caproni_ca_133「友方单位部署或召集时，使友方总部获得 +2 防御力。」
    "caproni_ca_133": [
        Effect(op="heal_hq", target="own_hq", params={"amount": 2}, trigger="friendly_deploy"),
    ],
    # coastal_battalion_7「友方单位部署时，其每具有 1 个对战词条，使其获得一次 +1+1。」
    "coastal_battalion_7": [
        Effect(op="buff", target="source", params={"attack_from": "deployed_keywords", "defense_from": "deployed_keywords"}, trigger="friendly_deploy"),
    ],
}


def register_batch801(engine) -> None:
    """注册批次801。"""
    for cid, effs in BATCH_801.items():
        engine.register_card_effects(cid, effs)
