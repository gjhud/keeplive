<h1 align="center">Local Desktop Computer Use</h1>

<p align="center">
  Safely control your local desktop from AstrBot WebChat using natural language and <code>cua-driver</code>, with per-app approvals and one-click Full Access switching.
</p>

<p align="center">
  <a href="https://github.com/wcqqq1214/astrbot_plugin_computer_use/releases/tag/v0.1.0"><img src="https://img.shields.io/badge/version-0.1.0-10A37F?style=flat-square&logo=desktop&logoColor=white" alt="Version 0.1.0"></a>
  <a href="https://github.com/wcqqq1214/astrbot_plugin_computer_use/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/wcqqq1214/astrbot_plugin_computer_use/test.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=tests" alt="Tests"></a>
  <a href="https://github.com/AstrBotDevs/AstrBot"><img src="https://img.shields.io/badge/AstrBot-%E2%89%A54.30.0-0EA5E9?style=flat-square" alt="AstrBot ≥ 4.30.0"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-%E2%89%A53.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python ≥ 3.12"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-AGPL--3.0-64748B?style=flat-square" alt="License: AGPL-3.0"></a>
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <strong>English</strong>
</p>

<p align="center">
  <a href="#tested-platforms-and-models">Tested Scope</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="#permission-modes-and-safety">Permission Modes</a> ·
  <a href="#natural-language-examples">Examples</a> ·
  <a href="#plugin-settings">Settings</a> ·
  <a href="#model-adaptation-and-background-capture">Models &amp; Capture</a> ·
  <a href="#faq">FAQ</a>
</p>

---

