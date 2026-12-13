# gjhud/keeplive 备份清单

生成时间：2026-12-14 00:30:00（增量更新）
文件数：3476
总大小：260.4 MB

## 目录

- `astrbot/config/`：AstrBot 配置（cmd_config.json 已脱敏）
- `astrbot/plugins/`：插件源码 bilikards / opencode_bridge / watchmode / kards_match / playwright_tools / vote
- `astrbot/kards_engine/`：KARDS 引擎核心包（kards_engine.py / per_card_effects.py / board_render.py 等 11 个正式文件）
- `astrbot/plugin_data/bilikards/`：DIY 卡、别名、卡表 json、`deck_card_cache/` 全量卡图、`deck_images/` 卡组出图
- `astrbot/scripts/`：keepalive / rotate-logs / start 脚本、测试与报告
- `opencode/config/`：opencode.json + service.json（密码已脱敏）
- `opencode/context/`：OpenCode 会话数据库（opencode.db 三件套）与 shell/log 上下文
- `opencode/context_temp/`：历史工作脚本与进度报告（已剔除含密钥文件）
- `opencode/install/`：npm 启动壳与包元信息（不含 203MB 二进制）

## 2026-12-14 增量内容

- kards_match 插件（对局引擎桥接 + 棋盘渲染）
- kards_engine 独立包（单位 up 全局编号修复、棋盘扩边/总部移开/锯齿线/间隙 50px 样式）
- bilikards 多轮修复（卡面模板、DIY、卡组出图）
- keepalive_astrbot.ps1 并入日志轮转（512MB 阈值）+ ASTRBOT_RELOAD 热重载
- bilikards 全量卡图缓存更新

## 排除项

- AstrBot 本体（474.5MB，按授权舍弃）
- `node_modules/opencode-ai/bin/opencode.exe`（203MB，超过 GitHub 单文件上限）与依赖目录
- 私钥 `github_ssh_key.txt`、公钥文件、含明文 key 的 9 个诊断脚本
- bilikards `assets/`（55 个真实模板）与 `fonts/`（衍生字体）：授权未确认，克隆后回退自绘
- opencode key 文件（duanyan.key / sensenova.key）
- `__pycache__`、`*.pyc`、`.git`、`data/temp/`
- kards_engine 临时测试脚本（_smoke*.py / _append600.py / _backfill_dump*.json 等）
