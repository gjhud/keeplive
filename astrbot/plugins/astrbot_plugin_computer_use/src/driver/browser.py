"""Chrome pages owned by Computer Use, isolated from visible browser tabs."""

from __future__ import annotations

import asyncio
import json
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import WebSocketException

from .base import DriverError

_CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
_USER_PORT = (
    Path.home() / "Library/Application Support/Google/Chrome/DevToolsActivePort"
)
_WIDTH, _HEIGHT = 1440, 900
_FIRST_PAINT = {"x": 0, "y": 0, "width": 1, "height": 1, "scale": 1}


class _Page:
    """One protocol connection bound exclusively to its own hidden target."""

    def __init__(self, socket: ClientConnection):
        self.socket = socket
        self.id = uuid.uuid4().hex[:12]
        self.popup_url: str | None = None
        self._session: str | None = None
        self._seq = 0

    async def call(self, method, *, wait_for=None, **params):
        """Run one command and wait for its response and optional completion event."""
        self._seq += 1
        msg = {"id": self._seq, "method": method, "params": params}
        if self._session:
            msg["sessionId"] = self._session
        await self.socket.send(json.dumps(msg))
        result = None
        while result is None or wait_for:
            reply = json.loads(await self.socket.recv())
            if reply.get("id") == self._seq:
                if "error" in reply:
                    raise DriverError("browser_error", f"Chrome refused {method}.")
                result = reply["result"]
                if result.get("errorText"):
                    raise DriverError("navigation_failed", result["errorText"])
            elif wait_for and reply.get("method") == wait_for:
                wait_for = None
            elif reply.get("method") == "Page.windowOpen":
                popup = reply["params"]
                if popup["userGesture"] and popup["url"].startswith(
                    ("http://", "https://")
                ):
                    self.popup_url = popup["url"]
        return result

    async def navigate(self, url: str, *, managed: bool) -> None:
        """Open a hidden target that Chrome removes when this connection closes."""
        target = await self.call(
            "Target.createTarget", url="about:blank", hidden=True, background=True
        )
        attached = await self.call(
            "Target.attachToTarget", targetId=target["targetId"], flatten=True
        )
        self._session = attached["sessionId"]
        await self.call(
            "Emulation.setDeviceMetricsOverride",
            width=_WIDTH,
            height=_HEIGHT,
            deviceScaleFactor=1,
            mobile=False,
        )
        await self.call("Page.enable")
        if managed:
            # Submit in place so Chrome preserves the form method and body.
            await self.call(
                "Page.addScriptToEvaluateOnNewDocument",
                source="""(() => {
                    function submitHere(form, button) {
                        const target = button?.getAttribute("formtarget") ?? form.target;
                        if (target.toLowerCase() === "_blank")
                            (button ?? form).setAttribute(button ? "formtarget" : "target", "_self");
                    }
                    addEventListener("submit", e => submitHere(e.target, e.submitter), true);
                    // Direct submit() skips the submit event.
                    const submit = HTMLFormElement.prototype.submit;
                    HTMLFormElement.prototype.submit = function () {
                        submitHere(this);
                        return submit.call(this);
                    };
                })();""",
            )
        await self.call("Page.navigate", url=url, wait_for="Page.domContentEventFired")

    async def advance(self, budget: int, policy: str = "advance") -> None:
        """Run page timers for the requested virtual milliseconds."""
        await self.call(
            "Emulation.setVirtualTimePolicy",
            policy=policy,
            budget=budget,
            wait_for="Emulation.virtualTimeBudgetExpired",
        )

    async def screenshot(self, *, initial: bool = False) -> str:
        """Let delayed page scripts run, then return Chrome's base64 PNG."""
        policy = "pauseIfNetworkFetchesPending"
        # Prime lazy loading only on open. Clipped captures can hang after scrolling.
        budgets = (1000, 4000) if initial else (5000,)
        for frame, budget in enumerate(budgets):
            if frame:
                await self.call("Page.captureScreenshot", clip=_FIRST_PAINT)
            try:
                async with asyncio.timeout(5):
                    await self.advance(budget, policy)
            except TimeoutError:
                # Resume the pending budget, then advance the remaining frames freely.
                policy = "advance"
                await self.call(
                    "Emulation.setVirtualTimePolicy",
                    policy=policy,
                    wait_for="Emulation.virtualTimeBudgetExpired",
                )
        return (await self.call("Page.captureScreenshot", format="png"))["data"]


