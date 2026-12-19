"""Unit tests for CuaDriver MCP schema mapping and session lifecycle."""

from __future__ import annotations

import asyncio
import contextlib
import types
import unittest

from src.driver.base import DriverError
from src.driver.cua_driver import CuaDriver


class _FakeSession:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []
        self.fail_next = False

    async def call_tool(self, name: str, arguments: dict):
        self.calls.append((name, arguments))
        if self.fail_next:
            self.fail_next = False
            raise BrokenPipeError("broken pipe")
        if name == "check_permissions":
            return types.SimpleNamespace(
                isError=False,
                content=[types.SimpleNamespace(type="text", text="ok")],
                structuredContent={"accessibility": True, "screen_recording": True},
            )
        if name == "health_report":
            return types.SimpleNamespace(
                isError=False,
                content=[types.SimpleNamespace(type="text", text="ok")],
                structuredContent={
                    "driver_version": "0.73.7",
                    "overall": "ok",
                    "checks": [],
                },
            )
        if name == "get_window_state":
            return types.SimpleNamespace(
                isError=False,
                content=[
                    types.SimpleNamespace(
                        type="image", data="aGVsbG8=", mimeType="image/png"
                    ),
                    types.SimpleNamespace(type="text", text="[0] Button"),
                ],
                structuredContent={"snapshot_id": "s00000001", "app_name": "Notes"},
            )
        return types.SimpleNamespace(
            isError=False,
            content=[types.SimpleNamespace(type="text", text="{}")],
            structuredContent={"ok": True},
        )


class CuaDriverTest(unittest.IsolatedAsyncioTestCase):
    async def test_cua_driver_tool_mapping_and_reconnect(self) -> None:
        sessions: list[_FakeSession] = []

        @contextlib.asynccontextmanager
        async def factory(_cmd: str):
            sess = _FakeSession()
            sessions.append(sess)
            yield sess

        driver = CuaDriver(
            command_getter=lambda: "/bin/sh",
            session_factory=factory,
        )
        try:
            health = await driver.health_check()
            self.assertTrue(health["accessibility"])
            self.assertEqual(health["driver_version"], "0.73.7")

            obs = await driver.observe(
                session="test_sess", pid=42, window_id=99, max_image_dimension=1024
            )
            self.assertEqual(obs["structured"]["snapshot_id"], "s00000001")
            self.assertEqual(obs["images"][0]["mime_type"], "image/png")

            await driver.click(
                session="test_sess", element_token="s00000001:1", clicks=2
            )
            await driver.click(
                session="test_sess", pid=42, window_id=99, x=10, y=20, clicks=2
            )
            name, args = sessions[0].calls[-1]
            self.assertEqual(name, "click")
            self.assertEqual(args["count"], 2)
            self.assertEqual(
                args["target"], {"kind": "window", "pid": 42, "window_id": 99}
            )
            self.assertTrue({"scope", "pid", "window_id"}.isdisjoint(args))
            await driver.click(
                session="test_sess", pid=42, window_id=99, x=10, y=20, button="right"
            )
            await driver.press_key(
                session="test_sess", keys=["cmd", "c"], pid=42, window_id=99
            )
            await driver.launch_app(session="test_sess", name="Calculator")

            # Simulate broken pipe recovery on next call
            sessions[0].fail_next = True
            await driver.list_windows(session="test_sess")
            self.assertEqual(len(sessions), 2)

            recorded = [name for s in sessions for name, _ in s.calls]
            self.assertIn("get_window_state", recorded)
            self.assertIn("double_click", recorded)
            self.assertIn("right_click", recorded)
            self.assertIn("hotkey", recorded)
            self.assertIn("launch_app", recorded)
            self.assertEqual(recorded.count("list_windows"), 2)

            sessions[-1].fail_next = True
            with self.assertRaises(DriverError):
                await driver.type_text(session="test_sess", text="hello")
            self.assertEqual(
                sum(name == "type_text" for s in sessions for name, _ in s.calls), 1
            )
        finally:
            await driver.close()

    async def test_stop_interrupts_active_and_queued_calls(self) -> None:
        started = asyncio.Event()
        calls = []

        class Session:
            async def call_tool(self, name, arguments):
                calls.append(name)
                started.set()
                await asyncio.Event().wait()

        @contextlib.asynccontextmanager
        async def factory(_):
            yield Session()

        driver = CuaDriver(command_getter=lambda: "/bin/sh", session_factory=factory)
        active = asyncio.create_task(driver.list_windows(session="test_sess"))
        await started.wait()
        queued = asyncio.create_task(driver.click(session="test_sess", x=1, y=2))
        await asyncio.sleep(0)
        await driver.stop()
        results = await asyncio.gather(active, queued, return_exceptions=True)
        self.assertTrue(all(isinstance(r, DriverError) for r in results))
        self.assertEqual(calls, ["list_windows"])
        self.assertEqual((await driver.health_check())["overall"], "stopped")
        with self.assertRaises(DriverError):
            await driver.start()

    async def test_missing_binary_raises_driver_error(self) -> None:
        driver = CuaDriver(command_getter=lambda: "/definitely/missing/cua-driver-xyz")
        with self.assertRaises(DriverError) as ctx:
            await driver.start()
        self.assertEqual(ctx.exception.code, "driver_missing")
