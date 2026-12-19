"""WebChat InteractiveView approval coordinator for per-app Computer Use consent."""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any, Literal

ApprovalOutcome = Literal[
    "approve_once",
    "approve_app",
    "confirm_full_access",
    "deny",
    "timeout",
    "cancelled",
]

EmitViewFn = Callable[[Any, str, Any], Awaitable[None]]


@dataclass
class PendingApproval:
    """In-flight approval request waiting on a WebChat UIInteraction click."""

    approval_id: str
    umo: str
    app_name: str
    tool_name: str
    args_summary: dict[str, Any]
    event: asyncio.Event = field(default_factory=asyncio.Event)
    decision: ApprovalOutcome | None = None
    card_data: dict[str, Any] = field(default_factory=dict)


class ApprovalManager:
    """Coordinates blocking tool approval requests with asynchronous WebChat clicks."""

    def __init__(self, emit_view_fn: EmitViewFn | None = None) -> None:
        self._emit_view_fn = emit_view_fn
        self._pending: dict[str, PendingApproval] = {}

    async def _emit(self, event: Any, module_name: str, result: Any) -> None:
        if self._emit_view_fn is not None:
            await self._emit_view_fn(event, module_name, result)
            return
        from astrbot.core.message.interactive_ui import emit_view

        await emit_view(event, module_name, result)

    @property
    def pending_count(self) -> int:
        return len(self._pending)

    async def request_approval(
        self,
        *,
        event: Any,
        module_name: str,
        umo: str,
        app_name: str,
        tool_name: str,
        args_summary: dict[str, Any],
        timeout_seconds: int = 60,
        fallback_text: str = "",
        title: str = "Computer Use Approval",
        full_access: bool = False,
        once_only: bool = False,
    ) -> ApprovalOutcome:
        """Emit an approval card to WebChat and wait until clicked, timed out, or cancelled."""
        from astrbot.api.interactive_ui import ViewResult

        approval_id = uuid.uuid4().hex
        card_data = {
            "approval_id": approval_id,
            "status": "pending",
            "full_access": full_access,
            "once_only": once_only,
            "browser_profile": args_summary.get("browser_profile"),
            "browser_login": args_summary.get("action") == "browser_login",
            "app_name": app_name,
            "tool_name": tool_name,
            "args_summary": json.dumps(args_summary, ensure_ascii=False),
            "timeout_seconds": timeout_seconds,
            "expires_at_ms": int((time.time() + timeout_seconds) * 1000),
        }
        pending = PendingApproval(
            approval_id=approval_id,
            umo=umo,
            app_name=app_name,
            tool_name=tool_name,
            args_summary=dict(args_summary),
            card_data=card_data,
        )
        self._pending[approval_id] = pending

        view_result = ViewResult(
            name="approval_card",
            title=title,
            text=fallback_text or f"Approval required for {app_name}: {tool_name}",
            data=card_data,
        )

        try:
            async with asyncio.timeout(timeout_seconds):
                await self._emit(event, module_name, view_result)
                await pending.event.wait()
            return pending.decision or "deny"
        except TimeoutError:
            pending.decision = "timeout"
            return "timeout"
        except asyncio.CancelledError:
            pending.decision = "cancelled"
            raise
        finally:
            self._pending.pop(approval_id, None)

    async def emit_error_card(
        self,
        *,
        event: Any,
        module_name: str,
        title: str,
        summary: str,
        steps: list[str],
        severity: Literal["warning", "error"] = "warning",
        reason_code: str = "setup_required",
        details: str | None = None,
    ) -> None:
        """Emit a non-blocking setup or driver error card into WebChat."""
        from astrbot.api import logger
        from astrbot.api.interactive_ui import ViewResult

        numbered = "\n".join(
            f"{idx}. {step}" for idx, step in enumerate(steps, start=1)
        )
        fallback_text = "\n".join(part for part in (title, summary, numbered) if part)
        card_data: dict[str, Any] = {
            "severity": severity,
            "reason_code": reason_code,
            "title": title,
            "summary": summary,
            "steps": list(steps),
            "details": details or "",
        }
        view_result = ViewResult(
            name="error_card",
            title=title,
            text=fallback_text,
            data=card_data,
        )
        try:
            await self._emit(event, module_name, view_result)
        except (RuntimeError, ValueError, KeyError, AttributeError, OSError) as exc:
            logger.debug("Skipping error_card emission: %s", exc)

    def resolve(
        self,
        *,
        approval_id: str,
        action_id: str,
        umo: str | None = None,
        actor: str = "admin",
        existing_data: dict[str, Any] | None = None,
    ) -> tuple[bool, dict[str, Any]]:
        """Resolve a pending approval from a WebChat ``@filter.ui_action`` callback."""
        base = dict(existing_data or {})
        pending = self._pending.get(approval_id)
        if pending is None:
            if base.get("status") == "pending":
                base["status"] = "expired"
            return False, base

        if umo is not None and pending.umo != umo:
            return False, base

        statuses = {"deny": "denied"}
        if pending.card_data["full_access"]:
            statuses["confirm_full_access"] = "confirmed_full_access"
        else:
            statuses["approve_once"] = "approved_once"
            if not pending.card_data["once_only"]:
                statuses["approve_app"] = "approved_app"
        if action_id not in statuses:
            return False, base

        pending.decision = action_id  # type: ignore[assignment]
        updated = dict(pending.card_data)
        updated["status"] = statuses[action_id]
        updated["resolved_by"] = actor
        pending.card_data = updated
        pending.event.set()
        return True, updated

    def cancel_umo(self, umo: str) -> int:
        """Cancel all pending approvals for a given session."""
        cancelled = 0
        for approval_id, pending in list(self._pending.items()):
            if pending.umo == umo:
                pending.decision = "cancelled"
                pending.event.set()
                self._pending.pop(approval_id, None)
                cancelled += 1
        return cancelled

    def cancel_all(self) -> int:
        """Cancel every pending approval across all sessions."""
        cancelled = 0
        for approval_id, pending in list(self._pending.items()):
            pending.decision = "cancelled"
            pending.event.set()
            self._pending.pop(approval_id, None)
            cancelled += 1
        return cancelled
