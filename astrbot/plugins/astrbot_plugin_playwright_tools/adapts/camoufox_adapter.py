import os
from typing import TYPE_CHECKING
from .base import BrowserAdapterBase

if TYPE_CHECKING:
    from playwright.async_api import Browser, BrowserContext
else:
    try:
        from playwright.async_api import Browser, BrowserContext
    except ImportError:
        Browser = None
        BrowserContext = None

# 动态导入 Camoufox 驱动
try:
    from camoufox.async_api import AsyncCamoufox
except ImportError:
    AsyncCamoufox = None

from astrbot.api import logger

class CamoufoxAdapter(BrowserAdapterBase):
    """基于 Camoufox 的异步浏览器适配器。"""

    def __init__(
        self,
        headless: bool = True,
        geoip: bool = False,
        user_agent: str = "",
        window_width: int = 1280,
        window_height: int = 720,
        executable_path: str = "",
    ):
        super().__init__(
            headless=headless,
            user_agent=user_agent,
            window_width=window_width,
            window_height=window_height,
            executable_path=executable_path,
        )
        self.geoip = geoip
        self._camoufox_cm = None
        self._browser = None

    @property
    def browser(self) -> "Browser | None":
        """获取当前活跃的 Playwright Browser 实例。"""
        return self._browser

    async def start(self) -> None:
        """启动 Camoufox 浏览器实例并获取 Playwright Browser。"""
        if self._browser is not None:
            return

        if AsyncCamoufox is None:
            raise RuntimeError(
                "未检测到 camoufox 依赖包。请先运行 pip install camoufox[geoip] 进行安装。"
            )

        self._camoufox_cm = AsyncCamoufox(headless=self.headless, geoip=self.geoip)
        self._browser = await self._camoufox_cm.__aenter__()

        if hasattr(self._browser, "on"):
            def _on_disconnected():
                logger.warning("[CamoufoxAdapter] 检测到底层浏览器进程已断开/崩溃")
                self._browser = None
                self._trigger_disconnect_callbacks()
            try:
                self._browser.on("disconnected", _on_disconnected)
            except Exception as e:
                logger.debug(f"[CamoufoxAdapter] 注册 disconnected 事件监听异常: {e}")

    async def stop(self) -> None:
        """关闭浏览器并释放资源。"""
        if self._camoufox_cm is not None:
            try:
                await self._camoufox_cm.__aexit__(None, None, None)
            finally:
                self._camoufox_cm = None
                self._browser = None

    async def export_cookies(self, file_path: str = "") -> str:
        """导出默认上下文的 Cookie 为 JSON 文件，返回文件路径或错误说明。

        用途：把浏览器里的登录态（如 B 站 SESSDATA）交给其他插件的
        HTTP 客户端复用，避免每次都走浏览器抓页面。
        """
        if self._browser is None:
            return ""
        try:
            cookies = []
            seen = set()
            # 遍历本适配器上所有已存在上下文（含外部插件专用上下文），
            # 登录态在 pw_page 实际使用的浏览器上下文里，
            # 新建的空上下文拿不到任何 Cookie
            for ctx in list(getattr(self._browser, "contexts", []) or []):
                try:
                    for c in await ctx.cookies():
                        key = (c.get("name"), c.get("domain"), c.get("path"))
                        if key in seen:
                            continue
                        seen.add(key)
                        cookies.append(c)
                except Exception as exc:
                    logger.debug("[CamoufoxAdapter] 读取上下文 Cookie 失败: %s", exc)
            # 兜底：PlaywrightServiceAPI 挂在插件主类上，里面持有多租户上下文池
            if not cookies:
                plugin = getattr(getattr(self, "_owner_plugin", None), "service", None)
                mgr = getattr(plugin, "context_manager", None) if plugin else None
                pool = getattr(mgr, "contexts", {}) if mgr else {}
                for managed in list(pool.values()):
                    bctx = getattr(managed, "browser_context", None)
                    if bctx is None:
                        continue
                    try:
                        for c in await bctx.cookies():
                            key = (c.get("name"), c.get("domain"), c.get("path"))
                            if key in seen:
                                continue
                            seen.add(key)
                            cookies.append(c)
                    except Exception as exc:
                        logger.debug("[CamoufoxAdapter] 读取托管上下文 Cookie 失败: %s", exc)
            import json as _json

            data = _json.dumps(cookies, ensure_ascii=False, indent=2)
            path = file_path or os.path.join(
                os.path.expanduser("~"), "Documents", "pw_cookies.json"
            )
            directory = os.path.dirname(path)
            if directory:
                os.makedirs(directory, exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(data)
            logger.info("[CamoufoxAdapter] 已导出 %s 条 Cookie 到 %s", len(cookies), path)
            return path
        except Exception as e:
            logger.warning(f"[CamoufoxAdapter] 导出 Cookie 失败: {e}")
            return ""

    async def create_context(self, storage_state_path: str | None = None) -> "BrowserContext":
        """创建独立的 BrowserContext，若 storage_state 文件有效且存在则注入。"""
        if not self.is_running:
            await self.start()

        kwargs = {}
        if self.window_width and self.window_height:
            kwargs["viewport"] = {"width": self.window_width, "height": self.window_height}
        if self.user_agent:
            kwargs["user_agent"] = self.user_agent
        if storage_state_path and os.path.exists(storage_state_path):
            kwargs["storage_state"] = storage_state_path

        context = await self._browser.new_context(**kwargs)
        return context
