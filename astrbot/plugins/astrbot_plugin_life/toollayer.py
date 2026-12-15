"""工具层：让唤醒时的"我"知道自己有什么，但一次只给目录，详情按需打开。

为什么要这两步：
- 一次把所有工具的完整说明塞进提示词，几十个工具就是几千字，每趟醒来都付这个钱；
- 而且大部分趟次只用得上一个。

所以分两步：
  1. 材料里给一份**目录**：每层一句话（介绍可由管理员在能力登记表里覆盖）；
  2. 它挑中哪个，调 `life_tool_open`：
     · plugin  → 把那个插件下的工具真正挂进本轮 ToolSet，下一轮就能直接调；
     · toolkit → 给出入口脚本、相对路径、使用手册（README 或管理员填的路径）。

发现顺序：宿主注册表（最准）→ 插件内 tools/ → 管理员额外登记的外部工具包。
一律只读，不改任何插件的文件。
"""
from __future__ import annotations

import re
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from astrbot.core.agent.tool import FunctionTool

PLUGIN_RE = re.compile(r'astrbot_plugin_[A-Za-z0-9_]+')
MANUAL_NAMES = ('README.md', 'README.txt', 'readme.md', '使用说明.md', '_来源说明.md', 'MANUAL.md')
INDEX_PER_LAYER = 12
INDEX_INTRO = 60
MANUAL_CHARS = 1800

ENTRY_NAMES = ('search.py', 'cli.py', '__main__.py', 'main.py', 'run.py')


def _clean_md(value):
    """README 首行常是 `# 标题` / `> 面向：…` / `**加粗**`，清掉这些符号再当介绍。"""
    text = str(value or '').strip()
    for _ in range(2):
        text = text.lstrip('#> ').strip()
    text = text.replace('**', '').replace('`', '')
    return text


def _short(value, limit=INDEX_INTRO):
    text = ' '.join(_clean_md(value).split())
    return text if len(text) <= limit else text[:limit] + '…'


def _first_sentence(value, limit=INDEX_INTRO):
    text = _short(value, 400)
    for mark in ('。', '\n', '；'):
        if mark in text[:limit]:
            return text.split(mark)[0][:limit]
    return _short(text, limit)


def _owner_plugin(tool):
    hit=PLUGIN_RE.search(str(getattr(tool,'handler_module_path','') or ''))
    if hit:return hit.group(0)
    """认一个工具属于哪个插件：模块路径里那段 astrbot_plugin_xxx 最可靠。"""
    for holder in (tool, getattr(tool, 'handler', None), type(tool)):
        module = getattr(holder, '__module__', '') or ''
        hit = PLUGIN_RE.search(module)
        if hit:
            return hit.group(0)
    name = str(getattr(tool, 'name', '') or '')
    for part in name.split('_'):
        if part.startswith('astrbot'):
            return part
    return 'astrbot_plugin_life'


def _registered(context):
    """宿主注册表里的全部 llm_tool。拿不到就返回空，唤醒照常进行。"""
    try:
        registry = context.provider_manager.llm_tools
        return [t for t in (getattr(registry,'func_list',[]) or []) if getattr(t,'active',True)]
    except Exception:
        return []


def _manual_in(folder):
    base = Path(folder)
    for name in MANUAL_NAMES:
        candidate = base / name
        if candidate.is_file():
            return candidate
    try:
        for candidate in sorted(base.glob('*.md'))[:1]:
            return candidate
    except OSError:
        pass
    return None


def _entry_in(folder):
    """只认约定入口名。不退回"目录里随便哪个 .py"——工作区里到处是脚本，
    那样会把聊天记录目录也当成工具包。"""
    base = Path(folder)
    for name in ENTRY_NAMES:
        candidate = base / name
        if candidate.is_file():
            return candidate
    return None


def _overrides(core):
    """管理员在能力登记表里写的一句话介绍与手册位置，键是工具层 key。"""
    out = {}
    try:
        for action_id, row in (core.binder().all() or {}).items():
            out[str(action_id)] = {'mode': row.get('mode') or '', 'intro': row.get('label') or '',
                                   'manual': row.get('flow') or '', 'name': row.get('label') or '',
                                   'tools':json.loads(row.get('tools') or '[]'),'ref': row.get('ref') or ''}
    except Exception:
        return out
    return out


_CACHE = {'at': 0.0, 'key': None, 'items': None}
_CACHE_TTL = 20.0        # 秒：每拍唤醒都要这份目录，而插件注册表几秒内不会变


