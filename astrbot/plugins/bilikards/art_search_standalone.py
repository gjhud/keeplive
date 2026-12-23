# -*- coding: utf-8 -*-
"""独立调用卡图对抗检索器，绕开 llm_tool 桥接层。

桥接层不给 event 参数，所有 kards_* 工具都会报
"missing 1 required positional argument: 'event'"。
这里直接实例化 CardSearcher 调 search()，不经过任何 event。

用法：
    python art_search_standalone.py <图片路径> [更多图片...]
"""
import importlib.util
import os
import sys

PLUGIN = os.path.join(
    'C:\\', 'Users', 'Administrator', 'Documents', '默认项目',
    'data', 'plugins', 'bilikards')


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(paths):
    sys.path.insert(0, PLUGIN)
    cas = load_module('card_adversarial_search',
                      os.path.join(PLUGIN, 'card_adversarial_search.py'))
    data_paths = load_module('data_paths', os.path.join(PLUGIN, 'data_paths.py'))

    cache_dir = str(data_paths.CARD_CACHE_DIR)
    print('cache_dir =', cache_dir, 'exists=', os.path.isdir(cache_dir))
    if not os.path.isdir(cache_dir):
        print('卡图缓存目录不存在，检索器起不来')
        return 1

    print('加载检索器…')
    searcher = cas.CardSearcher(cache_dir)
    print('入库卡数', len(searcher.names))

    from PIL import Image

    for p in paths:
        print()
        print('=' * 60)
        print('图片:', p)
        if not os.path.exists(p):
            print('  找不到文件')
            continue
        print('  大小 %d 字节' % os.path.getsize(p))
        with Image.open(p) as im:
            im.load()
            q = im.convert('RGB').copy()
            print('  尺寸', q.size)
        try:
            res = searcher.search(q, topk=5, refine=True)
        except Exception as e:
            print('  search 异常:', repr(e))
            continue
        verdict = res.get('verdict')
        best = res.get('best', ('', 0.0))
        ch = res.get('channel', '')
        print('  verdict=%s  channel=%s' % (verdict, ch))
        print('  top1: %s  %.1f%%' % (best[0], best[1]))
        print('  ---- top5 ----')
        for i, item in enumerate(res.get('top', [])[:5], 1):
            nm = item.get('name', '') if isinstance(item, dict) else getattr(item, 'name', str(item))
            sc = item.get('score', 0.0) if isinstance(item, dict) else getattr(item, 'score', 0.0)
            print('   %d. %-28s %.1f%%' % (i, nm, sc))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))