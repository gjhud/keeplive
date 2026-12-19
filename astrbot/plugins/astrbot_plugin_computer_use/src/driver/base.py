"""Abstract desktop driver contract."""

from __future__ import annotations

from typing import Any, Protocol


class DriverError(RuntimeError):
    """Raised when the underlying desktop driver cannot complete an operation."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class DesktopDriver(Protocol):
    """Protocol implemented by desktop automation backends (e.g. CuaDriver)."""

    stopped: bool

    async def stop(self) -> None:
        """Suspend desktop operations and close the transport."""
        ...

    async def list_apps(self, *, session: str) -> list[dict[str, Any]]:
        """List installed applications and their bundle identifiers."""
        ...

    async def start(self) -> None:
        """Ensure the driver transport is connected and initialized."""
        ...

    async def close(self) -> None:
        """Close the driver transport and clean up resources."""
        ...

    async def health_check(self) -> dict[str, Any]:
        """Return driver availability and OS permission status."""
        ...

    async def list_windows(
        self,
        *,
        session: str,
        app: str | None = None,
        pid: int | None = None,
        on_screen_only: bool = True,
    ) -> dict[str, Any]:
        """List desktop windows."""
        ...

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
        """Capture window or desktop state (accessibility tree + optional screenshot)."""
        ...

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
        """Perform a mouse or AX click."""
        ...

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
        """Insert or type text into a target element or window."""
        ...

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
        """Press a single key or hotkey combination."""
        ...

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
        """Scroll a window or desktop target."""
        ...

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
        """Perform a drag gesture."""
        ...

    async def launch_app(
        self,
        *,
        session: str,
        name: str | None = None,
        bundle_id: str | None = None,
    ) -> dict[str, Any]:
        """Launch an application in the background."""
        ...
