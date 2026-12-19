"""Integration tests running against the real AstrBot codebase."""

from __future__ import annotations

import asyncio
import base64
import io
import json
import sys
import tempfile
import time
import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import yaml
from PIL import Image

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT.parent) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT.parent))

from astrbot.api import AstrBotConfig
from astrbot.api.interactive_ui import ViewSpec
from astrbot.api.star import Context
from astrbot.core.agent.run_context import ContextWrapper
from astrbot.core.agent.tool import ToolSet
from astrbot.core.astr_agent_runtime.context import AstrAgentContext
from astrbot.core.message.components import UIInteraction, ViewContext
from astrbot.core.platform.astr_message_event import AstrMessageEvent
from astrbot.core.platform.astrbot_message import AstrBotMessage, MessageMember
from astrbot.core.platform.message_type import MessageType
from astrbot.core.platform.platform_metadata import PlatformMetadata
from astrbot.core.provider.entities import ProviderRequest
from astrbot.core.provider.func_tool_manager import FunctionToolManager
from astrbot_plugin_computer_use.main import ComputerUsePlugin
from astrbot_plugin_computer_use.src.driver import browser
from astrbot_plugin_computer_use.src.tools import COMPUTER_USE_TOOL_NAMES


@asynccontextmanager
async def _browser_site(stall_started: asyncio.Event | None = None):
    """Provide an isolated sign-in, delayed content, and a new-tab search form."""
    visits = []
    release_image = asyncio.Event()

    async def serve(reader, writer):
        request = await reader.read(4096)
        if not request:
            writer.close()
            return
        path = request.split()[1]
        headers = b""
        if path == b"/login":
            headers = b"Set-Cookie: session=member; HttpOnly; Max-Age=3600\r\n"
            body = b"Signed in"
        elif path == b"/account":
            visits.append(b"session=member" in request)
            body = b"<script>setTimeout(() => document.body.style.background = 'lime', 1600)</script>"
        elif path == b"/live":
            body = b"<script>setTimeout(() => document.body.style.background = 'lime', 12000)</script>"
        elif path == b"/async":
            body = (
                b"""<button style="width:200px;height:100px" """
                b"""onclick="fetch('/check').then(() => window.open('/account'))">Open</button>"""
            )
        elif path == b"/check":
            await asyncio.sleep(0.3)
            body = b"OK"
        elif path == b"/stall":
            if stall_started:
                stall_started.set()
            await release_image.wait()
            writer.close()
            return
        elif path in (b"/post", b"/script"):
            submit = (
                b"type=button onclick='this.form.submit()'"
                if path == b"/script"
                else b"type=submit"
            )
            body = (
                b"<form action=/result method=post target=_blank>"
                b"<input name=q value=Tokyo type=hidden>"
                b"<button %s style='width:200px;height:100px'>Go</button></form>"
                % submit
            )
            if path == b"/post":
                body += b"<img src=/stall><script>setTimeout(() => document.body.style.background = 'lime', 1600)</script>"
        elif path == b"/result":
            visits.append((request.split()[0], request.split(b"\r\n\r\n")[1]))
            body = b"Done"
        elif path == b"/form":
            body = b"<form action=/search target=_blank><input name=q style='width:100%;height:100px'></form>"
        elif path == b"/search?q=Tokyo":
            body = b"<section style='height:100vh'></section><main style='height:100vh;background:lime'>"
        else:
            body = b""
        writer.write(
            b"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nConnection: close\r\n"
            + headers
            + b"\r\n<body style='margin:0;background:red'>"
            + body
        )
        writer.close()

    async with await asyncio.start_server(serve, "127.0.0.1", 0) as server:
        try:
            yield f"http://127.0.0.1:{server.sockets[0].getsockname()[1]}", visits
        finally:
            release_image.set()


