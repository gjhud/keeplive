# -*- coding: utf-8 -*-
"""KARDS 效果语义规则（用户口述，勿凭感觉改）"""

SEMANTIC_RULES = {
    "攻击": "主动攻击（attack 触发）",
    "战斗": "特殊字段：双方忽略词条直接战斗，不算攻击，只能由特殊效果触发（combat）",
    "对抗": "包括战斗及攻击（= combat + attack）",
    "交战": "攻击和反击都算交战（= attack + counter），不含战斗",
}
