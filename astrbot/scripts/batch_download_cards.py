#!/usr/bin/env python3
"""批量下载所有卡牌卡图，使用三层 fallback 策略"""

import asyncio
import aiohttp
import json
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

# 统计
stats = {
    'total': 0,
    'success': 0,
    'failed': 0,
    'source_stats': {0: 0, 1: 0, 2: 0},  # 各源成功次数
}

async def download_card_image(session: aiohttp.ClientSession, card_id: str, timeout: aiohttp.ClientTimeout):
    """使用三层策略下载单张卡图"""
    card_id_lower = card_id.lower()
    
    for source_idx, get_url in enumerate(DOWNLOAD_SOURCES):
        url = get_url(card_id)
        
        try:
            async with session.get(url, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.read()
                    if data and len(data) > 100:  # 基本有效性检查
                        # 保存图片
                        cache_path = CARD_CACHE_DIR / f"{card_id_lower}.webp"
                        CACHE_DIR.mkdir(parents=True, exist_ok=True)
                        cache_path.write_bytes(data)
                        return True, source_idx, len(data)
        except Exception as e:
            continue
    
    return False, -1, 0

async def batch_download():
    """批量下载所有卡牌"""
    global stats
    
    # 读取卡牌ID
    card_ids = CARD_IDS_FILE.read_text(encoding='utf-8').strip().split('\n')
    stats['total'] = len(card_ids)
    
    print(f"开始批量下载 {stats['total']} 张卡图")
    print(f"{'='*60}")
    
    # 创建缓存目录
    CARD_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    
    # 进度记录
    start_time = datetime.now()
    success_count = 0
    failed_count = 0
    
    async with aiohttp.ClientSession() as session:
        timeout = aiohttp.ClientTimeout(total=15, connect=8, sock_read=12)
        
        for i, card_id in enumerate(card_ids, 1):
            # 显示进度
            if i % 50 == 0:
                elapsed = (datetime.now() - start_time).total_seconds()
                rate = i / elapsed if elapsed > 0 else 0
                print(f"\n进度: {i}/{stats['total']} ({i*100//stats['total']}%) | "
                      f"成功: {success_count} | 失败: {failed_count} | 速率: {rate:.1f} 张/秒")
            
            success, source_idx, size = await download_card_image(session, card_id, timeout)
            
            if success:
                success_count += 1
                stats['success'] += 1
                stats['source_stats'][source_idx] += 1
                # print(f"✓ {card_id} - 源{source_idx+1} - {size} 字节")
            else:
                failed_count += 1
                stats['failed'] += 1
    
    # 最终统计
    elapsed = (datetime.now() - start_time).total_seconds()
    print(f"\n{'='*60}")
    print(f"下载完成!")
    print(f"总耗时: {elapsed:.2f} 秒")
    print(f"平均速率: {stats['total']/elapsed:.1f} 张/秒")
    print(f"\n下载结果:")
    print(f"  成功: {success_count} 张 ({success_count*100//stats['total']}%)")
    print(f"  失败: {failed_count} 张 ({failed_count*100//stats['total']}%)")
    
    print(f"\n各源使用统计:")
    print(f"  官网直连: {stats['source_stats'][0]} 张")
    print(f"  wsrv.nl: {stats['source_stats'][1]} 张")
    print(f"  weserv.nl: {stats['source_stats'][2]} 张")
    
    # 保存统计报告
    report = {
        'timestamp': datetime.now().isoformat(),
        'total': stats['total'],
        'success': success_count,
        'failed': failed_count,
        'source_stats': stats['source_stats'],
        'elapsed_seconds': elapsed,
        'rate': stats['total']/elapsed if elapsed > 0 else 0
    }
    
    report_path = CARD_CACHE_DIR / "download_report.json"
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"\n统计报告已保存至: {report_path}")

asyncio.run(batch_download())
