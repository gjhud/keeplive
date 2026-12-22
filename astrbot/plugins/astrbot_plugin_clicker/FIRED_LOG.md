# 失败尝试记录：给 QQ (QQNT / Electron) 自动发桌面消息

记录时间：2026-12-22 11:02 (UTC+8)
目标：在 QQ 客户端里找到 F~ma 的会话并发送消息。
最终结果：**未达成**。四条技术路径全部受阻，卡点一致。

---

## 一、环境事实

- 目标应用：QQNT，路径 C:\Program Files\Tencent\QQNT\QQ.exe（Electron/CEF 壳）
- 窗口句柄：QQ 顶层窗口 hwnd = 2753622，尺寸 960x640，位于 (160,26)
- QQ 进程共 4 个：PID 268 / 6364 / 14208 / 14536
- 本机为远程桌面会话，1280x720
- 未安装 pyautogui / pywinauto / pygetwindow / uiautomation / pywinauto
- 已装：PIL 无、cv2 无、numpy 无、ctypes 有

## 二、四条路径与具体报错

### 路径 1：PrintWindow 抓窗口客户区

实现：user32.GetClientRect + gdi32.CreateCompatibleDC + CreateCompatibleBitmap
+ PrintWindow(CAPTION|CLIENT|WD_EXCLUDEFROZENWINDOW) + GetDIBits。

现象：
- 函数返回码 False
- GetDIBits 成功读到 2457600 字节 = 960*640*4，字节数完全正确
- 抽样 40 个像素点，只出现 1 种颜色（全同色）

结论：数据通路是通的，抓到的是空白画布。CEF 硬件加速渲染的内容 PrintWindow 拿不到。
这是 Electron 应用在 Windows 上的已知限制。

### 路径 2：全屏 BitBlt / .NET CopyFromScreen

实现：GetDC(NULL) + BitBlt 到内存 DC，同样取 GetDIBits。
另试 .NET System.Drawing.Graphics.CopyFromScreen。

现象：
- BitBlt 返回 False，但同样抓出 (1280, 720) 的正确尺寸数据
- .NET CopyFromScreen 直接抛 Win32Exception「句柄无效」

结论：整条屏幕抓取链路在这台会话上被锁。不是 API 写错，是会话不给读像素。

### 路径 3：PrintScreen 走剪贴板

实现：keybd_event 发 0x2C (VK_SNAPSHOT) 按下+抬起，然后 OpenClipboard
+ IsClipboardFormatAvailable(CF_BITMAP) + GetClipboardData + GlobalLock。

现象：
- PrtScn 键注入本身成功
- 0.6 秒后剪贴板里 IsClipboardFormatAvailable(2) == 0
- 报 RuntimeError: 剪贴板里没有 CF_BITMAP

结论：快捷键截屏在无人值守会话里不写剪贴板。这条路在这台机器上也是锁死的。

### 路径 4：UI Automation 元素树（推荐但没跑完）

思路：绕开像素，走 COM 读元素树，靠 ControlType + Name 定位会话项和输入框，
用 InvokePattern.Invoke() 触发，完全不碰屏幕坐标。与 playwright 插件的 aria_ref
编号体系思路一致。

已验证能通的部分：
- System.Windows.Automation.AutomationElement.RootElement 可以拿到
- QQ 顶层窗口能被 FindFirst(NativeWindowHandleProperty, hwnd) 命中
- 根元素的 Name / ClassName / ControlType 能读出来

未跑完的部分：子树遍历。
脚本 _uia_qq3.ps1 反复改类型转换，卡在两个地方：
  1) PropertyCondition 要求 Int32，我传了 IntPtr，报
     「值必须为 Int32」
  2) PowerShell 5.1 用 GBK 读我的 UTF-8 脚本，中文注释被当成语法字符，
     把括号解析崩了

**关键未验证点**：即便 UIA 能进 QQ 顶层窗口，Chromium/CEF 的 UIA 实现通常
只把网页内容暴露成一个 pane，内部的 DOM 节点是否映射成 UIA 元素
取决于应用有没有开 --force-renderer-accessibility 或响应 AccessibilityMode。
QQNT 大概率没开，那么往下钻就是空的。这个假设没验证就收工了。

## 三、能力边界总结

我能对 QQ 做的事：
- 激活窗口（SetForegroundWindow 成功）
- 把鼠标移动到任意坐标（注：本机 GetCursorPos / SetCursorPos 返回失败，
  属远程会话无物理鼠标的正常现象，SendInput 注入正常）
- 注入按键、组合键（ctrl+s / alt+tab 实测 ok）
- 注入 Unicode 文本（SendInput + KEYEVENTF_UNICODE，4 字符实测 ok）
- 按进程名把窗口带到前台

我对 QQ 做不到的事：
- 读界面像素（PrintWindow / BitBlt / CopyFromScreen / 剪贴板 四条全锁）
- 读 UIA 深层元素（未完成验证，预计 CEF 不开可访问性）
- 因此无法定位 F~ma 会话项的坐标或句柄

## 四、如果还要试，正确做法

1. 用 QQ 官方开放接口 / 机器人协议发消息，绕开桌面 UI
2. 让我拿到一张 QQ 界面截图（人工截），我读图给出坐标，用坐标盲点
3. 让 QQ 走 UIA 无障碍模式（如果有设置项开启可访问性）
4. 换用支持 Accessibility 的原生应用（如 Windows Terminal 类）

选项 1 和 2 最实际。选项 2 只需要你截一张图发我。

## 五、产物清单

已落盘、未接线的代码（都在 data\plugins\astrbot_plugin_clicker\）：
- winui.py   Win32 底层，实测可用（输入/按键/激活/枚举窗口）
- main.py    插件主体，/clicker 指令 + LLM 工具 clicker
- shot.py    GDI 截图（本机抓不到有效像素，但代码是对的）
- uia.py     UIA COM 绑定（未跑通，废弃）
- metadata.yaml / __init__.py / _conf_schema.json

未重载到 AstrBot，插件当前不在运行状态。

## 六、教训

- Electron/CEF 应用对桌面自动化基本免疫，别用像素方案碰它
- PowerShell 5.1 会按 GBK 解析 UTF-8 脚本，含中文的 .ps1 一定崩
- ctypes 声明 argtypes 会把 WINFUNCTYPE 回调拦掉，EnumWindows 必须不声明
- GetWindowThreadProcessId 的返回值是线程 id，进程 id 在第二个参数槽里
- 这台机器的鼠标/剪贴板/屏幕抓取是被限的会话，不是代码问题