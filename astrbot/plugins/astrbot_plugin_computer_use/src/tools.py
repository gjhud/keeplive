"""AstrBot FunctionTools exposing safe local desktop Computer Use via cua-driver."""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import mcp
from astrbot.api import FunctionTool, logger
from astrbot.api.event import AstrMessageEvent
from astrbot.core.agent.run_context import ContextWrapper
from astrbot.core.agent.runtime import get_agent_permissions
from astrbot.core.agent.tool import ToolExecResult
from astrbot.core.astr_agent_runtime.context import AstrAgentContext
from astrbot.core.message.message_event_result import MessageChain
from astrbot.core.utils.media_utils import (
    MODEL_IMAGE_MAX_BYTES,
    normalize_model_image_max_size,
)
from mcp.types import ContentBlock

from .approval import ApprovalManager
from .audit import AuditLogger
from .driver.base import DesktopDriver, DriverError
from .driver.browser import WebBrowser
from .image_utils import (
    ScaledImage,
    map_coordinates,
    prepare_screenshot,
)
from .messages import t
from .model_profile import GENERIC_PROFILE, PROFILE_KEY, ModelProfile
from .policy import PolicyEngine, normalize_app_name

_PAGE_CAPTURES_KEY = "astrbot_plugin_computer_use.page_captures"
_WEB_PAGE = {
    "type": "string",
    "description": "Managed background page_id returned by cu_observe. Use without desktop or window targets.",
}

_ACTION_SCOPE = {
    "type": "string",
    "enum": ["window", "desktop"],
    "description": "Provide a pid or element_token for a window. Set desktop explicitly for desktop actions.",
    "default": "window",
}

_DELIVERY_MODE = {
    "type": "string",
    "enum": ["background", "foreground"],
    "default": "background",
    "description": "Prefer background. Foreground input, desktop input and existing browser controls require one-time confirmation.",
}

COMPUTER_USE_TOOL_NAMES = frozenset(
    {
        "cu_control",
        "cu_list_windows",
        "cu_observe",
        "cu_click",
        "cu_type",
        "cu_scroll_drag",
        "cu_window_action",
    }
)


@dataclass(repr=False)
class _WebScreenshot:
    preview: ScaledImage | None
    page_id: str | None
    delivered: ScaledImage | None = None
    needs_refresh: bool = False


@dataclass(repr=False)
class _PageCaptures:
    """Hold this message's screenshots without logging their URLs or image data."""

    images: dict[tuple[str, str], _WebScreenshot] = field(default_factory=dict)


@dataclass(frozen=True)
class WindowSnapshot:
    pid: int
    window_id: int
    app_name: str
    query: str | None
    max_elements: int


@dataclass
class DesktopToolState:
    """Shared runtime state injected into all Computer Use tools."""

    policy: PolicyEngine
    approval: ApprovalManager
    audit: AuditLogger
    driver: DesktopDriver
    browser_root: Path
    module_name: str
    config_getter: Any
    context_getter: Any
    mode_setter: Callable[[str], str]
    browsers: dict[str, WebBrowser] = field(default_factory=dict)
    snapshots: dict[tuple[str, str], WindowSnapshot] = field(default_factory=dict)
    last_captures: dict[str, dict[str, Any]] = field(default_factory=dict)

    def profile_for(self, event: AstrMessageEvent) -> ModelProfile:
        """Reuse the prompt's profile for this turn, including pending approvals."""
        return event.get_extra(PROFILE_KEY, GENERIC_PROFILE)

    def browser_for(self, event: AstrMessageEvent) -> WebBrowser:
        """Reuse login state across one administrator's WebChat conversations.

        Args:
            event: Authorized WebChat event.

        Returns:
            Browser for this administrator, with chat-specific page handles.
        """
        actor = event.get_sender_id()
        if actor not in self.browsers:
            directory = uuid.uuid5(uuid.NAMESPACE_URL, f"webchat:{actor}").hex
            self.browsers[actor] = WebBrowser(self.browser_root / directory)
        return self.browsers[actor]

    async def stop(self) -> tuple[int, int]:
        """Stop all sessions and discard references owned by the old driver."""
        cleared = self.policy.clear_all()
        cancelled = self.approval.cancel_all()
        self.snapshots.clear()
        self.last_captures.clear()
        browsers, self.browsers = self.browsers, {}
        await asyncio.gather(
            self.driver.stop(), *(browser.stop() for browser in browsers.values())
        )
        return cleared, cancelled

    async def resolve_app_name(
        self,
        umo: str,
        *,
        pid: int | None,
        window_id: int | None,
        element_token: str | None,
        bundle_id: str | None,
        app_name: str | None,
    ) -> str | None:
        """Resolve the target from driver metadata before requesting consent."""
        if element_token:
            snapshot = self.snapshots.get((umo, element_token.partition(":")[0]))
            if not snapshot:
                return None
            if pid not in (None, snapshot.pid) or window_id not in (
                None,
                snapshot.window_id,
            ):
                return None
            return snapshot.app_name
        if pid is not None:
            result = await self.driver.list_windows(
                session=_driver_session(umo), pid=pid, on_screen_only=False
            )
            for window in result["structured"]["windows"]:
                if window["pid"] == pid and window_id in (None, window["window_id"]):
                    return window["app_name"]
            return None
        if bundle_id:
            for app in await self.driver.list_apps(session=_driver_session(umo)):
                if app["bundle_id"] == bundle_id:
                    return app["name"]
            return None
        return app_name


def _driver_session(umo: str) -> str:
    """Keep snapshot history local to each chat without exposing its ID."""
    return uuid.uuid5(uuid.NAMESPACE_URL, f"astrbot:{umo}").hex


def _to_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, default=str)


async def _emit_gate_error_card(
    state: DesktopToolState,
    event: Any,
    *,
    lang: str,
    is_admin: bool,
    actor: str,
) -> str:
    steps: list[str] = []
    if not is_admin:
        steps.append(t("step_add_admin", lang=lang, user=actor or "astrbot"))
    if not state.policy.enabled:
        steps.append(t("step_enable_plugin", lang=lang))
    title = t("setup_card_title", lang=lang)
    summary = t("setup_card_summary", lang=lang)
    await state.approval.emit_error_card(
        event=event,
        module_name=state.module_name,
        title=title,
        summary=summary,
        steps=steps,
        severity="warning",
        reason_code="setup_required",
    )
    numbered = "; ".join(f"{idx}. {step}" for idx, step in enumerate(steps, start=1))
    return f"{summary} {numbered}".strip()


