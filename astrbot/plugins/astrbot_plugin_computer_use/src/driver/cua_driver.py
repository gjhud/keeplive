"""cua-driver MCP stdio bridge."""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .base import DriverError

_DEFAULT_SEARCH_PATHS = (
    Path.home() / ".local" / "bin" / "cua-driver",
    Path("/opt/homebrew/bin/cua-driver"),
    Path("/usr/local/bin/cua-driver"),
    Path("/Applications/CuaDriver.app/Contents/MacOS/cua-driver"),
)


def discover_cua_driver_binary(configured_path: str | None = None) -> str | None:
    """Locate the ``cua-driver`` executable from config, PATH, or standard locations."""
    if configured_path and configured_path.strip():
        candidate = Path(configured_path.strip()).expanduser()
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
        resolved = shutil.which(configured_path.strip())
        if resolved:
            return resolved
        return None

    in_path = shutil.which("cua-driver")
    if in_path:
        return in_path

    for path in _DEFAULT_SEARCH_PATHS:
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
    return None


@dataclass
class _CallRequest:
    tool_name: str
    arguments: dict[str, Any]
    timeout: float
    future: asyncio.Future[dict[str, Any]]


def _extract_mcp_payload(result: Any) -> dict[str, Any]:
    """Normalize an MCP ``CallToolResult`` into a plugin-friendly dictionary."""
    texts: list[str] = []
    images: list[dict[str, str]] = []
    for item in getattr(result, "content", None) or []:
        item_type = getattr(item, "type", None)
        if item_type == "text" or hasattr(item, "text"):
            text_val = getattr(item, "text", None)
            if isinstance(text_val, str) and text_val:
                texts.append(text_val)
        elif item_type == "image" or (
            hasattr(item, "data") and hasattr(item, "mimeType")
        ):
            data_val = getattr(item, "data", None)
            mime_val = getattr(item, "mimeType", None) or "image/png"
            if isinstance(data_val, str) and data_val:
                images.append({"base64": data_val, "mime_type": str(mime_val)})

    structured = getattr(result, "structuredContent", None)
    if not isinstance(structured, dict):
        structured = {}
        if len(texts) == 1:
            try:
                parsed = json.loads(texts[0])
                if isinstance(parsed, dict):
                    structured = parsed
            except json.JSONDecodeError:
                pass

    is_error = bool(getattr(result, "isError", False))
    text_joined = "\n".join(texts).strip()
    return {
        "ok": not is_error,
        "text": text_joined,
        "structured": structured,
        "images": images,
    }


def _input_target(scope: str, pid: int | None, window_id: int | None) -> dict[str, Any]:
    """Use one cua-driver target form per action."""
    if scope == "desktop":
        return {"target": {"kind": "desktop", "display_id": "primary"}}
    if pid is not None and window_id is not None:
        return {"target": {"kind": "window", "pid": pid, "window_id": window_id}}
    return {"pid": pid, "window_id": window_id}


