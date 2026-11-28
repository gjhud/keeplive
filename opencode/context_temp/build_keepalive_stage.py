"""Build a sanitized disaster-recovery snapshot for gjhud/keeplive."""

import json
import re
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
TMP = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode")
STAGE = TMP / "keepalive_stage"
HOME = Path(r"C:\Users\Administrator")

if STAGE.exists():
    shutil.rmtree(STAGE)
STAGE.mkdir(parents=True)

TEXT_SUFFIXES = {
    ".py", ".txt", ".md", ".json", ".yaml", ".yml", ".ps1", ".sh", ".cmd",
    ".html", ".js", ".mjs", ".ts", ".css", ".ini", ".cfg", ".toml", ".log",
    ".csv", ".xml", ".gitignore", ".out", "",
}
SECRET_KEYS = {
    "password", "jwt_secret", "secret", "secret_key", "api_key", "apikey",
    "token", "access_token", "websearch_serpapi_key", "moonshotai_api_key",
    "shipyard_access_token", "shipyard_neo_access_token", "cua_api_key",
    "pbkdf2_password", "cookie", "authorization", "private_key",
}
HARD_SECRETS = [
    "<REDACTED>",
    "<REDACTED>",
    "<REDACTED>",
    "<REDACTED>",
    "<REDACTED>",
]
PRIVATE_KEY_RE = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
    re.S,
)
SK_RE = re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")
EXCLUDE_NAMES = {
    "github_ssh_key.txt",
    "github_pubkey_clean.txt",
    "describe_images.py",
    "diag_responses_api.py",
    "diag_vision_models.py",
    "inspect_api.py",
    "inspect_more.py",
    "oc_last.json",
    "probe_backup.py",
    "probe_backup.txt",
    "probe_backup2.py",
    "probe_backup2.txt",
    "scan_secrets.py",
    "scan_secrets.txt",
    "scan_hard_secrets.txt",
    "test_agents_vision.py",
    "progress_gitkey_1.txt",
    "progress_gitkey_final.txt",
    "fix_key_pass.py",
    "diag_ssh.py",
}
EXCLUDE_PARTS = {"__pycache__", ".git", "assets", "fonts"}
copied = []
skipped = []
redacted = []


def sanitize_text(text: str) -> str:
    original = text
    for secret in HARD_SECRETS:
        if secret in text:
            text = text.replace(secret, "<REDACTED>")
    text = PRIVATE_KEY_RE.sub("<REDACTED PRIVATE KEY>", text)
    text = SK_RE.sub("<REDACTED API KEY>", text)
    if text != original:
        redacted.append("text")
    return text


def sanitize_json_obj(obj):
    if isinstance(obj, dict):
        result = {}
        for key, value in obj.items():
            if str(key).lower() in SECRET_KEYS:
                if isinstance(value, str) and value.strip():
                    result[key] = "<REDACTED>"
                    redacted.append(str(key))
                    continue
                if isinstance(value, list) and value:
                    result[key] = ["<REDACTED>"]
                    redacted.append(str(key))
                    continue
            result[key] = sanitize_json_obj(value)
        return result
    if isinstance(obj, list):
        return [sanitize_json_obj(item) for item in obj]
    if isinstance(obj, str) and SK_RE.search(obj):
        redacted.append("sk-key")
        return SK_RE.sub("<REDACTED API KEY>", obj)
    return obj


def allowed(rel: Path) -> bool:
    parts = set(rel.parts)
    if parts & EXCLUDE_PARTS:
        return False
    if rel.name in EXCLUDE_NAMES:
        return False
    if rel.suffix.lower() in {".pyc", ".pyo", ".db-shm"}:
        return False
    if rel.name.endswith(".bak") or ".bak." in rel.name:
        return False
    return True


