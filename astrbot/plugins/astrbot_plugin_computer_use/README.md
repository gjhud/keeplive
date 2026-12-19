<h1 align="center">本地桌面控制（Computer Use）</h1>

<p align="center">
  通过 <code>cua-driver</code> 在 AstrBot WebChat 中直接用自然语言安全操控本机桌面，支持按应用审批与 Full Access 一键切换。
</p>

<p align="center">
  <a href="https://github.com/wcqqq1214/astrbot_plugin_computer_use/releases/tag/v0.1.0"><img src="https://img.shields.io/badge/version-0.1.0-10A37F?style=flat-square&logo=desktop&logoColor=white" alt="Version 0.1.0"></a>
  <a href="https://github.com/wcqqq1214/astrbot_plugin_computer_use/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/wcqqq1214/astrbot_plugin_computer_use/test.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=tests" alt="Tests"></a>
  <a href="https://github.com/AstrBotDevs/AstrBot"><img src="https://img.shields.io/badge/AstrBot-%E2%89%A54.30.0-0EA5E9?style=flat-square" alt="AstrBot ≥ 4.30.0"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-%E2%89%A53.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python ≥ 3.12"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-AGPL--3.0-64748B?style=flat-square" alt="License: AGPL-3.0"></a>
</p>

<p align="center">
  <strong>简体中文</strong> · <a href="README_en.md">English</a>
</p>

<p align="center">
  <a href="#已测试平台与模型">已测试平台与模型</a> ·
  <a href="#快速开始">快速开始</a> ·
  <a href="#权限模式与安全控制">权限模式</a> ·
  <a href="#自然语言示例">使用示例</a> ·
  <a href="#插件设置">插件设置</a> ·
  <a href="#模型适配与后台截图">模型与截图</a> ·
  <a href="#常见问题">常见问题</a>
</p>

---

