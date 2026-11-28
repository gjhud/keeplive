#!/usr/bin/env python3
"""包装器：正确导入 bilikards 插件模块"""

import sys
import importlib.util
from pathlib import Path

# 设置插件路径
plugin_dir = Path(r'C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards')
sys.path.insert(0, str(plugin_dir))

# 导入 deck_code 模块
deck_code = importlib.import_module('deck_code', package='bilikards')

# 导入 deck_image 模块
spec = importlib.util.spec_from_file_location("deck_image", plugin_dir / "deck_image.py")
deck_image = importlib.util.module_from_spec(spec)
spec.loader.exec_module(deck_image)

print("=" * 60)
print("卡牌搜索卡图渲染详细测试")
print("=" * 60)

# 1. 检查字体文件
print("\n1. 检查字体文件:")
print(f"   字体路径: {deck_image.FONT_PATH}")
print(f"   等宽字体路径: {deck_image.MONO_FONT_PATH}")

import os
font_exists = os.path.exists(deck_image.FONT_PATH)
mono_exists = os.path.exists(deck_image.MONO_FONT_PATH)
print(f"   主字体存在: {font_exists}")
print(f"   等宽字体存在: {mono_exists}")

# 2. 测试字体加载
from PIL import ImageFont
try:
    font = ImageFont.truetype(deck_image.FONT_PATH, 16)
    print("   ✓ 主字体加载成功")
except Exception as e:
    print(f"   ✗ 主字体加载失败: {e}")
    font = ImageFont.load_default()
    print("   使用默认字体")

try:
    mono_font = ImageFont.truetype(deck_image.MONO_FONT_PATH, 16)
    print("   ✓ 等宽字体加载成功")
except Exception as e:
    print(f"   ✗ 等宽字体加载失败: {e}")

# 3. 测试渲染函数
print("\n2. 测试 render_search_grid 函数:")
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
    import asyncio
    path = deck_image.render_search_grid(
        items=items,
        query="苏联",
        limit=3,
        page=1,
        total=10
    )
    print(f"   ✓ 渲染成功!")
    print(f"   输出文件: {path}")
    print(f"   文件大小: {path.stat().st_size} 字节")
except Exception as e:
    print(f"   ✗ 渲染失败: {e}")
    import traceback
    traceback.print_exc()

print("\n3. 测试已结束")
print("=" * 60)