This plugin bridges [`cua-driver`](https://github.com/trycua/cua) into a local AstrBot instance over MCP (`stdio`), complementing AstrBot's built-in `local` runtime (shell, Python, and file tools). **No slash commands are required**: once enabled, WebChat administrators can inspect screens, browse webpages in headless Chrome, and drive desktop apps in plain language, switching anytime between **Approval Mode** and **Full Access**. Requires **AstrBot 4.30.0+**.

## Tested platforms and models

* **Platforms**: Tested on **macOS (Apple Silicon)** only so far. `cua-driver` also supports Windows and Linux, though this plugin has not yet been tested on those platforms; feedback and PRs are welcome.
* **Models**: Tested with **DeepSeek** (e.g. `deepseek-flash`) and **GPT** multimodal models. Auto-detection rules for Claude, Gemini, and other vision + tool-calling models are built in, but have not all been verified end-to-end on real hardware.

## Quick start

### 1. Install `cua-driver`

* **macOS / Linux**:
  ```bash
  /bin/bash -c "$(curl -fsSL https://cua.ai/driver/install.sh)"
  ```
* **Windows (PowerShell)**:
  ```powershell
  irm https://cua.ai/driver/install.ps1 | iex
  ```

On macOS, run `cua-driver permissions grant` and enable **Accessibility** and **Screen Recording** for `Cua Driver` in **System Settings → Privacy & Security**. Background browsing on macOS also requires Google Chrome installed in `/Applications`.

### 2. Configure AstrBot and the plugin

1. **Add your WebChat username as an administrator**: AstrBot treats sessions as `member` unless the sender ID is in `admins_id`. Open WebUI → **Config → Access Control → Administrators (`admins_id`)**, add your WebChat login username (default: `astrbot`), and save.
2. **Turn on the plugin master switch**: Open **Plugins → Local Desktop Computer Use (`astrbot_plugin_computer_use`) → Config**, enable `enabled` (off by default), and save.
3. **Select a vision + tool-calling model**: Pick a multimodal tool-calling model in WebChat (for example DeepSeek or GPT). If `modalities` is defined on the provider, include `image` and `tool_use`.
4. **Verify setup and start chatting**: Open **Plugin Views → control** — the setup card at the top checks admin status, `enabled`, `cua-driver`, and OS permissions automatically. Once ready, send desktop tasks directly in WebChat (optionally set `computer_use_runtime` to `local` in AstrBot if you also want local shell and file tools).

## Permission modes and safety

| Mode | Regular app approvals | Always-enforced guardrails |
| --- | --- | --- |
| **Approval Mode (`approval`, default)** | Untrusted apps prompt a WebChat card (**Allow once**, **Trust app in session**, or **Deny**). | WebChat + admin gate, `blocked_apps`, per-action confirmation for sensitive input, audit log |
| **Full Access (`full_access`)** | Skips regular app approval prompts. | WebChat + admin gate, `blocked_apps`, per-action confirmation for sensitive input, audit log |

> [!IMPORTANT]
> **Foreground input, desktop-wide input, and input to existing browser windows** (Chrome, Safari, Firefox, Edge, Brave, Chromium, Arc, and ego lite) can change focus or switch tabs. In both modes (including trusted and pre-approved apps), every such action requires one-time confirmation.

Switch anytime via **3 synchronized paths**:

1. **Plugin Views Control Page**: Open **Plugin Views → control** and click the segmented toggle (**Approval Mode** ↔ **Full Access**). This page also shows driver permissions and recent audit logs.
2. **Plugin Settings**: Set `permission_mode` and save.
3. **Natural Language**: Say *"Switch to Full Access"* or *"Switch back to Approval mode"* in WebChat: downshifting applies immediately; elevating requires clicking **Save and enable Full Access**, applies across all sessions, and persists across restarts.

**Emergency Stop and Resume**: Clicking **Emergency Stop** in the control panel or issuing a stop request in WebChat pauses desktop control for all sessions, clears session trust, and cancels queued actions (actions already delivered to an app cannot be undone). This pause lasts until the plugin reloads, or you can click **Resume desktop control** in **Plugin Views → control**.

## Natural-language examples

* **Capture a page in the background**: *"Open the Bilibili homepage and send a screenshot here."*
* **Operate desktop apps**: *"List open windows and add a note in Notes reminding me about the 9am meeting."*
* **Switch permission mode**: *"Enable Full Access"* / *"Switch back to Approval mode"* (`cu_control(action="set_mode", mode=...)`)
* **Check status and detected model**: *"Check driver permissions and active model settings."* (`cu_control(action="status")`)
* **Revoke trust or stop**: *"Revoke session trust for Notes."* / *"Stop local desktop control."*

## Background browsing and sign-in

Each WebChat administrator gets a separate headless Chrome profile under `browsers/` in the plugin data directory. The same administrator can reuse persistent website logins across chats and plugin restarts. Sign in to this profile once and again when the site expires the session.

| Goal | Example request | Behavior |
| --- | --- | --- |
| Browse in the background | “Open Bilibili, search for West Lake, and send me the results screenshot.” | The plugin works in a hidden page and leaves your open Chrome tabs alone. |
| Sign in to the dedicated profile | “Open the dedicated Chrome window so I can sign in to Bilibili.” | Approve once, sign in yourself, quit only the dedicated Chrome instance, then continue in chat. Keep passwords and codes out of chat. |
| Use a personal Chrome login for one capture | “Use my personal Chrome login to capture the Bilibili homepage in the background.” | Approve once to create a new hidden page in your Chrome. It closes immediately after capture and accepts no follow-up input. |

Personal Chrome access requires you to [allow debugging connections](https://developer.chrome.com/blog/chrome-devtools-mcp-debug-your-browser-session) in `chrome://inspect/#remote-debugging` and respond to Chrome's consent prompt. The plugin never enables debugging, copies cookies, or switches to the active tab when a connection fails. Visiting a site may update its session in that browser. Both sign-in actions require one-time consent even with Full Access.

## Plugin settings

| Setting | Default | Description |
| --- | --- | --- |
| `enabled` | `false` | Master switch allowing WebChat administrators to control this desktop. |
| `permission_mode` | `approval` | `approval` (per-app confirmation) or `full_access` (skip regular app approvals). |
| `approval_timeout_seconds` | `60` | Approval Mode only; confirmation cards expire automatically, even after reopening chat. |
| `preapproved_apps` | `[]` | Approval Mode only; skips regular approvals for listed apps across sessions (sensitive input still confirms). |
| `blocked_apps` | Password managers, system settings, etc. | Always blocked in both modes; takes precedence over pre-approvals. |
| `cua_driver_command` | *(empty)* | Set an absolute path to `cua-driver` only if automatic discovery fails. |

Tool notices and fallback messages follow the AstrBot session locale. Switching permission modes preserves your approval settings.

## Model adaptation and background capture

* **Per-turn model and coordinate detection**: At the start of each turn, the plugin checks the request model ID, WebChat model selection, and session provider default in order, so switching models takes effect on the next turn (AstrBot handles model selection, retries, and fallback). All seven tools (`cu_control`, `cu_list_windows`, `cu_observe`, `cu_click`, `cu_type`, `cu_scroll_drag`, `cu_window_action`) prefer Accessibility `element_token` actions with background delivery and fall back to pixel coordinates from the latest screenshot (no manual Retina scaling needed).
  * **Image caps & coordinates**: Longest screenshot edge is capped at `2560px` (`2048px` for GPT). Gemini uses a `0–1000` normalized grid; DeepSeek, GPT, Claude, and others use delivered screenshot pixels.
* **Keep working on the same page** with the `page_id` returned by `cu_observe(url=...)`. Use it with `cu_click`, `cu_type`, `cu_scroll_drag`, or `cu_observe` in the same chat. Each chat retains its latest managed page. The browser closes after five minutes of inactivity or an emergency stop. Reopen the URL to continue.
* **On-demand screenshot delivery**: Routine observations return images to the model only. When you ask to see a screenshot, the assistant passes `send_to_chat=true` to deliver the exact image once directly to WebChat for the same profile and page. Input invalidates the old image.

## FAQ

### Agent replies "current role is member" / Shell or Python is disabled instead of using Computer Use?

If your WebChat username is missing from `admins_id` or `enabled` is `false`, the 6 desktop action tools remain hidden while `cu_control` emits an inline **`error_card` setup guide** (also shown at the top of **Plugin Views → control**). Add your username (default: `astrbot`) under **Config → Access Control → Administrators (`admins_id`)**, enable `enabled` in plugin settings, and retry.

### `cua-driver` not found?

Verify `~/.local/bin/cua-driver` or `/Applications/CuaDriver.app/Contents/MacOS/cua-driver` is installed and executable, or set `cua_driver_command` in plugin settings.

### Blank screenshots or ignored clicks on macOS?

Run `cua-driver permissions status --json` to confirm both `accessibility` and `screen_recording` are `true`. If not, run `cua-driver permissions grant`, enable both in System Settings, and restart AstrBot.

## Security and disclaimer

* **Local trusted environments only**: Never expose an AstrBot Dashboard with this plugin enabled to the public internet without authentication; use HTTPS, a VPN, or an SSH tunnel for remote access.
* **Audit log**: Permission checks, mode changes, and tool executions are appended to `data/plugin_data/astrbot_plugin_computer_use/audit.jsonl`.

Informed by [trycua/cua](https://github.com/trycua/cua) and [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness). Licensed under [AGPL-3.0](LICENSE).