async def _preflight_and_authorize(
    state: DesktopToolState,
    context: ContextWrapper[AstrAgentContext],
    *,
    tool_name: str,
    args_summary: dict[str, Any],
    app_name: str | None = None,
    pid: int | None = None,
    window_id: int | None = None,
    element_token: str | None = None,
    bundle_id: str | None = None,
    scope: str | None = None,
    delivery_mode: str | None = None,
    skip_app_gate: bool = False,
    reuse_web_capture: bool = False,
) -> tuple[str | None, str | None]:
    """Enforce platform/admin/lease/app-consent before calling the driver."""
    event = context.context.event
    umo = event.unified_msg_origin
    actor = str(event.get_sender_id() or "unknown")
    platform_name = event.get_platform_name()
    is_admin = get_agent_permissions(context).is_admin

    state.policy.update_config(state.config_getter())
    lang = await state.context_getter().get_locale(umo=umo)

    gate = state.policy.check_gate(
        platform_name=platform_name,
        is_admin=is_admin,
    )
    if not gate.allowed:
        if platform_name == "webchat":
            err = await _emit_gate_error_card(
                state,
                event,
                lang=lang,
                is_admin=is_admin,
                actor=actor,
            )
        else:
            err = t(gate.reason_key or "admin_only", lang=lang)
        state.audit.record(
            phase="denied",
            umo=umo,
            actor=actor,
            tool=tool_name,
            app=app_name or "N/A",
            args_summary=args_summary,
            decision=gate.reason_key,
            ok=False,
            error=err,
        )
        return None, f"error: {err}"

    if state.driver.stopped and tool_name != "cu_control":
        return None, "error: Desktop control is paused. Resume it in the control panel."

    if skip_app_gate:
        return "System", None

    if scope == "window" and not element_token and pid is None:
        return (
            None,
            "error: Provide a pid or element_token for window actions. Use scope='desktop' only for desktop actions.",
        )

    is_desktop_wide = scope == "desktop"
    if is_desktop_wide:
        if app_name or element_token or pid is not None or window_id is not None:
            return None, "error: Use either a desktop or a window target."
        target_label: str | None = "Desktop"
    else:
        try:
            target_label = await state.resolve_app_name(
                umo,
                pid=pid,
                window_id=window_id,
                element_token=element_token,
                bundle_id=bundle_id,
                app_name=app_name,
            )
        except DriverError as exc:
            return None, await _format_and_emit_driver_error(state, event, exc)
    if not target_label:
        return (
            None,
            "error: Cannot verify the application. Refresh the target before retrying.",
        )

    decision = state.policy.check_app(
        umo,
        target_label,
        is_desktop_wide=is_desktop_wide,
        delivery_mode=delivery_mode,
    )
    if decision == "deny_blocked":
        err = t("blocked_app", lang=lang, app=target_label)
        state.audit.record(
            phase="denied",
            umo=umo,
            actor=actor,
            tool=tool_name,
            app=target_label,
            args_summary=args_summary,
            decision="deny_blocked",
            ok=False,
            error=err,
        )
        return None, f"error: {err}"

    if (
        not is_desktop_wide
        and app_name
        and normalize_app_name(app_name) != normalize_app_name(target_label)
    ):
        return (
            None,
            "error: The app name does not match the driver target. Refresh the target.",
        )

    if reuse_web_capture:
        return target_label, None
    if scope in {"user_browser", "browser_login"}:
        decision = "need_once"
    if decision in {"need_approval", "need_once"}:
        args_summary = {k: v for k, v in args_summary.items() if v is not None}
        timeout_sec = state.policy.approval_timeout_seconds
        fallback = t(
            "approval_fallback",
            lang=lang,
            app=target_label,
            tool=tool_name,
            args=_to_json(args_summary),
        )
        outcome = await state.approval.request_approval(
            event=event,
            module_name=state.module_name,
            umo=umo,
            app_name=target_label,
            tool_name=tool_name,
            args_summary=args_summary,
            timeout_seconds=timeout_sec,
            fallback_text=fallback,
            once_only=decision == "need_once",
            title="Computer Use Approval",
        )
        if outcome == "approve_app":
            state.policy.trust_app(umo, target_label)
        elif outcome != "approve_once":
            msg_key = (
                "approval_timeout"
                if outcome == "timeout"
                else (
                    "approval_cancelled"
                    if outcome == "cancelled"
                    else "approval_denied"
                )
            )
            err = t(
                msg_key,
                lang=lang,
                app=target_label,
                tool=tool_name,
                timeout=timeout_sec,
            )
            state.audit.record(
                phase="approval",
                umo=umo,
                actor=actor,
                tool=tool_name,
                app=target_label,
                args_summary=args_summary,
                decision=outcome,
                ok=False,
                error=err,
            )
            return None, f"error: {err}"

        state.audit.record(
            phase="approval",
            umo=umo,
            actor=actor,
            tool=tool_name,
            app=target_label,
            args_summary=args_summary,
            decision=outcome,
            ok=True,
        )

    return target_label, None


async def _format_and_emit_driver_error(
    state: DesktopToolState,
    event: AstrMessageEvent,
    exc: Exception,
) -> str:
    lang = await state.context_getter().get_locale(umo=event.unified_msg_origin)
    if isinstance(exc, DriverError):
        if exc.code == "driver_missing":
            step = t("step_install_driver", lang=lang)
            if event.get_platform_name() == "webchat":
                await state.approval.emit_error_card(
                    event=event,
                    module_name=state.module_name,
                    title=t("error_card_title", lang=lang),
                    summary=t("driver_missing", lang=lang),
                    steps=[step],
                    severity="error",
                    reason_code="driver_missing",
                    details=str(exc),
                )
            return f"error: {t('driver_missing', lang=lang)}"
        if exc.code == "permissions_missing":
            step = t("step_grant_permissions", lang=lang)
            if event.get_platform_name() == "webchat":
                await state.approval.emit_error_card(
                    event=event,
                    module_name=state.module_name,
                    title=t("error_card_title", lang=lang),
                    summary=t("permissions_missing", lang=lang, detail=str(exc)),
                    steps=[step],
                    severity="error",
                    reason_code="permissions_missing",
                    details=str(exc),
                )
            return f"error: {t('permissions_missing', lang=lang, detail=str(exc))}"
    return f"error: {exc}"


def _resolve_mapped_xy(
    state: DesktopToolState,
    *,
    event: AstrMessageEvent,
    scope: str,
    pid: int | None,
    window_id: int | None,
    x: float | None,
    y: float | None,
) -> tuple[float | None, float | None, dict[str, Any]]:
    if x is None or y is None:
        return x, y, {}
    umo = event.unified_msg_origin
    coord_mode = state.profile_for(event).coordinate_mode
    capture_key = f"{umo}:desktop" if scope == "desktop" else f"{umo}:{pid}:{window_id}"
    capture_info = state.last_captures.get(capture_key, {})
    if coord_mode == "normalized_1000" and not capture_info:
        raise ValueError(
            "Call cu_observe on this target before using normalized coordinates."
        )
    mapped_x, mapped_y = map_coordinates(
        x, y, coord_mode=coord_mode, scaled=capture_info.get("scaled")
    )
    return mapped_x, mapped_y, capture_info


