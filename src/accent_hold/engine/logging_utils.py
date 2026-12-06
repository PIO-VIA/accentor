# SPDX-License-Identifier: GPL-3.0-or-later
"""Privacy-enforced diagnostic and timing logger (ADR 0013).

Typed characters, keyvals, keycodes, preedit text, and exception messages are
NEVER written to logs. Only anonymous timing durations and structural event/error
types are emitted.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from accent_hold.constants import APP_NAME


def default_log_path() -> Path:
    """Return a user-private log path under XDG_STATE_HOME (avoids /tmp symlink races)."""
    state_home = os.environ.get("XDG_STATE_HOME")
    base = Path(state_home) if state_home else Path.home() / ".local" / "state"
    return base / APP_NAME / "engine.log"


def configure_file_logger(path: Path | None = None) -> logging.Logger:
    """Create a private (0600) file logger for the engine process."""
    log_path = path if path is not None else default_log_path()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.parent.chmod(0o700)

    logger = logging.getLogger("accent_hold.engine")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if not logger.handlers:
        # Ensure user-only permissions when creating the log file.
        fd = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        os.close(fd)
        handler = logging.FileHandler(log_path, encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger


class PrivacySafeLogger:
    """Structured logger wrapper that structurally prevents logging typed content."""

    __slots__ = ("_logger",)

    def __init__(self, logger: logging.Logger | None = None) -> None:
        self._logger = logger if logger is not None else logging.getLogger("accent_hold.engine")

    def log_key_timing(self, duration_us: float, *, handled: bool, state: str) -> None:
        """Record anonymous key-event processing duration in microseconds."""
        self._logger.info(
            "event=key duration_us=%.2f handled=%s state=%s",
            duration_us,
            handled,
            state,
        )

    def log_lifecycle(self, event: str, *, state: str) -> None:
        """Record a non-sensitive lifecycle transition (focus_out, reset, disable, etc.)."""
        self._logger.info("event=%s state=%s", event, state)

    def log_presenter_switch(self, presenter_name: str) -> None:
        """Record switching between popup presenters (e.g. NativePresenter <-> DBusPresenter)."""
        self._logger.info("event=presenter_switch presenter=%s", presenter_name)

    def log_fail_open(self, context: str, exc: BaseException) -> None:
        """Record a fail-open recovery using only the exception class name (never its message)."""
        self._logger.error(
            "event=fail_open context=%s error_type=%s",
            context,
            type(exc).__name__,
        )


__all__ = [
    "PrivacySafeLogger",
    "configure_file_logger",
    "default_log_path",
]