def _default_session_factory(command: str):
    """Create an async context manager yielding an initialized MCP ClientSession."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    @contextlib.asynccontextmanager
    async def _ctx():
        params = StdioServerParameters(command=command, args=["mcp"])
        async with (
            stdio_client(params) as (read, write),
            ClientSession(read, write) as session,
        ):
            await session.initialize()
            yield session

    return _ctx()


class CuaDriver:
    """Manages a persistent ``cua-driver mcp`` stdio session in a single owner task."""

    def __init__(
        self,
        *,
        command_getter: Callable[[], str | None] | None = None,
        session_factory: Callable[[str], Any] | None = None,
    ) -> None:
        self._command_getter = command_getter or (lambda: None)
        self._session_factory = session_factory or _default_session_factory
        self.stopped = False
        self._lock = asyncio.Lock()
        self._owner_task: asyncio.Task[None] | None = None
        self._queue: asyncio.Queue[_CallRequest] | None = None
        self._ready_future: asyncio.Future[None] | None = None

    def resolve_binary(self) -> str:
        binary = discover_cua_driver_binary(self._command_getter())
        if not binary:
            raise DriverError(
                "driver_missing",
                "cua-driver binary was not found on PATH or standard install locations.",
            )
        return binary

    async def start(self) -> None:
        """Start the dedicated MCP session owner task if not already running."""
        async with self._lock:
            if self.stopped:
                raise DriverError(
                    "stopped", "Resume desktop control in the control panel."
                )
            if self._owner_task is None or self._owner_task.done():
                binary = self.resolve_binary()
                self._queue = asyncio.Queue()
                self._ready_future = asyncio.get_running_loop().create_future()
                self._owner_task = asyncio.create_task(
                    self._run_session_loop(binary, self._queue, self._ready_future),
                    name="astrbot_cua_driver_mcp",
                )
            ready = self._ready_future
        await asyncio.shield(ready)

    async def _run_session_loop(
        self,
        binary: str,
        queue: asyncio.Queue[_CallRequest],
        ready_future: asyncio.Future[None],
    ) -> None:
        try:
            async with self._session_factory(binary) as session:
                if not ready_future.done():
                    ready_future.set_result(None)
                while True:
                    req = await queue.get()
                    if req.future.done():
                        continue
                    try:
                        raw_result = await asyncio.wait_for(
                            session.call_tool(req.tool_name, req.arguments),
                            timeout=req.timeout,
                        )
                        if not req.future.done():
                            req.future.set_result(_extract_mcp_payload(raw_result))
                    except asyncio.CancelledError:
                        if not req.future.done():
                            req.future.set_exception(
                                DriverError(
                                    "driver_closed", "Desktop action interrupted."
                                )
                            )
                        raise
                    except Exception as exc:  # noqa: BLE001
                        if not req.future.done():
                            req.future.set_exception(exc)
        except Exception as exc:  # noqa: BLE001
            if not ready_future.done():
                ready_future.set_exception(
                    DriverError("driver_start_failed", str(exc) or type(exc).__name__)
                )
            self._fail_queued(queue, exc)
        finally:
            self._fail_queued(
                queue, DriverError("driver_closed", "cua-driver session closed.")
            )

    @staticmethod
    def _fail_queued(queue: asyncio.Queue[_CallRequest], exc: BaseException) -> None:
        while not queue.empty():
            item = queue.get_nowait()
            if not item.future.done():
                item.future.set_exception(exc)

    async def stop(self) -> None:
        """Pause all desktop calls until the user resumes from the control panel."""
        self.stopped = True
        await self.close()

    async def close(self) -> None:
        """Interrupt the active call and discard queued work before disconnecting."""
        async with self._lock:
            task = self._owner_task
            if task is None:
                return
            self._owner_task = None
            self._queue = None
            if self._ready_future and not self._ready_future.done():
                self._ready_future.set_exception(
                    DriverError("driver_closed", "Driver startup interrupted.")
                )
            self._ready_future = None
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    async def _call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        *,
        timeout: float = 30.0,
    ) -> dict[str, Any]:
        read_only = tool_name in {
            "list_apps",
            "list_windows",
            "get_window_state",
            "get_desktop_state",
            "check_permissions",
            "health_report",
        }
        for attempt in range(2):
            await self.start()
            queue = self._queue
            if queue is None:
                raise DriverError("driver_closed", "cua-driver queue unavailable.")
            loop = asyncio.get_running_loop()
            future: asyncio.Future[dict[str, Any]] = loop.create_future()
            await queue.put(
                _CallRequest(
                    tool_name=tool_name,
                    arguments={k: v for k, v in arguments.items() if v is not None},
                    timeout=timeout,
                    future=future,
                )
            )
            try:
                payload = await future
                if not payload.get("ok"):
                    text = payload.get("text") or "cua-driver tool returned an error."
                    if "permissions_pending" in text or "Screen Recording" in text:
                        raise DriverError("permissions_missing", text)
                    raise DriverError("tool_error", text)
                return payload
            except DriverError:
                raise
            except Exception as exc:
                await self.close()
                if attempt == 0 and read_only:
                    continue
                raise DriverError(
                    "driver_call_failed",
                    f"cua-driver call `{tool_name}` failed: {exc}."
                    + ("" if read_only else " Check the desktop before retrying."),
                ) from exc
        raise DriverError(
            "driver_call_failed", f"cua-driver call `{tool_name}` failed."
        )

    async def health_check(self) -> dict[str, Any]:
        """Query cua-driver permissions and health report."""
        if self.stopped:
            return {"overall": "stopped"}
        binary = discover_cua_driver_binary(self._command_getter())
        if not binary:
            return {
                "installed": False,
                "binary": None,
                "overall": "missing",
                "accessibility": False,
                "screen_recording": False,
            }
        perms = await self._call_tool(
            "check_permissions", {"prompt": False}, timeout=15.0
        )
        report = await self._call_tool("health_report", {}, timeout=15.0)
        perm_data = perms.get("structured") or {}
        report_data = report.get("structured") or {}
        return {
            "installed": True,
            "binary": binary,
            "driver_version": report_data.get("driver_version")
            or (report_data.get("build") or {}).get("version"),
            "overall": report_data.get("overall", "unknown"),
            "accessibility": bool(perm_data.get("accessibility", False)),
            "screen_recording": bool(perm_data.get("screen_recording", False)),
            "checks": report_data.get("checks", []),
            "text": report.get("text", ""),
        }

    async def list_apps(self, *, session: str) -> list[dict[str, Any]]:
        """Return installed application names and bundle identifiers."""
        result = await self._call_tool("list_apps", {"session": session})
        return result["structured"]["apps"]

    async def list_windows(
        self,
        *,
        session: str,
        app: str | None = None,
        pid: int | None = None,
        on_screen_only: bool = True,
    ) -> dict[str, Any]:
        return await self._call_tool(
            "list_windows",
            {
                "app": app,
                "pid": pid,
                "on_screen_only": on_screen_only,
                "session": session,
            },
        )

    async def observe(
        self,
        *,
        session: str,
        pid: int | None = None,
        window_id: int | None = None,
        query: str | None = None,
        since: str | None = None,
        include_tree: bool = True,
        include_screenshot: bool = True,
        max_image_dimension: int = 1280,
        max_elements: int = 250,
    ) -> dict[str, Any]:
        if pid is not None and window_id is not None:
            return await self._call_tool(
                "get_window_state",
                {
                    "pid": pid,
                    "window_id": window_id,
                    "tree_format": "markdown",
                    "include_accessibility_tree": include_tree,
                    "include_screenshot": include_screenshot,
                    "max_image_dimension": max_image_dimension,
                    "max_elements": max_elements,
                    "query": query,
                    "since": since,
                    "session": session,
                },
                timeout=35.0,
            )
        return await self._call_tool(
            "get_desktop_state",
            {
                "max_image_dimension": max_image_dimension,
                "session": session,
            },
            timeout=35.0,
        )

    async def click(
        self,
        *,
        session: str,
        pid: int | None = None,
        window_id: int | None = None,
        element_token: str | None = None,
        x: float | None = None,
        y: float | None = None,
        button: str = "left",
        clicks: int = 1,
        modifiers: list[str] | None = None,
        delivery_mode: str = "background",
        capture_id: str | None = None,
        scope: str = "window",
    ) -> dict[str, Any]:
        if (
            element_token
            and clicks == 2
            and button == "left"
            and not modifiers
            and scope == "window"
        ):
            return await self._call_tool(
                "double_click",
                {
                    "pid": pid,
                    "window_id": window_id,
                    "element_token": element_token,
                    "delivery_mode": delivery_mode,
                    "session": session,
                },
            )
        if capture_id is None and button == "right" and scope == "window":
            return await self._call_tool(
                "right_click",
                {
                    "pid": pid,
                    "window_id": window_id,
                    "element_token": element_token,
                    "x": x,
                    "y": y,
                    "modifier": modifiers,
                    "delivery_mode": delivery_mode,
                    "session": session,
                },
            )
        return await self._call_tool(
            "click",
            {
                **_input_target(scope, pid, window_id),
                "element_token": element_token,
                "x": x,
                "y": y,
                "button": button,
                "count": clicks if clicks != 1 else None,
                "modifier": modifiers,
                "delivery_mode": delivery_mode,
                "capture_id": capture_id,
                "session": session,
            },
        )

    async def type_text(
        self,
        *,
        session: str,
        text: str,
        pid: int | None = None,
        window_id: int | None = None,
        element_token: str | None = None,
        x: float | None = None,
        y: float | None = None,
        delivery_mode: str = "background",
        scope: str = "window",
    ) -> dict[str, Any]:
        return await self._call_tool(
            "type_text",
            {
                "text": text,
                **_input_target(scope, pid, window_id),
                "element_token": element_token,
                "x": x,
                "y": y,
                "delivery_mode": delivery_mode,
                "session": session,
            },
        )

    async def press_key(
        self,
        *,
        session: str,
        key: str | None = None,
        keys: list[str] | None = None,
        modifiers: list[str] | None = None,
        pid: int | None = None,
        window_id: int | None = None,
        element_token: str | None = None,
        x: float | None = None,
        y: float | None = None,
        delivery_mode: str = "background",
        scope: str = "window",
    ) -> dict[str, Any]:
        if keys and len(keys) >= 2:
            return await self._call_tool(
                "hotkey",
                {
                    "keys": keys,
                    **_input_target(scope, pid, window_id),
                    "element_token": element_token,
                    "x": x,
                    "y": y,
                    "delivery_mode": delivery_mode,
                    "session": session,
                },
            )
        resolved_key = key or (keys[0] if keys else "")
        return await self._call_tool(
            "press_key",
            {
                "key": resolved_key,
                "modifiers": modifiers,
                **_input_target(scope, pid, window_id),
                "element_token": element_token,
                "x": x,
                "y": y,
                "delivery_mode": delivery_mode,
                "session": session,
            },
        )

    async def scroll(
        self,
        *,
        session: str,
        direction: str,
        amount: int = 3,
        by: str = "line",
        pid: int | None = None,
        window_id: int | None = None,
        element_token: str | None = None,
        x: float | None = None,
        y: float | None = None,
        delivery_mode: str = "background",
        scope: str = "window",
    ) -> dict[str, Any]:
        return await self._call_tool(
            "scroll",
            {
                "direction": direction,
                "amount": amount,
                "by": by,
                **_input_target(scope, pid, window_id),
                "element_token": element_token,
                "x": x,
                "y": y,
                "delivery_mode": delivery_mode,
                "session": session,
            },
        )

    async def drag(
        self,
        *,
        session: str,
        from_x: float,
        from_y: float,
        to_x: float,
        to_y: float,
        pid: int | None = None,
        window_id: int | None = None,
        button: str = "left",
        delivery_mode: str = "background",
        scope: str = "window",
    ) -> dict[str, Any]:
        return await self._call_tool(
            "drag",
            {
                "from_x": from_x,
                "from_y": from_y,
                "to_x": to_x,
                "to_y": to_y,
                "button": button,
                **_input_target(scope, pid, window_id),
                "delivery_mode": delivery_mode,
                "session": session,
            },
        )

    async def launch_app(
        self,
        *,
        session: str,
        name: str | None = None,
        bundle_id: str | None = None,
    ) -> dict[str, Any]:
        return await self._call_tool(
            "launch_app",
            {
                "name": name,
                "bundle_id": bundle_id,
                "session": session,
            },
        )