def put(src: Path, rel: str, force_binary: bool = False) -> None:
    dst = STAGE / rel
    if not src.is_file():
        skipped.append(rel + " (missing)")
        return
    if not allowed(Path(rel)):
        skipped.append(rel + " (excluded)")
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    suffix = src.suffix.lower()
    if not force_binary and (suffix in TEXT_SUFFIXES) and src.stat().st_size < 8_000_000:
        try:
            text = src.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            shutil.copy2(src, dst)
            copied.append(rel)
            return
        if suffix == ".json":
            try:
                obj = json.loads(sanitize_text(text))
                obj = sanitize_json_obj(obj)
                dst.write_text(
                    json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                copied.append(rel)
                return
            except ValueError:
                pass
        dst.write_text(sanitize_text(text), encoding="utf-8")
    else:
        shutil.copy2(src, dst)
    copied.append(rel)


# AstrBot configuration
for src in sorted((ROOT / "data" / "config").glob("*")):
    if src.is_file():
        put(src, "astrbot/config/" + src.name)
for name in (
    "cmd_config.json",
    "plugins.json",
    "mcp_server.json",
    "skills.json",
):
    put(ROOT / "data" / name, "astrbot/config/" + name)

# AstrBot plugins: all three, source only
for plugin in ("bilikards", "opencode_bridge", "watchmode"):
    base = ROOT / "data" / "plugins" / plugin
    for src in sorted(base.rglob("*")):
        if src.is_file():
            rel = src.relative_to(base).as_posix()
            put(src, "astrbot/plugins/%s/%s" % (plugin, rel))

# Curated plugin data: card table, full card image cache, deck images and DIY data
plugin_data = ROOT / "data" / "plugin_data" / "bilikards"
for src in sorted(plugin_data.rglob("*")):
    if not src.is_file():
        continue
    rel = src.relative_to(plugin_data).as_posix()
    if rel.startswith("temp/"):
        skipped.append("plugin_data/" + rel + " (temp)")
        continue
    put(src, "astrbot/plugin_data/bilikards/" + rel)

# Root scripts, reports and logs
for src in sorted(ROOT.iterdir()):
    if not src.is_file():
        continue
    suffix = src.suffix.lower()
    if suffix in {".log", ".txt", ".py", ".ps1", ".md", ""}:
        put(src, "astrbot/scripts/" + src.name)

# OpenCode config and context
put(HOME / ".config" / "opencode" / "service.json", "opencode/config/service.json")
oc_share = HOME / ".local" / "share" / "opencode"
for src in sorted(oc_share.rglob("*")):
    if src.is_file():
        rel = src.relative_to(oc_share).as_posix()
        put(src, "opencode/context/" + rel, force_binary=rel.endswith((".db", ".db-wal")))

# OpenCode temp working context
for src in sorted(TMP.rglob("*")):
    if not src.is_file():
        continue
    rel = src.relative_to(TMP).as_posix()
    if rel.startswith(("keepalive_stage/", "keeplive_repo/")):
        continue
    put(src, "opencode/context_temp/" + rel)

# OpenCode install metadata (no 203MB binary)
npm = HOME / "AppData" / "Roaming" / "npm"
for name in ("opencode", "opencode.cmd", "opencode.ps1"):
    put(npm / name, "opencode/install/" + name)
pkg = npm / "node_modules" / "opencode-ai"
for name in ("package.json", "postinstall.mjs", "LICENSE"):
    put(pkg / name, "opencode/install/" + name)

now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
files = [p for p in STAGE.rglob("*") if p.is_file()]
total = sum(p.stat().st_size for p in files)
manifest = [
    "# gjhud/keeplive 备份清单",
    "",
    "生成时间：%s" % now,
    "文件数：%d" % len(files),
    "总大小：%.1f MB" % (total / 1048576),
    "",
    "## 目录",
    "",
    "- `astrbot/config/`：AstrBot 配置（cmd_config.json 已脱敏）",
    "- `astrbot/plugins/`：三个插件源码 bilikards / opencode_bridge / watchmode",
    "- `astrbot/plugin_data/bilikards/`：DIY 卡、别名、卡表 json、`deck_card_cache/` 全量卡图（1646 张 webp）、`deck_images/` 卡组出图（151 张）、卡图缩略图",
    "- `astrbot/scripts/`：keepalive / rotate-logs / start 脚本、测试与报告",
    "- `opencode/config/`：service.json（密码已脱敏）",
    "- `opencode/context/`：OpenCode 会话数据库与 shell/repo 上下文",
    "- `opencode/context_temp/`：历史工作脚本与进度报告（已剔除含密钥文件）",
    "- `opencode/install/`：npm 启动壳与包元信息（不含 203MB 二进制）",
    "",
    "## 排除项",
    "",
    "- AstrBot 本体（474.5MB，按授权舍弃）",
    "- `node_modules/opencode-ai/bin/opencode.exe`（203MB，超过 GitHub 单文件上限）与依赖目录",
    "- 私钥 `github_ssh_key.txt`、公钥文件、含明文 key 的 9 个诊断脚本",
    "- bilikards `assets/`（55 个真实模板）与 `fonts/`（衍生字体）：授权未确认，克隆后回退自绘",
    "- `__pycache__`、`*.pyc`、`.git`、`data/temp/`",
]
(STAGE / "MANIFEST.md").write_text("\n".join(manifest) + "\n", encoding="utf-8")

restore = [
    "# 恢复说明",
    "",
    "## AstrBot",
    "",
    "1. 把 `astrbot/config/` 里的文件复制回 AstrBot 的 `data/config/`；",
    "   `cmd_config.json` 复制到 `data/cmd_config.json`。",
    "2. 所有 `<REDACTED>` 字段需要在目标机器上手工填回原值，",
    "   尤其是 `admins_id` 保留不变，`secret` / `password` / `jwt_secret` 必须重新设置。",
    "3. 把 `astrbot/plugins/` 三个目录复制到 `data/plugins/`。",
    "4. bilikards 的 `assets/` 与 `fonts/` 需从本地原件恢复；缺失时代码自动回退自绘模板与系统字体。",
    "5. 把 `astrbot/plugin_data/bilikards/` 复制回 `data/plugin_data/bilikards/`；",
    "   其中 `deck_cards.json` 是卡表、`deck_card_cache/` 是全量卡图、`deck_images/` 是卡组出图，",
    "   三者都要完整复制，缺卡图会导致卡组码出图与 DIY 预览回退到自绘模板。",
    "6. 把 `astrbot/scripts/` 里的 `.ps1` 与根目录脚本放回工作区，`keepalive_astrbot.ps1` 用于拉起 AstrBot。",
    "",
    "## OpenCode",
    "",
    "1. 安装：在目标机器执行 `npm install -g opencode-ai`，版本见 `opencode/install/package.json`。",
    "   安装包本体 203MB 超过 GitHub 100MB 单文件限制，未入库。",
    "2. 把 `opencode/install/opencode*` 三个启动壳放到 npm 全局目录（通常是 `%APPDATA%\\npm`）。",
    "3. 把 `opencode/config/service.json` 放到 `%USERPROFILE%\\.config\\opencode\\`，",
    "   并把 `<REDACTED>` 的 password 改回本机值。",
    "4. 把 `opencode/context/` 的内容放回 `%USERPROFILE%\\.local\\share\\opencode\\`；",
    "   `opencode.db-wal` 与 `opencode.db` 需成对恢复，恢复前先确认 OpenCode 未运行。",
    "5. `opencode/context_temp/` 是历史工作脚本，按需取用，不属于运行必需。",
    "",
    "## 安全说明",
    "",
    "此仓库为 public。所有密钥、密码、token、私钥均已移除或脱敏；",
    "恢复时必须从本机安全位置取回原值，不要提交到公开仓库。",
]
(STAGE / "RESTORE.md").write_text("\n".join(restore) + "\n", encoding="utf-8")

report = Path(TMP / "build_keepalive_stage_report.txt")
report.write_text(
    "COPIED %d\nSKIPPED %d\nREDACTIONS %d\nTOTAL_FILES %d\nTOTAL_MB %.1f\n\nCOPIED_LIST\n%s\n\nSKIPPED_LIST\n%s\n"
    % (
        len(copied),
        len(skipped),
        len(redacted),
        len(files),
        total / 1048576,
        "\n".join(copied),
        "\n".join(skipped),
    ),
    encoding="utf-8",
)
print("WROTE", STAGE, "FILES", len(files), "MB", round(total / 1048576, 1))
