#!/usr/bin/env python3
"""测试字体加载"""

import sys
from pathlib import Path

# 添加插件目录到路径
plugin_dir = Path(r'C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards')
sys.path.insert(0, str(plugin_dir))

# 导入模块
from deck_image import FONT_PATH, MONO_FONT_PATH

print(f"字体路径: {FONT_PATH}")
print(f"等宽字体路径: {MONO_FONT_PATH}")

# 检查文件是否存在
font_path = Path(FONT_PATH)
mono_path = Path(MONO_FONT_PATH)

print(f"\n字体文件存在: {font_path.exists()}")
print(f"等宽字体文件存在: {mono_path.exists()}")

# 测试加载字体
from PIL import ImageFont
try:
    font = ImageFont.truetype(FONT_PATH, 16)
    print(f"✓ 字体加载成功: {FONT_PATH}")
except Exception as e:
    print(f"✗ 字体加载失败: {e}")

try:
    mono_font = ImageFont.truetype(MONO_FONT_PATH, 16)
    print(f"✓ 等宽字体加载成功: {MONO_FONT_PATH}")
except Exception as e:
    print(f"✗ 等宽字体加载失败: {e}")

# 测试实际渲染
from PIL import Image, ImageDraw
try:
    img = Image.new('RGB', (100, 50), 'white')
    draw = ImageDraw.Draw(img)
    draw.text((10, 10), "KARDS", font=ImageFont.truetype(FONT_PATH, 16))
    img.save(r'C:\Users\Administrator\Documents\默认项目\test_font.png')
    print(f"✓ 渲染测试成功，图片已保存")
except Exception as e:
    print(f"✗ 渲染测试失败: {e}")
