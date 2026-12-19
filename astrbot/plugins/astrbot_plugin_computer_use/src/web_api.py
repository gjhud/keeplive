"""WebUI endpoints for Computer Use status, mode toggle, and emergency stop."""

from __future__ import annotations

from typing import Any

from astrbot.api.star import Context
from astrbot.api.web import json_response, request
from astrbot.core.workspace import API_KEY_USERNAME_PREFIX

from .driver.base import DriverError
from .tools import DesktopToolState


def _unauthorized_error() -> str | None:
    username = str(request.username or "")
    if not username:
        return "unauthorized"
    if username.startswith(API_KEY_USERNAME_PREFIX):
        return "api_key_not_allowed"
    return None


def _resolve_admins(context: Context) -> list[str]:
    try:
        cfg = context.get_config()
    except (AttributeError, KeyError, TypeError, ValueError):
        return []
    raw_admins = cfg.get("admins_id", []) if hasattr(cfg, "get") else []
    if not isinstance(raw_admins, list):
        return []
    return [str(item).strip() for item in raw_admins if str(item).strip()]


def register_routes(context: Context, state: DesktopToolState) -> None:
    """Register desktop control endpoints sharing the tool session state."""
    policy = state.policy
    audit = state.audit

    async def handle_status() -> Any:
        if err := _unauthorized_error():
            return json_response({"status": "error", "message": err}, status_code=403)
        policy.update_config(state.config_getter())
        try:
            driver_health = await state.driver.health_check()
        except (DriverError, OSError, RuntimeError, ValueError) as exc:
            driver_health = {"installed": True, "overall": "error", "error": str(exc)}
        username = str(request.username or "")
        is_admin = username in _resolve_admins(context)
        driver_installed = bool(driver_health.get("installed"))
        permissions_ok = (
            driver_installed
            and driver_health.get("accessibility") is True
            and driver_health.get("screen_recording") is True
        )
        issues: list[str] = []
        if not is_admin:
            issues.append("admin_only")
        if not policy.enabled:
            issues.append("plugin_disabled")
        if driver_health.get("overall") == "stopped":
            issues.append("stopped")
        elif driver_health.get("overall") == "error":
            issues.append("driver_error")
        elif not driver_installed:
            issues.append("driver_missing")
        elif not permissions_ok:
            issues.append("permissions_missing")
        return json_response(
            {
                "status": "ok",
                "policy": policy.status_snapshot(),
                "setup": {
                    "username": username,
                    "is_admin": is_admin,
                    "enabled": policy.enabled,
                    "driver_installed": driver_installed,
                    "permissions_ok": permissions_ok,
                    "ready": not issues,
                    "issues": issues,
                },
                "pending_approvals": state.approval.pending_count,
                "driver": driver_health,
                "recent_audit": audit.recent(20),
            }
        )

    async def handle_mode() -> Any:
        if err := _unauthorized_error():
            return json_response({"status": "error", "message": err}, status_code=403)
        body = await request.json(default={}) or {}
        if not isinstance(body, dict):
            return json_response(
                {"status": "error", "message": "invalid_request"}, status_code=400
            )
        mode = body.get("mode")
        if not isinstance(mode, str):
            return json_response(
                {"status": "error", "message": "invalid_mode"}, status_code=400
            )
        try:
            resolved = state.mode_setter(mode)
        except OSError as exc:
            return json_response(
                {"status": "error", "message": str(exc)}, status_code=500
            )
        except ValueError:
            return json_response(
                {"status": "error", "message": "invalid_mode"}, status_code=400
            )
        audit.record(
            phase="mode_change",
            umo="webui",
            actor=str(request.username),
            tool="web_api.mode",
            app="System",
            decision=resolved,
            ok=True,
        )
        return json_response(
            {
                "status": "ok",
                "permission_mode": resolved,
                "policy": policy.status_snapshot(),
            }
        )

    async def handle_stop() -> Any:
        if err := _unauthorized_error():
            return json_response({"status": "error", "message": err}, status_code=403)
        cleared_sessions, cancelled = await state.stop()
        audit.record(
            phase="stop",
            umo="webui",
            actor=str(request.username),
            tool="web_api.stop",
            app="System",
            decision="emergency_stop",
            ok=True,
        )
        return json_response(
            {
                "status": "ok",
                "cleared_sessions": cleared_sessions,
                "cancelled_approvals": cancelled,
            }
        )

    async def handle_resume() -> Any:
        if err := _unauthorized_error():
            return json_response({"status": "error", "message": err}, status_code=403)
        state.driver.stopped = False
        audit.record(
            phase="resume",
            umo="webui",
            actor=str(request.username),
            tool="web_api.resume",
            app="System",
            ok=True,
        )
        return json_response({"status": "ok"})

    context.register_web_api(
        "/astrbot_plugin_computer_use/status",
        handle_status,
        ["GET"],
        "Computer Use status and audit trail",
    )
    context.register_web_api(
        "/astrbot_plugin_computer_use/mode",
        handle_mode,
        ["POST"],
        "Switch Computer Use between approval and full_access mode",
    )
    context.register_web_api(
        "/astrbot_plugin_computer_use/stop",
        handle_stop,
        ["POST"],
        "Emergency stop for all Computer Use sessions and cua-driver",
    )
    context.register_web_api(
        "/astrbot_plugin_computer_use/resume",
        handle_resume,
        ["POST"],
        "Resume desktop control after an emergency stop",
    )
