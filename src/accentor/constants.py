# SPDX-License-Identifier: GPL-3.0-or-later
"""Centralized project constants (single source of truth, no scattered magic values)."""

from __future__ import annotations

from typing import Final

# Application and freedesktop.org / GNOME reverse-DNS identifiers (ADR 0023).
APP_NAME: Final[str] = "accentor"
APP_ID: Final[str] = "io.github.pio_via.Accentor"
DBUS_BUS_NAME: Final[str] = APP_ID
DBUS_OBJECT_PATH: Final[str] = "/io/github/pio_via/Accentor/Popup"
DBUS_INTERFACE: Final[str] = f"{APP_ID}.Popup"
DBUS_POPUP_BUS_NAME: Final[str] = DBUS_INTERFACE
DBUS_INTERFACE_VERSION: Final[int] = 2
GSETTINGS_SCHEMA_ID: Final[str] = "org.gnome.shell.extensions.accentor"
EXTENSION_UUID: Final[str] = "accentor@pio-via.github.io"

# Core hold-key defaults and invariants.
DEFAULT_HOLD_MS: Final[int] = 300
MIN_HOLD_MS: Final[int] = 50
MAX_HOLD_MS: Final[int] = 2000
DEFAULT_LANGUAGE: Final[str] = "fr"
MAX_VARIANTS_PER_KEY: Final[int] = 9  # Selection via digits 1..9

# Emoji board defaults and allowed trigger / key modes.
DEFAULT_EMOJI_ENABLED: Final[bool] = True
EMOJI_TRIGGER_HOLD: Final[str] = "hold"
EMOJI_TRIGGER_TAP: Final[str] = "tap"
DEFAULT_EMOJI_TRIGGER: Final[str] = EMOJI_TRIGGER_HOLD
VALID_EMOJI_TRIGGERS: Final[tuple[str, ...]] = (EMOJI_TRIGGER_HOLD, EMOJI_TRIGGER_TAP)
DEFAULT_EMOJI_KEY: Final[str] = "alt_l"
VALID_EMOJI_KEYS: Final[tuple[str, ...]] = ("alt_l", "alt_r", "ctrl_r", "menu", "f9", "f12")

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
    "DEFAULT_EMOJI_ENABLED",
    "DEFAULT_EMOJI_KEY",
    "DEFAULT_EMOJI_TRIGGER",
    "DEFAULT_HOLD_MS",
    "DEFAULT_LANGUAGE",
    "EMOJI_TRIGGER_HOLD",
    "EMOJI_TRIGGER_TAP",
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
    "VALID_EMOJI_KEYS",
    "VALID_EMOJI_TRIGGERS",
]
