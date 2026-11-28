#!/usr/bin/env python3
"""简单测试：字体和渲染"""

from PIL import Image, ImageDraw, ImageFont

# 测试字体
font_path = "C:/Windows/Fonts/simhei.ttf"
print(f"测试字体路径: {font_path}")

# 检查文件是否存在
import os
print(f"文件存在: {os.path.exists(font_path)}")

# 尝试加载字体
try:
    font = ImageFont.truetype(font_path, 16)
    print("✓ 字体加载成功")
except Exception as e:
    print(f"✗ 字体加载失败: {e}")
    font = ImageFont.load_default()
    print("使用默认字体")

# 创建图片并测试渲染
img = Image.new('RGB', (200, 100), 'white')
draw = ImageDraw.Draw(img)

try:
    draw.text((10, 10), "KARDS 测试", font=font, fill='black')
    img.save("C:/Users/Administrator/Documents/默认项目/test_render.png")
    print("✓ 渲染成功，图片已保存")
except Exception as e:
    print(f"✗ 渲染失败: {e}")
