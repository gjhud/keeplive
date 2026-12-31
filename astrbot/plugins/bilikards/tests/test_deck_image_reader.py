"""Tests for deck_image_reader (KARDS deck image -> deck code)."""

from __future__ import annotations

import asyncio
import collections
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw, ImageOps

# .../data/plugins/bilikards/tests/test_deck_image_reader.py
PLUGINS_DIR = Path(__file__).resolve().parents[2]
if str(PLUGINS_DIR) not in sys.path:
    sys.path.insert(0, str(PLUGINS_DIR))

from bilikards import data_paths, deck_code, deck_image_reader as reader  # noqa: E402

SAMPLE_CODE = "%%53|5ucCbn;5W6LctbjdicAbO;6Q7qcEd7ddd4;cy"
# Same deck with one ordinary USA card replaced by the USA Elite
# "第 327 探路者步兵团" (Ah), matching the 4x10 external sheet case.
ELITE_CODE = "%%53|cCbn5uAh;bObjcAdictd46L5W;d7ddcE7q6Q;cy"


def _deck_counts(code: str) -> dict[str, int]:
    deck = deck_code.decode_deck_code(code)
    counts: collections.Counter[str] = collections.Counter()
    for card in deck.cards:
        counts[str(card.import_id)] += int(card.count)
    return dict(counts)


def _tiles_from_counts(counts: dict[str, int], resolved: bool = True) -> list[dict]:
    tiles = []
    slot = 0
    for import_id, count in counts.items():
        for _ in range(count):
            tiles.append(
                {
                    "slot": slot,
                    "row": slot // 10,
                    "col": slot % 10,
                    "kind": "card",
                    "import_id": import_id,
                    "score": 0.97,
                    "source": "local",
                    "box": [0, 0, 10, 10],
                }
            )
            slot += 1
    if not resolved:
        tiles.append(
            {
                "slot": slot,
                "row": slot // 10,
                "col": slot % 10,
                "kind": "unresolved",
                "reason": "测试用未识别卡格",
                "box": [0, 0, 10, 10],
            }
        )
    return tiles


def _cache_index() -> dict[str, Path]:
    cache_dir = Path(data_paths.CARD_CACHE_DIR)
    if not cache_dir.is_dir():
        return {}
    suffixes = {".webp", ".png", ".jpg", ".jpeg", ".bmp"}
    result = {}
    for path in cache_dir.iterdir():
        if path.is_file() and path.suffix.lower() in suffixes and not path.name.startswith("_"):
            result.setdefault(path.stem.lower(), path)
    return result


def _load_tile(import_id: str, cache: dict[str, Path], size: tuple[int, int]) -> Image.Image | None:
    row = deck_code.CARDS.get(import_id)
    if not row:
        return None
    path = cache.get(str(row[0]).lower())
    if path is None:
        return None
    with Image.open(path) as im:
        im.load()
        return ImageOps.fit(im.convert("RGB"), size, Image.LANCZOS)


