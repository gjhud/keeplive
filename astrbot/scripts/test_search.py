#!/usr/bin/env python3
"""测试搜索卡图功能"""

import asyncio
import sys
from pathlib import Path

# 添加插件目录到路径
plugin_dir = Path(r'C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards')
sys.path.insert(0, str(plugin_dir))

# 导入模块
from deck_code import decode_deck_code
from deck_image import render_search_grid

# 测试搜索渲染
items = [
    {
        "card_id": "101_infantry_regiment",
        "name": "第101步兵旅",
        "cost": 4,
        "faction": "Soviet"
    },
    {
        "card_id": "t34_85",
        "name": "T-34/85",
        "cost": 5,
        "faction": "Soviet"
    },
    {
        "card_id": "panther",
        "name": "Panther",
        "cost": 6,
        "faction": "Germany"
    },
]

try:
    print("测试搜索卡图渲染...")
    path = render_search_grid(
        items=items,
        query="苏联",
        limit=3,
        page=1,
        total=10
    )
    print(f"✓ 搜索卡图渲染成功!")
    print(f"  输出文件: {path}")
    print(f"  文件大小: {path.stat().st_size} 字节")
except Exception as e:
    print(f"✗ 搜索卡图渲染失败: {e}")
    import traceback
    traceback.print_exc()