def discover(context, core):
    """列工具层（带 20 秒缓存）。

    2026-12-15：心跳一拍（60 秒）就会调一次这里，每次都全量扫插件注册表 +
    读管理员覆盖表 + 读每个工具包目录。加个短缓存，改完面板里的介绍最多晚 20 秒生效。
    """
    import time as _time
    key = (id(core),getattr(core,'binding_rev',0),tuple(id(t) for t in _registered(context)))
    now = _time.monotonic()
    if _CACHE['items'] is not None and _CACHE['key'] == key and (now - _CACHE['at']) < _CACHE_TTL:
        return _CACHE['items']
    items = _discover(context, core)
    _CACHE.update(at=now, key=key, items=items)
    return items


def _discover(context, core):
    """列出工具层。返回 [{key, layer, name, intro, ref, manual, tools, auto}]。"""
    items, seen = [], set()
    over = _overrides(core)
    for action,row in over.items():
        layer=row['mode']
        if layer not in ('manual','api','plugin'):continue
        key={'api':'a:','manual':'m:','plugin':'p:'}[layer]+action
        items.append(dict(key=key,layer=layer,name=row['name'] or action,
            intro=_short(row['intro'] or row['manual'] or action),ref=Path(row['ref']).name if layer=='plugin' else action,
            manual=row['manual'],tools=row['tools'],auto=False))
        seen.add(key)

    # ---- 1) 插件层：宿主注册表按插件分组 --------------------------------
    groups = {}
    for tool in _registered(context):
        plugin = _owner_plugin(tool)
        if plugin == 'astrbot_plugin_life':
            # 自己的 life_* 已经直接挂在手上了，别在目录里再列一遍自己。
            continue
        groups.setdefault(plugin, []).append(tool)
    for plugin, tools in sorted(groups.items()):
        key = 'p:' + plugin.replace('astrbot_plugin_', '', 1)
        if key in seen:
            continue
        seen.add(key)
        custom = over.get(key) or over.get(plugin) or {}
        names = [str(getattr(t, 'name', '') or '') for t in tools if getattr(t, 'name', None)]
        intro = custom.get('intro') or _first_sentence(getattr(tools[0], 'description', ''))
        items.append({'key': key, 'layer': 'plugin', 'name': custom.get('name') or plugin,
                      'intro': _short(intro), 'ref': plugin, 'manual': custom.get('manual') or '',
                      'tools': names, 'auto': True})

    # ---- 2) 工具包层：插件自带 tools/ --------------------------------
    try:
        from .core import scan_tools as _scan_builtin
        builtin = _scan_builtin()
    except Exception:
        builtin = {}
    for name, (label, entry) in sorted(builtin.items()):
        if name in over:continue
        key = 't:' + name
        if key in seen:
            continue
        seen.add(key)
        custom = over.get(key) or over.get(name) or {}
        folder = Path(entry).parent
        manual = custom.get('manual') or ''
        found = _manual_in(folder)
        intro = custom.get('intro') or ''
        if not intro and found is not None:
            try:
                intro = _first_sentence(found.read_text(encoding='utf-8', errors='replace'), 90)
            except OSError:
                intro = ''
        items.append({'key': key, 'layer': 'toolkit', 'name': custom.get('name') or name,
                      'intro': _short(intro or label), 'ref': str(folder),
                      'manual': manual or (str(found) if found else ''),
                      'tools': [], 'auto': True})

    # ---- 3) 外部工具包：只认管理员显式登记的 ----------------------------
    # 不再遍历 extra_roots 的子目录：那棵树是工作区，几十个目录里一半带脚本，
    # 全扫进来会变成几十页噪声，反而看不出哪个真能用。
    # 登记走面板的能力表（mode=toolkit，label=一句话介绍，flow=手册/说明位置）。
    for action_id, row in sorted(over.items()):
        if row.get('mode') != 'toolkit':
            continue
        key = 't:' + action_id
        if key in seen:
            continue
        ref = row.get('ref') or ''
        folder = Path(ref) if ref else None
        if folder is None or not folder.is_dir():
            continue
        seen.add(key)
        manual = row.get('manual') or ''
        if not (manual and Path(manual).is_file()):
            found = _manual_in(folder)
            manual = str(found) if found is not None else manual
        items.append({'key': key, 'layer': 'toolkit',
                      'name': row.get('name') or folder.name,
                      'intro': _short(row.get('intro') or '外部工具包'),
                      'ref': str(folder), 'manual': manual, 'tools': [], 'auto': False})
    return items


