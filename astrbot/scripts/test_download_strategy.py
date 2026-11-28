#!/usr/bin/env python3
"""测试三层卡图下载策略"""

import asyncio
import aiohttp
from PIL import Image
import io
from pathlib import Path

# 添加插件目录到路径
plugin_dir = Path(r'C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards')
import sys
sys.path.insert(0, str(plugin_dir))

from deck_image import (
    CARD_IMAGE_OFFICIAL,
    CARD_IMAGE_WSsrv,
    CARD_IMAGE_weserv,
    CARD_IMAGE_kardscm,
)

async def test_download_strategy():
    print("=== 测试三层卡图下载策略 ===\n")
    
    test_cards = ["101_infantry_regiment", "t34_85", "panther"]
    
    async with aiohttp.ClientSession() as session:
        timeout = aiohttp.ClientTimeout(total=15, connect=8, sock_read=12)
        
        for card_id in test_cards:
            print(f"\n测试卡牌: {card_id}")
            print(f"{'='*50}")
            
            # 1. 官网直连
            url1 = CARD_IMAGE_OFFICIAL.format(card_id=card_id)
            print(f"1. 官网直连: {url1}")
            try:
                async with session.get(url1, timeout=timeout) as resp:
                    if resp.status == 200:
                        data = await resp.read()
                        if data:
                            img = Image.open(io.BytesIO(data))
                            img.load()
                            print(f"   ✓ 成功! 格式: {img.format}, 尺寸: {img.size}")
                        else:
                            print("   ✗ 空响应")
                    else:
                        print(f"   ✗ 状态码: {resp.status}")
            except Exception as e:
                print(f"   ✗ 错误: {e}")
            
            # 2. wsrv.nl 中转
            url2 = CARD_IMAGE_WSsrv.format(card_id=card_id)
            print(f"\n2. wsrv.nl 中转: {url2}")
            try:
                async with session.get(url2, timeout=timeout) as resp:
                    if resp.status == 200:
                        data = await resp.read()
                        if data:
                            img = Image.open(io.BytesIO(data))
                            img.load()
                            print(f"   ✓ 成功! 格式: {img.format}, 尺寸: {img.size}")
                        else:
                            print("   ✗ 空响应")
                    else:
                        print(f"   ✗ 状态码: {resp.status}")
            except Exception as e:
                print(f"   ✗ 错误: {e}")
            
            # 3. weserv.nl 中转
            url3 = CARD_IMAGE_weserv.format(card_id=card_id)
            print(f"\n3. weserv.nl 中转: {url3}")
            try:
                async with session.get(url3, timeout=timeout) as resp:
                    if resp.status == 200:
                        data = await resp.read()
                        if data:
                            img = Image.open(io.BytesIO(data))
                            img.load()
                            print(f"   ✓ 成功! 格式: {img.format}, 尺寸: {img.size}")
                        else:
                            print("   ✗ 空响应")
                    else:
                        print(f"   ✗ 状态码: {resp.status}")
            except Exception as e:
                print(f"   ✗ 错误: {e}")
            
            # 4. kardscm API
            url4 = CARD_IMAGE_kardscm.format(card_id=card_id)
            print(f"\n4. kardscm API: {url4}")
            try:
                async with session.get(url4, timeout=timeout) as resp:
                    if resp.status == 200:
                        data = await resp.read()
                        if data:
                            img = Image.open(io.BytesIO(data))
                            img.load()
                            print(f"   ✓ 成功! 格式: {img.format}, 尺寸: {img.size}")
                        else:
                            print("   ✗ 空响应")
                    else:
                        print(f"   ✗ 状态码: {resp.status}")
            except Exception as e:
                print(f"   ✗ 错误: {e}")

asyncio.run(test_download_strategy())
