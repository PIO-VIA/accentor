# SPDX-License-Identifier: GPL-3.0-or-later
"""Centralized project constants (single source of truth, no scattered magic values)."""

from __future__ import annotations

from typing import Final

# Application and freedesktop.org / GNOME reverse-DNS identifiers (ADR 0018).
APP_NAME: Final[str] = "accent-hold"
APP_ID: Final[str] = "io.github.pio_via.AccentHold"
DBUS_BUS_NAME: Final[str] = APP_ID
DBUS_OBJECT_PATH: Final[str] = "/io/github/pio_via/AccentHold/Popup"
DBUS_INTERFACE: Final[str] = f"{APP_ID}.Popup"
DBUS_POPUP_BUS_NAME: Final[str] = DBUS_INTERFACE
DBUS_INTERFACE_VERSION: Final[int] = 1
GSETTINGS_SCHEMA_ID: Final[str] = APP_ID
EXTENSION_UUID: Final[str] = "accent-hold@pio-via.github.io"

# Core hold-key defaults and invariants.
DEFAULT_HOLD_MS: Final[int] = 300
MIN_HOLD_MS: Final[int] = 50
MAX_HOLD_MS: Final[int] = 2000
DEFAULT_LANGUAGE: Final[str] = "fr"
MAX_VARIANTS_PER_KEY: Final[int] = 9  # Selection via digits 1..9

# Canonical non-character key tokens understood by HoldCore.
KEY_RETURN: Final[str] = "Return"
KEY_ESCAPE: Final[str] = "Escape"
KEY_LEFT: Final[str] = "Left"
KEY_RIGHT: Final[str] = "Right"
KEY_OTHER: Final[str] = "Other"

__all__ = [
    "APP_ID",
    "APP_NAME",
    "DBUS_BUS_NAME",
    "DBUS_INTERFACE",
    "DBUS_INTERFACE_VERSION",
    "DBUS_OBJECT_PATH",
    "DBUS_POPUP_BUS_NAME",
    "DEFAULT_HOLD_MS",
    "DEFAULT_LANGUAGE",
    "EXTENSION_UUID",
    "GSETTINGS_SCHEMA_ID",
    "KEY_ESCAPE",
    "KEY_LEFT",
    "KEY_OTHER",
    "KEY_RETURN",
    "KEY_RIGHT",
    "MAX_HOLD_MS",
    "MAX_VARIANTS_PER_KEY",
    "MIN_HOLD_MS",
]