async def _web_input(
    state: DesktopToolState,
    context: ContextWrapper[AstrAgentContext],
    tool_name: str,
    page_id: str,
    args: dict[str, Any],
    app_name: str | None,
    text: str | None = None,
) -> str:
    """Keep managed page actions out of the native desktop input path."""
    if (
        app_name
        or args["pid"] is not None
        or args["window_id"] is not None
        or args.get("element_token")
        or args["scope"] != "window"
        or args["delivery_mode"] != "background"
    ):
        return (
            "error: Use page_id alone without a desktop, window or foreground target."
        )
    if (
        args.get("button", "left") != "left"
        or args.get("clicks", 1) != 1
        or args.get("modifiers")
        or args.get("keys")
        or args.get("key") not in (None, "return", "enter")
        or args.get("action") == "drag"
    ):
        return "error: Background pages support a single left click, text, Enter or scrolling."
    x, y = args.get("x"), args.get("y")
    if (x is None) != (y is None):
        return "error: Provide both x and y."
    event = context.context.event
    umo = event.unified_msg_origin
    capture = state.last_captures.get(f"{umo}:web")
    if not capture or capture["page_id"] != page_id:
        return "error: Open the page in this chat with cu_observe first."
    args.update(scope="webpage", page_id=page_id)
    _, err = await _preflight_and_authorize(
        state,
        context,
        tool_name=tool_name,
        args_summary=args,
        app_name="Google Chrome",
        scope="webpage",
    )
    if err:
        return err
    if x is not None and y is not None:
        x, y = map_coordinates(
            x,
            y,
            coord_mode=state.profile_for(event).coordinate_mode,
            scaled=capture["scaled"],
        )
    started = time.monotonic()
    try:
        await state.browser_for(event).interact(
            umo,
            page_id,
            x=x,
            y=y,
            text=text,
            key=args.get("key"),
            direction=args.get("direction"),
            amount=args.get("amount", 3),
            by=args.get("by", "line"),
        )
        pages = event.get_extra(_PAGE_CAPTURES_KEY)
        if pages and (shot := pages.images.get(("managed", page_id))):
            shot.preview = None
            shot.needs_refresh = True
    except DriverError as exc:
        err = await _format_and_emit_driver_error(state, event, exc)
    state.audit.record(
        phase="error" if err else "submit",
        umo=umo,
        actor=event.get_sender_id(),
        tool=tool_name,
        app="Google Chrome",
        args_summary=args,
        duration_ms=int((time.monotonic() - started) * 1000),
        ok=not err,
        error=err,
    )
    return err or _to_json({"ok": True, "page_id": page_id})


@dataclass
class CuListWindowsTool(FunctionTool):
    state: DesktopToolState = field(kw_only=True, repr=False)
    name: str = "cu_list_windows"
    description: str = "List visible desktop windows with their pid, window_id, app_name, title, and bounds."
    execution_timeout: int | None = 180
    parameters: dict = field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "app": {
                    "type": "string",
                    "description": "Optional case-insensitive app name filter.",
                },
                "on_screen_only": {
                    "type": "boolean",
                    "description": "Only return windows on the current Space.",
                    "default": True,
                },
            },
        }
    )

    async def call(
        self,
        context: ContextWrapper[AstrAgentContext],
        app: str | None = None,
        on_screen_only: bool = True,
    ) -> ToolExecResult:
        args = {"app": app, "on_screen_only": on_screen_only}
        target_label, err = await _preflight_and_authorize(
            self.state,
            context,
            tool_name=self.name,
            args_summary=args,
            skip_app_gate=True,
        )
        if err:
            return err

        started = time.monotonic()
        umo = context.context.event.unified_msg_origin
        actor = str(context.context.event.get_sender_id() or "unknown")
        try:
            resp = await self.state.driver.list_windows(
                session=_driver_session(umo), app=app, on_screen_only=on_screen_only
            )
            windows = (resp.get("structured") or {}).get("windows") or []
            compact = [
                {
                    "app_name": w.get("app_name"),
                    "pid": w.get("pid"),
                    "window_id": w.get("window_id"),
                    "title": w.get("title"),
                    "bounds": w.get("bounds"),
                    "is_on_screen": w.get("is_on_screen"),
                    "z_index": w.get("z_index"),
                }
                for w in windows
                if isinstance(w, dict) and w.get("kind") != "window_sharing_indicator"
            ]
            self.state.audit.record(
                phase="submit",
                umo=umo,
                actor=actor,
                tool=self.name,
                app=target_label or "System",
                args_summary=args,
                duration_ms=int((time.monotonic() - started) * 1000),
                ok=True,
            )
            return _to_json({"ok": True, "count": len(compact), "windows": compact})
        except (DriverError, OSError, RuntimeError, ValueError, TypeError) as exc:
            logger.warning("cu_list_windows failed: %s", exc)
            err_msg = await _format_and_emit_driver_error(
                self.state, context.context.event, exc
            )
            self.state.audit.record(
                phase="error",
                umo=umo,
                actor=actor,
                tool=self.name,
                app=target_label or "System",
                args_summary=args,
                duration_ms=int((time.monotonic() - started) * 1000),
                ok=False,
                error=err_msg,
            )
            return err_msg


