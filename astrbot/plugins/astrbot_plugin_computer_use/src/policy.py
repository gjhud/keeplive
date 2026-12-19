"""Security policy and per-app consent state (WebChat + admin gated)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

AppDecision = Literal["allow", "need_approval", "need_once", "deny_blocked"]
PermissionMode = Literal["approval", "full_access"]

VALID_PERMISSION_MODES: tuple[PermissionMode, ...] = ("approval", "full_access")

# Background input to an existing browser can still switch the active tab.
_BROWSER_APPS = {
    "google chrome",
    "safari",
    "firefox",
    "microsoft edge",
    "brave browser",
    "chromium",
    "arc",
    "ego lite",
}

DEFAULT_BLOCKED_APPS = [
    "1Password",
    "Keychain Access",
    "Passwords",
    "System Settings",
    "System Preferences",
    "Bitwarden",
    "KeePassXC",
]


def normalize_app_name(name: str | None) -> str:
    """Normalize an application display name or bundle suffix for matching."""
    if not name:
        return ""
    cleaned = name.strip()
    if cleaned.lower().endswith(".app"):
        cleaned = cleaned[:-4]
    return " ".join(cleaned.lower().split())


@dataclass(frozen=True)
class GateCheckResult:
    """Result of evaluating session-level access controls."""

    allowed: bool
    reason_key: str | None = None


class PolicyEngine:
    """Enforces WebChat-only, admin-only, blocklist, and permission mode."""

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self._config: dict[str, Any] = dict(config or {})
        self._trusted_apps: dict[str, set[str]] = {}

    def update_config(self, config: dict[str, Any]) -> None:
        """Replace the active plugin configuration snapshot."""
        self._config = dict(config)

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", False))

    @property
    def permission_mode(self) -> PermissionMode:
        raw = self._config.get("permission_mode")
        if raw == "full_access":
            return "full_access"
        if raw == "approval":
            return "approval"
        if self._config.get("require_app_approval") is False:
            return "full_access"
        return "approval"

    @property
    def is_full_access(self) -> bool:
        return self.permission_mode == "full_access"

    @property
    def require_app_approval(self) -> bool:
        return self.permission_mode == "approval"

    def set_permission_mode(self, mode: str) -> PermissionMode:
        """Validate and apply ``approval`` or ``full_access`` mode."""
        if mode == "approval":
            self._config["permission_mode"] = "approval"
            return "approval"
        if mode == "full_access":
            self._config["permission_mode"] = "full_access"
            return "full_access"
        raise ValueError(
            f"Invalid permission_mode {mode!r}; expected one of {VALID_PERMISSION_MODES}."
        )

    @property
    def approval_timeout_seconds(self) -> int:
        raw = self._config.get("approval_timeout_seconds", 60)
        try:
            seconds = int(raw)
        except (TypeError, ValueError):
            return 60
        return max(10, min(160, seconds))

    def blocked_apps(self) -> set[str]:
        raw = self._config.get("blocked_apps")
        items = DEFAULT_BLOCKED_APPS if raw is None else raw
        if not isinstance(items, list):
            items = DEFAULT_BLOCKED_APPS
        return {
            norm
            for item in items
            if isinstance(item, str) and (norm := normalize_app_name(item))
        }

    def preapproved_apps(self) -> set[str]:
        raw = self._config.get("preapproved_apps", [])
        if not isinstance(raw, list):
            return set()
        return {
            norm
            for item in raw
            if isinstance(item, str) and (norm := normalize_app_name(item))
        }

    def check_gate(
        self,
        *,
        platform_name: str,
        is_admin: bool,
    ) -> GateCheckResult:
        """Evaluate global switch, WebChat platform, and administrator role."""
        if not self.enabled:
            return GateCheckResult(False, "plugin_disabled")
        if platform_name != "webchat":
            return GateCheckResult(False, "only_webchat")
        if not is_admin:
            return GateCheckResult(False, "admin_only")
        return GateCheckResult(True)

    def trust_app(self, umo: str, app_name: str) -> bool:
        """Trust an app for the current WebChat session (called on user approval)."""
        norm = normalize_app_name(app_name)
        if not norm or norm in self.blocked_apps():
            return False
        self._trusted_apps.setdefault(umo, set()).add(norm)
        return True

    def untrust_app(self, umo: str, app_name: str) -> bool:
        """Remove an app from the session trust set."""
        norm = normalize_app_name(app_name)
        trusted = self._trusted_apps.get(umo)
        if not trusted or norm not in trusted:
            return False
        trusted.remove(norm)
        if not trusted:
            self._trusted_apps.pop(umo, None)
        return True

    def trusted_apps(self, umo: str) -> list[str]:
        """Return sorted trusted app names for a session."""
        return sorted(self._trusted_apps.get(umo, set()))

    def clear_session(self, umo: str) -> bool:
        """Clear session-level trusted apps for one conversation."""
        return self._trusted_apps.pop(umo, None) is not None

    def clear_all(self) -> int:
        """Clear session-level trusted apps across all sessions."""
        count = len(self._trusted_apps)
        self._trusted_apps.clear()
        return count

    def check_app(
        self,
        umo: str,
        app_name: str | None,
        *,
        is_desktop_wide: bool = False,
        delivery_mode: str | None = None,
    ) -> AppDecision:
        """Determine whether an action on an app/desktop may run directly or needs approval."""
        norm = normalize_app_name("Desktop" if is_desktop_wide else app_name)
        if not norm:
            norm = "unknown"

        blocked = self.blocked_apps()
        if norm in blocked or any(b in norm for b in blocked):
            return "deny_blocked"

        if delivery_mode is not None and (
            delivery_mode == "foreground" or is_desktop_wide or norm in _BROWSER_APPS
        ):
            return "need_once"

        if self.is_full_access:
            return "allow"

        trusted = self._trusted_apps.get(umo, set())
        if is_desktop_wide:
            if "desktop" in trusted:
                return "allow"
            return "need_approval"

        if norm in trusted or norm in self.preapproved_apps():
            return "allow"

        return "need_approval"

    def status_snapshot(self, umo: str | None = None) -> dict[str, Any]:
        """Return a serializable summary for LLM status queries and Web API."""
        return {
            "enabled": self.enabled,
            "permission_mode": self.permission_mode,
            "is_full_access": self.is_full_access,
            "require_app_approval": self.require_app_approval,
            "approval_timeout_seconds": self.approval_timeout_seconds,
            "blocked_apps": sorted(self.blocked_apps()),
            "preapproved_apps": sorted(self.preapproved_apps()),
            "trusted_apps": self.trusted_apps(umo) if umo else [],
            "active_session_count": len(self._trusted_apps),
        }
