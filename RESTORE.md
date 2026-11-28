# 恢复说明

## AstrBot

1. 把 `astrbot/config/` 里的文件复制回 AstrBot 的 `data/config/`；
   `cmd_config.json` 复制到 `data/cmd_config.json`。
2. 所有 `<REDACTED>` 字段需要在目标机器上手工填回原值，
   尤其是 `admins_id` 保留不变，`secret` / `password` / `jwt_secret` 必须重新设置。
3. 把 `astrbot/plugins/` 三个目录复制到 `data/plugins/`。
4. bilikards 的 `assets/` 与 `fonts/` 需从本地原件恢复；缺失时代码自动回退自绘模板与系统字体。
5. 把 `astrbot/plugin_data/bilikards/` 复制回 `data/plugin_data/bilikards/`；
   其中 `deck_cards.json` 是卡表、`deck_card_cache/` 是全量卡图、`deck_images/` 是卡组出图，
   三者都要完整复制，缺卡图会导致卡组码出图与 DIY 预览回退到自绘模板。
6. 把 `astrbot/scripts/` 里的 `.ps1` 与根目录脚本放回工作区，`keepalive_astrbot.ps1` 用于拉起 AstrBot。

## OpenCode

1. 安装：在目标机器执行 `npm install -g opencode-ai`，版本见 `opencode/install/package.json`。
   安装包本体 203MB 超过 GitHub 100MB 单文件限制，未入库。
2. 把 `opencode/install/opencode*` 三个启动壳放到 npm 全局目录（通常是 `%APPDATA%\npm`）。
3. 把 `opencode/config/service.json` 放到 `%USERPROFILE%\.config\opencode\`，
   并把 `<REDACTED>` 的 password 改回本机值。
4. 把 `opencode/context/` 的内容放回 `%USERPROFILE%\.local\share\opencode\`；
   `opencode.db-wal` 与 `opencode.db` 需成对恢复，恢复前先确认 OpenCode 未运行。
5. `opencode/context_temp/` 是历史工作脚本，按需取用，不属于运行必需。

## 安全说明

此仓库为 public。所有密钥、密码、token、私钥均已移除或脱敏；
恢复时必须从本机安全位置取回原值，不要提交到公开仓库。