@dataclass
class CuControlTool(FunctionTool):
    state: DesktopToolState = field(kw_only=True, repr=False)
    name: str = "cu_control"
    description: str = (
        "Inspect local Computer Use driver health and permissions, switch between "
        "approval and full_access permission modes, revoke trust for an app, "
        "or stop all desktop control until resumed in the plugin control panel."
    )
    execution_timeout: int | None = 180
    parameters: dict = field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["status", "set_mode", "untrust_app", "stop"],
                    "default": "status",
                },
                "mode": {
                    "type": "string",
                    "enum": ["approval", "full_access"],
                    "description": "Target permission mode when action='set_mode'.",
                },
                "app_name": {
                    "type": "string",
                    "description": "App name to untrust when action='untrust_app'.",
                },
            },
            "required": ["action"],
        }
    )

    async def call(
        self,
        context: ContextWrapper[AstrAgentContext],
        action: str = "status",
        mode: str | None = None,
        app_name: str | None = None,
    ) -> ToolExecResult:
        args = {"action": action, "mode": mode, "app_name": app_name}
        _, err = await _preflight_and_authorize(
            self.state,
            context,
            tool_name=self.name,
            args_summary=args,
            skip_app_gate=True,
        )
        if err:
            return err

        umo = context.context.event.unified_msg_origin
        actor = str(context.context.event.get_sender_id() or "unknown")
        started = time.monotonic()

        if action == "status":
            try:
                health = await self.state.driver.health_check()
            except (DriverError, OSError, RuntimeError, ValueError) as exc:
                health = {"installed": True, "overall": "error", "error": str(exc)}
            profile = self.state.profile_for(context.context.event)
            self.state.audit.record(
                phase="submit",
                umo=umo,
                actor=actor,
                tool=self.name,
                app="System",
                args_summary=args,
                duration_ms=int((time.monotonic() - started) * 1000),
                ok=True,
            )
            return _to_json(
                {
                    "ok": True,
                    "policy": self.state.policy.status_snapshot(umo),
                    "pending_approvals": self.state.approval.pending_count,
                    "driver": health,
                    "model_profile": profile.name,
                    "coordinate_mode": profile.coordinate_mode,
                }
            )

        if action == "set_mode":
            if mode not in ("approval", "full_access"):
                return "error: `set_mode` requires `mode` to be 'approval' or 'full_access'."
            if mode == "full_access" and not self.state.policy.is_full_access:
                timeout_sec = self.state.policy.approval_timeout_seconds
                outcome = await self.state.approval.request_approval(
                    event=context.context.event,
                    module_name=self.state.module_name,
                    umo=umo,
                    app_name="Full Access Mode",
                    tool_name="cu_control(set_mode=full_access)",
                    args_summary={"mode": "full_access"},
                    timeout_seconds=timeout_sec,
                    full_access=True,
                    fallback_text="Enable Full Access for all sessions until changed, including after restart?",
                    title="Computer Use Approval",
                )
                if outcome != "confirm_full_access":
                    self.state.audit.record(
                        phase="approval",
                        umo=umo,
                        actor=actor,
                        tool=self.name,
                        app="Full Access Mode",
                        args_summary=args,
                        decision=outcome,
                        ok=False,
                        error=f"Mode elevation {outcome}",
                    )
                    return f"error: Switching to full_access mode was {outcome}."
                self.state.audit.record(
                    phase="approval",
                    umo=umo,
                    actor=actor,
                    tool=self.name,
                    app="Full Access Mode",
                    args_summary=args,
                    decision=outcome,
                    ok=True,
                )

            try:
                resolved_mode = self.state.mode_setter(mode)
            except OSError as exc:
                return f"error: {exc}"
            self.state.audit.record(
                phase="mode_change",
                umo=umo,
                actor=actor,
                tool=self.name,
                app="System",
                args_summary=args,
                decision=resolved_mode,
                duration_ms=int((time.monotonic() - started) * 1000),
                ok=True,
            )
            return _to_json(
                {
                    "ok": True,
                    "permission_mode": resolved_mode,
                    "policy": self.state.policy.status_snapshot(umo),
                }
            )

        if action == "untrust_app":
            if not app_name or not app_name.strip():
                return "error: `untrust_app` requires `app_name`."
            removed = self.state.policy.untrust_app(umo, app_name)
            self.state.audit.record(
                phase="submit",
                umo=umo,
                actor=actor,
                tool=self.name,
                app=app_name.strip(),
                args_summary=args,
                decision="untrust_app",
                duration_ms=int((time.monotonic() - started) * 1000),
                ok=True,
            )
            return _to_json(
                {
                    "ok": True,
                    "app_name": app_name.strip(),
                    "removed": removed,
                    "trusted_apps": self.state.policy.trusted_apps(umo),
                }
            )

        if action == "stop":
            cleared, cancelled = await self.state.stop()
            self.state.audit.record(
                phase="stop",
                umo=umo,
                actor=actor,
                tool=self.name,
                app="System",
                args_summary=args,
                decision="stop",
                duration_ms=int((time.monotonic() - started) * 1000),
                ok=True,
            )
            return _to_json(
                {
                    "ok": True,
                    "cleared_sessions": cleared,
                    "cancelled_approvals": cancelled,
                }
            )

        return f"error: Unsupported cu_control action: {action}"


