"""Read a manifest as inert data; never import or run its entry point."""
import json
from pathlib import Path
from .domain import LifeError


def inspect_manifest(path, package_root):
    root, file = Path(package_root).resolve(), Path(path).resolve()
    if not file.is_relative_to(root) or file.suffix.lower() != '.json':
        raise LifeError('INVALID_MANIFEST', '说明文件必须是配套包根目录内的 JSON')
    if not file.is_file(): return {'state': 'missing', 'executable': False}
    if file.stat().st_size > 65536: raise LifeError('INVALID_MANIFEST', '说明文件过大')
    try: body = json.loads(file.read_text(encoding='utf-8'))
    except (ValueError, UnicodeError): raise LifeError('INVALID_MANIFEST', '说明文件不是有效 UTF-8 JSON')
    required = {'id', 'entry', 'invocation', 'dependencies', 'failure_contract', 'forms', 'tool_ref'}
    if not isinstance(body, dict) or not required <= body.keys(): raise LifeError('INVALID_MANIFEST', '说明文件缺少必要字段')
    if not isinstance(body['entry'], str): raise LifeError('INVALID_MANIFEST', '入口格式错误')
    entry = (root / body['entry']).resolve()
    if not entry.is_relative_to(root): raise LifeError('INVALID_MANIFEST', '入口不能越出配套包目录')
    if not isinstance(body['forms'], list) or not set(body['forms']) <= {'phone', 'cpu_pc', 'gpu_pc'}:
        raise LifeError('INVALID_MANIFEST', '运行形态错误')
    return {'state': 'declared' if entry.exists() else 'missing', 'executable': False,
            'descriptor': body, 'binding': 'unbound', 'message': '说明存在不等于能力可执行；本版只展示'}