def render_index(items, per_layer=INDEX_PER_LAYER):
    """目录文本。只给"是什么"，不给"怎么用"——怎么用等它挑完再问。"""
    if not items:
        return ''
    lines = ['【工具层 · 目录】',
             '你手边有不少东西，但这里只列名字和一句话。决定用哪个之后，先调 life_tool_open 取它的用法，再动手。']
    blocks = (('plugin', '· 插件（打开后它的工具直接可调）'),
              ('toolkit', '· 工具包（打开后看手册和可用入口）'),('manual','· 手写流程'),('api','· API 能力'))
    for layer, title in blocks:
        rows = [item for item in items if item['layer'] == layer]
        if not rows:
            continue
        lines.append(title)
        for item in rows[:per_layer]:
            suffix = f'〔{len(item["tools"])} 个工具〕' if layer == 'plugin' and item['tools'] else ''
            lines.append(f'  - {item["key"]}｜{item["name"]}：{item["intro"]}{suffix}')
        if len(rows) > per_layer:
            lines.append(f'  …这一层还有 {len(rows) - per_layer} 项，用 life_tool_list 看全。')
    lines.append('没有合适的，就别硬凑——这不是清单，是手边有什么。')
    return '\n'.join(lines)


def render_full(items, layer='all'):
    rows = [item for item in items if layer in ('all', item['layer'])]
    if not rows:
        return '工具层是空的。'
    lines = []
    for item in rows:
        head = f'{item["key"]}｜{item["name"]}（{item["layer"]}）：{item["intro"]}'
        if item['tools']:
            head += '｜工具：' + '、'.join(item['tools'][:12])
        if item['manual'] and item['layer']=='toolkit':
            head += '｜手册：' + item['manual']
        lines.append(head)
    return '\n'.join(lines)


def _mount(context, item, holder):
    """把插件层这一项下面的工具真正挂进本轮 ToolSet。返回挂上的名字。"""
    if holder is None:
        return []
    tools = holder.get('tools')
    loaded = holder.setdefault('loaded', set())
    if tools is None:
        return []
    names = []
    for tool in _registered(context):
        if _owner_plugin(tool) != item['ref']:
            continue
        name = str(getattr(tool, 'name', '') or '')
        if item['tools'] and name not in item['tools']:continue
        if not name:
            continue
        try:
            if name not in loaded:
                tools.add_tool(tool)
                loaded.add(name)
            names.append(name)
        except Exception:
            continue
    return names


def _detail_plugin(context, item, holder):
    mounted = _mount(context, item, holder)
    lines = [f'已打开：{item["name"]}（插件）']
    if item['intro']:
        lines.append('它是干什么的：' + item['intro'])
    if not mounted:
        lines.append('这个插件当前没有注册任何可调用工具，或它的实例已经卸载。')
        return '\n'.join(lines)
    lines.append('这一轮你现在就能直接调用下面这些（参数照定义给，不用再问）：')
    for tool in _registered(context):
        name = str(getattr(tool, 'name', '') or '')
        if name not in mounted:
            continue
        desc = _short(getattr(tool, 'description', ''), 220)
        params = getattr(tool, 'parameters', None) or {}
        props = params.get('properties') if isinstance(params, dict) else None
        required = params.get('required') if isinstance(params, dict) else None
        argline = ''
        if isinstance(props, dict) and props:
            argline = '｜参数：' + '、'.join(
                f'{k}{"*" if isinstance(required, list) and k in required else ""}' for k in list(props)[:10])
        lines.append(f'- {name}：{desc}{argline}')
    lines.append('用完了还想用别的东西，就再 open 一个——同一轮里可以打开多个。')
    return '\n'.join(lines)


def _detail_toolkit(item):
    folder = Path(item['ref'])
    entry = _entry_in(folder)
    lines = [f'已打开：{item["name"]}（工具包）']
    if item['intro']:
        lines.append('它是干什么的：' + item['intro'])
    lines.append('入口：' + (str(entry) if entry else '（没认出入口脚本）'))
    lines.append('目录：' + str(folder))
    if item['ref']:
        try:
            names = [p.name for p in sorted(folder.iterdir(), key=lambda p: p.name.lower())][:15]
            lines.append('里面有：' + '、'.join(names))
        except OSError:
            pass
    manual = item['manual']
    body = ''
    if manual:
        path = Path(manual)
        if path.is_file():
            try:
                body = path.read_text(encoding='utf-8', errors='replace')[:MANUAL_CHARS]
            except OSError:
                body = ''
        if not body:
            body = str(manual)[:MANUAL_CHARS]
    if body:
        lines.append('手册：')
        lines.append(body)
    else:
        lines.append('没有找到手册。要确认它的用法，最省事的是让入口脚本打一次 --help。')
    lines.append('这是命令行工具，不是我能直接调的函数：要跑它得有执行命令行的手段。'
                 '手上没有那样的手段，就把路径留着、先做别的，别自己编造它的输出。')
    return '\n'.join(lines)