@dataclass
class CuObserveTool(FunctionTool):
    state: DesktopToolState = field(kw_only=True, repr=False)
    name: str = "cu_observe"
    description: str = (
        "Capture a background webpage by URL or page_id, a window by pid + window_id, "
        "or the desktop with no target. Use send_to_chat=true to deliver a requested screenshot directly."
    )
    execution_timeout: int | None = 180
    parameters: dict = field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Open an HTTP(S) URL in a hidden page without changing existing tabs.",
                },
                "page_id": _WEB_PAGE,
                "browser_profile": {
                    "type": "string",
                    "enum": ["managed", "user"],
                    "description": "Default managed reuses the admin's separate login. Use user only for an explicitly requested personal Chrome session. It requires approval and only captures a new hidden page.",
                },
                "send_to_chat": {
                    "type": "boolean",
                    "description": "Send the screenshot to this chat and return only a receipt. For a screenshot alone, set true immediately. For analysis too, inspect first, then send by page_id when available.",
                    "default": False,
                },
                "pid": {"type": "integer", "description": "Target process ID."},
                "window_id": {"type": "integer", "description": "Target window ID."},
                "app_name": {
                    "type": "string",
                    "description": "Optional target app name for approval display.",
                },
                "query": {
                    "type": "string",
                    "description": "Optional case-insensitive AX element filter (supports a|b).",
                },
                "since": {
                    "type": "string",
                    "description": "Optional previous snapshot_id or 'latest' for diff read.",
                },
                "include_tree": {
                    "type": "boolean",
                    "description": "Include Accessibility element tree when observing a window.",
                    "default": True,
                },
                "include_screenshot": {
                    "type": "boolean",
                    "description": "Include a screenshot image in the result.",
                    "default": True,
                },
                "max_elements": {
                    "type": "integer",
                    "description": "Max AX nodes to walk (default 250).",
                    "default": 250,
                },
            },
        }
    )

    async def call(
        self,
        context: ContextWrapper[AstrAgentContext],
        pid: int | None = None,
        window_id: int | None = None,
        app_name: str | None = None,
        query: str | None = None,
        since: str | None = None,
        include_tree: bool = True,
        include_screenshot: bool = True,
        max_elements: int = 250,
        url: str | None = None,
        send_to_chat: bool = False,
        browser_profile: str = "managed",
        page_id: str | None = None,
    ) -> ToolExecResult:
        event = context.context.event
        web = url is not None or page_id is not None
        screenshot = None
        scaled: ScaledImage | None = None
        if browser_profile not in {"managed", "user"} or (
            browser_profile == "user" and not url
        ):
            return "error: Select managed or provide a URL for the user profile."
        if web:
            if pid is not None or window_id is not None or app_name:
                return "error: Provide a webpage without a window or app."
            app_name = "Google Chrome"
            scope = "webpage"
            args = {"browser_profile": browser_profile, "send_to_chat": send_to_chat}
            if url is not None and page_id is None:
                page = urlsplit(url)
                if (
                    page.scheme not in {"http", "https"}
                    or not page.hostname
                    or page.username is not None
                ):
                    return "error: Web screenshots require an HTTP or HTTPS URL without credentials."
                url = page._replace(path=page.path or "/").geturl()
                args["web_host"] = page.netloc
                page_key = (browser_profile, url)
            elif page_id and url is None:
                args["page_id"] = page_id
                page_key = (browser_profile, page_id)
            else:
                return "error: Use either a URL or a page_id."
            pages = event.get_extra(_PAGE_CAPTURES_KEY) or _PageCaptures()
            screenshot = pages.images.get(page_key)
            if screenshot:
                active = self.state.last_captures.get(
                    f"{event.unified_msg_origin}:web", {}
                )
                if screenshot.page_id and screenshot.page_id != active.get("page_id"):
                    # A closed page can still supply an image, never an input target.
                    if send_to_chat:
                        scaled = screenshot.preview or screenshot.delivered
                        if scaled:
                            page_id = None
                elif screenshot.needs_refresh:
                    page_id = screenshot.page_id
                elif send_to_chat or (url and screenshot.preview is None):
                    scaled = screenshot.preview
                    if url:
                        scaled = scaled or screenshot.delivered
                    page_id = screenshot.page_id
        else:
            if (pid is None) != (window_id is None):
                return "error: A window observation requires both pid and window_id."
            scope = "desktop" if pid is None else "window"
            include_screenshot = include_screenshot or send_to_chat
            args = {
                "pid": pid,
                "window_id": window_id,
                "query": query,
                "since": since,
                "include_tree": include_tree,
                "include_screenshot": include_screenshot,
                "max_elements": max_elements,
                "send_to_chat": send_to_chat,
            }
        target_label, err = await _preflight_and_authorize(
            self.state,
            context,
            tool_name=self.name,
            args_summary=args,
            app_name=app_name,
            pid=pid,
            window_id=window_id,
            scope="user_browser" if browser_profile == "user" else scope,
            reuse_web_capture=scaled is not None,
        )
        if target_label is None:
            return err

        umo = event.unified_msg_origin
        profile = self.state.profile_for(event)
        settings = (
            self.state.context_getter().get_config(umo=umo).get("provider_settings", {})
        )
        limit = normalize_model_image_max_size(
            settings.get("image_compress_options", {}).get("max_size")
        )
        max_edge = min(limit, profile.screenshot_max_edge)
        actor = str(event.get_sender_id() or "unknown")
        started = time.monotonic()

        summary: dict[str, Any] = {
            "ok": True,
            "scope": scope,
            "app_name": target_label,
            "sent_to_chat": False,
            "image_size": None,
        }
        try:
            raw_image = None
            if web:
                if scaled is None:
                    browser = self.state.browser_for(event)
                    if page_id:
                        raw_image = await browser.observe(umo, page_id)
                    elif url:
                        raw_image, page_id = await browser.capture(
                            session=umo, url=url, profile=browser_profile
                        )
                summary["browser_profile"] = browser_profile
                if page_id:
                    summary.update(
                        page_id=page_id, coordinate_mode=profile.coordinate_mode
                    )
            else:
                # The driver resolves "latest" across sessions even with distinct session IDs.
                if since == "latest":
                    since = next(
                        (
                            sid
                            for (owner, sid), snapshot in reversed(
                                self.state.snapshots.items()
                            )
                            if owner == umo
                            and snapshot.pid == pid
                            and snapshot.window_id == window_id
                            and snapshot.query == query
                            and snapshot.max_elements == max_elements
                        ),
                        None,
                    )
                elif since and (umo, since) not in self.state.snapshots:
                    since = None

                resp = await self.state.driver.observe(
                    session=_driver_session(umo),
                    pid=pid,
                    window_id=window_id,
                    query=query,
                    since=since,
                    include_tree=include_tree,
                    include_screenshot=include_screenshot,
                    max_image_dimension=max_edge,
                    max_elements=max_elements,
                )
                images = resp.get("images")
                raw_image = (
                    images[0]["base64"] if images and include_screenshot else None
                )
                structured = dict(resp.get("structured") or {})
                for stale_id in structured.get("invalidated_snapshot_ids", []):
                    self.state.snapshots.pop((umo, stale_id), None)
                snapshot_id = structured.get("snapshot_id")
                if (
                    snapshot_id
                    and include_tree
                    and pid is not None
                    and window_id is not None
                ):
                    self.state.snapshots[umo, snapshot_id] = WindowSnapshot(
                        pid,
                        window_id,
                        structured.get("app_name") or target_label,
                        query,
                        max_elements,
                    )
                summary.update(
                    app_name=structured.get("app_name") or target_label,
                    pid=structured.get("pid", pid),
                    window_id=structured.get("window_id", window_id),
                    window_title=structured.get("window_title"),
                    snapshot_id=snapshot_id,
                    ui_tree_revision=structured.get("ui_tree_revision"),
                    capture_id=structured.get("capture_id"),
                    coordinate_mode=profile.coordinate_mode,
                    truncated=structured.get("truncated"),
                    degraded_reason=structured.get("degraded_reason"),
                    tree_markdown=structured.get("tree_markdown")
                    or resp.get("text", ""),
                )

            if raw_image:
                scaled = await asyncio.to_thread(
                    prepare_screenshot,
                    raw_image,
                    max_edge=max_edge,
                    max_bytes=MODEL_IMAGE_MAX_BYTES,
                )
                if web:
                    if screenshot and page_id == screenshot.page_id:
                        screenshot.preview = scaled
                        screenshot.needs_refresh = False
                    else:
                        screenshot = _WebScreenshot(scaled, page_id)
                        pages.images[page_key] = screenshot
                    if page_id:
                        # A new turn has no URL alias for an existing page yet.
                        if url is None:
                            url = self.state.last_captures[f"{umo}:web"]["url"]
                            pages.images[browser_profile, url] = screenshot
                        pages.images[browser_profile, page_id] = screenshot
                        self.state.last_captures[f"{umo}:web"] = {
                            "url": url,
                            "page_id": page_id,
                            "scaled": scaled.geometry,
                        }
                    event.set_extra(_PAGE_CAPTURES_KEY, pages)
                else:
                    key = (
                        f"{umo}:desktop"
                        if scope == "desktop"
                        else f"{umo}:{pid}:{window_id}"
                    )
                    self.state.last_captures[key] = {
                        "scaled": scaled.geometry,
                        "capture_id": structured.get("capture_id"),
                    }
            if scaled is not None:
                summary["image_size"] = {
                    "width": scaled.geometry.width,
                    "height": scaled.geometry.height,
                }
                if send_to_chat and context.context.send_to_user:
                    if not screenshot or screenshot.delivered != scaled:
                        await event.send(
                            MessageChain().base64_image(scaled.base64_data)
                        )
                    if screenshot:
                        screenshot.delivered = scaled
                        screenshot.preview = None
                    summary["sent_to_chat"] = True

            content: list[ContentBlock] = [
                mcp.types.TextContent(type="text", text=_to_json(summary))
            ]
            if scaled is not None and not summary["sent_to_chat"]:
                content.append(
                    mcp.types.ImageContent(
                        type="image",
                        data=scaled.base64_data,
                        mimeType=scaled.mime_type,
                    )
                )
            self.state.audit.record(
                phase="submit",
                umo=umo,
                actor=actor,
                tool=self.name,
                app=target_label or "Desktop",
                args_summary=args,
                duration_ms=int((time.monotonic() - started) * 1000),
                ok=True,
            )
            return mcp.types.CallToolResult(content=content)
        except (DriverError, OSError, RuntimeError, ValueError, TypeError) as exc:
            logger.warning("cu_observe failed: %s", exc)
            err_msg = await _format_and_emit_driver_error(self.state, event, exc)
            self.state.audit.record(
                phase="error",
                umo=umo,
                actor=actor,
                tool=self.name,
                app=target_label or "Desktop",
                args_summary=args,
                duration_ms=int((time.monotonic() - started) * 1000),
                ok=False,
                error=err_msg,
            )
            return err_msg