class _StubDriver:
    def __init__(self) -> None:
        self.clicks: list[dict] = []
        self.page_urls: list[str] = []
        buf = io.BytesIO()
        Image.new("RGB", (800, 600), color=(30, 60, 90)).save(buf, format="PNG")
        self.image_bytes = buf.getvalue()
        self.snapshot_id = 0
        self.stopped = False

    async def start(self) -> None:
        return None

    async def stop(self) -> None:
        self.stopped = True

    async def health_check(self) -> dict:
        return {
            "installed": True,
            "overall": "ok",
            "accessibility": True,
            "screen_recording": True,
        }

    async def list_windows(self, **kwargs) -> dict:
        _ = kwargs
        return {
            "ok": True,
            "structured": {
                "windows": [
                    {
                        "app_name": "Notes",
                        "pid": 123,
                        "window_id": 456,
                        "title": "Notes",
                        "bounds": {"x": 0, "y": 0, "width": 800, "height": 600},
                        "is_on_screen": True,
                        "z_index": 1,
                    },
                    {"app_name": "Finder", "pid": 999, "window_id": 888},
                    {"app_name": "Passwords", "pid": 321, "window_id": 654},
                    {"app_name": "Google Chrome", "pid": 222, "window_id": 333},
                ]
            },
        }

    async def capture(self, *, session, url, profile):
        self.page_urls.append(url)
        buf = io.BytesIO()
        Image.new("RGB", (80, 60), color=(len(self.page_urls), 0, 0)).save(buf, "PNG")
        return buf.getvalue(), str(
            len(self.page_urls)
        ) if profile == "managed" else None

    async def observe(self, **kwargs) -> dict:
        self.snapshot_id += 1
        return {
            "ok": True,
            "text": "[1] Button 'Save'",
            "images": [
                {
                    "base64": base64.b64encode(self.image_bytes).decode("ascii"),
                    "mime_type": "image/png",
                }
            ],
            "structured": {
                "app_name": "Notes",
                "pid": 123,
                "window_id": 456,
                "snapshot_id": f"s{self.snapshot_id:08d}",
                "invalidated_snapshot_ids": [f"s{self.snapshot_id - 1:08d}"]
                if self.snapshot_id > 1
                else [],
                "capture_id": "cap_1",
                "tree_markdown": "[1] Button 'Save'",
            },
        }

    async def click(self, **kwargs) -> dict:
        self.clicks.append(kwargs)
        return {"ok": True, "structured": {"clicked": True}}

    async def type_text(self, **kwargs) -> dict:
        _ = kwargs
        return {"ok": True, "structured": {"typed": True}}

    async def press_key(self, **kwargs) -> dict:
        _ = kwargs
        return {"ok": True, "structured": {"pressed": True}}

    async def scroll(self, **kwargs) -> dict:
        _ = kwargs
        return {"ok": True, "structured": {"scrolled": True}}

    async def drag(self, **kwargs) -> dict:
        _ = kwargs
        return {"ok": True, "structured": {"dragged": True}}

    async def launch_app(self, **kwargs) -> dict:
        _ = kwargs
        return {"ok": True, "structured": {"pid": 123}}


class _DummyContext(Context):
    def __init__(self, tmp_dir: Path) -> None:
        self._tool_mgr = FunctionToolManager()
        self._web_apis: list[tuple] = []
        self._config = {"platform_settings": {"locale": "zh-CN"}}
        self._tmp_dir = tmp_dir
        self.provider_manager = SimpleNamespace(llm_tools=self._tool_mgr, inst_map={})
        self.current_provider = None

    async def get_using_provider_async(self, umo):
        return self.current_provider

    def add_llm_tools(self, *tools) -> None:
        for tool in tools:
            self._tool_mgr.func_list.append(tool)

    def unregister_llm_tool(self, name: str) -> None:
        self._tool_mgr.remove_func(name)

    def register_web_api(self, route, handler, methods, desc) -> None:
        self._web_apis.append((route, handler, methods, desc))

    def get_config(self, umo: str | None = None) -> dict:
        _ = umo
        return self._config


class _DummyEvent(AstrMessageEvent):
    def __init__(
        self,
        *,
        platform_name: str = "webchat",
        role: str = "admin",
        sender_id: str = "astrbot",
        session_id: str = "webchat!astrbot!sess1",
    ) -> None:
        abm = AstrBotMessage()
        abm.sender = MessageMember(sender_id, sender_id)
        abm.type = MessageType.FRIEND_MESSAGE
        abm.message = []
        abm.message_id = "msg1"
        abm.self_id = platform_name
        abm.session_id = session_id
        meta = PlatformMetadata(
            name=platform_name,
            description=platform_name,
            id=platform_name,
            support_ui_interaction=(platform_name == "webchat"),
        )
        super().__init__(
            message_str="",
            message_obj=abm,
            platform_meta=meta,
            session_id=session_id,
        )
        self.role = role
        self.sent: list = []

    async def send(self, message) -> None:
        self.sent.append(message)


