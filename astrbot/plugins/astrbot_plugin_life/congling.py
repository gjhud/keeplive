"""从绫那条线上的素材：日记、梦。

为什么接这个：生活插件这条线的材料——手札、日程、【还惦记着】——
全都指向同一件事。实测 29 条手札里 17 条在算流星雨，连着几趟醒来
都在同一页纸上打转。原因不是没自由，是**每次醒来能看到的自己只有一个侧面**。

从绫那边存着 46 篇日记、几十段梦，题材完全不一样：
「夜里想起望山」「没敢说出口的那句」、梦见水面上浮着插件一样的方块……
那是同一个人在另一条线留下的记录。接进来，她眼前才有别的东西可看。

规矩：只读、短连接、表不存在就返回空。没装从绫也不能把唤醒搞挂。
"""
import json
import sqlite3
from pathlib import Path

DIARY_DAYS = 3
DIARY_LIMIT = 2
DIARY_CLIP = 260
DREAM_CLIP = 320
MEM_LIMIT = 5
MEM_CLIP = 90


def _db_path():
    """从绫的库。从本文件往上找 plugin_data/astrbot_plugin_congling/。"""
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / 'plugin_data' / 'astrbot_plugin_congling' / 'congling.db'
        if candidate.exists():
            return candidate
    return None


def _connect():
    path = _db_path()
    if path is None:
        return None
    try:
        db = sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=3)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA busy_timeout=3000')
        return db
    except Exception:
        return None


def _clip(value, limit):
    text = '' if value is None else str(value).replace('\n', ' ').strip()
    return text if len(text) <= limit else text[:limit] + '…'


def recent_diary(limit=DIARY_LIMIT):
    db = _connect()
    if db is None:
        return []
    try:
        rows = db.execute(
            'SELECT day_key, title, text, mood, tags FROM mem_diary '
            'WHERE hidden=0 OR hidden IS NULL ORDER BY day_key DESC, id DESC LIMIT ?',
            (int(limit),)).fetchall()
    except Exception:
        return []
    finally:
        db.close()
    out = []
    for row in rows:
        mood = str(row['mood'] or '').strip()
        out.append({
            'day': str(row['day_key'] or ''),
            'title': str(row['title'] or '').strip(),
            'mood': mood,
            'text': _clip(row['text'], DIARY_CLIP),
        })
    return out


def recent_dream(limit=1):
    db = _connect()
    if db is None:
        return []
    try:
        rows = db.execute(
            "SELECT night_key, dream_json FROM night_dream_plan "
            "WHERE status='delivered' AND dream_json IS NOT NULL AND dream_json!='' "
            'ORDER BY rowid DESC LIMIT ?', (int(limit),)).fetchall()
    except Exception:
        return []
    finally:
        db.close()
    out = []
    for row in rows:
        try:
            body = json.loads(row['dream_json'])
        except Exception:
            continue
        text = _clip(body.get('text'), DREAM_CLIP)
        if not text:
            continue
        out.append({'night': str(row['night_key'] or ''),
                    'text': text,
                    'tags': [str(x) for x in (body.get('tags') or [])][:3]})
    return out


def memories(owner_id='', limit=MEM_LIMIT):
    """从绫的记忆原子——只挑对她自己有用的那两类。

    这张表有 8831 行，取法很讲究：
      · 按重要度排，前面全是"洛水是群友共养的机器人"这种群介绍
      · 按时间排，全是群友的闲话（胖橘对身高自卑、老鼠人要更新 DSH）
      · scope='self' 是日记的副本，跟已经接进来的日记重复
    真正有意义的只有：
      1) 跟他之间的对话记忆（scope=user + 他的号）
      2) 关于她自己的关系（kind=relation 且提到了她）
    群友的情绪和约定一律不取——那是别人的心事，不该出现在她的本子里。
    """
    db = _connect()
    if db is None:
        return []
    try:
        rows = db.execute(
            "SELECT kind, text, importance FROM mem_atom "
            "WHERE status='active' AND text NOT LIKE '我写的%' "
            "AND ((scope='user' AND subject_id=?) "
            "     OR (kind='relation' AND text LIKE '%洛水%')) "
            "ORDER BY importance DESC, created_at DESC LIMIT ?",
            (str(owner_id or ''), int(limit))).fetchall()
    except Exception:
        return []
    finally:
        db.close()
    out = []
    seen = set()
    for row in rows:
        text = _clip(row['text'], MEM_CLIP)
        if not text or text in seen:
            continue
        seen.add(text)
        out.append({'kind': str(row['kind'] or ''), 'text': text})
    return out


def block(owner_id='', brief=False):
    """拼成一段。读不到就返回空，调用方直接跳过。"""
    diaries = recent_diary()
    dreams = recent_dream()
    if not diaries and not dreams and not memories(owner_id):
        return ''
    lines = ['【你另一条线上写下的 · 同一个人，换了个本子记】']
    if brief:
        # 只留标题：日记正文是这条线上最长的一块，砍它最省字数。
        # 想看得细，她可以自己去翻（那边有面板）。
        for item in diaries:
            head = f"- {item['day']}"
            if item['title']:
                head += f"「{item['title']}」"
            if item['mood']:
                head += f"（{item['mood']}）"
            lines.append(head)
        lines.append('（只留了标题。想细看，那边的本子自己能翻。）')
        if not dreams:
            lines.append('（这些是你自己写的，不是你看到的消息。）')
            return '\n'.join(lines)
    else:
        for item in diaries:
            head = f"- {item['day']}"
            if item['title']:
                head += f"「{item['title']}」"
            if item['mood']:
                head += f"（{item['mood']}）"
            lines.append(head)
            if item['text']:
                lines.append('  ' + item['text'])
    for item in dreams:
        head = '【梦' + (f' · {item["night"]}' if item['night'] else '') + '】'
        if item['tags']:
            head += '（' + '、'.join(item['tags']) + '）'
        lines.append(head)
        body = item['text']
        lines.append('  ' + (_clip(body, 120) if brief else body))
    mem = memories(owner_id)
    if mem:
        lines.append('【他那边还记着的事】')
        for item in mem:
            lines.append('- ' + item['text'])
    lines.append('（这些是你自己写的、自己做的梦，不是你看到的消息。'
                 '想接着想就接着想，不接也行。）')
    return '\n'.join(lines)