@dataclass
class CuClickTool(FunctionTool):
    state: DesktopToolState = field(kw_only=True, repr=False)
    name: str = "cu_click"
    description: str = (
        "Click an Accessibility element_token (preferred) or use (x, y) in the "
        "coordinate_mode returned by cu_observe. Use page_id with x and y for a background webpage."
    )
    execution_timeout: int | None = 180
    parameters: dict = field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "page_id": _WEB_PAGE,
                "element_token": {
                    "type": "string",
                    "description": "Element handle <snapshot_id>:<row> from cu_observe.",
                },
                "pid": {"type": "integer", "description": "Target process ID."},
                "window_id": {"type": "integer", "description": "Target window ID."},
                "app_name": {"type": "string", "description": "Optional app name."},
                "x": {
                    "type": "number",
                    "description": "X coordinate in observed screenshot.",
                },
                "y": {
                    "type": "number",
                    "description": "Y coordinate in observed screenshot.",
                },
                "button": {
                    "type": "string",
                    "enum": ["left", "right", "middle"],
                    "default": "left",
                },
                "clicks": {"type": "integer", "default": 1, "minimum": 1, "maximum": 3},
                "modifiers": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional cmd, shift, option or ctrl. On macOS these require foreground input.",
                },
                "delivery_mode": _DELIVERY_MODE.copy(),
                "scope": _ACTION_SCOPE.copy(),
            },
        }
    )

    async def call(
        self,
        context: ContextWrapper[AstrAgentContext],
        element_token: str | None = None,
        pid: int | None = None,
        window_id: int | None = None,
        app_name: str | None = None,
        x: float | None = None,
        y: float | None = None,
        button: str = "left",
        clicks: int = 1,
        modifiers: list[str] | None = None,
        delivery_mode: str = "background",
        scope: str = "window",
        page_id: str | None = None,
    ) -> ToolExecResult:
        if not element_token and (x is None or y is None):
            return "error: Provide either `element_token` or both `x` and `y`."
        args = {
            "element_token": element_token,
            "pid": pid,
            "window_id": window_id,
            "x": x,
            "y": y,
            "button": button,
            "clicks": clicks,
            "modifiers": modifiers,
            "delivery_mode": delivery_mode,
            "scope": scope,
        }
        if page_id is not None:
            return await _web_input(
                self.state, context, self.name, page_id, args, app_name
            )
        target_label, err = await _preflight_and_authorize(
            self.state,
            context,
            tool_name=self.name,
            args_summary=args,
            app_name=app_name,
            pid=pid,
            window_id=window_id,
            element_token=element_token,
            scope=scope,
            delivery_mode=delivery_mode,
        )
        if err:
            return err

        umo = context.context.event.unified_msg_origin
        actor = str(context.context.event.get_sender_id() or "unknown")
        started = time.monotonic()
        try:
            mapped_x, mapped_y, capture = _resolve_mapped_xy(
                self.state,
                event=context.context.event,
                scope=scope,
                pid=pid,
                window_id=window_id,
                x=x,
                y=y,
            )
            resp = await self.state.driver.click(
                session=_driver_session(umo),
                pid=pid,
                window_id=window_id,
                element_token=element_token,
                x=mapped_x,
                y=mapped_y,
                button=button,
                clicks=clicks,
                modifiers=modifiers,
                delivery_mode=delivery_mode,
                capture_id=capture.pop("capture_id", None),
                scope=scope,
            )
            self.state.audit.record(
                phase="submit",
                umo=umo,
                actor=actor,
                tool=self.name,
                app=target_label or "Desktop",
                args_summary=args,
                duration_ms=int((time.monotonic() - started) * 1000),
                ok=True,
            )
            return _to_json(
                {
                    "ok": True,
                    "result": resp.get("structured") or resp.get("text"),
                }
            )
        except (DriverError, OSError, RuntimeError, ValueError, TypeError) as exc:
            err_msg = await _format_and_emit_driver_error(
                self.state, context.context.event, exc
            )
            self.state.audit.record(
                phase="error",
                umo=umo,
                actor=actor,
                tool=self.name,
                app=target_label or "Desktop",
                args_summary=args,
                duration_ms=int((time.monotonic() - started) * 1000),
                ok=False,
                error=err_msg,
            )
            return err_msg


