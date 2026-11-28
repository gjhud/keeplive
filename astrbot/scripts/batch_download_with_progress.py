#!/usr/bin/env python3
"""批量下载所有卡牌卡图，包含进度汇报"""

import asyncio
import aiohttp
import json
from pathlib import Path
from datetime import datetime, timedelta
import time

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

class CardDownloader:
    def __init__(self):
        self.stats = {
            'total': 0,
            'success': 0,
            'failed': 0,
            'source_stats': {0: 0, 1: 0, 2: 0},
            'start_time': None,
            'last_report_time': None,
        }
        self.card_ids = []
        
    def load_card_ids(self):
        """加载卡牌ID列表"""
        self.card_ids = CARD_IDS_FILE.read_text(encoding='utf-8').strip().split('\n')
        self.stats['total'] = len(self.card_ids)
        self.stats['start_time'] = datetime.now()
        self.stats['last_report_time'] = datetime.now()
        print(f"加载了 {len(self.card_ids)} 张卡牌ID")
        
    async def download_card_image(self, session, card_id, timeout):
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
    
    def print_progress(self, downloaded=0, failed=0):
        """打印进度信息"""
        elapsed = (datetime.now() - self.stats['start_time']).total_seconds()
        rate = downloaded / elapsed if elapsed > 0 else 0
        progress = downloaded * 100 // self.stats['total']
        
        print(f"\n{'='*60}")
        print(f"下载进度: {downloaded}/{self.stats['total']} ({progress}%)")
        print(f"已用时间: {elapsed:.1f} 秒")
        print(f"平均速率: {rate:.2f} 张/秒")
        print(f"成功: {downloaded} 张 | 失败: {failed} 张")
        print(f"各源使用: 官网{self.stats['source_stats'][0]} | wsrv.nl{self.stats['source_stats'][1]} | weserv.nl{self.stats['source_stats'][2]}")
    
    async def save_report(self, downloaded, failed):
        """保存详细统计报告"""
        elapsed = (datetime.now() - self.stats['start_time']).total_seconds()
        report = {
            'timestamp': datetime.now().isoformat(),
            'total': self.stats['total'],
            'downloaded': downloaded,
            'failed': failed,
            'source_stats': self.stats['source_stats'],
            'elapsed_seconds': elapsed,
            'rate': downloaded / elapsed if elapsed > 0 else 0
        }
        
        report_path = CARD_CACHE_DIR / "download_report.json"
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        print(f"详细报告已保存至: {report_path}")
    
    async def run_batch_download(self):
        """执行批量下载"""
        self.load_card_ids()
        
        print(f"开始批量下载 {self.stats['total']} 张卡图")
        print(f"{'='*60}")
        
        # 创建缓存目录
        CARD_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        
        success_count = 0
        failed_count = 0
        
        async with aiohttp.ClientSession() as session:
            timeout = aiohttp.ClientTimeout(total=15, connect=8, sock_read=12)
            
            for i, card_id in enumerate(self.card_ids, 1):
                # 每5分钟汇报一次进度
                if i % 50 == 0 or i == self.stats['total']:
                    elapsed = (datetime.now() - self.stats['start_time']).total_seconds()
                    if elapsed >= 300:  # 5分钟
                        self.print_progress(success_count, failed_count)
                        await self.save_report(success_count, failed_count)
                        self.stats['last_report_time'] = datetime.now()
                
                success, source_idx, size = await download_card_image(session, card_id, timeout)
                
                if success:
                    success_count += 1
                    self.stats['success'] += 1
                    self.stats['source_stats'][source_idx] += 1
                else:
                    failed_count += 1
                    self.stats['failed'] += 1
        
        # 最终报告
        self.print_progress(success_count, failed_count)
        await self.save_report(success_count, failed_count)
        print(f"\n{'='*60}")
        print("批量下载完成!")

async def main():
    downloader = CardDownloader()
    await downloader.run_batch_download()

if __name__ == "__main__":
    asyncio.run(main())
