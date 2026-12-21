# 千问桥接（qwenwork_bridge）

让 AstrBot 的 QQ 消息进入本机千问办公（QwenWork）助手的独立会话，并把回复与进度推回 QQ。与 `opencode_bridge`（`#oc`）并列，命令前缀为 `#qw`。

## 命令

- `#qw <内容>`：把内容交给千问；忙时自动排队并告知位置。
- `#qw result`：重发最近一次结果。
- `#qw status`：查看当前会话、正在执行的任务、按对话分组的排队数量与最近结果。
- `#qw list`：列出会话（序号 + 标题 + 更新时间），当前会话用 ● 标记。
- `#qw switch <序号|标题>`：切换后续消息使用的会话，不停止当前任务。
- `#qw stop`：中断当前任务并清空排队任务。
- `#qw new`：新建会话，清空上下文、排队任务与旧任务引用。
- `#qw 答案 <内容>`：答复千问提出的阻塞式问题（需开启 `question_forward`）。
- `#qw 允许 [once|always]` / `#qw 拒绝`：处理千问的授权请求（`permission_mode=qq` 时）。
- `--"内容"`：插话，不等当前任务结束，立刻把内容插到千问的下一步。
- `#qw help`：帮助。

## 工作原理

1. 千问办公桌面端在本机启动一个 OpenCode 兼容的引擎服务（默认 `http://127.0.0.1:4096`，无需密码）。插件连不上默认端口时会自动扫描 `QwenWorkCN.exe` 监听的本地端口并校验 `/global/health`。
2. 桌面端为每个工作区生成引擎配置（`~/.qwenworkcn/.harness/flash-cli/config/<id>/launch-config/*.json`），其中包含模型提供商、`qwenwork` Agent、工具与权限。插件在新建会话前把它同步到引擎的 XDG 配置文件（`.../xdg-config/qwenwork/opencode.json`，剔除 `temperature/topP/topK` 这类由桌面端托管的采样参数），这样通过 HTTP 新建的会话才能解析出千问的模型。
3. 每条消息进入单线程 FIFO 队列；提交前记录最新 assistant 消息 ID，轮询时只取本次任务新增的消息，按 **消息 ID + 完成状态 + finish 字段** 判定最终回复；只推送 `text` 片段，不推送 `reasoning`。
4. 进度：每进行 `progress_steps` 步或安静期 `progress_seconds` 秒且有变化时推一条；最终结果始终单独推送；`finish=error` 会立刻报错而不是等到超时。
5. 待答问题（`/api/session/{sid}/question`）与授权请求（`/api/session/{sid}/permission`）会以 `【需答复】` / `【需授权】` 推到 QQ，答复后任务继续；`permission_mode` 也可以设为自动放行/拒绝。
6. 消息通过 AstrBot 内部 `/api/v1/im/messages` 推回原 QQ 会话，默认整条发送不截断。

## 注意

- 引擎按工作目录缓存实例，实例只在创建时读取配置。若某目录在插件同步配置之前已经被实例化，会出现 `Model unavailable`；此时重启千问办公桌面端，或把 `location` 换成一个新目录即可。
- `#qw list` 默认只显示与 `location` 同目录的会话；千问办公桌面端自己在这个目录下开的会话也会出现在列表里，`#qw switch` 可以切过去，请谨慎操作。
- 本机命令执行权限由千问引擎的权限系统决定；默认 `permission_mode=qq`，所有需要授权的操作都会先推到 QQ 等你答复。

## 配置

配置见 `_conf_schema.json`。常用项：`service_url`、`location`、`agent`、`model`、`permission_mode`、`question_forward`、`system_hint`、`allowed_senders`。