@dataclass
class CuTypeTool(FunctionTool):
    state: DesktopToolState = field(kw_only=True, repr=False)
    name: str = "cu_type"
    description: str = (
        "Type text or press a key or shortcut. Never send browser shortcuts to the user's "
        "working window during a background task. For a managed page, use page_id with text and/or key=return."
    )
    execution_timeout: int | None = 180
    parameters: dict = field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "page_id": _WEB_PAGE,
                "text": {"type": "string", "description": "Text to insert/type."},
                "key": {
                    "type": "string",
                    "description": "Single key to press (e.g. return, escape, tab).",
                },
                "keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Hotkey chord, modifiers first (e.g. ['cmd', 'c']).",
                },
                "modifiers": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Modifiers for single key press.",
                },
                "element_token": {
                    "type": "string",
                    "description": "Target AX element token.",
                },
                "pid": {"type": "integer", "description": "Target process ID."},
                "window_id": {"type": "integer", "description": "Target window ID."},
                "app_name": {"type": "string", "description": "Optional app name."},
                "x": {
                    "type": "number",
                    "description": "Optional X coordinate to focus before typing.",
                },
                "y": {
                    "type": "number",
                    "description": "Optional Y coordinate to focus before typing.",
                },
                "delivery_mode": _DELIVERY_MODE.copy(),
                "scope": _ACTION_SCOPE.copy(),
            },
        }
    )

    async def call(
        self,
        context: ContextWrapper[AstrAgentContext],
        text: str | None = None,
        key: str | None = None,
        keys: list[str] | None = None,
        modifiers: list[str] | None = None,
        element_token: str | None = None,
        pid: int | None = None,
        window_id: int | None = None,
        app_name: str | None = None,
        x: float | None = None,
        y: float | None = None,
        delivery_mode: str = "background",
        scope: str = "window",
        page_id: str | None = None,
    ) -> ToolExecResult:
        if text is None and key is None and not keys:
            return "error: Provide `text`, `key`, or `keys`."
        args = {
            "text_length": len(text) if text is not None else None,
            "key": key,
            "keys": keys,
            "modifiers": modifiers,
            "element_token": element_token,
            "pid": pid,
            "window_id": window_id,
            "x": x,
            "y": y,
            "delivery_mode": delivery_mode,
            "scope": scope,
        }
        if page_id is not None:
            return await _web_input(
                self.state, context, self.name, page_id, args, app_name, text
            )
        target_label, err = await _preflight_and_authorize(
            self.state,
            context,
            tool_name=self.name,
            args_summary=args,
            app_name=app_name,
            pid=pid,
            window_id=window_id,
            element_token=element_token,
            scope=scope,
            delivery_mode=delivery_mode,
        )
        if err:
            return err

        umo = context.context.event.unified_msg_origin
        actor = str(context.context.event.get_sender_id() or "unknown")
        started = time.monotonic()
        results: list[Any] = []
        try:
            mapped_x, mapped_y, _ = _resolve_mapped_xy(
                self.state,
                event=context.context.event,
                scope=scope,
                pid=pid,
                window_id=window_id,
                x=x,
                y=y,
            )
            if text is not None:
                resp = await self.state.driver.type_text(
                    session=_driver_session(umo),
                    text=text,
                    pid=pid,
                    window_id=window_id,
                    element_token=element_token,
                    x=mapped_x,
                    y=mapped_y,
                    delivery_mode=delivery_mode,
                    scope=scope,
                )
                results.append(resp.get("structured") or resp.get("text"))
            if key is not None or keys:
                resp = await self.state.driver.press_key(
                    session=_driver_session(umo),
                    key=key,
                    keys=keys,
                    modifiers=modifiers,
                    pid=pid,
                    window_id=window_id,
                    element_token=element_token,
                    x=mapped_x if text is None else None,
                    y=mapped_y if text is None else None,
                    delivery_mode=delivery_mode,
                    scope=scope,
                )
                results.append(resp.get("structured") or resp.get("text"))
        except (DriverError, OSError, RuntimeError, ValueError, TypeError) as exc:
            err_msg = await _format_and_emit_driver_error(
                self.state, context.context.event, exc
            )
            if results:
                err_msg = (
                    "type_text completed, but press_key failed. "
                    f"Check with cu_observe before retrying. {err_msg}"
                )
            self.state.audit.record(
                phase="error",
                umo=umo,
                actor=actor,
                tool=self.name,
                app=target_label or "Desktop",
                args_summary=args,
                duration_ms=int((time.monotonic() - started) * 1000),
                ok=False,
                error=err_msg,
            )
            if results:
                return _to_json(
                    {
                        "ok": False,
                        "results": results,
                        "failed_step": "press_key",
                        "error": err_msg,
                    }
                )
            return err_msg

        self.state.audit.record(
            phase="submit",
            umo=umo,
            actor=actor,
            tool=self.name,
            app=target_label or "Desktop",
            args_summary=args,
            duration_ms=int((time.monotonic() - started) * 1000),
            ok=True,
        )
        return _to_json({"ok": True, "results": results})


