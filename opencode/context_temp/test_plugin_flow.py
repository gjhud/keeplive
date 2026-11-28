import asyncio
import importlib.util
import json
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
PLUGIN = ROOT / "data" / "plugins" / "opencode_bridge" / "main.py"

spec = importlib.util.spec_from_file_location("opencode_bridge_main", PLUGIN)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class Logger:
    def info(self, *args, **kwargs):
        print("INFO", args)

    def warning(self, *args, **kwargs):
        print("WARN", args)

    def debug(self, *args, **kwargs):
        pass


bridge = object.__new__(module.OpenCodeBridge)
bridge.config = json.loads((ROOT / "data" / "config" / "opencode_bridge_config.json").read_text(encoding="utf-8"))
bridge.data_dir = Path(r"C:\Users\Administrator\AppData\Local\Temp\2\opencode\plugin_state")
bridge.data_dir.mkdir(parents=True, exist_ok=True)
bridge.state_file = bridge.data_dir / "state.json"
bridge.state = {}
bridge.logger = Logger()
bridge._session = None
bridge._tasks = set()

received = []


async def fake_push(umo, text):
    received.append(text)
    print("PUSH", umo, text)


bridge._push = fake_push


async def main():
    sid, start = await bridge._submit("请只回复：桥接测试通过。不要调用工具。")
    print("SESSION", sid, "START", start)
    await bridge._deliver("test-umo", sid, start, 90)
    await bridge._session.close()


asyncio.run(main())
print("RESULT COUNT", len(received))
