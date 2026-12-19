"""AstrBot entry point for the local desktop Computer Use plugin."""

from __future__ import annotations

from copy import copy
from pathlib import Path
from typing import Any

from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.interactive_ui import ViewResult
from astrbot.api.provider import ProviderRequest
from astrbot.api.star import Context, Star, register
from astrbot.core.utils.astrbot_path import get_astrbot_plugin_data_path

from .src.approval import ApprovalManager
from .src.audit import AuditLogger
from .src.driver.cua_driver import CuaDriver
from .src.model_profile import PROFILE_KEY, resolve_profile
from .src.policy import PolicyEngine
from .src.tools import (
    COMPUTER_USE_TOOL_NAMES,
    CuClickTool,
    CuControlTool,
    CuListWindowsTool,
    CuObserveTool,
    CuScrollDragTool,
    CuTypeTool,
    CuWindowActionTool,
    DesktopToolState,
)
from .src.web_api import register_routes

__all__ = ["ComputerUsePlugin"]


@register(
    "astrbot_plugin_computer_use",
    "wcqqq1214",
    "通过 cua-driver 在 WebChat 中用自然语言安全操控本机桌面。",
    "0.1.0",
)
class ComputerUsePlugin(Star):
    """Bridge local desktop Computer Use via cua-driver with approval & full-access modes."""

    def __init__(
        self,
        context: Context,
        config: AstrBotConfig | None = None,
    ) -> None:
        super().__init__(context)
        self.config = config if config is not None else AstrBotConfig()
        self.policy = PolicyEngine(dict(self.config))
        self.approval = ApprovalManager()
        data_dir = Path(get_astrbot_plugin_data_path()) / "astrbot_plugin_computer_use"
        self.audit = AuditLogger(data_dir / "audit.jsonl")
        self.driver = CuaDriver(
            command_getter=lambda: (
                str(self.config.get("cua_driver_command") or "").strip() or None
            )
        )
        self.tool_state = DesktopToolState(
            policy=self.policy,
            approval=self.approval,
            audit=self.audit,
            driver=self.driver,
            browser_root=data_dir / "browsers",
            module_name=self.__class__.__module__,
            config_getter=lambda: dict(self.config),
            context_getter=lambda: self.context,
            mode_setter=self.set_permission_mode,
        )
        self._tools = [
            CuControlTool(state=self.tool_state),
            CuListWindowsTool(state=self.tool_state),
            CuObserveTool(state=self.tool_state),
            CuClickTool(state=self.tool_state),
            CuTypeTool(state=self.tool_state),
            CuScrollDragTool(state=self.tool_state),
            CuWindowActionTool(state=self.tool_state),
        ]
        self.context.add_llm_tools(*self._tools)
        register_routes(self.context, self.tool_state)

    def _sync_policy(self) -> None:
        self.policy.update_config(dict(self.config))

    def set_permission_mode(self, mode: str) -> str:
        """Persist and apply ``approval`` or ``full_access`` mode."""
        self._sync_policy()
        resolved = self.policy.set_permission_mode(mode)
        self.config["permission_mode"] = resolved
        try:
            self.config.save_config()
        except OSError as exc:
            self.config["permission_mode"] = self.policy.set_permission_mode("approval")
            raise OSError(
                "Could not save the permission mode. Approval is active until reload. "
                "Check the configuration file before restarting."
            ) from exc
        return resolved

    @filter.on_llm_request()
    async def filter_tools_and_inject_prompt(
        self, event: AstrMessageEvent, request: ProviderRequest
    ) -> None:
        """Expose Computer Use tools directly to WebChat admins and guide setup on WebChat."""
        self._sync_policy()
        platform_name = event.get_platform_name()
        is_admin = getattr(event, "role", "member") == "admin"
        gate = self.policy.check_gate(platform_name=platform_name, is_admin=is_admin)

        if platform_name != "webchat":
            if request.func_tool:
                request.func_tool = copy(request.func_tool)
                for tool_name in COMPUTER_USE_TOOL_NAMES:
                    request.func_tool.remove_tool(tool_name)
            return

        if not gate.allowed:
            if request.func_tool:
                request.func_tool = copy(request.func_tool)
                for tool_name in COMPUTER_USE_TOOL_NAMES - {"cu_control"}:
                    request.func_tool.remove_tool(tool_name)
            reasons: list[str] = []
            if not is_admin:
                sender = str(event.get_sender_id() or "astrbot")
                reasons.append(
                    f"WebChat user `{sender}` is not in `admins_id` (current role is `member`)"
                )
            if not self.policy.enabled:
                reasons.append("plugin config `enabled` is `false`")
            reason_summary = "; ".join(reasons) or str(gate.reason_key or "not_ready")
            request.system_prompt = (
                (request.system_prompt or "")
                + "\n<local_computer_use_unavailable>\n"
                + f"Local desktop Computer Use is not ready yet: {reason_summary}.\n"
                + "ONLY when the user asks to view, open, click, or control their local desktop/apps "
                "(Computer Use), call `cu_control(action='status')` so the WebChat setup card is displayed, "
                "then explain the exact missing steps in your reply. Do NOT fall back to `astrbot_execute_shell` "
                "or `astrbot_execute_python` to work around desktop GUI control. "
                "If the user is not asking for desktop control, ignore this notice and answer normally.\n"
                + "</local_computer_use_unavailable>\n"
            )
            return

        model = request.model or event.get_extra("selected_model")
        if not model:
            selected = event.get_extra("selected_provider")
            provider = (
                self.context.get_provider_by_id(selected)
                if selected
                else await self.context.get_using_provider_async(
                    umo=event.unified_msg_origin
                )
            )
            model = provider.get_model() if provider else None
        profile = resolve_profile(model)
        event.set_extra(PROFILE_KEY, profile)
        trusted = self.policy.trusted_apps(event.unified_msg_origin)
        blocked = sorted(self.policy.blocked_apps())
        request.system_prompt = (
            (request.system_prompt or "")
            + "\n<local_computer_use>\n"
            + profile.system_instructions
            + "\nUse `cu_control` when the user asks in natural language to check desktop control "
            "permissions/status, switch `permission_mode` (`approval` vs `full_access`), "
            "revoke trust for an app, or stop desktop control.\n"
            + f"Permission mode: `{self.policy.permission_mode}`.\n"
            + f"Session trusted apps: {', '.join(trusted) if trusted else '(none)'}.\n"
            + f"Blocked apps: {', '.join(blocked) if blocked else '(none)'}.\n"
            + "</local_computer_use>\n"
        )

    @filter.ui_action()
    async def handle_approval_action(self, event: AstrMessageEvent) -> Any:
        """Handle clicks from the WebChat ``approval_card`` InteractiveView."""
        interaction = event.get_ui_interaction()
        if interaction is None:
            return
        if (
            event.get_platform_name() != "webchat"
            or getattr(event, "role", "member") != "admin"
        ):
            event.set_extra(
                "ui_action_error",
                {
                    "code": "FORBIDDEN",
                    "message": "Only WebChat administrators can approve.",
                },
            )
            return

        view_data = interaction.view.data
        approval_id = str(view_data.get("approval_id") or "")
        ok, updated_data = self.approval.resolve(
            approval_id=approval_id,
            action_id=interaction.action_id,
            umo=event.unified_msg_origin,
            actor=str(event.get_sender_id() or "admin"),
            existing_data=view_data,
        )
        if not ok and updated_data.get("status") != "expired":
            event.set_extra(
                "ui_action_error",
                {
                    "code": "APPROVAL_EXPIRED",
                    "message": "Approval request is no longer active.",
                },
            )
            return
        yield ViewResult(data=updated_data)

    async def terminate(self) -> None:
        """Clean up approvals, driver subprocess, and registered tools on unload."""
        await self.tool_state.stop()
        for tool_name in COMPUTER_USE_TOOL_NAMES:
            try:
                self.context.unregister_llm_tool(tool_name)
            except (KeyError, AttributeError, RuntimeError) as exc:
                logger.debug("Skipping tool unregister for %s: %s", tool_name, exc)
