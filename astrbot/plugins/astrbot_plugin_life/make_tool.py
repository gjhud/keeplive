"""【已停用 2026-12】原本让唤醒里的"我"给自己造工具。

现在这条路关掉了：模型现写的东西没人读过、也验不实。
缺东西走四种指向登记（plugin / toolkit / manual / api）。下面留着原设计说明备查：


手头没有能干这件事的东西时，别硬凑——写一个小工具出来，落进插件自己的
`tools/gen_<能力>/`，接到那个能力上，然后当场跑一次看能不能用。

这条链没有人看着，所以闸比管理页那条严：
  · import 只许标准库白名单里的
  · 危险调用（删东西、eval、os.system）直接拒
  · 生成数量有上限，防止越造越乱
"""
import asyncio
from pathlib import Path
from dataclasses import dataclass, field
from typing import Any

from astrbot.core.agent.tool import FunctionTool

from .domain import LifeError
from . import toolsmith

TOOLS_DIR = Path(__file__).resolve().parent / 'tools'
MAX_GENERATED = 8

DESCRIPTION = '【已停用】不再由模型现写工具；要接东西请走四种指向登记。'


@dataclass
class MakeTool(FunctionTool):
    name: str = 'life_make_tool'
    description: str = DESCRIPTION
    parameters: dict = field(default_factory=lambda: {
        'type': 'object',
        'properties': {
            'capability': {'type': 'string', 'description': '要接到哪个能力上，例如 draw、listen'},
            'goal': {'type': 'string', 'description': '这个工具要干什么，越具体越好'},
        },
        'required': ['capability', 'goal'],
    })
    host: Any = None
    core: Any = None
    umo: str = ''
    sender: str = ''

    def _existing(self):
        try:
            return sorted(p.name for p in TOOLS_DIR.glob('gen_*') if p.is_dir())
        except OSError:
            return []

    async def call(self, outer, **kwargs) -> str:
        # 2026-12 停用：不再让模型现写工具。
        # 理由和面板「新建工具」那条一样——写出来的东西落盘前没人读过，
        # 也只能当场跑一次，挡不住「语法没问题、其实是废物」。
        # 要用手边没有的东西，走四种指向登记：plugin / toolkit / manual / api。
        return ('现在不现写工具了。缺东西就先看能不能接到已有的插件、工具包、'
                '手写流程或者 API 上——这四种都只是登记，不写代码。')
