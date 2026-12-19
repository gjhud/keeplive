"""Unit tests for model profiles and screenshot coordinate scaling."""

from __future__ import annotations

import base64
import io
import unittest

from PIL import Image

from src.image_utils import map_coordinates, prepare_screenshot
from src.model_profile import resolve_profile


class ModelProfileAndImageTest(unittest.TestCase):
    def test_model_name_determines_screenshot_limits_and_coordinates(self) -> None:
        profile = resolve_profile("deepseek-flash")
        self.assertEqual(profile.name, "deepseek")
        self.assertEqual(profile.coordinate_mode, "image_pixels")
        self.assertIn("Prefer `element_token`", profile.system_instructions)

        gpt = resolve_profile("vendor/GPT-5.4")
        self.assertEqual(gpt.screenshot_max_edge, 2048)
        gemini = resolve_profile("models/gemini-2.5-pro")
        self.assertEqual(gemini.name, "gemini")
        self.assertEqual(gemini.coordinate_mode, "normalized_1000")
        self.assertIn("normalized_1000", gemini.system_instructions)
        self.assertNotIn("image_pixels", gemini.system_instructions)
        self.assertEqual(resolve_profile("local-chat").name, "generic")

    def test_screenshot_fits_model_byte_limit_before_coordinate_mapping(self) -> None:
        buf = io.BytesIO()
        Image.effect_noise((640, 400), 40).convert("RGBA").save(buf, format="PNG")
        image = prepare_screenshot(buf.getvalue(), max_bytes=64 * 1024)
        data = base64.b64decode(image.base64_data)
        self.assertLess(len(data), 64 * 1024)
        with Image.open(io.BytesIO(data)) as sent:
            self.assertEqual(image.mime_type, Image.MIME[sent.format])
            point = map_coordinates(
                sent.width / 2,
                sent.height / 2,
                coord_mode="image_pixels",
                scaled=image.geometry,
            )
        self.assertEqual(point, (320, 200))

    def test_prepare_screenshot_and_coordinate_mapping(self) -> None:
        buf = io.BytesIO()
        Image.new("RGB", (2560, 1600), color=(20, 40, 60)).save(buf, format="PNG")
        image = prepare_screenshot(buf.getvalue(), max_edge=1280, max_bytes=512 * 1024)
        scaled = image.geometry
        self.assertEqual(scaled.orig_width, 2560)
        self.assertEqual(scaled.orig_height, 1600)
        self.assertEqual(scaled.width, 1280)
        self.assertEqual(scaled.height, 800)
        self.assertAlmostEqual(scaled.scale_x, 2.0)
        self.assertAlmostEqual(scaled.scale_y, 2.0)
        self.assertTrue(base64.b64decode(image.base64_data))

        px, py = map_coordinates(640, 400, coord_mode="image_pixels", scaled=scaled)
        self.assertEqual((px, py), (1280.0, 800.0))

        nx, ny = map_coordinates(500, 500, coord_mode="normalized_1000", scaled=scaled)
        self.assertEqual((nx, ny), (1280.0, 800.0))

        cx, cy = map_coordinates(9999, -10, coord_mode="image_pixels", scaled=scaled)
        self.assertEqual((cx, cy), (2559.0, 0.0))
