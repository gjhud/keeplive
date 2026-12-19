"""Unit tests for ApprovalManager with stubbed ViewResult."""

from __future__ import annotations

import asyncio
import sys
import types
import unittest
from dataclasses import dataclass
from unittest.mock import patch

from src.approval import ApprovalManager


@dataclass
class _StubViewResult:
    name: str | None = None
    data: dict | None = None
    text: str = ""
    title: str = ""


def _stub_astrbot_modules() -> dict[str, types.ModuleType]:
    astrbot_mod = types.ModuleType("astrbot")
    api_mod = types.ModuleType("astrbot.api")
    iui_mod = types.ModuleType("astrbot.api.interactive_ui")
    iui_mod.ViewResult = _StubViewResult  # type: ignore[attr-defined]
    api_mod.interactive_ui = iui_mod  # type: ignore[attr-defined]
    astrbot_mod.api = api_mod  # type: ignore[attr-defined]
    return {
        "astrbot": astrbot_mod,
        "astrbot.api": api_mod,
        "astrbot.api.interactive_ui": iui_mod,
    }


class ApprovalManagerTest(unittest.IsolatedAsyncioTestCase):
    async def test_approve_once_and_approve_app(self) -> None:
        emitted: list[_StubViewResult] = []

        async def fake_emit(event, module_name, view_result):
            _ = (event, module_name)
            emitted.append(view_result)

        mgr = ApprovalManager(emit_view_fn=fake_emit)
        with patch.dict(sys.modules, _stub_astrbot_modules()):
            task = asyncio.create_task(
                mgr.request_approval(
                    event=object(),
                    module_name="mod",
                    umo="u1",
                    app_name="Notes",
                    tool_name="cu_click",
                    args_summary={"x": 10},
                    timeout_seconds=5,
                )
            )
            await asyncio.sleep(0)
            self.assertEqual(len(emitted), 1)
            approval_id = emitted[0].data["approval_id"]
            ok, updated = mgr.resolve(
                approval_id=approval_id,
                action_id="approve_app",
                umo="u1",
                actor="astrbot",
            )
            self.assertTrue(ok)
            self.assertEqual(updated["status"], "approved_app")
            outcome = await task
            self.assertEqual(outcome, "approve_app")
            self.assertEqual(mgr.pending_count, 0)

    async def test_timeout_and_cancel_all(self) -> None:
        async def noop_emit(event, module_name, view_result):
            _ = (event, module_name, view_result)

        mgr = ApprovalManager(emit_view_fn=noop_emit)
        with patch.dict(sys.modules, _stub_astrbot_modules()):
            outcome = await mgr.request_approval(
                event=object(),
                module_name="mod",
                umo="u1",
                app_name="Notes",
                tool_name="cu_click",
                args_summary={},
                timeout_seconds=0.05,  # type: ignore[arg-type]
            )
            self.assertEqual(outcome, "timeout")
            self.assertEqual(mgr.pending_count, 0)

            task = asyncio.create_task(
                mgr.request_approval(
                    event=object(),
                    module_name="mod",
                    umo="u1",
                    app_name="Notes",
                    tool_name="cu_click",
                    args_summary={},
                    timeout_seconds=5,
                )
            )
            await asyncio.sleep(0)
            self.assertEqual(mgr.cancel_all(), 1)
            self.assertEqual(await task, "cancelled")

    def test_resolve_wrong_umo_or_expired(self) -> None:
        mgr = ApprovalManager()
        ok, data = mgr.resolve(
            approval_id="missing",
            action_id="deny",
            existing_data={"status": "pending"},
        )
        self.assertFalse(ok)
        self.assertEqual(data["status"], "expired")
