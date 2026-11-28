# gjhud/keeplive 备份清单

生成时间：2026-11-29 00:09:42
文件数：2437
总大小：172.5 MB

## 目录

- `astrbot/config/`：AstrBot 配置（cmd_config.json 已脱敏）
- `astrbot/plugins/`：三个插件源码 bilikards / opencode_bridge / watchmode
- `astrbot/plugin_data/bilikards/`：DIY 卡、别名、卡表 json、`deck_card_cache/` 全量卡图（1646 张 webp）、`deck_images/` 卡组出图（151 张）、卡图缩略图
- `astrbot/scripts/`：keepalive / rotate-logs / start 脚本、测试与报告
- `opencode/config/`：service.json（密码已脱敏）
- `opencode/context/`：OpenCode 会话数据库与 shell/repo 上下文
- `opencode/context_temp/`：历史工作脚本与进度报告（已剔除含密钥文件）
- `opencode/install/`：npm 启动壳与包元信息（不含 203MB 二进制）

## 排除项

- AstrBot 本体（474.5MB，按授权舍弃）
- `node_modules/opencode-ai/bin/opencode.exe`（203MB，超过 GitHub 单文件上限）与依赖目录
- 私钥 `github_ssh_key.txt`、公钥文件、含明文 key 的 9 个诊断脚本
- bilikards `assets/`（55 个真实模板）与 `fonts/`（衍生字体）：授权未确认，克隆后回退自绘
- `__pycache__`、`*.pyc`、`.git`、`data/temp/`
