#!/usr/bin/env python3
"""测试卡图下载功能"""

import asyncio
import aiohttp
from PIL import Image
import io

async def test_card_download():
    print("测试卡图下载...")
    
    card_ids = ["101_infantry_regiment", "t34_85", "panther"]
    urls = []
    
    for card_id in card_ids:
        url = f"https://wsrv.nl/?url=www.kards.com%2Fimages%2Fcard%2Fv53%2Fzh-Hans%2F{card_id}.avif&output=webp&w=400"
        urls.append((card_id, url))
    
    async with aiohttp.ClientSession() as session:
        for card_id, url in urls:
            print(f"\n测试 {card_id}...")
            try:
                async with session.get(url, timeout=15) as response:
                    print(f"  状态码: {response.status}")
                    if response.status == 200:
                        data = await response.read()
                        print(f"  文件大小: {len(data)} 字节")
                        if len(data) > 0:
                            try:
                                img = Image.open(io.BytesIO(data))
                                img.load()
                                print(f"  ✓ 图片格式: {img.format}, 尺寸: {img.size}, 模式: {img.mode}")
                                # 保存测试
                                output_path = f"C:/Users/Administrator/Documents/默认项目/test_{card_id}.webp"
                                img.convert("RGB").save(output_path, "JPEG")
                                print(f"  ✓ 已保存至 {output_path}")
                            except Exception as e:
                                print(f"  ✗ 图片解析失败: {e}")
                        else:
                            print("  ✗ 空响应")
                    else:
                        print(f"  ✗ 下载失败")
            except Exception as e:
                print(f"  ✗ 连接错误: {e}")

asyncio.run(test_card_download())
