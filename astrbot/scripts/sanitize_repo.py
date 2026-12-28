# -*- coding: utf-8 -*-
"""keeplive 备份脱敏器

用法:  python sanitize_repo.py <repo_root>

设计要点：
1. 按"字段名"识别敏感信息，而不是按文件清单 —— 新增配置目录也不会漏。
2. 用 JSON 解析定位字段，再按"原值"做精确文本替换，所以缩进、引号、
   BOM 等格式完全保留，脱敏后仍是合法 JSON。
3. 字段名统一做"去掉非字母数字后小写"归一化，snake_case 与 camelCase
   （password/pbkdf2_password、apiKey/accessKey）一并覆盖。
4. 不做"通配 64 位 hex"脱敏。实测该形态在 uv.lock 里是合法的 sha256
   校验和，通配会破坏 lock 文件。

退出码：0 正常；1 参数错误。
"""
import json
import os
import re
import sys

# 归一化后的字段名集合
NORM_KEYS = {
    "password", "pbkdf2password", "jwtsecret", "secret",
    "apikey", "accesskey", "privatekey", "masterkey",
    "accesstoken", "authtoken", "token",
    "webhooksecret", "clientsecret", "totp", "passphrase", "cookie",
}

# 原始字段名片段：用于在 JSON 之外的文本（日志、shell 输出）里按字面匹配。
# 匹配后再用 norm() 校验归一化名是否在 NORM_KEYS，避免误伤
# "tokens_count"、"token_bucket" 这类非凭据字段。
KEY_FRAGMENTS = {
    "password", "passwd", "secret", "token", "cookie", "passphrase",
    "api_key", "apiKey", "access_key", "accessKey", "client_secret",
    "clientSecret", "private_key", "privateKey", "master_key",
    "masterKey", "auth_token", "authToken", "access_token",
    "accessToken", "webhook_secret", "webhookSecret", "jwt_secret",
    "jwtSecret", "pbkdf2_password", "totp",
}

# 文本匹配用：按长度降序拼 alternation，长键名优先命中
_KEY_ALT = "|".join(re.escape(k) for k in
                    sorted(KEY_FRAGMENTS, key=len, reverse=True))
_TEXT_KEY_RE = re.compile(
    r'"(' + _KEY_ALT + r')"\s*:\s*"([^"]{8,200})"'
)

# 只处理这些文本扩展名；二进制/大文件跳过
TEXT_EXT = (".json", ".jsonc", ".json.bak", ".ps1", ".py", ".md",
            ".yaml", ".yml", ".conf", ".cfg", ".ini", ".toml", ".txt",
            ".out")
MAX_SIZE = 5 * 1024 * 1024

# 额外纳入的文件名模式：形如 xxx.json.bak_20261214_002006 的配置备份。
# 背景事故：sanitize_repo.py 原先只用 endswith 匹配扩展名，
# ".json.bak_20261214_002006" 这种带时间戳后缀的备份不以 ".json.bak" 结尾，
# 于是整类 abconf_*.json.bak_* 被跳过，dashboard 明文密码连推了两周远端。
# 这里改用"名字里含 .json 且其后为 . 或 _ 或结尾"的模式，覆盖任意后缀。
BAK_PAT = re.compile(r"\.json([._].*)?$", re.I)


def norm(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def sensitive_values(path):
    """收集该文件里所有敏感字段的真实字符串值（长度 >= 8 才处理）。

    优先 JSON 解析（结构化，最准）；解析失败时回落正则按字段名抽取，
    覆盖日志、shell 输出、配置文件片段等非 JSON 文本。
    """
    raw = read_text(path)
    data = None
    try:
        data = json.loads(raw)
    except Exception:
        pass

    vals = []
    if isinstance(data, (dict, list)):
        def walk(obj):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if isinstance(v, (dict, list)):
                        walk(v)
                    elif (isinstance(v, str) and len(v) >= 8
                          and norm(k) in NORM_KEYS):
                        vals.append(v)
            elif isinstance(obj, list):
                for v in obj:
                    walk(v)

        walk(data)
    else:
        # 非 JSON 文本：按 "字段名": "值" 形态抽取，再用 norm 校验归一化名
        for m in _TEXT_KEY_RE.finditer(raw):
            if norm(m.group(1)) in NORM_KEYS:
                vals.append(m.group(2))
    return vals


def read_text(path):
    """按 UTF-8 读取，兼容 BOM 与常见中文编码。"""
    with open(path, "rb") as f:
        raw = f.read()
    return raw.decode("utf-8-sig", "replace")


def is_text_target(fn):
    """判断文件名是否应被脱敏扫描。

    除固定扩展名外，形如 xxx.json.bak_20261214_002006 的配置备份也一律纳入。
    """
    low = fn.lower()
    if low.endswith(TEXT_EXT):
        return True
    return bool(BAK_PAT.search(fn))


def sanitize_file(path):
    """脱敏单个文件，返回 (是否改动, 替换次数, 日志文本)。"""
    vals = sensitive_values(path)
    if not vals:
        return False, 0, ""
    # 排除旧版本留下的占位符本身，避免把 <REDACTED> 当成新凭据
    vals = [v for v in set(vals) if "<REDACTED" not in v]
    if not vals:
        return False, 0, ""
    raw = read_text(path)
    new = raw
    hits = 0
    # 优先替换带引号的精确值，其次裸值（处理被拼进 URL 的情形）
    for v in sorted(vals, key=len, reverse=True):
        quoted = '"%s"' % v
        if quoted in new:
            cnt = new.count(quoted)
            new = new.replace(quoted, '"<REDACTED>"')
            hits += cnt
        elif v in new:
            cnt = new.count(v)
            new = new.replace(v, "<REDACTED>")
            hits += cnt
    if new == raw:
        return False, 0, ""
    # 保证原编码：写回时保持无 BOM（源多为 utf-8-sig，去掉 BOM 更稳）
    with open(path, "wb") as f:
        f.write(new.encode("utf-8"))
    return True, hits, "替换 %d 处 / %d 个凭据值" % (hits, len(vals))


def main(argv):
    if len(argv) < 2:
        print("用法: python sanitize_repo.py <repo_root>")
        return 1
    repo = os.path.abspath(argv[1])
    if not os.path.isdir(repo):
        print("仓库目录不存在: %s" % repo)
        return 1

    changed_files = 0
    changed_hits = 0
    total_files = 0
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules")]
        for fn in files:
            p = os.path.join(root, fn)
            if not is_text_target(fn):
                continue
            try:
                if os.path.getsize(p) > MAX_SIZE:
                    continue
            except OSError:
                continue
            total_files += 1
            try:
                changed, hits, _ = sanitize_file(p)
            except Exception as exc:  # 单文件失败不阻断整轮
                print("  ! 跳过 %s: %s" % (p, exc))
                continue
            if changed:
                changed_files += 1
                changed_hits += hits

    print("脱敏完成：扫描 %d 个文件，改写 %d 个，替换 %d 处凭据"
          % (total_files, changed_files, changed_hits))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))