class WebBrowser:
    """One administrator's managed profile, with separate pages for each chat."""

    def __init__(self, profile: Path):
        self.profile = profile
        self._process: asyncio.subprocess.Process | None = None
        self._login: asyncio.subprocess.Process | None = None
        self._pages: dict[str, _Page] = {}
        self._lock = asyncio.Lock()
        self._idle: asyncio.Task | None = None
        self._active: asyncio.Task | None = None
        self._stopped = False

    @asynccontextmanager
    async def _operation(self):
        async with self._lock:
            if self._stopped:
                raise DriverError("stopped", "Desktop control is paused.")
            if self._idle:
                self._idle.cancel()
            self._active = asyncio.current_task()
            try:
                async with asyncio.timeout(45):
                    yield
            except asyncio.CancelledError:
                if self._stopped:
                    raise DriverError("stopped", "Desktop control is paused.") from None
                raise
            except TimeoutError:
                raise DriverError(
                    "browser_timeout", "Chrome did not finish in time."
                ) from None
            except (OSError, WebSocketException):
                raise DriverError(
                    "browser_unavailable", "Could not connect to Chrome."
                ) from None
            finally:
                self._active = None
                if self._process and not self._stopped:
                    self._idle = asyncio.create_task(self._expire())

    async def _expire(self):
        await asyncio.sleep(300)
        async with self._lock:
            await self._shutdown()

    async def _shutdown(self) -> None:
        for page in self._pages.values():
            await page.socket.close()
        self._pages.clear()
        if self._process and self._process.returncode is None:
            self._process.terminate()
            await self._process.wait()
        self._process = None

    async def stop(self) -> None:
        """Cancel pending web work and shut down only the plugin's headless Chrome."""
        self._stopped = True
        if self._active:
            self._active.cancel()
        async with self._lock:
            if self._idle:
                self._idle.cancel()
            await self._shutdown()

    async def _launch(self, *args: str) -> asyncio.subprocess.Process:
        if not _CHROME.is_file():
            raise DriverError(
                "browser_missing", "Install Google Chrome in /Applications."
            )
        if self._login and self._login.returncode is None:
            raise DriverError(
                "login_open",
                "Finish signing in and quit the dedicated Chrome window first.",
            )
        self.profile.mkdir(mode=0o700, parents=True, exist_ok=True)
        return await asyncio.create_subprocess_exec(
            _CHROME,
            f"--user-data-dir={self.profile}",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-sync",
            *args,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )

    async def login(self, url: str) -> None:
        """Open the separate managed profile for an approved manual sign-in.

        Args:
            url: HTTP(S) page where the administrator will sign in.

        Raises:
            DriverError: Chrome cannot start or a login window is already open.
        """
        async with self._operation():
            await self._shutdown()
            self._login = await self._launch("--new-window", url)

    async def capture(
        self, *, session: str, url: str, profile: str
    ) -> tuple[str, str | None]:
        """Open an HTTP(S) page in a hidden target and take its first screenshot.

        Args:
            session: Chat identity.
            url: URL for a new hidden target.
            profile: Managed profile or the explicitly authorized user browser.

        Returns:
            Encoded PNG and the handle of a managed page, if any.

        Raises:
            DriverError: Chrome cannot open the requested page or access is unavailable.
        """
        async with self._operation():
            if profile == "user":
                endpoint = _USER_PORT
                if not endpoint.is_file():
                    raise DriverError(
                        "attachment_unavailable",
                        "Chrome has no authorized session. Enable remote debugging in "
                        "chrome://inspect/#remote-debugging or sign in to the managed browser.",
                    )
            else:
                endpoint = self.profile / "DevToolsActivePort"
                if self._process is None or self._process.returncode is not None:
                    endpoint.unlink(missing_ok=True)
                    self._process = await self._launch(
                        "--headless",
                        "--mute-audio",
                        "--remote-debugging-port=0",
                        "about:blank",
                    )
                    while not endpoint.is_file():
                        if self._process.returncode is not None:
                            raise DriverError(
                                "browser_busy",
                                "Close the dedicated login window before using this profile.",
                            )
                        await asyncio.sleep(0.05)

            port, path = endpoint.read_text().splitlines()
            socket = await connect(
                f"ws://127.0.0.1:{int(port)}{path}",
                proxy=None,
                open_timeout=30,
                close_timeout=2,
                max_size=16 * 1024 * 1024,
            )
            page = _Page(socket)
            try:
                await page.navigate(url, managed=profile == "managed")
                data = await page.screenshot(initial=True)
                if profile == "user":
                    return data, None
                previous = self._pages.get(session)
                if previous:
                    await previous.socket.close()
                self._pages[session] = page
                return data, page.id
            finally:
                if self._pages.get(session) is not page:
                    await socket.close()

    def _page(self, session: str, page_id: str) -> _Page:
        page = self._pages.get(session)
        if not page or page.id != page_id:
            raise DriverError(
                "page_expired",
                "This page is no longer active in this chat. Open its URL again.",
            )
        return page

    async def advance_time(self, session: str, wait_ms: int) -> None:
        """Advance the page clock paused by the last screenshot.

        Args:
            session: Chat whose managed page should run timers.
            wait_ms: Requested wait in milliseconds.
        """
        page = self._pages.get(session)
        if page:
            async with self._operation():
                await page.advance(wait_ms)

    async def observe(self, session: str, page_id: str) -> str:
        """Capture the current state without navigating away from the active page.

        Args:
            session: Owning chat.
            page_id: Handle from the previous observation.

        Returns:
            The current page image as a base64 PNG.

        Raises:
            DriverError: This page has expired or Chrome cannot capture it.
        """
        async with self._operation():
            page = self._page(session, page_id)
            image = await page.screenshot()
            # A click can open a window after a fetch finishes during observation.
            if page.popup_url:
                url, page.popup_url = page.popup_url, None
                await page.call("Page.navigate", url=url)
                image = await page.screenshot()
            return image

    async def interact(
        self,
        session: str,
        page_id: str,
        *,
        x: float | None,
        y: float | None,
        text: str | None = None,
        key: str | None = None,
        direction: str | None = None,
        amount: int = 3,
        by: str = "line",
    ) -> None:
        """Send input to a managed page without using system input or the clipboard.

        Args:
            session: Owning chat.
            page_id: Handle from the latest managed observation.
            x: Pointer position in viewport pixels, or None to keep keyboard focus.
            y: Vertical pointer position.
            text: Text to insert after any focus click.
            key: Optional Enter key after insertion.
            direction: Scroll direction instead of a click or typing.
            amount: Number of lines or pages to scroll.
            by: Scroll unit.

        Raises:
            DriverError: The page has expired or Chrome rejected the input.
        """
        async with self._operation():
            page = self._page(session, page_id)
            if direction:
                horizontal = direction in {"left", "right"}
                step = (_WIDTH if horizontal else _HEIGHT) if by == "page" else 40
                distance = step * amount * (-1 if direction in {"right", "down"} else 1)
                await page.call(
                    "Input.synthesizeScrollGesture",
                    gestureSourceType="mouse",
                    speed=8000,
                    x=x if x is not None else _WIDTH / 2,
                    y=y if y is not None else _HEIGHT / 2,
                    xDistance=distance if horizontal else 0,
                    yDistance=0 if horizontal else distance,
                )
                return

            if x is not None:
                for kind in ("mousePressed", "mouseReleased"):
                    await page.call(
                        "Input.dispatchMouseEvent",
                        type=kind,
                        x=x,
                        y=y,
                        button="left",
                        clickCount=1,
                    )
            if text is not None:
                await page.call("Input.insertText", text=text)
            if key:
                for kind in ("keyDown", "keyUp"):
                    await page.call(
                        "Input.dispatchKeyEvent",
                        type=kind,
                        key="Enter",
                        code="Enter",
                        windowsVirtualKeyCode=13,
                        text="\r" if kind == "keyDown" else "",
                    )
            # Let queued form submissions run even if a resource is still pending.
            await page.advance(100)
            # Hidden targets cannot open tabs. Follow the requested link in place.
            if page.popup_url:
                url, page.popup_url = page.popup_url, None
                await page.call("Page.navigate", url=url)
