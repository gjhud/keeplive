"""Unit tests for PolicyEngine and AuditLogger."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.audit import AuditLogger
from src.policy import PolicyEngine


class PolicyEngineTest(unittest.TestCase):
    def test_gate_requires_enabled_webchat_and_admin_directly(self) -> None:
        engine = PolicyEngine({"enabled": False})
        self.assertEqual(
            engine.check_gate(platform_name="webchat", is_admin=True).reason_key,
            "plugin_disabled",
        )

        engine.update_config({"enabled": True})
        self.assertEqual(
            engine.check_gate(platform_name="aiocqhttp", is_admin=True).reason_key,
            "only_webchat",
        )
        self.assertEqual(
            engine.check_gate(platform_name="webchat", is_admin=False).reason_key,
            "admin_only",
        )
        self.assertTrue(
            engine.check_gate(platform_name="webchat", is_admin=True).allowed
        )

    def test_approval_vs_full_access_modes(self) -> None:
        engine = PolicyEngine(
            {
                "enabled": True,
                "permission_mode": "approval",
                "blocked_apps": ["1Password", "System Settings"],
                "preapproved_apps": ["Calculator"],
            }
        )
        self.assertEqual(engine.permission_mode, "approval")
        self.assertFalse(engine.is_full_access)

        # Approval mode checks
        self.assertEqual(engine.check_app("u1", "1Password.app"), "deny_blocked")
        self.assertEqual(engine.check_app("u1", "System Settings"), "deny_blocked")
        self.assertEqual(engine.check_app("u1", "Calculator"), "allow")
        self.assertEqual(engine.check_app("u1", "Notes"), "need_approval")
        self.assertEqual(
            engine.check_app("u1", "Notes", is_desktop_wide=True),
            "need_approval",
        )

        self.assertFalse(engine.trust_app("u1", "1Password"))
        self.assertTrue(engine.trust_app("u1", "Notes.app"))
        self.assertEqual(engine.trusted_apps("u1"), ["notes"])
        self.assertEqual(engine.check_app("u1", "Notes"), "allow")
        self.assertTrue(engine.untrust_app("u1", "Notes"))
        self.assertEqual(engine.check_app("u1", "Notes"), "need_approval")

        # Full Access allows observations of untrusted apps and the desktop.
        self.assertEqual(engine.set_permission_mode("full_access"), "full_access")
        self.assertTrue(engine.is_full_access)
        self.assertEqual(engine.check_app("u1", "Notes"), "allow")
        self.assertEqual(
            engine.check_app("u1", "Notes", is_desktop_wide=True),
            "allow",
        )
        self.assertEqual(engine.check_app("u1", "1Password"), "deny_blocked")

        # Back to approval mode and invalid mode rejection
        self.assertEqual(engine.set_permission_mode("approval"), "approval")
        self.assertEqual(engine.check_app("u1", "Notes"), "need_approval")
        with self.assertRaises(ValueError):
            engine.set_permission_mode("invalid")

        # Legacy require_app_approval=False fallback
        legacy = PolicyEngine({"enabled": True, "require_app_approval": False})
        self.assertEqual(legacy.permission_mode, "full_access")
        self.assertEqual(legacy.check_app("u1", "Notes"), "allow")

        self.assertTrue(engine.trust_app("u1", "Finder"))
        self.assertTrue(engine.clear_session("u1"))
        self.assertEqual(engine.trusted_apps("u1"), [])
        self.assertTrue(engine.trust_app("u1", "Finder"))
        self.assertEqual(engine.clear_all(), 1)
        self.assertEqual(engine.trusted_apps("u1"), [])

    def test_audit_logger_redacts_text_and_ignores_images(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "audit.jsonl"
            audit = AuditLogger(log_path)
            audit.record(
                phase="submit",
                umo="webchat:FriendMessage:webchat!astrbot!s1",
                actor="astrbot",
                tool="cu_type",
                app="Notes",
                args_summary={"text": "super secret", "base64": "AAAA"},
                ok=True,
            )
            entries = audit.recent(10)
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["args"], {"text": "<12 chars>"})