def _draw_random_picture(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, rng: random.Random) -> None:
    top = (36, 96, 160)
    bottom = (248, 190, 86)
    for yy in range(h):
        t = yy / max(1, h - 1)
        color = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        draw.line((x, y + yy, x + w, y + yy), fill=color)
    for _ in range(7):
        cx = x + rng.randint(10, max(11, w - 10))
        cy = y + rng.randint(10, max(11, h - 10))
        rad = rng.randint(max(8, w // 10), max(12, w // 4))
        color = (rng.randint(30, 250), rng.randint(30, 250), rng.randint(30, 250))
        draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=color)
    draw.rectangle((x, y, x + w - 1, y + h - 1), outline=(240, 240, 240), width=2)


def _draw_hq_placeholder(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, faction: str) -> None:
    color = tuple(reader.FACTION_COLORS[faction])
    draw.rectangle((x, y, x + w - 1, y + h - 1), fill=(24, 30, 39))
    # 3px frame matches the bilikards-style HQ placeholder.
    for i in range(3):
        draw.rectangle((x + i, y + i, x + w - 1 - i, y + h - 1 - i), outline=color)


def _make_grid_image(
    counts: dict[str, int],
    *,
    cols: int,
    rows: int,
    tile_w: int,
    tile_h: int,
    gap_x: int,
    gap_y: int,
    left: int,
    top: int,
    canvas: tuple[int, int],
    background: tuple[int, int, int],
    bottom_right: str = "random",
    extra_tile: dict[str, int] | None = None,
) -> Image.Image:
    cache = _cache_index()
    import_ids = []
    for import_id, count in counts.items():
        import_ids.extend([import_id] * int(count))
    rng = random.Random(20261230)
    rng.shuffle(import_ids)
    if extra_tile:
        for import_id, count in extra_tile.items():
            import_ids.extend([import_id] * int(count))

    image = Image.new("RGB", canvas, background)
    draw = ImageDraw.Draw(image)
    slot = 0
    for r in range(rows):
        for c in range(cols):
            x = left + c * (tile_w + gap_x)
            y = top + r * (tile_h + gap_y)
            is_bottom_right = r == rows - 1 and c == cols - 1
            if is_bottom_right and bottom_right == "random":
                _draw_random_picture(draw, x, y, tile_w, tile_h, rng)
                slot += 1
                continue
            if is_bottom_right and bottom_right == "hq":
                _draw_hq_placeholder(draw, x, y, tile_w, tile_h, "USA")
                slot += 1
                continue
            if slot >= len(import_ids):
                slot += 1
                continue
            tile = _load_tile(import_ids[slot], cache, (tile_w, tile_h))
            if tile is None:
                raise unittest.SkipTest(f"缺少卡图缓存，无法生成测试图：{import_ids[slot]}")
            image.paste(tile, (x, y))
            slot += 1
    return image


class DeckImageReaderUnitTest(unittest.TestCase):
    def test_finalize_local_fast_deck_roundtrip(self):
        counts = _deck_counts(SAMPLE_CODE)
        self.assertEqual(sum(counts.values()), 39)
        tiles = _tiles_from_counts(counts)
        layout = {"source": "bilikards_fast", "rows": 4, "cols": 10}
        result = reader._finalize_local(
            tiles,
            layout,
            {"source": "placeholder_color", "faction": "USA"},
        )
        self.assertTrue(result.get("ok"), result)
        decoded = deck_code.decode_deck_code(result["code"])
        decoded_counts = collections.Counter()
        for card in decoded.cards:
            decoded_counts[str(card.import_id)] += int(card.count)
        self.assertEqual(dict(decoded_counts), counts)
        self.assertEqual(result["main_faction"], "USA")
        self.assertEqual(result["ally_faction"], "Japan")
        self.assertEqual(result["layout"]["source"], "bilikards_fast")
        self.assertEqual(result["hq"]["source"], "placeholder_color")

    def test_finalize_local_infers_main_from_elite_card(self):
        counts = _deck_counts(ELITE_CODE)
        self.assertIn("Ah", counts)
        self.assertGreaterEqual(counts["Ah"], 1)
        tiles = _tiles_from_counts(counts)
        layout = {"source": "generic", "rows": 4, "cols": 10}
        result = reader._finalize_local(tiles, layout, {})
        self.assertTrue(result.get("ok"), result)
        self.assertEqual(result["main_faction"], "USA")
        self.assertEqual(result["ally_faction"], "Japan")
        self.assertEqual(result["hq"]["source"], "inferred")
        joined = "\n".join(result["warnings"])
        self.assertIn("精英卡所属阵营", joined)
        decoded = deck_code.decode_deck_code(result["code"])
        decoded_counts = collections.Counter()
        for card in decoded.cards:
            decoded_counts[str(card.import_id)] += int(card.count)
        self.assertEqual(dict(decoded_counts), counts)

    def test_infer_main_tie_on_elite_falls_back_to_card_counts(self):
        cards = [
            {"import_id": "Ah"},  # USA Elite
            {"import_id": "5C"},  # Japan Elite
            {"import_id": "cE"},  # USA Standard
            {"import_id": "cE"},
            {"import_id": "6Q"},  # Japan Standard x3
            {"import_id": "6Q"},
            {"import_id": "6Q"},
        ]
        warnings: list[str] = []
        self.assertEqual(reader._infer_main_from_deck(cards, warnings), "Japan")
        joined = "\n".join(warnings)
        self.assertIn("多个阵营", joined)
        self.assertIn("多数", joined)

    def test_infer_main_counts_without_elite_and_tie_fails(self):
        cards = [{"import_id": "cE"}, {"import_id": "cE"}, {"import_id": "6Q"}]
        warnings: list[str] = []
        self.assertEqual(reader._infer_main_from_deck(cards, warnings), "USA")
        tie = [{"import_id": "cE"}, {"import_id": "6Q"}]
        tie_warnings: list[str] = []
        self.assertIsNone(reader._infer_main_from_deck(tie, tie_warnings))

    def test_finalize_local_treats_single_extra_tile_as_unknown_hq(self):
        counts = _deck_counts(SAMPLE_CODE)
        tiles = _tiles_from_counts(counts, resolved=False)
        result = reader._finalize_local(
            tiles,
            {"source": "generic", "rows": 4, "cols": 10},
            {},
        )
        self.assertTrue(result.get("ok"), result)
        self.assertEqual(result["hq"]["source"], "unknown_hq_card")
        self.assertIn("HQ", "\n".join(result["warnings"]))

    def test_finalize_local_refuses_when_too_many_unresolved(self):
        counts = _deck_counts(SAMPLE_CODE)
        tiles = _tiles_from_counts(counts, resolved=True)
        # Remove two real cards and add two unresolved cells: only 37 resolved.
        tiles = tiles[:-2] + [
            {"slot": 37, "row": 3, "col": 7, "kind": "unresolved", "reason": "a"},
            {"slot": 38, "row": 3, "col": 8, "kind": "unresolved", "reason": "b"},
        ]
        result = reader._finalize_local(
            tiles,
            {"source": "generic", "rows": 4, "cols": 10},
            {"source": "placeholder_color", "faction": "USA"},
        )
        self.assertFalse(result.get("ok"))
        self.assertEqual(result["error_code"], "UNRESOLVED_TILES")
        self.assertEqual(len(result["unresolved"]), 2)
        self.assertEqual(result["_vision_plan"], "tiles")

    def test_alt_art_is_warned_and_output_as_prototype(self):
        tiles = [
            {
                "slot": 0,
                "row": 0,
                "col": 0,
                "kind": "card",
                "import_id": "bn",  # 死神降临 has alt import_id 24
            }
        ]
        warnings: list[str] = []
        _hq, normal = reader._collect_hq_and_warnings(tiles, {}, warnings)
        self.assertEqual(len(normal), 1)
        joined = "\n".join(warnings)
        self.assertIn("异画", joined)
        self.assertIn("原型", joined)

    def test_map_card_name_unique_ambiguous_and_fuzzy(self):
        self.assertEqual(reader.map_card_name("M8 灰狗"), "d7")
        self.assertEqual(reader.map_card_name("M8 GREYHOUND"), "d7")
        self.assertEqual(reader.map_card_name("M8灰狗"), "d7")  # punctuation fuzzy
        # 老兵版与基础版共用同名，名称无法唯一确定，必须拒绝猜测。
        self.assertIsNone(reader.map_card_name("第 327 探路者步兵团"))
        self.assertIsNone(reader.map_card_name("不存在的卡牌名"))
        self.assertIsNone(reader.map_card_name("A"))

    def test_low_resolution_fails_fast(self):
        result = reader.analyze_image(Image.new("RGB", (300, 200), (30, 30, 30)))
        self.assertFalse(result.get("ok"))
        self.assertEqual(result["error_code"], "LOW_RESOLUTION")

    def test_format_result_success_and_failure(self):
        ok_text = reader.format_result(
            {
                "ok": True,
                "code": SAMPLE_CODE,
                "main_faction": "USA",
                "ally_faction": "Japan",
                "cards": {"d7": 3, "cE": 3},
                "confidence": 0.95,
                "layout": {"cols": 10, "rows": 4},
                "tile_details": [{"source": "local"}, {"source": "vision"}],
                "warnings": ["测试提示"],
            }
        )
        self.assertIn("卡组码：", ok_text)
        self.assertIn(SAMPLE_CODE, ok_text)
        self.assertIn("10列×4行", ok_text)
        self.assertIn("视觉兜底 1 张", ok_text)
        self.assertIn("测试提示", ok_text)

        fail_text = reader.format_result(
            {
                "ok": False,
                "message": "有 1 个卡格无法确定",
                "unresolved": [{"row": 2, "col": 3}],
                "vision_attempted": False,
            }
        )
        self.assertIn("卡组识别失败", fail_text)
        self.assertIn("第2行第3列", fail_text)
        self.assertIn("请提供清晰", fail_text)


class DeckImageReaderSyntheticImageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cache = _cache_index()
        if not cache:
            raise unittest.SkipTest("deck_card_cache 不存在，跳过合成卡组图测试")
        templates = reader._load_templates()
        if len(templates.get("card_ids") or []) < 39:
            raise unittest.SkipTest("本地卡图模板不足 39 张，跳过合成卡组图测试")
        cls.counts = _deck_counts(ELITE_CODE)

    def test_external_4x10_random_picture_ignored_and_elite_inferred(self):
        image = _make_grid_image(
            self.counts,
            cols=10,
            rows=4,
            tile_w=142,
            tile_h=200,
            gap_x=16,
            gap_y=22,
            left=85,
            top=130,
            canvas=(1660, 1040),
            background=(44, 36, 28),
            bottom_right="random",
        )
        result = asyncio.run(reader.recognize_image(image, allow_vision=False))
        self.assertTrue(result.get("ok"), result)
        self.assertEqual(result["main_faction"], "USA")
        self.assertEqual(result["ally_faction"], "Japan")
        self.assertEqual(result["layout"]["rows"], 4)
        self.assertEqual(result["layout"]["cols"], 10)
        self.assertEqual(result["layout"]["ignored_slot"], 39)
        self.assertEqual(result["hq"]["source"], "inferred")
        self.assertEqual(result["cards"], self.counts)
        joined = "\n".join(result["warnings"])
        self.assertIn("忽略右下角随机图片格", joined)
        self.assertIn("精英卡所属阵营", joined)
        self.assertEqual(deck_code.decode_deck_code(result["code"]).total, 39)

    def test_external_8x5_hq_placeholder_color(self):
        sample_counts = _deck_counts(SAMPLE_CODE)
        image = _make_grid_image(
            sample_counts,
            cols=8,
            rows=5,
            tile_w=154,
            tile_h=216,
            gap_x=28,
            gap_y=28,
            left=148,
            top=130,
            canvas=(1600, 1420),
            background=(38, 44, 56),
            bottom_right="hq",
        )
        result = asyncio.run(reader.recognize_image(image, allow_vision=False))
        self.assertTrue(result.get("ok"), result)
        self.assertEqual(result["hq"]["source"], "placeholder_color")
        self.assertEqual(result["hq"]["faction"], "USA")
        self.assertEqual(result["main_faction"], "USA")
        self.assertEqual(result["ally_faction"], "Japan")
        self.assertEqual(result["layout"]["rows"], 5)
        self.assertEqual(result["layout"]["cols"], 8)
        self.assertEqual(result["layout"]["ignored_slot"], None)
        self.assertEqual(result["cards"], sample_counts)
        self.assertNotIn("忽略右下角随机图片格", "\n".join(result["warnings"]))

    def test_4x10_confident_card_at_bottom_right_is_not_silently_dropped(self):
        # 40 real cards is not a legal 39-card deck.  The bottom-right card must
        # not be discarded as if it were the random picture.
        image = _make_grid_image(
            _deck_counts(SAMPLE_CODE),
            cols=10,
            rows=4,
            tile_w=142,
            tile_h=200,
            gap_x=16,
            gap_y=22,
            left=85,
            top=130,
            canvas=(1660, 1040),
            background=(44, 36, 28),
            bottom_right="card",
            extra_tile={"cy": 1},
        )
        result = asyncio.run(reader.recognize_image(image, allow_vision=False))
        self.assertFalse(result.get("ok"))
        self.assertEqual(result["error_code"], "INCOMPLETE_DECK")
        self.assertIn("40/39", result["message"])


class DeckImageReaderVisionFallbackTest(unittest.TestCase):
    def test_full_vision_fallback_builds_valid_code(self):
        counts = _deck_counts(SAMPLE_CODE)
        vision_cards = []
        for import_id, count in counts.items():
            row = deck_code.CARDS[import_id]
            chosen = ""
            for name in (row[1], row[2]):
                if reader.map_card_name(name) == import_id:
                    chosen = name
                    break
            self.assertTrue(chosen, f"测试卡名无法唯一映射：{import_id}")
            vision_cards.append({"name_zh": chosen, "count": count})

        async def fake_call(candidate, prompt, image):
            return {"main_faction": "USA", "cards": vision_cards}

        blank = Image.new("RGB", (1300, 900), (30, 30, 30))
        with mock.patch.object(reader, "_vision_candidates", return_value=["fake/vision"]), \
             mock.patch.object(reader, "_vision_context_available", return_value=True), \
             mock.patch.object(reader, "_call_vision_json", side_effect=fake_call):
            result = asyncio.run(reader.recognize_image(blank, allow_vision=True))
        self.assertTrue(result.get("ok"), result)
        self.assertEqual(result["provider"], "fake/vision")
        self.assertEqual(result["layout"]["source"], "vision_full")
        self.assertTrue(result.get("vision_attempted"))
        self.assertEqual(result["cards"], counts)
        self.assertIn("整图由视觉模型识别", "\n".join(result["warnings"]))
        self.assertEqual(deck_code.decode_deck_code(result["code"]).total, 39)

    def test_no_vision_model_keeps_failure_with_explanation(self):
        blank = Image.new("RGB", (1300, 900), (30, 30, 30))
        with mock.patch.object(reader, "_vision_candidates", return_value=[]), \
             mock.patch.object(reader, "_vision_context_available", return_value=True):
            result = asyncio.run(reader.recognize_image(blank, allow_vision=True))
        self.assertFalse(result.get("ok"))
        self.assertEqual(result["error_code"], "UNSUPPORTED_LAYOUT")
        self.assertFalse(result.get("vision_attempted"))
        self.assertIn("没有可用视觉模型", result["message"])


class DeckImageReaderTileVisionTest(unittest.TestCase):
    def _fixture(self):
        """Build a local UNRESOLVED_TILES failure with one missing card (d7)."""
        cache = _cache_index()
        tile = _load_tile("d7", cache, (120, 168))
        if tile is None:
            raise unittest.SkipTest("缺少卡图缓存，跳过单格视觉兜底测试")
        image = Image.new("RGB", (1300, 900), (34, 34, 40))
        image.paste(tile, (100, 100))
        counts = _deck_counts(SAMPLE_CODE)
        counts["d7"] -= 1
        if counts["d7"] <= 0:
            counts.pop("d7")
        tiles = _tiles_from_counts(counts)
        unresolved_slot = len(tiles)
        tiles.append(
            {
                "slot": unresolved_slot,
                "row": unresolved_slot // 10,
                "col": unresolved_slot % 10,
                "kind": "unresolved",
                "reason": "本地未命中（测试）",
                "box": [100, 100, 220, 268],
            }
        )
        layout = {"source": "generic", "rows": 4, "cols": 10}
        local = reader._finalize_local(
            tiles,
            layout,
            {"source": "placeholder_color", "faction": "USA", "color_distance": 0},
        )
        self.assertFalse(local.get("ok"))
        self.assertEqual(local["error_code"], "UNRESOLVED_TILES")
        self.assertEqual(local["_vision_plan"], "tiles")
        return image, local

    def test_tile_vision_fallback_fills_missing_card_and_verifies_locally(self):
        image, local = self._fixture()
        calls = []

        async def fake_call(candidate, prompt, crop):
            calls.append((candidate, prompt, crop.size))
            return {"name_zh": "M8 灰狗", "name_en": "M8 GREYHOUND"}

        with mock.patch.object(reader, "analyze_image", return_value=local), \
             mock.patch.object(reader, "_vision_candidates", return_value=["fake/vision"]), \
             mock.patch.object(reader, "_vision_context_available", return_value=True), \
             mock.patch.object(reader, "_call_vision_json", side_effect=fake_call):
            result = asyncio.run(reader.recognize_image(image, allow_vision=True))
        self.assertTrue(result.get("ok"), result)
        self.assertEqual(len(calls), 1)
        self.assertEqual(result["provider"], "fake/vision")
        self.assertTrue(result.get("vision_attempted"))
        self.assertEqual(result["cards"], _deck_counts(SAMPLE_CODE))
        self.assertEqual(result["main_faction"], "USA")
        self.assertEqual(result["ally_faction"], "Japan")
        self.assertEqual(deck_code.decode_deck_code(result["code"]).total, 39)
        self.assertIn("视觉模型", "\n".join(result["warnings"]))

    def test_tile_vision_wrong_card_is_rejected_by_local_verification(self):
        image, local = self._fixture()

        async def fake_call(candidate, prompt, crop):
            # VLM says a Japan card, but the tile image is clearly M8 Greyhound.
            return {"name_zh": "Ki-43 一式战 隼", "name_en": "Ki-43 HAYABUSA"}

        with mock.patch.object(reader, "analyze_image", return_value=local), \
             mock.patch.object(reader, "_vision_candidates", return_value=["fake/vision"]), \
             mock.patch.object(reader, "_vision_context_available", return_value=True), \
             mock.patch.object(reader, "_call_vision_json", side_effect=fake_call):
            result = asyncio.run(reader.recognize_image(image, allow_vision=True))
        self.assertFalse(result.get("ok"))
        self.assertEqual(result["error_code"], "VISION_FAILED")
        self.assertIn("本地卡图复核", result["message"])


if __name__ == "__main__":
    unittest.main()
