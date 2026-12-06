# SPDX-License-Identifier: GPL-3.0-or-later
"""IBus engine adapter, keymap translation, native presenter, and privacy-safe logging.

PyGObject-dependent classes live in ``ibus_engine`` and ``main`` so importing this
package remains safe in headless environments without ``python3-gi``.
"""

from __future__ import annotations

from accent_hold.engine.controller import EngineController, TextSink, TimerScheduler
from accent_hold.engine.keymap import KeyEvent, translate_key_event
from accent_hold.engine.logging_utils import (
    PrivacySafeLogger,
    configure_file_logger,
    default_log_path,
)
from accent_hold.engine.native_presenter import LookupSink, NativePresenter

__all__ = [
    "EngineController",
    "KeyEvent",
    "LookupSink",
    "NativePresenter",
    "PrivacySafeLogger",
    "TextSink",
    "TimerScheduler",
    "configure_file_logger",
    "default_log_path",
    "translate_key_event",
]
