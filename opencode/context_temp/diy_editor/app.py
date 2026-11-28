"""Standalone DIY card editor prototype."""

from __future__ import annotations

import base64
import json
from pathlib import Path

from aiohttp import web
from PIL import Image

from card_render import art_from_bytes, render_card_png

ROOT = Path(__file__).resolve().parent
STORE = ROOT / "cards.json"


def _decode_art(value: str) -> Image.Image | None:
    if not value:
        return None
    raw = value.split(",", 1)[1] if value.startswith("data:") else value
    return art_from_bytes(base64.b64decode(raw))


async def index(request):
    return web.FileResponse(ROOT / "index.html")


async def render(request):
    body = await request.json()
    spec = body.get("spec") if isinstance(body.get("spec"), dict) else body
    try:
        art = _decode_art(str(body.get("art") or spec.get("art") or ""))
        png = render_card_png(spec, art)
    except Exception as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=400)
    return web.json_response({
        "ok": True,
        "image": "data:image/png;base64," + base64.b64encode(png).decode("ascii"),
        "size": [500, 702],
    })


def _load() -> list:
    if not STORE.exists():
        return []
    try:
        data = json.loads(STORE.read_text("utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


async def save(request):
    body = await request.json()
    spec = body.get("spec") if isinstance(body.get("spec"), dict) else body
    art = str(body.get("art") or spec.get("art") or "")
    cards = _load()
    entry = dict(spec)
    entry.pop("art", None)
    entry["id"] = str(entry.get("id") or f"DIY-{len(cards) + 1:02d}")
    if art:
        entry["art"] = art
    cards = [c for c in cards if c.get("id") != entry["id"]]
    cards.append(entry)
    STORE.write_text(json.dumps(cards, ensure_ascii=False, indent=2), encoding="utf-8")
    return web.json_response({"ok": True, "id": entry["id"], "count": len(cards)})


async def list_cards(request):
    return web.json_response({"ok": True, "cards": [
        {k: v for k, v in c.items() if k != "art"} for c in _load()
    ]})


def build_app():
    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_post("/api/render", render)
    app.router.add_post("/api/save", save)
    app.router.add_get("/api/list", list_cards)
    return app


if __name__ == "__main__":
    web.run_app(build_app(), host="127.0.0.1", port=8765)
