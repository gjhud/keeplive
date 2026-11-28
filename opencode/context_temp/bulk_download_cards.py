import asyncio
import io
import json
import time
from pathlib import Path
from urllib.parse import quote

import aiohttp
from PIL import Image

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
DATA = ROOT / "data" / "plugin_data" / "bilikards"
CACHE = DATA / "deck_card_cache"
CACHE.mkdir(parents=True, exist_ok=True)

cards = json.loads((DATA / "deck_cards.json").read_text(encoding="utf-8"))["cards"]
ids = sorted({str(v[0]).lower() for v in cards.values() if v and v[0]})
print("total cards:", len(ids), flush=True)

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


def build_urls(card_id: str, retry: bool = False) -> list[str]:
    q = quote(card_id, safe="")
    wsrv = (
        f"https://wsrv.nl/?url=www.kards.com%2Fimages%2Fcard%2Fv53%2Fzh-Hans%2F{q}.avif"
        "&output=webp&w=400"
    )
    weserv = (
        f"https://images.weserv.nl/?url=www.kards.com%2Fimages%2Fcard%2Fv53%2Fzh-Hans%2F{q}.avif"
        "&output=webp&w=400"
    )
    official = f"https://www.kards.com/images/card/v53/zh-Hans/{q}.avif"
    api = f"https://api.kards.com/cards/{q}/image"
    order = [wsrv, weserv, official, api]
    if retry:
        order = [weserv, wsrv, official, api]
    return order


async def fetch_one(session, sem, card_id: str, retry: bool = False) -> tuple[str, str]:
    target = CACHE / f"{card_id}.webp"
    if target.exists() and target.stat().st_size > 100:
        return card_id, "skip"
    timeout = aiohttp.ClientTimeout(total=35 if retry else 20, connect=10, sock_read=15)
    async with sem:
        for url in build_urls(card_id, retry):
            try:
                async with session.get(url, timeout=timeout) as resp:
                    if resp.status != 200:
                        continue
                    blob = await resp.read()
                if len(blob) < 100:
                    continue
                with Image.open(io.BytesIO(blob)) as im:
                    im.load()
                tmp = target.with_suffix(".tmp")
                tmp.write_bytes(blob)
                tmp.replace(target)
                return card_id, "ok"
            except Exception:
                continue
    return card_id, "fail"


async def run_pass(session, ids, concurrency, retry=False):
    sem = asyncio.Semaphore(concurrency)
    tasks = [asyncio.create_task(fetch_one(session, sem, cid, retry)) for cid in ids]
    counts = {"ok": 0, "skip": 0, "fail": 0}
    failed = []
    done = 0
    started = time.monotonic()
    for task in asyncio.as_completed(tasks):
        cid, result = await task
        counts[result] += 1
        if result == "fail":
            failed.append(cid)
        done += 1
        if done % 100 == 0:
            print(
                f"progress {done}/{len(ids)} ok={counts['ok']} skip={counts['skip']} "
                f"fail={counts['fail']} elapsed={time.monotonic()-started:.0f}s",
                flush=True,
            )
    return counts, failed


async def main():
    connector = aiohttp.TCPConnector(limit=12, ttl_dns_cache=300)
    headers = {"User-Agent": UA, "Referer": "https://www.kards.com/"}
    started = time.monotonic()
    async with aiohttp.ClientSession(connector=connector, headers=headers) as session:
        counts, failed = await run_pass(session, ids, 10, retry=False)
        print("pass1", counts, "failed", len(failed), flush=True)
        if failed:
            counts2, failed2 = await run_pass(session, failed, 4, retry=True)
            print("pass2", counts2, "still failed", len(failed2), flush=True)
            failed = failed2
    cached = [p for p in CACHE.glob("*.webp") if p.stat().st_size > 100]
    total_bytes = sum(p.stat().st_size for p in cached)
    print(
        f"DONE cached={len(cached)}/{len(ids)} bytes={total_bytes} "
        f"elapsed={time.monotonic()-started:.0f}s",
        flush=True,
    )
    if failed:
        print("failed sample:", failed[:30], flush=True)


asyncio.run(main())
