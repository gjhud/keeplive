import asyncio
import logging
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(ROOT / "data" / "plugins"))
from bilikards import main as bm


class FakeImage:
    def __init__(self, file=""):
        self.file = file


class FakeEvent:
    def __init__(self, text="", images=(), sender="tester", session="session-tester"):
        self._text = text
        self._images = list(images)
        self._sender = sender
        self._session = session

    def get_sender_id(self):
        return self._sender

    def get_session_id(self):
        return self._session

    def get_message_str(self):
        return self._text

    def get_messages(self):
        return self._images

    def plain_result(self, text):
        return ("plain", text)


SELF = SimpleNamespace(logger=logging.getLogger("test-import-trigger"))
bm.Image = FakeImage
bm._pending_import.clear()
bm._save_pending_imports = lambda: None

calls = []

async def fake_import(event, image, card_id):
    calls.append(card_id)
    yield ("import", card_id)

SELF._import_card_image = fake_import


async def collect(event):
    return [r async for r in bm.BiliKards.import_pending_card_image(SELF, event)]


async def main():
    # 1. arbitrary image, no pending -> ignored
    result = await collect(FakeEvent("", [FakeImage("IMG_20261127.jpg")]))
    print("random image:", result, "calls:", calls, flush=True)
    assert result == [] and calls == []

    # 2. unknown id in caption -> ignored
    result = await collect(FakeEvent("brand_new_card", [FakeImage()]))
    print("unknown caption id:", result, "calls:", calls, flush=True)
    assert result == [] and calls == []

    # 3. known card id in caption -> imports again
    result = await collect(FakeEvent("aa_barrage", [FakeImage()]))
    print("known caption id:", result, "calls:", calls, flush=True)
    assert result == [("import", "aa_barrage")] and calls == ["aa_barrage"]
    calls.clear()

    # 4. known card id in file name -> imports again
    result = await collect(FakeEvent("", [FakeImage("78th_yongsan.webp")]))
    print("known file name:", result, "calls:", calls, flush=True)
    assert result == [("import", "78th_yongsan")] and calls == ["78th_yongsan"]
    calls.clear()

    # 5. explicit pending id works for every image in the session for 1 min
    bm._pending_import["session-tester"] = ("aa_barrage", time.time() + 60, "tester")
    result = await collect(FakeEvent("", [FakeImage("a.jpg"), FakeImage("b.jpg")]))
    print("pending images:", result, "calls:", calls, flush=True)
    assert result == [("import", "aa_barrage"), ("import", "aa_barrage")]
    assert calls == ["aa_barrage", "aa_barrage"]
    assert bm._pending_import["session-tester"][0] == "aa_barrage"
    calls.clear()

    # 6. a different sender in the same session cannot use the pending state
    result = await collect(FakeEvent("", [FakeImage("c.jpg")], sender="someone-else"))
    print("other sender:", result, "calls:", calls, flush=True)
    assert result == [] and calls == []

    # 7. expired pending is rejected and cleaned up
    bm._pending_import["session-tester"] = ("aa_barrage", time.time() - 1, "tester")
    result = await collect(FakeEvent("", [FakeImage("d.jpg")]))
    print("expired pending:", result, "calls:", calls, flush=True)
    assert result and result[0][0] == "plain" and calls == []
    assert "session-tester" not in bm._pending_import


asyncio.run(main())
print("OK")