def open_item(context, core, key, holder=None):
    """打开一项。返回 (给模型看的文本, 本轮挂上的工具名)。"""
    raw = str(key or '').strip()
    if not raw:
        return '要给一个 key（目录里每行开头的 p:xxx 或 t:xxx）。', []
    items = discover(context, core)
    hit = next((item for item in items if item['key'] == raw), None)
    if hit is None:
        hit = next((item for item in items if item['name'] == raw), None)
    if hit is None:
        matches=[item for item in items if raw in item['key'] or raw in item['name']]
        if len(matches)>1:return '请选择具体编号：'+'、'.join(x['key'] for x in matches),[]
        hit=matches[0] if matches else None
    if hit is None:
        return f'工具层里没有「{raw}」。现有的：' + '、'.join(item['key'] for item in items[:20]), []
    if hit['layer'] == 'plugin':
        return _detail_plugin(context, hit, holder), list(
            (holder or {}).get('loaded') or [])
    if hit['layer']=='manual':return '手写流程（供选择）：'+hit['manual'][:3800],[]
    if hit['layer']=='api':
        from .api_tool import ApiCallTool
        if not holder or holder.get('tools') is None:return '当前场次未连接 API 工具',[]
        holder['tools'].add_tool(ApiCallTool(core=core,host=context))
        return f"请调用 life_api_call，capability={hit['ref']}，prompt 填本次请求。",['life_api_call']
    entry=_entry_in(hit['ref'])
    if entry and holder and holder.get('tools') is not None:
        runner=holder.setdefault('package',PackageTool())
        runner.entries[hit['key']]=entry
        holder['tools'].add_tool(runner)
        return f"已打开 {hit['key']}。用 life_package_run(key, args) 调用，args 为字符串数组。\n"+_detail_toolkit(hit).rsplit('这是命令行工具',1)[0],['life_package_run']
    return _detail_toolkit(hit), []


@dataclass
class PackageTool(FunctionTool):
    name:str='life_package_run'
    description:str='调用本场已打开的 Python 工具包。按手册逐项填写参数，查看帮助可用 ["--help"]。'
    parameters:dict=field(default_factory=lambda:{'type':'object','properties':{'key':{'type':'string'},'args':{'type':'array','items':{'type':'string'}}},'required':['key','args']})
    entries:dict=field(default_factory=dict)

    async def call(self,context,**kw):
        import asyncio,sys
        entry=self.entries.get(kw.get('key'));args=kw.get('args')
        if not entry or not isinstance(args,list) or not all(isinstance(x,str) for x in args):return '请先打开工具包并按手册填写参数。'
        proc=await asyncio.create_subprocess_exec(sys.executable,'-X','utf8',str(entry),*args,cwd=str(entry.parent),
            stdin=asyncio.subprocess.DEVNULL,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.STDOUT)
        try:
            output,_=await proc.communicate()
        finally:
            if proc.returncode is None:
                proc.kill();await proc.wait()
        return f'退出码 {proc.returncode}：'+output.decode('utf8','replace')[:3900]


# ---------------------------------------------------------------- 工具面
@dataclass
class ToolListTool(FunctionTool):
    name: str = 'life_tool_list'
    description: str = ('看工具层的完整目录（插件类 = 可直接调用；工具包类 = 按入口路径与手册用）。'
                        '平时用不上——材料里已经给了摘要；只有摘要被截断、或想确认到底还有什么时候才开。')
    parameters: dict = field(default_factory=lambda: {'type': 'object', 'properties': {
        'layer': {'type': 'string', 'enum': ['all', 'plugin', 'toolkit','manual','api'],
                  'description': '只列某一层，默认 all'}}, 'required': []})
    core: Any = None
    astrbot: Any = None

    async def call(self, context, **kw):
        import asyncio
        try:
            items = await asyncio.to_thread(discover, self.astrbot, self.core)
        except Exception as exc:
            return f'读工具层失败：{type(exc).__name__}'
        return render_full(items, str(kw.get('layer') or 'all'))


@dataclass
class ToolOpenTool(FunctionTool):
    name: str = 'life_tool_open'
    description: str = ('打开工具层里的一项，取它到底怎么用。插件类：把它下面的工具挂进你这一轮能调用的列表，'
                        '下一轮就能直接调；工具包类：给你入口脚本路径和使用手册。'
                        '要用某个东西之前，先开它——不要凭名字猜参数。')
    parameters: dict = field(default_factory=lambda: {'type': 'object', 'properties': {
        'key': {'type': 'string', 'description': '目录里每行开头的 p:xxx 或 t:xxx'}},
        'required': ['key']})
    core: Any = None
    astrbot: Any = None
    holder: Any = None

    async def call(self, context, **kw):
        import asyncio
        try:
            text, _ = await asyncio.to_thread(open_item, self.astrbot, self.core,
                                              kw.get('key'), self.holder)
            return text
        except Exception as exc:
            return f'打开失败：{type(exc).__name__}: {exc}'


def build_tools(core, astrbot, holder):
    """挂给唤醒用的那两个工具。holder 是 run() 里那个可变 dict，用来动态加工具。"""
    return [ToolListTool(core=core, astrbot=astrbot),
            ToolOpenTool(core=core, astrbot=astrbot, holder=holder)]
