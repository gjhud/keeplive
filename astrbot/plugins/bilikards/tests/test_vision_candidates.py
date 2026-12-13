"""Verify _vision_candidates enumerates every image-capable provider."""
import sys
import unittest

sys.path.insert(0, "data/plugins/bilikards")

import web_api  # noqa: E402


def _make_providers(*ids):
    return [
        {"id": i, "model": i.split("/", 1)[1], "source": i.split("/", 1)[0]}
        for i in ids
    ]


class VisionCandidatesTest(unittest.TestCase):
    def setUp(self):
        self._original_providers = web_api._vision_providers
        self._original_config = web_api._plugin_config

    def tearDown(self):
        web_api._vision_providers = self._original_providers
        web_api._plugin_config = self._original_config

    def _install(self, providers, config):
        web_api._vision_providers = lambda: providers
        web_api._plugin_config = dict(config or {})

    def test_all_image_providers_are_candidates(self):
        self._install(
            _make_providers(
                "openai-responses/deepseek-v4.1-flash-1017",
                "openai-responses/Sage-S2.1-Flash",
                "openai-responses/Agents-A1",
                "gemini-pro-vision",
            ),
            {"vision_provider_id": "openai-responses/deepseek-v4.1-flash-1017"},
        )
        self.assertEqual(
            web_api._vision_candidates(),
            [
                "openai-responses/deepseek-v4.1-flash-1017",
                "openai-responses/Sage-S2.1-Flash",
                "gemini-pro-vision",
            ],
        )

    def test_excluded_provider_is_skipped(self):
        self._install(
            _make_providers(
                "openai-responses/Agents-A1",
                "openai-responses/Sage-S2.1-Flash",
            ),
            {},
        )
        self.assertNotIn("openai-responses/Agents-A1", web_api._vision_candidates())
        self.assertEqual(web_api._vision_candidates(), ["openai-responses/Sage-S2.1-Flash"])

    def test_preferred_provider_ranks_first(self):
        self._install(
            _make_providers(
                "openai-responses/Sage-S2.1-Flash",
                "openai-responses/deepseek-v4.1-flash-1017",
            ),
            {"vision_provider_id": "openai-responses/Sage-S2.1-Flash"},
        )
        self.assertEqual(
            web_api._vision_candidates("openai-responses/deepseek-v4.1-flash-1017")[0],
            "openai-responses/deepseek-v4.1-flash-1017",
        )

    def test_empty_provider_list(self):
        self._install([], {})
        with self.assertRaisesRegex(web_api.CardImportError, "没有可用的视觉模型"):
            web_api._vision_candidates()

    def test_max_attempts_capped(self):
        self._install(_make_providers(*[f"p{n}" for n in range(10)]), {})
        self.assertLessEqual(len(web_api._vision_candidates()), web_api.VISION_MAX_ATTEMPTS)


if __name__ == "__main__":
    unittest.main()
