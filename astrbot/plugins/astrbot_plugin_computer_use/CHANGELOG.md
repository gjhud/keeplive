# Changelog

## [Unreleased]

## [v0.1.0] - 2026-12-16

### 新增

- 首个可用版本：通过 MCP（`stdio`）桥接本机 `cua-driver`，为 AstrBot WebChat 提供直接用自然语言触发的本地桌面 Computer Use 能力（无需斜杠命令）。
- 提供 **审批模式（`approval`）** 与 **无审批模式（`full_access` / Full Access）** 双模式开关，支持在插件设置、**Plugin Views → control** 控制页以及自然语言（`cu_control(action="set_mode")`，升级需弹窗确认）三种方式同步切换。
- 收敛暴露 7 个工具（`cu_control`、`cu_list_windows`、`cu_observe`、`cu_click`、`cu_type`、`cu_scroll_drag`、`cu_window_action`），优先采用无障碍树 `element_token` 与后台投递，画布等场景回退截图坐标并自动预缩放防二次压缩偏移。
- 内置多层放权与安全机制：仅限 WebChat 管理员、总开关默认关闭、应用黑名单硬拦截、`InteractiveView` 按应用交互式审批卡、JSONL 审计日志及 Web API 紧急停止。
- 支持 GPT、DeepSeek 等多模态模型，每轮自动识别模型 ID 并应用对应截图尺寸上限（GPT 2048px / 其余 2560px）与坐标模式（Gemini 使用 0–1000 归一化坐标，DeepSeek/GPT/Claude 使用截图像素坐标）。
- 新增 WebChat 配置引导错误卡片（`error_card`）与 **Plugin Views → control** 顶部环境诊断卡片，缺少管理员权限、`enabled` 开关、`cua-driver` 或 macOS 权限时直接展示修复步骤；支持「紧急停止」后在控制面板一键恢复桌面控制。
- macOS 后台网页按 WebChat 管理员保留独立 Chrome 登录状态。支持在同一隐藏页面连续点击、输入、滚动和截图。
- 新增两种单次授权操作，可打开专用窗口手动登录，或在日常 Chrome 中临时打开隐藏页面截图。

### 优化与修复

- 精简插件配置与共享提示词：各模型共用桌面操作引导，模型选择、重试与回退由 AstrBot 负责；工具提示跟随会话语言，Full Access 隐藏应用审批设置并支持点击「保存并开启 Full Access」跨重启持久生效。
- 前台输入、整屏输入与操作已有浏览器窗口（Chrome、Safari、Firefox、Edge、Brave、Chromium、Arc、ego lite）统一要求逐次确认；审批卡展示组合键、输入位置、滚动单位与拖拽坐标，超时后自动禁用按钮。
- 优化截图定位与按需发图：按实际送达图片尺寸反算坐标并隔离不同窗口快照；直接发送模型查看的预览并去重，避免滚动后截图超时。

### Added

- Initial release bridging local `cua-driver` over MCP (`stdio`) for direct natural-language desktop Computer Use inside AstrBot WebChat with no slash commands required.
- Add **Approval Mode (`approval`)** and **Full Access Mode (`full_access`)** with synchronized switching across plugin settings, the **Plugin Views → control** page, and natural language (`cu_control(action="set_mode")`, with card confirmation when elevating).
- Expose 7 focused tools (`cu_control`, `cu_list_windows`, `cu_observe`, `cu_click`, `cu_type`, `cu_scroll_drag`, `cu_window_action`) supporting Accessibility `element_token` background delivery and pre-scaled screenshot coordinate fallback.
- Implement multi-layer authorization and safety controls: WebChat + admin-only gating, default-off master switch, hard app blocklist, interactive WebChat `InteractiveView` per-app approval cards, JSONL audit logging, and Web API emergency stop.
- Support GPT, DeepSeek and other vision models, detecting model IDs per turn to apply screenshot limits (`2048px` for GPT, `2560px` otherwise) and coordinate grids (`0–1000` for Gemini, delivered image pixels for DeepSeek/GPT/Claude).
- Add the WebChat `error_card` setup guide and **Plugin Views → control** diagnostic card for missing admin access, disabled plugin state, missing `cua-driver`, or missing macOS permissions, plus **Resume desktop control** after an emergency stop.
- Persist a separate Chrome profile per WebChat administrator on macOS and support clicks, typing, scrolling and screenshots on the same hidden page.
- Request one-time approval to open a dedicated manual sign-in window or use a personal Chrome session for a single hidden capture.

### Changed & Fixed

- Share desktop instructions across models and simplify settings (leaving model routing, retries, and fallback to AstrBot, following session locale, and hiding approval-only options in Full Access with persistent **Save and enable Full Access** elevation).
- Require one-time confirmation for foreground input, desktop-wide input, and input to existing browser windows; display modifier keys, typing targets, scroll units, and drag endpoints on approval cards and disable expired cards.
- Map coordinates accurately from delivered screenshot dimensions, isolate window snapshots, and deliver the inspected preview without duplicating unchanged images. Avoid screenshot timeouts after scrolling.
