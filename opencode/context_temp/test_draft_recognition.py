import asyncio
import hashlib
import json
import sys
import urllib.request
from pathlib import Path
from types import SimpleNamespace

root = Path(r"C:\Users\Administrator\Documents\默认项目")
sys.path.insert(0, str(root / "data" / "plugins"))

from bilikards import web_api

cfg = json.loads((root / "data" / "cmd_config.json").read_text(encoding="utf-8-sig"))
KEY = cfg["provider_sources"][0]["key"][0]
URL = "https://discovery-api.intern-ai.org.cn/v1/responses"


async def fake_generate(chat_provider_id, prompt, image_urls):
    model = str(chat_provider_id).split("/")[-1]
    payload = {
        "model": model,
        "input": [
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": prompt},
                    {"type": "input_image", "image_url": image_urls[0]},
                ],
            }
        ],
        "max_output_tokens": 1600,
    }
    req = urllib.request.Request(
        URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"},
        method="POST",
    )
    obj = json.loads(urllib.request.urlopen(req, timeout=120).read().decode("utf-8"))
    text = "".join(
        part.get("text", "")
        for item in obj.get("output", [])
        for part in item.get("content", [])
        if part.get("type") == "output_text"
    )
    return SimpleNamespace(completion_text=text)


fake_ctx = SimpleNamespace(
    provider_manager=SimpleNamespace(providers_config=cfg.get("provider", [])),
    register_web_api=lambda *a, **k: None,
    llm_generate=fake_generate,
)
web_api.register(fake_ctx, {})

cards_file = root / "data" / "plugin_data" / "bilikards" / "deck_cards.json"
before = hashlib.sha256(cards_file.read_bytes()).hexdigest()
image = (
    root
    / "data"
    / "plugin_data"
    / "bilikards"
    / "deck_card_cache"
    / "aa_barrage.webp"
).read_bytes()

summary = asyncio.run(web_api.recognize_card(image, "Ab", commit=False))
after = hashlib.sha256(cards_file.read_bytes()).hexdigest()

print("draft_entries=", len(summary.get("draft_entries") or []))
print("first_entry_id=", (summary.get("draft_entries") or [{}])[0].get("importId"))
print("first_name=", (summary.get("draft_entries") or [{}])[0].get("name_zh"))
print("cards_unchanged=", before == after)
print("added=", summary.get("added"), "errors=", summary.get("errors"))
