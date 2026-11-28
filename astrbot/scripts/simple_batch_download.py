#!/usr/bin/env python3
"""简单批量下载脚本，每5分钟汇报进度"""

import asyncio
import aiohttp
from pathlib import Path
from datetime import datetime
import time

CARD_CACHE_DIR = Path(r'C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards\deck_card_cache')
CARD_IDS_FILE = Path(r'C:\Users\Administrator\Documents\默认项目\card_ids.txt')

# 下载源
DOWNLOAD_SOURCES = [
    lambda card_id: f"https://wsrv.nl/?url=www.kards.com%2Fimages%2Fcard%2Fv53%2Fzh-Hans%2F{card_id}.avif&output=webp&w=400",
    lambda card_id: f"https://images.weserv.nl/?url=www.kards.com%2Fimages%2Fcard%2Fv53%2Fzh-Hans%2F{card_id}.avif&output=webp&w=400",
]

async def download_card(session, card_id, timeout):
    """下载单张卡图"""
    for get_url in DOWNLOAD_SOURCES:
        url = get_url(card_id)
        try:
            async with session.get(url, timeout=timeout) as resp:
                if resp.status == 200:
                    data = await resp.read()
                    if data and len(data) > 100:
                        cache_path = CARD_CACHE_DIR / f"{card_id.lower()}.webp"
                        CARD_CACHE_DIR.mkdir(parents=True, exist_ok=True)
                        cache_path.write_bytes(data)
                        return True
        except:
            continue
    return False

async def batch_download():
    """批量下载"""
    card_ids = CARD_IDS_FILE.read_text(encoding='utf-8').strip().split('\n')
    total = len(card_ids)
    start_time = time.time()
    success = 0
    failed = 0
    
    print(f"开始下载 {total} 张卡图")
    print(f"{'='*60}")
    
    async with aiohttp.ClientSession() as session:
        timeout = aiohttp.ClientTimeout(total=15, connect=8, sock_read=12)
        
        for i, card_id in enumerate(card_ids, 1):
            # 每50张或到达终点时汇报进度
            if i % 50 == 0 or i == total:
                elapsed = time.time() - start_time
                rate = i / elapsed if elapsed > 0 else 0
                progress = i * 100 // total
                
                print(f"\n进度: {i}/{total} ({progress}%)")
                print(f"已用时间: {elapsed:.1f} 秒")
                print(f"平均速率: {rate:.2f} 张/秒")
                print(f"成功: {success} 张 | 失败: {failed} 张")
                
                # 保存到文件
                report = {
                    'timestamp': datetime.now().isoformat(),
                    'current': i,
                    'total': total,
                    'success': success,
                    'failed': failed,
                    'elapsed': elapsed,
                    'rate': rate
                }
                report_path = CARD_CACHE_DIR / "progress.json"
                with open(report_path, 'w', encoding='utf-8') as f:
                    import json
                    json.dump(report, f, indent=2)
            
            if await download_card(session, card_id, timeout):
                success += 1
            else:
                failed += 1
    
    elapsed = time.time() - start_time
    print(f"\n{'='*60}")
    print(f"下载完成!")
    print(f"总耗时: {elapsed:.1f} 秒")
    print(f"成功: {success} 张 | 失败: {failed} 张")

asyncio.run(batch_download())
