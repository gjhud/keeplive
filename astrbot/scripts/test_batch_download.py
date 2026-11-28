#!/usr/bin/env python3
"""测试批量下载少量卡牌"""

import asyncio
import aiohttp
from pathlib import Path
from datetime import datetime

# 配置
CARD_CACHE_DIR = Path(r'C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards\deck_card_cache')
CARD_IDS_FILE = Path(r'C:\Users\Administrator\Documents\默认项目\card_ids.txt')

# 下载源
DOWNLOAD_SOURCES = [
    # 1. 官网直连
    lambda card_id: f"https://www.kards.com/images/card/v53/zh-Hans/{card_id}.avif",
    # 2. wsrv.nl 中转
    lambda card_id: f"https://wsrv.nl/?url=www.kards.com%2Fimages%2Fcard%2Fv53%2Fzh-Hans%2F{card_id}.avif&output=webp&w=400",
    # 3. weserv.nl 中转
    lambda card_id: f"https://images.weserv.nl/?url=www.kards.com%2Fimages%2Fcard%2Fv53%2Fzh-Hans%2F{card_id}.avif&output=webp&w=400",
]

async def download_card_image(session, card_id, timeout):
    """使用三层策略下载单张卡图"""
    card_id_lower = card_id.lower()
    
    for source_idx, get_url in enumerate(DOWNLOAD_SOURCES):
        url = get_url(card_id)
        
        try:
            async with session.get(url, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.read()
                    if data and len(data) > 100:
                        cache_path = CARD_CACHE_DIR / f"{card_id_lower}.webp"
                        CARD_CACHE_DIR.mkdir(parents=True, exist_ok=True)
                        cache_path.write_bytes(data)
                        return True, source_idx, len(data)
        except Exception as e:
            continue
    
    return False, -1, 0

async def test_batch_download():
    """测试批量下载10张卡图"""
    card_ids = CARD_IDS_FILE.read_text(encoding='utf-8').strip().split('\n')[:10]
    print(f"测试下载 {len(card_ids)} 张卡图")
    print(f"{'='*60}")
    
    start_time = datetime.now()
    success_count = 0
    failed_count = 0
    source_stats = {0: 0, 1: 0, 2: 0}
    
    async with aiohttp.ClientSession() as session:
        timeout = aiohttp.ClientTimeout(total=15, connect=8, sock_read=12)
        
        for i, card_id in enumerate(card_ids, 1):
            print(f"\n下载第 {i} 张: {card_id}")
            success, source_idx, size = await download_card_image(session, card_id, timeout)
            
            if success:
                success_count += 1
                source_stats[source_idx] += 1
                print(f"  ✓ 成功 - 源{source_idx+1} - {size} 字节")
            else:
                failed_count += 1
                print(f"  ✗ 失败")
    
    elapsed = (datetime.now() - start_time).total_seconds()
    print(f"\n{'='*60}")
    print(f"测试完成!")
    print(f"总耗时: {elapsed:.2f} 秒")
    print(f"\n下载结果:")
    print(f"  成功: {success_count} 张")
    print(f"  失败: {failed_count} 张")
    
    print(f"\n各源使用统计:")
    print(f"  官网直连: {source_stats[0]} 张")
    print(f"  wsrv.nl: {source_stats[1]} 张")
    print(f"  weserv.nl: {source_stats[2]} 张")

asyncio.run(test_batch_download())