本插件通过 MCP（`stdio`）将 [`cua-driver`](https://github.com/trycua/cua) 桥接到本地 AstrBot，与自带的 `local` 运行时（Shell / Python / 文件读写）互补配合。**无需任何斜杠命令**：开启后，WebChat 管理员即可用自然语言看图、后台网页截图与操控桌面应用，并在 **审批模式** 与 **Full Access** 之间随时切换。需要 **AstrBot 4.30.0+**。

## 已测试平台与模型

* **已测试平台**：目前仅在 **macOS（Apple Silicon）** 完成实机测试。底层 `cua-driver` 也支持 Windows 与 Linux，但本插件在这两个平台尚未实机验证，欢迎反馈或提交 PR。
* **已测试模型**：已实机验证 **DeepSeek**（如 `deepseek-flash`）及 **GPT** 系列多模态模型；Claude、Gemini 等支持看图与工具调用的模型已内置自动识别规则，暂未逐一实机验证。

## 快速开始

### 1. 安装 `cua-driver`

* **macOS / Linux**：
  ```bash
  /bin/bash -c "$(curl -fsSL https://cua.ai/driver/install.sh)"
  ```
* **Windows (PowerShell)**：
  ```powershell
  irm https://cua.ai/driver/install.ps1 | iex
  ```

macOS 安装后请执行 `cua-driver permissions grant`，在 **系统设置 → 隐私与安全性** 为 `Cua Driver` 开启 **辅助功能（Accessibility）** 和 **屏幕录制（Screen Recording）** 权限。如需后台操作网页，还需在 `/Applications` 安装 Google Chrome。

### 2. 配置 AstrBot 与插件

1. **将 WebChat 登录用户名加入管理员**：AstrBot 默认将非管理员会话识别为 `member`。打开 WebUI **配置 → 访问控制 → 管理员 ID（`admins_id`）**，填入你的 WebChat 登录用户名（默认 `astrbot`）并保存。
2. **开启插件总开关**：打开 **插件 → 本地桌面控制（`astrbot_plugin_computer_use`）→ 配置**，开启 `enabled`（默认关闭）并保存。
3. **选择多模态工具模型**：在 WebChat 中选用支持看图和工具调用的模型（如 DeepSeek 或 GPT）；若提供商配置了 `modalities`，需包含 `image` 和 `tool_use`。
4. **检查就绪状态并开始使用**：打开 **Plugin Views → control**，顶部诊断卡会自动核对管理员身份、`enabled` 开关、`cua-driver` 与系统权限；全部就绪后即可在 WebChat 直接用自然语言下达任务（可选：在 AstrBot 中将 `computer_use_runtime` 设为 `local` 以配合本机终端与文件工具）。

## 权限模式与安全控制

| 模式 | 常规应用审批 | 始终生效的硬护栏 |
| --- | --- | --- |
| **审批模式（`approval`，默认）** | 未信任应用在 WebChat 弹出确认卡，可选「仅本次允许」「本会话信任该应用」或「拒绝」。 | 仅 WebChat 管理员、`blocked_apps` 黑名单、高风险输入逐次确认、审计日志 |
| **Full Access（`full_access`）** | 跳过常规应用审批。 | 仅 WebChat 管理员、`blocked_apps` 黑名单、高风险输入逐次确认、审计日志 |

> [!IMPORTANT]
> **前台输入、整屏输入以及操作已有浏览器窗口**（Chrome、Safari、Firefox、Edge、Brave、Chromium、Arc、ego lite）可能改变焦点或切换标签页，无论处于哪种模式（含预授权和已信任应用），每次都会单独弹出确认。

可通过以下 **3 种同步方式** 随时切换：

1. **Plugin Views 控制面板**：打开 **Plugin Views → control**，点击分段开关切换 **审批模式** / **Full Access**（同页可看驱动权限状态与最近审计记录）。
2. **插件设置**：在 `permission_mode` 中直接选择并保存。
3. **自然语言指令**：在 WebChat 中说「开启 Full Access」或「切回审批模式」：切回审批模式立即生效；升级到 Full Access 需在确认卡点击 **保存并开启 Full Access**，对全部会话生效并在重启后保留。

**紧急停止与恢复**：点击控制面板「紧急停止」或在 WebChat 下达停止指令，会暂停所有会话的桌面控制、清空会话信任并取消排队操作（已送达应用的操作无法撤回）。停用状态仅在当前插件运行期间有效，在 **Plugin Views → control** 点击 **恢复桌面控制** 即可继续。

## 自然语言示例

* **后台网页截图**：「打开哔哩哔哩首页，截个图发到这里。」
* **操控桌面应用**：「看看现在打开了哪些窗口，在备忘录里新建一条待办并写上明早 9 点开会。」
* **切换权限模式**：「开启 Full Access」 / 「切回审批模式」（`cu_control(action="set_mode", mode=...)`）
* **检查状态与模型识别**：「检查桌面控制驱动、权限和当前识别的模型配置。」（`cu_control(action="status")`）
* **收回信任或紧急停止**：「取消本会话对 Notes 的信任。」 / 「停止本地桌面控制。」

## 后台浏览与登录

默认使用独立的无头 Chrome。每个 WebChat 管理员有一份专用浏览器数据，保存在插件数据目录的 `browsers/` 下。同一管理员换对话、重载插件后仍可复用网站保留的登录状态。首次使用专用浏览器需要自行登录，网站会话过期后需重新登录。

| 需求 | 在 WebChat 中这样说 | 会发生什么 |
| --- | --- | --- |
| 日常后台操作 | 「打开 B 站，搜索杭州西湖，把搜索结果截图发给我。」 | 在隐藏页面里操作，保留你正在使用的 Chrome 窗口和标签。 |
| 给专用浏览器登录 | 「打开专用 Chrome 窗口，我要手动登录哔哩哔哩。」 | 单次确认后弹出专用窗口。亲自登录后，退出这一个专用 Chrome 实例，再发下一条消息。请勿在聊天中发送密码或验证码。 |
| 临时使用日常 Chrome 的登录态 | 「用我日常 Chrome 的登录状态，后台截一张 B 站首页。」 | 单次确认后，在日常 Chrome 新建隐藏页面，截图后立即关闭该页。不能继续点击或输入。 |

临时使用日常 Chrome 需要你先在 `chrome://inspect/#remote-debugging` [允许调试连接](https://developer.chrome.com/blog/chrome-devtools-mcp-debug-your-browser-session)，并处理 Chrome 的授权提示。插件不会自动开启调试、复制 Cookie 或在连接失败时改用当前标签。访问网站仍可能更新对应浏览器里的登录状态。两类登录操作在 Full Access 下也要逐次确认。

## 插件设置

| 配置项 | 默认值 | 说明 |
| --- | --- | --- |
| `enabled` | `false` | 安全总开关，开启后允许 WebChat 管理员操控本机桌面。 |
| `permission_mode` | `approval` | `approval`（审批模式）或 `full_access`（跳过应用审批）。 |
| `approval_timeout_seconds` | `60` | 仅审批模式显示；确认卡超时自动拒绝，重新打开会话不会延长时间。 |
| `preapproved_apps` | `[]` | 仅审批模式显示；所有会话跳过这些应用的常规审批，仍保留高风险逐次确认。 |
| `blocked_apps` | 密码管理器、系统设置等 | 两种模式均绝对禁止操控的应用列表，黑名单优先于预授权。 |
| `cua_driver_command` | 留空 | 自动探测失败时填写 `cua-driver` 可执行文件的绝对路径。 |

工具提示与审批备用文本自动跟随当前会话回复语言；切换权限模式会保留已填写的审批配置。

## 模型适配与后台截图

* **自动识别模型与坐标**：每轮依次读取请求中的模型 ID、WebChat 当前选中模型与会话提供商默认模型，切换模型下一轮自动生效（模型选择、重试与回退由 AstrBot 负责）。7 个工具（`cu_control`、`cu_list_windows`、`cu_observe`、`cu_click`、`cu_type`、`cu_scroll_drag`、`cu_window_action`）优先使用无障碍 `element_token` 与后台投递；无元素标识时回退最近一次截图坐标，无需手动换算 Retina 缩放。
  * **尺寸与坐标规则**：截图长边默认上限 `2560px`（GPT 为 `2048px`）；Gemini 使用 `0–1000` 归一化坐标，DeepSeek、GPT、Claude 及其他模型使用截图像素坐标。
* **连续操作网页**使用 `cu_observe(url=...)` 返回的 `page_id`。在同一对话中可继续用 `cu_click`、`cu_type`、`cu_scroll_drag` 或 `cu_observe` 操作该页面。每个对话保留最近一个专用页面。浏览器空闲 5 分钟或紧急停止后会关闭，重新打开网址即可。
* **按需发送截图到对话**：常规观察仅把图片返回给模型；仅当你明确要求收图时，助手才会设置 `send_to_chat=true` 直接向 WebChat 发送原图。同一轮按浏览器和页面复用刚看过的截图，点击、输入或滚动后重新截图。

## 常见问题

### 提示「当前角色是 member，Shell 和 Python 执行被禁用」或无法触发桌面操作？

当 `admins_id` 未包含当前 WebChat 登录名或 `enabled` 尚未开启时，6 个桌面操控工具会被隐藏，模型会保留 `cu_control` 并在 WebChat 弹出 **配置引导错误卡片（`error_card`）**（同时显示在 **Plugin Views → control** 顶部）：按指引在 **配置 → 访问控制 → 管理员 ID（`admins_id`）** 加入你的用户名（默认 `astrbot`）并开启插件 `enabled` 即可。

### 提示未找到 `cua-driver`？

确认已完成安装且 `~/.local/bin/cua-driver` 或 `/Applications/CuaDriver.app/Contents/MacOS/cua-driver` 可执行，或在插件设置 `cua_driver_command` 填写绝对路径。

### macOS 截图黑屏或点击无效？

运行 `cua-driver permissions status --json` 检查 `accessibility` 与 `screen_recording` 是否均为 `true`；若为 `false`，执行 `cua-driver permissions grant` 并在系统设置授权后重启 AstrBot。

## 安全与声明

* **仅限本地受控环境**：切勿将开启本插件的 AstrBot Dashboard 无鉴权暴露到公网，远程访问请使用 HTTPS、VPN 或 SSH 隧道。
* **审计日志**：权限检查、模式切换与工具调用均记录在 `data/plugin_data/astrbot_plugin_computer_use/audit.jsonl`。

本插件参考了 [trycua/cua](https://github.com/trycua/cua) 与 [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness) 的设计，采用 [AGPL-3.0](LICENSE) 许可证。
