"""Append-only JSONL audit trail for desktop Computer Use actions."""

from __future__ import annotations

import json
import time
from collections import deque
from pathlib import Path
from typing import Any


class AuditLogger:
    """Records preparation, approval decisions, and tool outcomes without screenshots."""

    def __init__(self, log_path: Path) -> None:
        self.log_path = Path(log_path)

    def record(
        self,
        *,
        phase: str,
        umo: str,
        actor: str,
        tool: str,
        app: str,
        args_summary: dict[str, Any] | None = None,
        decision: str | None = None,
        duration_ms: int | None = None,
        ok: bool = True,
        error: str | None = None,
    ) -> dict[str, Any]:
        """Append one structured audit entry to the JSONL log."""
        entry: dict[str, Any] = {
            "ts": round(time.time(), 3),
            "phase": phase,
            "umo": umo,
            "actor": actor,
            "tool": tool,
            "app": app,
            "args": _sanitize_summary(args_summary or {}),
            "decision": decision,
            "duration_ms": duration_ms,
            "ok": ok,
            "error": error[:400] if error else None,
        }
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError:
            pass
        return entry

    def recent(self, limit: int = 20) -> list[dict[str, Any]]:
        """Return the most recent audit entries up to ``limit``."""
        if limit <= 0 or not self.log_path.is_file():
            return []
        entries: deque[dict[str, Any]] = deque(maxlen=limit)
        try:
            with self.log_path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        parsed = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(parsed, dict):
                        entries.append(parsed)
        except OSError:
            return []
        return list(entries)


def _sanitize_summary(data: dict[str, Any]) -> dict[str, Any]:
    """Redact or truncate potentially sensitive text and avoid binary payloads."""
    sanitized: dict[str, Any] = {}
    for key, value in data.items():
        if key in {"base64", "image", "data"}:
            continue
        if key == "text" and isinstance(value, str):
            sanitized[key] = f"<{len(value)} chars>"
        elif isinstance(value, str) and len(value) > 160:
            sanitized[key] = value[:157] + "..."
        else:
            sanitized[key] = value
    return sanitized
