"""让唤醒时的"我"能自己写手札。

life 的核心是"安排 → 真做过 → 记下来"。前两步现在能走了，
最后一步之前没有口子——模型只能在自己的思考里说"今天读了点什么"，
那些话进不了手札，页面也就看不到。

这个工具补上这一步：它直接往 records 里写一条 `note` 级手札，
写完立刻出现在生活页面的「手札」里。

刻意不做成"想好了自动落盘"：
写不写、写什么，得是它自己按下那个键。
"""
import asyncio
import uuid
from dataclasses import dataclass, field
from typing import Any

from astrbot.core.agent.tool import FunctionTool

from .domain import BOT, LifeError, local_day


@dataclass
class JournalTool(FunctionTool):
    name: str = 'life_write_journal'
    description: str = (
        '往生活插件里写一条手札，写完立刻出现在生活页面的「生活记忆」里，'
        '也会同步给「从绫开始」当作你自己的记忆。'
        '有真正想留下来的事、或者一句没头没尾的感想，就用它。'
        '这是写给自己的，不是汇报，别写"我已完成任务"这种话。'
        '一天里可以写多条。'
        'importance 是这条在你心里的分量，1 很轻 / 3 平常 / 5 记牢——自己定级，别一律填 3。'
        'tool / topic 是标签：这条写的事用到了什么本事、属于哪个主题，填得上就填。'
    )
    parameters: dict = field(default_factory=lambda: {
        'type': 'object',
        'properties': {
            'text': {
                'type': 'string',
                'description': '手札正文，第一人称，别超过 2000 字',
            },
            'unfinished': {
                'type': 'string',
                'description': '还惦记着、没做完的事。可以不填',
            },
            'importance': {
                'type': 'integer',
                'minimum': 1,
                'maximum': 5,
                'description': '这条手札的重要程度，1 很轻 / 3 平常 / 5 记牢。自己定级，别一律填 3',
            },
            'tool': {
                'type': 'string',
                'description': '工具标签：这条写的事用到了什么本事（能力名，多个用逗号）。可不填',
            },
            'topic': {
                'type': 'string',
                'description': '主题标签：这条写的事属于哪个主题（主题名或编号）。可不填',
            },
        },
        'required': ['text'],
    })
    core: Any = None

    async def call(self, context, **kwargs) -> str:
        text = str(kwargs.get('text') or '').strip()
        if not text:
            return '正文是空的，没写。'
        if self.core is None:
            return '生活核心没接上，写不了。'
        # 重要程度是「让 bot 自己定」，但不强制：没填就留空（从绫那边显示"未标"）。
        # 硬要求必填会把一次正常的写手札拖成两步（先被拒、再补字段），
        # 而 tick 唤醒的步数上限本来就紧。填了就必须是 1–5。
        importance = kwargs.get('importance')
        if importance is not None and (type(importance) is not int or not 1 <= importance <= 5):
            return '重要程度要给 1–5 的整数（1 很轻、5 记牢），或者先不填。'
        unfinished = str(kwargs.get('unfinished') or '').strip()[:4000]
        tag_tool = str(kwargs.get('tool') or '').strip()[:200]
        raw_topic = str(kwargs.get('topic') or '').strip()[:80]
        notice = ''
        topic_id = ''
        if raw_topic:
            def _look():
                with self.core.store.read() as db:
                    hit = db.execute('SELECT id FROM topics WHERE id=? OR name=?',
                                     (raw_topic, raw_topic)).fetchone()
                return hit[0] if hit else ''
            try:
                topic_id = await asyncio.to_thread(_look)
            except Exception:
                topic_id = ''
            if not topic_id:
                notice = f'（主题「{raw_topic}」没找到，这条没标主题）'
        try:
            profile = await asyncio.to_thread(self.core.profile)
            day = local_day(self.core.clock(), profile['timezone'])
            payload = {
                'day': day,
                'level': 'note',
                'text': text[:8000],
                'unfinished': unfinished,
                'checkpoint': {},
                'selected': False,
            }
            if importance is not None: payload['importance'] = importance
            if tag_tool: payload['tool'] = tag_tool
            if topic_id: payload['topic'] = topic_id
            row = await asyncio.to_thread(
                lambda: self.core.put(BOT, 'journal', payload,
                                      'bot-note-' + uuid.uuid4().hex[:12]))
            tail = f"，重要度 {importance}" if importance is not None else ""
            return f"记下了（{day}，手札 {row['id'][:8]}{tail}）。" + notice
        except LifeError as exc:
            return f'没写成：{exc.message}'
        except Exception as exc:
            return f'没写成：{exc!r}'[:200]
