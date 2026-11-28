#!/usr/bin/env python3
"""提取所有卡牌ID"""

import json
from pathlib import Path

deck_cards_path = Path(r'C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\deck_cards.json')

with open(deck_cards_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

card_ids = list(data['cards'].keys())
print(f"总卡牌数: {len(card_ids)}")
print(f"前10个卡牌ID: {card_ids[:10]}")

# 保存卡牌ID列表到文件
ids_file = Path(r'C:\Users\Administrator\Documents\默认项目\card_ids.txt')
ids_file.write_text('\n'.join(card_ids), encoding='utf-8')
print(f"卡牌ID列表已保存至: {ids_file}")
