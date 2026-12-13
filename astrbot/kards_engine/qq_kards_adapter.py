#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""QQ / AstrBot kards_match 适配器。纯文本输出；无需修改源码。"""
from __future__ import annotations

from .kards_engine import QQKardsAdapter, KardsEngine, qq_result_text, load_local_card_pool

__all__ = ["QQKardsAdapter", "KardsEngine", "qq_result_text", "load_local_card_pool"]

# 在 AstrBot kards_match 插件中可这样使用：
# from kards_engine.qq_kards_adapter import QQKardsAdapter, KardsEngine
# eng = KardsEngine(seed=...)
# adapter = QQKardsAdapter(eng)
# yield event.plain_result(adapter.status(event.get_sender_id() or ""))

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



