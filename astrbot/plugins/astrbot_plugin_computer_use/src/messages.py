"""Bilingual messages for astrbot_plugin_computer_use."""

from __future__ import annotations

from typing import Any

MESSAGES: dict[str, dict[str, str]] = {
    "zh-CN": {
        "only_webchat": "安全限制：本地桌面 Computer Use 仅允许在 WebChat 会话中使用。",
        "admin_only": "权限不足：仅管理员可执行本地桌面控制操作。",
        "plugin_disabled": "插件已关闭：请先在插件配置中开启 `enabled` 总开关。",
        "blocked_app": "安全策略拦截：应用 `{app}` 在黑名单中，禁止 AI 操控。",
        "approval_denied": "用户拒绝了对 `{app}` 执行 `{tool}`。",
        "approval_timeout": "等待对 `{app}` 执行 `{tool}` 的 WebChat 审批已超时（{timeout}s）。",
        "approval_cancelled": "对 `{app}` 执行 `{tool}` 的审批已被取消。",
        "approval_fallback": "桌面操作审批：{app} -> {tool} ({args})，请在 WebChat 卡片中确认。",
        "driver_missing": '未找到 cua-driver 可执行文件。请先运行 `/bin/bash -c "$(curl -fsSL https://cua.ai/driver/install.sh)"` 安装，或在插件配置中填写 `cua_driver_command`。',
        "permissions_missing": "macOS 系统权限未就绪（{detail}）。请在「系统设置 → 隐私与安全性」中为 Cua Driver 开启「辅助功能」和「屏幕录制」权限，或运行 `cua-driver permissions grant`。",
        "setup_card_title": "本地桌面控制尚未完成配置",
        "setup_card_summary": "当前会话缺少以下前置条件，请先在 AstrBot WebUI 中完成设置后重试：",
        "error_card_title": "本地桌面驱动未就绪",
        "step_add_admin": "在 AstrBot WebUI「配置 → 访问控制 → 管理员 ID（admins_id）」中添加当前用户 `{user}` 并保存。",
        "step_enable_plugin": "在 AstrBot WebUI「插件 → 本地桌面控制（astrbot_plugin_computer_use）→ 配置」中开启 `enabled` 并保存。",
        "step_install_driver": '在主机运行 `/bin/bash -c "$(curl -fsSL https://cua.ai/driver/install.sh)"` 安装 cua-driver，或在插件配置填写 `cua_driver_command`。',
        "step_grant_permissions": "在 macOS「系统设置 → 隐私与安全性」中为 Cua Driver 开启「辅助功能」和「屏幕录制」权限，或运行 `cua-driver permissions grant`。",
    },
    "en-US": {
        "only_webchat": "Security policy: local desktop Computer Use is only available in WebChat sessions.",
        "admin_only": "Permission denied: only administrators may control the local desktop.",
        "plugin_disabled": "Plugin disabled: enable `enabled` in plugin settings first.",
        "blocked_app": "Blocked by policy: `{app}` is in `blocked_apps` and cannot be controlled.",
        "approval_denied": "User denied `{tool}` on `{app}`.",
        "approval_timeout": "WebChat approval timed out after {timeout}s for `{tool}` on `{app}`.",
        "approval_cancelled": "Approval for `{tool}` on `{app}` was cancelled.",
        "approval_fallback": "Desktop approval required: {app} -> {tool} ({args}). Confirm in the WebChat card.",
        "driver_missing": 'cua-driver binary not found. Install it via `/bin/bash -c "$(curl -fsSL https://cua.ai/driver/install.sh)"` or set `cua_driver_command` in plugin settings.',
        "permissions_missing": "macOS permissions are not ready ({detail}). Enable Accessibility and Screen Recording for Cua Driver in System Settings, or run `cua-driver permissions grant`.",
        "setup_card_title": "Local Desktop Computer Use Needs Setup",
        "setup_card_summary": "Complete the following prerequisites in AstrBot WebUI and try again:",
        "error_card_title": "Local Desktop Driver Not Ready",
        "step_add_admin": "Add `{user}` under AstrBot WebUI → Config → Access Control → Administrators (`admins_id`) and save.",
        "step_enable_plugin": "Enable `enabled` under AstrBot WebUI → Plugins → Local Desktop Computer Use (`astrbot_plugin_computer_use`) → Config and save.",
        "step_install_driver": 'Install cua-driver on the host via `/bin/bash -c "$(curl -fsSL https://cua.ai/driver/install.sh)"` or set `cua_driver_command` in plugin settings.',
        "step_grant_permissions": "Enable Accessibility and Screen Recording for Cua Driver in System Settings → Privacy & Security, or run `cua-driver permissions grant`.",
    },
}


def t(key: str, *, lang: str, **kwargs: Any) -> str:
    """Format a message in the session locale supplied by AstrBot."""
    return MESSAGES[lang][key].format(**kwargs)
