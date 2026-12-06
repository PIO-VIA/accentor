# SPDX-License-Identifier: GPL-3.0-or-later
"""IBus engine adapter, keymap translation, native presenter, and privacy-safe logging.

PyGObject-dependent classes live in ``ibus_engine`` and ``main`` so importing this
package remains safe in headless environments without ``python3-gi``.
"""

from __future__ import annotations

from accentor.engine.controller import EngineController, TextSink, TimerScheduler
from accentor.engine.dbus_presenter import (
    NO_CURSOR_RECT,
    DBusPresenter,
    DBusTransport,
    default_dbus_xml_path,
    load_dbus_interface_xml,
)
from accentor.engine.keymap import KeyEvent, translate_key_event
from accentor.engine.logging_utils import (
    PrivacySafeLogger,
    configure_file_logger,
    default_log_path,
)
from accentor.engine.native_presenter import LookupSink, NativePresenter

__all__ = [
    "NO_CURSOR_RECT",
    "DBusPresenter",
    "DBusTransport",
    "EngineController",
    "KeyEvent",
    "LookupSink",
    "NativePresenter",
    "PrivacySafeLogger",
    "TextSink",
    "TimerScheduler",
    "configure_file_logger",
    "default_dbus_xml_path",
    "default_log_path",
    "load_dbus_interface_xml",
    "translate_key_event",
]
