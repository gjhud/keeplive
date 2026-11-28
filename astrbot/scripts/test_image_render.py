#!/usr/bin/env python3
"""测试图片渲染功能"""

import sys
from pathlib import Path

# 添加插件目录到路径
plugin_dir = Path(r'C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards')
sys.path.insert(0, str(plugin_dir))

# 导入模块
from deck_code import decode_deck_code

# 创建临时模块包装器
import importlib.util
spec = importlib.util.spec_from_file_location("deck_image", plugin_dir / "deck_image.py")
deck_image = importlib.util.module_from_spec(spec)
spec.loader.exec_module(deck_image)

# 测试卡组码解析和渲染
test_code = "%%53|5ucCbn;5W6LctbjdicAbO;6Q7qcEd7ddd4;cy"

try:
    deck = decode_deck_code(test_code)
    print(f"卡组码解析成功:")
    print(f"  主国: {deck.main_faction}")
    print(f"  盟国: {deck.ally_faction}")
    print(f"  总张数: {deck.total}")
    
    # 测试字体
    print(f"\n字体路径: {deck_image.FONT_PATH}")
    print(f"等宽字体路径: {deck_image.MONO_FONT_PATH}")
    
    from PIL import ImageFont
    try:
        font = ImageFont.truetype(deck_image.FONT_PATH, 16)
        print("✓ 字体加载成功")
    except Exception as e:
        print(f"✗ 字体加载失败: {e}")
        font = ImageFont.load_default()
        print("使用默认字体")
    
    # 测试渲染
    cards_path, info_path = deck_image.render_deck_images(deck)
    print(f"\n图片渲染成功:")
    print(f"  卡图墙: {cards_path}")
    print(f"  信息图: {info_path}")
    
except Exception as e:
    print(f"错误: {e}")
    import traceback
    traceback.print_exc()