@dataclass
class CuScrollDragTool(FunctionTool):
    state: DesktopToolState = field(kw_only=True, repr=False)
    name: str = "cu_scroll_drag"
    description: str = "Scroll a background page by page_id, scroll a window/element, or drag on the desktop."
    execution_timeout: int | None = 180
    parameters: dict = field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "page_id": _WEB_PAGE,
                "action": {
                    "type": "string",
                    "enum": ["scroll", "drag"],
                    "default": "scroll",
                },
                "direction": {
                    "type": "string",
                    "enum": ["up", "down", "left", "right"],
                    "description": "Scroll direction when action='scroll'.",
                },
                "amount": {
                    "type": "integer",
                    "default": 3,
                    "minimum": 1,
                    "maximum": 50,
                },
                "by": {"type": "string", "enum": ["line", "page"], "default": "line"},
                "element_token": {"type": "string"},
                "pid": {"type": "integer"},
                "window_id": {"type": "integer"},
                "app_name": {"type": "string"},
                "x": {"type": "number", "description": "Optional scroll X coordinate."},
                "y": {"type": "number", "description": "Optional scroll Y coordinate."},
                "from_x": {"type": "number", "description": "Drag start X."},
                "from_y": {"type": "number", "description": "Drag start Y."},
                "to_x": {"type": "number", "description": "Drag end X."},
                "to_y": {"type": "number", "description": "Drag end Y."},
                "delivery_mode": _DELIVERY_MODE.copy(),
                "scope": _ACTION_SCOPE.copy(),
            },
        }
    )

    async def call(
        self,
        context: ContextWrapper[AstrAgentContext],
        action: str = "scroll",
        direction: str = "down",
        amount: int = 3,
        by: str = "line",
        element_token: str | None = None,
        pid: int | None = None,
        window_id: int | None = None,
        app_name: str | None = None,
        x: float | None = None,
        y: float | None = None,
        from_x: float | None = None,
        from_y: float | None = None,
        to_x: float | None = None,
        to_y: float | None = None,
        delivery_mode: str = "background",
        scope: str = "window",
        page_id: str | None = None,
    ) -> ToolExecResult:
        if action == "drag" and element_token:
            return (
                "error: Drag requires a window or desktop target, not an element token."
            )
        if action == "drag" and None in (from_x, from_y, to_x, to_y):
            return "error: `drag` requires `from_x`, `from_y`, `to_x`, and `to_y`."
        args: dict[str, Any] = {
            "action": action,
            "pid": pid,
            "window_id": window_id,
            "delivery_mode": delivery_mode,
            "scope": scope,
        }
        if action == "drag":
            args.update(from_x=from_x, from_y=from_y, to_x=to_x, to_y=to_y)
        else:
            args.update(
                direction=direction,
                amount=amount,
                by=by,
                x=x,
                y=y,
                element_token=element_token,
            )
        if page_id is not None:
            return await _web_input(
                self.state, context, self.name, page_id, args, app_name
            )
        target_label, err = await _preflight_and_authorize(
            self.state,
            context,
            tool_name=self.name,
            args_summary=args,
            app_name=app_name,
            pid=pid,
            window_id=window_id,
            element_token=element_token,
            scope=scope,
            delivery_mode=delivery_mode,
        )
        if err:
            return err

        umo = context.context.event.unified_msg_origin
        actor = str(context.context.event.get_sender_id() or "unknown")
        started = time.monotonic()
        try:
            if action == "drag":
                assert (
                    from_x is not None
                    and from_y is not None
                    and to_x is not None
                    and to_y is not None
                )
                sx, sy, _ = _resolve_mapped_xy(
                    self.state,
                    event=context.context.event,
                    scope=scope,
                    pid=pid,
                    window_id=window_id,
                    x=from_x,
                    y=from_y,
                )
                ex, ey, _ = _resolve_mapped_xy(
                    self.state,
                    event=context.context.event,
                    scope=scope,
                    pid=pid,
                    window_id=window_id,
                    x=to_x,
                    y=to_y,
                )
                resp = await self.state.driver.drag(
                    session=_driver_session(umo),
                    from_x=float(sx or 0.0),
                    from_y=float(sy or 0.0),
                    to_x=float(ex or 0.0),
                    to_y=float(ey or 0.0),
                    pid=pid,
                    window_id=window_id,
                    delivery_mode=delivery_mode,
                    scope=scope,
                )
            else:
                mx, my, _ = _resolve_mapped_xy(
                    self.state,
                    event=context.context.event,
                    scope=scope,
                    pid=pid,
                    window_id=window_id,
                    x=x,
                    y=y,
                )
                resp = await self.state.driver.scroll(
                    session=_driver_session(umo),
                    direction=direction,
                    amount=amount,
                    by=by,
                    pid=pid,
                    window_id=window_id,
                    element_token=element_token,
                    x=mx,
                    y=my,
                    delivery_mode=delivery_mode,
                    scope=scope,
                )
            self.state.audit.record(
                phase="submit",
                umo=umo,
                actor=actor,
                tool=self.name,
                app=target_label or "Desktop",
                args_summary=args,
                duration_ms=int((time.monotonic() - started) * 1000),
                ok=True,
            )
            return _to_json(
                {"ok": True, "result": resp.get("structured") or resp.get("text")}
            )
        except (DriverError, OSError, RuntimeError, ValueError, TypeError) as exc:
            err_msg = await _format_and_emit_driver_error(
                self.state, context.context.event, exc
            )
            self.state.audit.record(
                phase="error",
                umo=umo,
                actor=actor,
                tool=self.name,
                app=target_label or "Desktop",
                args_summary=args,
                duration_ms=int((time.monotonic() - started) * 1000),
                ok=False,
                error=err_msg,
            )
            return err_msg


@dataclass
class CuWindowActionTool(FunctionTool):
    state: DesktopToolState = field(kw_only=True, repr=False)
    name: str = "cu_window_action"
    description: str = "Launch an app, wait briefly, or open the dedicated Chrome login window only on explicit user request."
    execution_timeout: int | None = 180
    parameters: dict = field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["launch_app", "wait", "browser_login"],
                    "default": "wait",
                },
                "url": {
                    "type": "string",
                    "description": "For browser_login only. HTTP(S) page where the user will sign in manually.",
                },
                "app_name": {
                    "type": "string",
                    "description": "App display name (e.g. Calculator).",
                },
                "bundle_id": {
                    "type": "string",
                    "description": "Optional macOS bundle ID.",
                },
                "wait_ms": {
                    "type": "integer",
                    "default": 1000,
                    "minimum": 100,
                    "maximum": 15000,
                },
            },
            "required": ["action"],
        }
    )

    async def call(
        self,
        context: ContextWrapper[AstrAgentContext],
        action: str = "wait",
        app_name: str | None = None,
        bundle_id: str | None = None,
        wait_ms: int = 1000,
        url: str = "",
    ) -> ToolExecResult:
        if action not in {"wait", "launch_app", "browser_login"}:
            return "error: Unknown window action."
        if action == "launch_app" and not app_name and not bundle_id:
            return "error: `launch_app` requires `app_name` or `bundle_id`."
        args = {
            "action": action,
            "app_name": app_name,
            "bundle_id": bundle_id,
            "wait_ms": wait_ms if action == "wait" else None,
        }
        if action == "browser_login":
            page = urlsplit(url)
            if (
                page.scheme not in {"http", "https"}
                or not page.hostname
                or page.username is not None
            ):
                return "error: Provide an HTTP or HTTPS login URL without credentials."
            app_name, bundle_id = "Google Chrome", None
            args = {"action": action, "web_host": page.netloc}
        target_label, err = await _preflight_and_authorize(
            self.state,
            context,
            tool_name=self.name,
            args_summary=args,
            app_name=app_name,
            bundle_id=bundle_id,
            scope=action,
            skip_app_gate=(action == "wait"),
        )
        if err:
            return err

        umo = context.context.event.unified_msg_origin
        actor = str(context.context.event.get_sender_id() or "unknown")
        started = time.monotonic()
        try:
            if action == "wait":
                bounded = max(100, min(15000, int(wait_ms)))
                browser = self.state.browsers.get(actor)
                if browser:
                    await browser.advance_time(umo, bounded)
                await asyncio.sleep(bounded / 1000.0)
                return _to_json({"ok": True, "waited_ms": bounded})

            if action == "browser_login":
                await self.state.browser_for(context.context.event).login(url)
                result: Any = {
                    "status": "awaiting_manual_login",
                    "instructions": "Ask the user to sign in, quit only the dedicated Chrome instance, and tell you when done. Do not inspect or type credentials.",
                }
            else:
                resp = await self.state.driver.launch_app(
                    session=_driver_session(umo), name=app_name, bundle_id=bundle_id
                )
                result = resp.get("structured") or resp.get("text")
            self.state.audit.record(
                phase="submit",
                umo=umo,
                actor=actor,
                tool=self.name,
                app=target_label or app_name or bundle_id or "App",
                args_summary=args,
                duration_ms=int((time.monotonic() - started) * 1000),
                ok=True,
            )
            return _to_json({"ok": True, "result": result})
        except (DriverError, OSError, RuntimeError, ValueError, TypeError) as exc:
            err_msg = await _format_and_emit_driver_error(
                self.state, context.context.event, exc
            )
            self.state.audit.record(
                phase="error",
                umo=umo,
                actor=actor,
                tool=self.name,
                app=target_label or "App",
                args_summary=args,
                duration_ms=int((time.monotonic() - started) * 1000),
                ok=False,
                error=err_msg,
            )
            return err_msg