class AstrBotIntegrationTest(unittest.IsolatedAsyncioTestCase):
    def test_metadata_view_specs_are_valid(self) -> None:
        raw = yaml.safe_load(
            (PLUGIN_ROOT / "metadata.yaml").read_text(encoding="utf-8")
        )
        self.assertEqual(raw["name"], "astrbot_plugin_computer_use")
        specs = [ViewSpec.model_validate(item) for item in raw["views"]]
        by_name = {spec.name: spec for spec in specs}
        self.assertEqual(by_name["control"].target, "plugin_page")
        self.assertEqual(by_name["approval_card"].target, "chat_message")
        self.assertEqual(by_name["error_card"].target, "chat_message")
        self.assertEqual(
            by_name["approval_card"].actions,
            ["approve_once", "approve_app", "confirm_full_access", "deny"],
        )
        for spec in specs:
            self.assertTrue((PLUGIN_ROOT / spec.entry).is_file())

    async def test_approval_and_full_access_mode_switching(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _DummyContext(Path(tmp))
            schema = json.loads(
                (PLUGIN_ROOT / "_conf_schema.json").read_text(encoding="utf-8")
            )
            cfg = AstrBotConfig(
                config_path=str(Path(tmp) / "plugin_config.json"),
                schema=schema,
            )
            cfg.update(
                {
                    "enabled": True,
                    "permission_mode": "approval",
                    "approval_timeout_seconds": 10,
                }
            )
            plugin = ComputerUsePlugin(ctx, cfg)
            stub_driver = _StubDriver()
            plugin.tool_state.driver = stub_driver  # type: ignore[assignment]

            emitted_cards: list[tuple[str, object]] = []

            async def fake_emit(event, module_name, view_result):
                _ = event
                emitted_cards.append((module_name, view_result))

            plugin.approval._emit_view_fn = fake_emit

            async def approve_latest_card(action_id: str, expected_status: str) -> None:
                card = emitted_cards[-1][1]
                ui_event = _DummyEvent(platform_name="webchat", role="admin")
                ui_event.message_obj.message = [
                    UIInteraction(
                        action_id=action_id,
                        interaction_id=f"int_{len(emitted_cards)}",
                        view=ViewContext(
                            id="view_1",
                            name="approval_card",
                            version=1,
                            revision=1,
                            data=card.data,  # type: ignore[attr-defined]
                        ),
                    )
                ]
                updates = []
                async for res in plugin.handle_approval_action(ui_event):
                    updates.append(res)
                self.assertEqual(len(updates), 1)
                self.assertEqual(updates[0].data["status"], expected_status)

            try:
                # 1. All 7 tools and 4 Web API routes registered
                registered = {t.name for t in ctx._tool_mgr.func_list}
                self.assertEqual(registered, set(COMPUTER_USE_TOOL_NAMES))
                routes = {r[0] for r in ctx._web_apis}
                self.assertEqual(
                    routes,
                    {
                        "/astrbot_plugin_computer_use/status",
                        "/astrbot_plugin_computer_use/mode",
                        "/astrbot_plugin_computer_use/stop",
                        "/astrbot_plugin_computer_use/resume",
                    },
                )

                # 2. Non-webchat strips all tools; WebChat member keeps cu_control with setup hint
                toolset = ToolSet()
                for t in ctx._tool_mgr.func_list:
                    toolset.add_tool(t)

                qq_req = ProviderRequest(prompt="hi", func_tool=toolset)
                await plugin.filter_tools_and_inject_prompt(
                    _DummyEvent(platform_name="aiocqhttp"), qq_req
                )
                self.assertTrue(qq_req.func_tool.empty())

                member_req = ProviderRequest(prompt="hi", func_tool=toolset)
                await plugin.filter_tools_and_inject_prompt(
                    _DummyEvent(platform_name="webchat", role="member"), member_req
                )
                self.assertEqual(
                    [t.name for t in member_req.func_tool.func_list],
                    ["cu_control"],
                )
                self.assertIn(
                    "<local_computer_use_unavailable>", member_req.system_prompt
                )

                # 3. WebChat admin gets tools & prompt immediately without any slash command
                web_event = _DummyEvent(platform_name="webchat", role="admin")
                web_req = ProviderRequest(prompt="open notes", func_tool=toolset)
                await plugin.filter_tools_and_inject_prompt(web_event, web_req)
                self.assertIn("<local_computer_use>", web_req.system_prompt)
                self.assertIn("Permission mode: `approval`.", web_req.system_prompt)
                self.assertFalse(web_req.func_tool.empty())

                # 4. Approval Mode: cu_click on untrusted Notes prompts card -> approve_app
                click_tool = next(t for t in plugin._tools if t.name == "cu_click")
                run_ctx = ContextWrapper(
                    context=AstrAgentContext(context=ctx, event=web_event)
                )
                click_task = asyncio.create_task(
                    click_tool.call(
                        run_ctx,
                        pid=123,
                        window_id=456,
                        app_name="Notes",
                        x=100,
                        y=200,
                        modifiers=["cmd"],
                    )
                )
                await asyncio.sleep(0)
                self.assertEqual(len(emitted_cards), 1)
                card_data = emitted_cards[-1][1].data
                self.assertGreater(card_data["expires_at_ms"], time.time() * 1000)
                summary = json.loads(card_data["args_summary"])
                self.assertEqual(summary["modifiers"], ["cmd"])
                await approve_latest_card("approve_app", "approved_app")

                click_result = await click_task
                self.assertIn('"ok": true', str(click_result))
                self.assertEqual(len(stub_driver.clicks), 1)

                # 5. Observe + element_token click reuse trusted Notes without prompting
                observe_tool = next(t for t in plugin._tools if t.name == "cu_observe")
                obs_result = await observe_tool.call(run_ctx, pid=123, window_id=456)
                self.assertEqual(len(emitted_cards), 1)
                self.assertEqual(len(obs_result.content), 2)
                mismatch = await click_tool.call(
                    run_ctx, element_token="s00000001:1", pid=999, window_id=888
                )
                self.assertTrue(mismatch.startswith("error:"))
                token_click_result = await click_tool.call(
                    run_ctx, element_token="s00000001:1"
                )
                self.assertIn('"ok": true', str(token_click_result))
                self.assertEqual(len(emitted_cards), 1)

                await observe_tool.call(run_ctx, pid=123, window_id=456, since="latest")
                stale = await click_tool.call(run_ctx, element_token="s00000001:1")
                self.assertTrue(stale.startswith("error:"))

                # 6. Elevating approval -> full_access via cu_control prompts confirmation card
                control_tool = next(t for t in plugin._tools if t.name == "cu_control")
                elevate_task = asyncio.create_task(
                    control_tool.call(run_ctx, action="set_mode", mode="full_access")
                )
                await asyncio.sleep(0)
                self.assertEqual(len(emitted_cards), 2)
                card = emitted_cards[-1][1]
                ok, _ = plugin.approval.resolve(
                    approval_id=card.data["approval_id"], action_id="approve_once"
                )
                self.assertFalse(ok)
                await approve_latest_card(
                    "confirm_full_access", "confirmed_full_access"
                )
                elevate_res = json.loads(str(await elevate_task))
                self.assertEqual(elevate_res["permission_mode"], "full_access")
                self.assertEqual(cfg["permission_mode"], "full_access")

                # 7. In Full Access mode, clicking a brand-new untrusted app (Finder) needs NO card
                finder_click = await click_tool.call(
                    run_ctx, pid=999, window_id=888, app_name="Finder", x=10, y=20
                )
                self.assertIn('"ok": true', str(finder_click))
                self.assertEqual(len(emitted_cards), 2)

                self.assertIsNone(stub_driver.clicks[-1]["capture_id"])
                web_event.set_extra("selected_model", "gemini-2.5-pro")
                await plugin.filter_tools_and_inject_prompt(
                    web_event, ProviderRequest()
                )
                unobserved = await click_tool.call(
                    run_ctx, pid=999, window_id=888, x=500, y=500
                )
                self.assertIn("cu_observe", unobserved)
                web_event.set_extra("selected_model", "deepseek-flash")
                await plugin.filter_tools_and_inject_prompt(
                    web_event, ProviderRequest()
                )
                blocked = await click_tool.call(
                    run_ctx, pid=321, window_id=654, app_name="Notes", x=10, y=20
                )
                self.assertTrue(blocked.startswith("error:"))
                self.assertEqual(len(stub_driver.clicks), 3)

                typing = next(t for t in plugin._tools if t.name == "cu_type")
                result = await typing.call(run_ctx, app_name="Notes", text="example")
                self.assertTrue(result.startswith("error:"))

                for x in (10, 20):
                    await click_tool.call(run_ctx, pid=123, window_id=456, x=x, y=20)
                self.assertEqual(
                    [call["capture_id"] for call in stub_driver.clicks[-2:]],
                    ["cap_1", None],
                )

                # 8. Downshifting full_access -> approval applies immediately without card
                down_res = json.loads(
                    str(
                        await control_tool.call(
                            run_ctx, action="set_mode", mode="approval"
                        )
                    )
                )
                self.assertEqual(down_res["permission_mode"], "approval")
                self.assertEqual(cfg["permission_mode"], "approval")
                self.assertEqual(len(emitted_cards), 2)

                pending = asyncio.create_task(
                    typing.call(run_ctx, pid=999, window_id=888, text="private message")
                )
                await asyncio.sleep(0)
                card = emitted_cards[-1][1]
                self.assertNotIn(
                    "private message", card.data["args_summary"] + card.text
                )
                await approve_latest_card("approve_once", "approved_once")
                self.assertTrue(json.loads(await pending)["ok"])

                # 9. Stop resets session and closes driver
                stop_res = json.loads(
                    str(await control_tool.call(run_ctx, action="stop"))
                )
                self.assertTrue(stop_res["ok"])
                self.assertTrue(stub_driver.stopped)
            finally:
                await plugin.terminate()

    async def test_failed_mode_save_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _DummyContext(Path(tmp))
            cfg = AstrBotConfig(
                config_path=str(Path(tmp) / "plugin.json"),
                schema=json.loads((PLUGIN_ROOT / "_conf_schema.json").read_text()),
            )
            cfg.update(enabled=True, permission_mode="full_access")
            plugin = ComputerUsePlugin(ctx, cfg)
            control = next(t for t in plugin._tools if t.name == "cu_control")
            run = ContextWrapper(
                context=AstrAgentContext(context=ctx, event=_DummyEvent())
            )
            with patch.object(
                AstrBotConfig, "save_config", side_effect=OSError("disk full")
            ):
                result = await control.call(run, action="set_mode", mode="approval")
            self.assertTrue(result.startswith("error:"))
            self.assertFalse(plugin.policy.is_full_access)
            await plugin.terminate()

    async def test_webchat_setup_error_card_emitted_when_prerequisites_missing(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _DummyContext(Path(tmp))
            schema = json.loads(
                (PLUGIN_ROOT / "_conf_schema.json").read_text(encoding="utf-8")
            )
            cfg = AstrBotConfig(
                config_path=str(Path(tmp) / "plugin_config.json"),
                schema=schema,
            )
            cfg.update({"enabled": False, "permission_mode": "approval"})
            plugin = ComputerUsePlugin(ctx, cfg)
            emitted_cards: list[tuple[str, object]] = []

            async def fake_emit(event, module_name, view_result):
                _ = event
                emitted_cards.append((module_name, view_result))

            plugin.approval._emit_view_fn = fake_emit
            try:
                member_event = _DummyEvent(
                    platform_name="webchat", role="member", sender_id="astrbot"
                )
                run_ctx = ContextWrapper(
                    context=AstrAgentContext(context=ctx, event=member_event)
                )
                control_tool = next(t for t in plugin._tools if t.name == "cu_control")

                ctx._config["platform_settings"]["locale"] = "en-US"
                status_out = str(await control_tool.call(run_ctx, action="status"))
                self.assertTrue(status_out.startswith("error:"))
                self.assertEqual(len(emitted_cards), 1)
                card = emitted_cards[0][1]
                self.assertEqual(card.name, "error_card")  # type: ignore[attr-defined]
                steps_joined = "\n".join(card.data["steps"])  # type: ignore[attr-defined]
                self.assertIn("astrbot", steps_joined)
                self.assertIn("enabled", steps_joined)
                self.assertIn("Administrators", steps_joined)

                deny_mode = str(
                    await control_tool.call(
                        run_ctx, action="set_mode", mode="full_access"
                    )
                )
                self.assertTrue(deny_mode.startswith("error:"))
                self.assertEqual(cfg["permission_mode"], "approval")
            finally:
                await plugin.terminate()


class DesktopTurnTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.ctx = _DummyContext(root)
        cfg = AstrBotConfig(
            config_path=str(root / "plugin.json"),
            schema=json.loads((PLUGIN_ROOT / "_conf_schema.json").read_text()),
        )
        cfg.update(enabled=True, permission_mode="full_access")
        self.plugin = ComputerUsePlugin(self.ctx, cfg)
        self.plugin.tool_state.browser_root = root / "profiles"
        self.addAsyncCleanup(self.plugin.terminate)
        self.tools = {tool.name: tool for tool in self.plugin._tools}
        self.event = _DummyEvent()
        self.run_ctx = ContextWrapper(
            context=AstrAgentContext(context=self.ctx, event=self.event)
        )

    async def test_webchat_model_switch_keeps_gpt_and_deepseek_turns_separate(
        self,
    ) -> None:
        self.ctx.current_provider = SimpleNamespace(
            get_model=lambda: "vendor/gpt-5.4-mini",
        )
        self.ctx.provider_manager.inst_map["work"] = SimpleNamespace(
            get_model=lambda: "deepseek-flash",
        )
        driver = _StubDriver()
        self.plugin.tool_state.driver = driver
        other = _DummyEvent()
        other.set_extra("selected_provider", "work")
        gpt_request = ProviderRequest()
        deepseek_request = ProviderRequest(image_urls=["test.png"])
        await self.plugin.filter_tools_and_inject_prompt(self.event, gpt_request)
        await self.plugin.filter_tools_and_inject_prompt(other, deepseek_request)
        self.assertEqual(gpt_request.system_prompt, deepseek_request.system_prompt)
        other_run = ContextWrapper(
            context=AstrAgentContext(context=self.ctx, event=other)
        )
        for run, expected in ((self.run_ctx, "gpt"), (other_run, "deepseek")):
            status = json.loads(await self.tools["cu_control"].call(run))
            self.assertEqual(status["model_profile"], expected)

        self.event.set_extra("selected_model", "deepseek-flash")
        self.ctx._config["provider_settings"] = {
            "image_compress_options": {"max_size": 640}
        }
        req = ProviderRequest(model="gemini-2.5-pro")
        await self.plugin.filter_tools_and_inject_prompt(self.event, req)
        self.assertIn("normalized_1000", req.system_prompt)
        self.event.set_extra("selected_model", "gpt-5.4")
        status = json.loads(await self.tools["cu_control"].call(self.run_ctx))
        self.assertEqual(status["model_profile"], "gemini")
        result = await self.tools["cu_observe"].call(
            self.run_ctx, pid=123, window_id=456
        )
        observation = json.loads(result.content[0].text)
        self.assertEqual(observation["coordinate_mode"], "normalized_1000")
        self.assertEqual(observation["image_size"], {"width": 640, "height": 480})
        await self.tools["cu_click"].call(
            self.run_ctx, pid=123, window_id=456, x=500, y=500
        )
        self.assertEqual((driver.clicks[-1]["x"], driver.clicks[-1]["y"]), (400, 300))

    async def test_webpage_screenshot_is_sent_once_without_relaying_a_tool_image(
        self,
    ) -> None:
        driver = _StubDriver()
        self.plugin.tool_state.driver = driver
        self.plugin.tool_state.browsers["astrbot"] = driver
        observe = self.tools["cu_observe"]
        preview = await observe.call(self.run_ctx, pid=123, window_id=456)
        self.assertEqual(preview.content[1].type, "image")
        self.assertFalse(self.event.sent)

        url = "https://example.org/"
        page = await observe.call(self.run_ctx, url="https://example.org")
        other_url = "https://example.org/other"
        await observe.call(self.run_ctx, url=other_url)
        self.assertFalse(self.event.sent)
        delivered = await observe.call(self.run_ctx, url=url, send_to_chat=True)
        self.assertTrue(json.loads(delivered.content[0].text)["sent_to_chat"])
        self.assertEqual([part.type for part in delivered.content], ["text"])
        self.assertEqual(len(self.event.sent), 1)
        (image,) = self.event.sent[0].chain
        self.assertEqual(await image.convert_to_base64(), page.content[1].data)
        self.assertEqual(driver.page_urls, [url, other_url])
        self.assertEqual(driver.snapshot_id, 1)
        self.assertNotIn("page_id", json.loads(delivered.content[0].text))
        reopened = await observe.call(self.run_ctx, url=url)
        self.assertNotEqual(
            json.loads(reopened.content[0].text)["page_id"],
            json.loads(page.content[0].text)["page_id"],
        )

        self.plugin.config["blocked_apps"] = ["Google Chrome"]
        blocked = await observe.call(self.run_ctx, url=url, send_to_chat=True)
        self.assertTrue(blocked.startswith("error:"))
        self.assertEqual(driver.page_urls, [url, other_url, url])

    async def test_delivered_page_is_reused_only_until_the_next_message(self) -> None:
        driver = _StubDriver()
        self.plugin.tool_state.browsers["astrbot"] = driver
        observe = self.tools["cu_observe"]
        url = "https://example.org/"
        await observe.call(self.run_ctx, url=url, send_to_chat=True)
        observed = await observe.call(self.run_ctx, url=url)
        (sent,) = self.event.sent[0].chain
        self.assertEqual(observed.content[1].data, await sent.convert_to_base64())
        await observe.call(self.run_ctx, url=url, send_to_chat=True)
        self.assertEqual(len(self.event.sent), 1)

        next_message = _DummyEvent()
        next_run = ContextWrapper(
            context=AstrAgentContext(context=self.ctx, event=next_message)
        )
        await observe.call(next_run, url=url, send_to_chat=True)
        self.assertEqual(len(next_message.sent), 1)
        self.assertEqual(driver.page_urls, [url, url])

    @unittest.skipUnless(
        Path("/Applications/Google Chrome.app").is_dir(), "Requires Chrome on macOS"
    )
    async def test_sent_page_refreshes_by_id_and_sends_only_changed_images(
        self,
    ) -> None:
        async with _browser_site() as (origin, _):
            observe = self.tools["cu_observe"]
            first = await observe.call(
                self.run_ctx, url=origin + "/live", send_to_chat=True
            )
            page_id = json.loads(first.content[0].text)["page_id"]
            original = await self.event.sent[0].chain[0].convert_to_base64()
            unchanged = await observe.call(self.run_ctx, page_id=page_id)
            self.assertEqual(unchanged.content[1].data, original)
            await observe.call(self.run_ctx, page_id=page_id, send_to_chat=True)
            self.assertEqual(len(self.event.sent), 1)

            updated = await observe.call(self.run_ctx, page_id=page_id)
            self.assertNotEqual(updated.content[1].data, original)
            await observe.call(self.run_ctx, page_id=page_id, send_to_chat=True)
            await observe.call(self.run_ctx, page_id=page_id, send_to_chat=True)
            self.assertEqual(len(self.event.sent), 2)
            self.assertEqual(
                await self.event.sent[1].chain[0].convert_to_base64(),
                updated.content[1].data,
            )

            await self.tools["cu_scroll_drag"].call(
                self.run_ctx, page_id=page_id, by="page", amount=1
            )
            await observe.call(self.run_ctx, page_id=page_id, send_to_chat=True)
            self.assertEqual(len(self.event.sent), 2)

    @unittest.skipUnless(
        Path("/Applications/Google Chrome.app").is_dir(), "Requires Chrome on macOS"
    )
    async def test_wait_without_a_page_does_not_queue_behind_another_chat(self) -> None:
        other = ContextWrapper(
            context=AstrAgentContext(
                context=self.ctx, event=_DummyEvent(session_id="other")
            )
        )
        loading = asyncio.Event()
        async with (
            _browser_site(loading) as (origin, _),
            asyncio.timeout(10),
            asyncio.TaskGroup() as group,
        ):
            capture = group.create_task(
                self.tools["cu_observe"].call(self.run_ctx, url=origin + "/post")
            )
            await loading.wait()
            result = await self.tools["cu_window_action"].call(
                other, action="wait", wait_ms=200
            )
            self.assertTrue(json.loads(result)["ok"])
            self.assertFalse(capture.done())
            capture.cancel()

    @unittest.skipUnless(
        Path("/Applications/Google Chrome.app").is_dir(), "Requires Chrome on macOS"
    )
    async def test_wait_advances_the_managed_page_clock(self) -> None:
        async with _browser_site() as (origin, _):
            observe = self.tools["cu_observe"]
            first = await observe.call(self.run_ctx, url=origin + "/live")
            page_id = json.loads(first.content[0].text)["page_id"]
            # Two observations advance ten seconds. The page changes at twelve.
            await self.tools["cu_window_action"].call(
                self.run_ctx, action="wait", wait_ms=3000
            )
            result = await observe.call(self.run_ctx, page_id=page_id)
            with Image.open(
                io.BytesIO(base64.b64decode(result.content[1].data))
            ) as img:
                red, green, _ = img.convert("RGB").getpixel((400, 200))
                self.assertGreater(green, red)

    @unittest.skipUnless(
        Path("/Applications/Google Chrome.app").is_dir(), "Requires Chrome on macOS"
    )
    async def test_observe_follows_popup_after_async_click(self) -> None:
        async with _browser_site() as (origin, _):
            observe = self.tools["cu_observe"]
            preview = await observe.call(self.run_ctx, url=origin + "/async")
            page_id = json.loads(preview.content[0].text)["page_id"]
            await self.tools["cu_click"].call(self.run_ctx, page_id=page_id, x=50, y=40)
            result = await observe.call(self.run_ctx, page_id=page_id)
            with Image.open(
                io.BytesIO(base64.b64decode(result.content[1].data))
            ) as img:
                red, green, _ = img.convert("RGB").getpixel((400, 200))
                self.assertGreater(green, red)

    @unittest.skipUnless(
        Path("/Applications/Google Chrome.app").is_dir(), "Requires Chrome on macOS"
    )
    async def test_managed_browser_preserves_login_and_waits_for_content(self) -> None:
        async with _browser_site() as (origin, visits):
            observe = self.tools["cu_observe"]
            await observe.call(self.run_ctx, url=origin + "/login")
            await self.plugin.tool_state.stop()
            self.plugin.driver.stopped = False
            new_chat = ContextWrapper(
                context=AstrAgentContext(
                    context=self.ctx, event=_DummyEvent(session_id="new")
                )
            )
            result = await observe.call(new_chat, url=origin + "/account")
            self.assertEqual(visits, [True])
        with Image.open(io.BytesIO(base64.b64decode(result.content[1].data))) as img:
            red, green, _ = img.convert("RGB").getpixel((50, 50))
            self.assertGreater(green, red)

    @unittest.skipUnless(
        Path("/Applications/Google Chrome.app").is_dir(), "Requires Chrome on macOS"
    )
    async def test_slow_image_does_not_block_capture_or_new_tab_post(self) -> None:
        observe = self.tools["cu_observe"]
        for path in ("/post", "/script"):
            with self.subTest(path=path):
                async with _browser_site() as (origin, visits):
                    async with asyncio.timeout(10):
                        preview = await observe.call(self.run_ctx, url=origin + path)
                    if path == "/post":
                        data = base64.b64decode(preview.content[1].data)
                        with Image.open(io.BytesIO(data)) as img:
                            red, green, _ = img.convert("RGB").getpixel((400, 200))
                            self.assertGreater(green, red)
                    page_id = json.loads(preview.content[0].text)["page_id"]
                    await self.tools["cu_click"].call(
                        self.run_ctx, page_id=page_id, x=50, y=40
                    )
                    await observe.call(self.run_ctx, page_id=page_id)
                    self.assertEqual(visits, [(b"POST", b"q=Tokyo")])

    @unittest.skipUnless(
        Path("/Applications/Google Chrome.app").is_dir(), "Requires Chrome on macOS"
    )
    async def test_managed_page_input_updates_the_screenshot_only_in_its_chat(
        self,
    ) -> None:
        async with _browser_site() as (origin, _):
            observe = self.tools["cu_observe"]
            preview = await observe.call(self.run_ctx, url=origin + "/form")
            page_id = json.loads(preview.content[0].text)["page_id"]
            other = ContextWrapper(
                context=AstrAgentContext(
                    context=self.ctx, event=_DummyEvent(session_id="other")
                )
            )
            denied = await observe.call(other, page_id=page_id)
            self.assertTrue(denied.startswith("error:"))
            await self.tools["cu_click"].call(self.run_ctx, page_id=page_id, x=50, y=40)
            await self.tools["cu_type"].call(
                self.run_ctx, page_id=page_id, text="Tokyo", key="return"
            )
            await observe.call(self.run_ctx, page_id=page_id)
            await self.tools["cu_scroll_drag"].call(
                self.run_ctx, page_id=page_id, by="page", amount=1
            )
            # A clipped capture after scrolling can hang Chrome's hidden target.
            with patch.object(
                browser._Page, "call", autospec=True, side_effect=browser._Page.call
            ) as cdp:
                await observe.call(self.run_ctx, page_id=page_id, send_to_chat=True)
            self.assertFalse(
                any(
                    "clip" in call.kwargs
                    for call in cdp.call_args_list
                    if call.args[1] == "Page.captureScreenshot"
                )
            )
            (image,) = self.event.sent[0].chain
            data = base64.b64decode(await image.convert_to_base64())
            with Image.open(io.BytesIO(data)) as img:
                red, green, _ = img.convert("RGB").getpixel((50, 50))
                self.assertGreater(green, red)

            event = _DummyEvent()
            next_turn = ContextWrapper(
                context=AstrAgentContext(context=self.ctx, event=event)
            )
            result = await observe.call(next_turn, page_id=page_id)
            await observe.call(next_turn, url=origin + "/form", send_to_chat=True)
            (image,) = event.sent[0].chain
            self.assertEqual(await image.convert_to_base64(), result.content[1].data)

    @unittest.skipUnless(
        Path("/Applications/Google Chrome.app").is_dir(), "Requires Chrome on macOS"
    )
    async def test_user_capture_reuses_only_the_approved_browser_without_taking_over(
        self,
    ) -> None:
        approvals = []

        async def approve(event, module_name, view):
            approvals.append(view.data["browser_profile"])
            self.plugin.approval.resolve(
                approval_id=view.data["approval_id"], action_id="approve_once"
            )

        self.plugin.approval._emit_view_fn = approve
        personal = browser.WebBrowser(self.ctx._tmp_dir / "personal")
        self.addAsyncCleanup(personal.stop)
        with patch.object(
            browser, "_USER_PORT", personal.profile / "DevToolsActivePort"
        ):
            async with _browser_site() as (origin, visits):
                _, previous = await personal.capture(
                    session="owner", url=origin + "/login", profile="managed"
                )
                observe = self.tools["cu_observe"]
                url = origin + "/account"
                await observe.call(self.run_ctx, url=url)
                result = await observe.call(
                    self.run_ctx, url=url, browser_profile="user"
                )
                self.assertNotIn("page_id", json.loads(result.content[0].text))
                await observe.call(
                    self.run_ctx, url=url, browser_profile="user", send_to_chat=True
                )
                self.assertEqual(approvals, ["user"])
                self.assertEqual(visits, [False, True])
                await personal.observe("owner", previous)

    async def test_visible_input_requires_one_time_consent_even_in_full_access(
        self,
    ) -> None:
        driver = _StubDriver()
        self.plugin.tool_state.driver = driver
        self.plugin.policy.trust_app(self.event.unified_msg_origin, "Notes")
        prompts = []

        async def decide(event, module_name, view):
            prompts.append(view.data["app_name"])
            approval_id = view.data["approval_id"]
            ok, _ = self.plugin.approval.resolve(
                approval_id=approval_id, action_id="approve_app"
            )
            self.assertFalse(ok)
            self.plugin.approval.resolve(
                approval_id=approval_id,
                action_id="approve_once" if len(prompts) == 1 else "deny",
            )

        self.plugin.approval._emit_view_fn = decide
        click = self.tools["cu_click"]
        await click.call(
            self.run_ctx, pid=123, window_id=456, x=1, y=2, delivery_mode="foreground"
        )
        denied = await self.tools["cu_type"].call(
            self.run_ctx, pid=222, window_id=333, keys=["cmd", "t"]
        )
        self.assertTrue(denied.startswith("error:"))
        await self.tools["cu_scroll_drag"].call(self.run_ctx, scope="desktop", x=1, y=2)
        denied = await self.tools["cu_observe"].call(
            self.run_ctx, url="https://example.org/", browser_profile="user"
        )
        self.assertTrue(denied.startswith("error:"))
        denied = await self.tools["cu_window_action"].call(
            self.run_ctx, action="browser_login", url="https://example.org/login"
        )
        self.assertTrue(denied.startswith("error:"))
        self.assertEqual(
            prompts,
            ["Notes", "Google Chrome", "Desktop", "Google Chrome", "Google Chrome"],
        )
        self.assertEqual([c["delivery_mode"] for c in driver.clicks], ["foreground"])

    async def test_interleaved_observations_keep_each_chats_diff_and_click_target(
        self,
    ) -> None:
        other = _DummyEvent(session_id="webchat!astrbot!second")
        second = ContextWrapper(context=AstrAgentContext(context=self.ctx, event=other))
        requests = []

        async def call_tool(name, arguments, **kwargs):
            if name == "list_windows":
                return await _StubDriver().list_windows()
            requests.append(arguments)
            return {"structured": {"snapshot_id": f"s{len(requests)}"}}

        with patch.object(self.plugin.driver, "_call_tool", call_tool):
            for run in (self.run_ctx, second, self.run_ctx):
                await self.tools["cu_observe"].call(
                    run,
                    pid=123,
                    window_id=456,
                    include_screenshot=False,
                    since="latest",
                )
            await self.tools["cu_click"].call(second, element_token="s2:1")
        a, b, diff, click = requests
        self.assertNotEqual(a["session"], b["session"])
        self.assertIsNone(b["since"])
        self.assertEqual(diff["since"], "s1")
        self.assertEqual(click["session"], b["session"])

    async def test_key_failure_preserves_text_result(self) -> None:
        driver = _StubDriver()
        self.plugin.tool_state.driver = driver
        with patch.object(driver, "press_key", side_effect=RuntimeError("key failed")):
            partial = await self.tools["cu_type"].call(
                self.run_ctx, pid=123, window_id=456, text="example", key="return"
            )
        result = json.loads(partial)
        self.assertFalse(result["ok"])
        self.assertEqual(result["results"], [{"typed": True}])
        self.assertEqual(result["failed_step"], "press_key")
        self.assertIn("key failed", result["error"])
