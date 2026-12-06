# SPDX-License-Identifier: GPL-3.0-or-later
"""Pure key-event translation from IBus keyvals/modifiers into HoldCore tokens.

Bitmask and keysym values were verified directly against ``gi.repository.IBus``
(IBus 1.5.34-rc2 / Ubuntu 26.04) so this module stays importable without PyGObject.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from accent_hold.constants import KEY_ESCAPE, KEY_LEFT, KEY_OTHER, KEY_RETURN, KEY_RIGHT

# IBus.ModifierType bitmasks verified by live introspection.
MOD_SHIFT: Final[int] = 0x1
MOD_LOCK: Final[int] = 0x2
MOD_CONTROL: Final[int] = 0x4
MOD_MOD1: Final[int] = 0x8  # Alt
MOD_MOD4: Final[int] = 0x40  # Super on Wayland/XKB
MOD_SUPER: Final[int] = 0x4000000
MOD_HYPER: Final[int] = 0x8000000
MOD_META: Final[int] = 0x10000000
MOD_RELEASE: Final[int] = 0x40000000

# Any shortcut modifier must never be intercepted by accent-hold (ADR 0012).
SHORTCUT_MODIFIERS: Final[int] = (
    MOD_CONTROL | MOD_MOD1 | MOD_MOD4 | MOD_SUPER | MOD_HYPER | MOD_META
)

# Navigation / control keysyms verified against IBus.KEY_*.
KEYVAL_RETURN: Final[int] = 0xFF0D
KEYVAL_KP_ENTER: Final[int] = 0xFF8D
KEYVAL_ESCAPE: Final[int] = 0xFF1B
KEYVAL_LEFT: Final[int] = 0xFF51
KEYVAL_KP_LEFT: Final[int] = 0xFF96
KEYVAL_RIGHT: Final[int] = 0xFF53
KEYVAL_KP_RIGHT: Final[int] = 0xFF98

# Standalone modifier keysyms ignored without changing state (ADR 0012).
MODIFIER_KEYVALS: Final[frozenset[int]] = frozenset(
    {
        0xFFE1,  # Shift_L
        0xFFE2,  # Shift_R
        0xFFE3,  # Control_L
        0xFFE4,  # Control_R
        0xFFE5,  # Caps_Lock
        0xFFE6,  # Shift_Lock
        0xFFE7,  # Meta_L
        0xFFE8,  # Meta_R
        0xFFE9,  # Alt_L
        0xFFEA,  # Alt_R
        0xFFEB,  # Super_L
        0xFFEC,  # Super_R
        0xFFED,  # Hyper_L
        0xFFEE,  # Hyper_R
        0xFE03,  # ISO_Level3_Shift (AltGr)
    }
)


@dataclass(frozen=True, slots=True)
class KeyEvent:
    """Normalized key event ready for HoldCore."""

    token: str
    is_release: bool


def translate_key_event(keyval: int, state: int, unicode_char: str) -> KeyEvent | None:
    """Translate raw IBus key event fields into a ``KeyEvent`` or ``None`` to ignore.

    Returns ``None`` for standalone modifier key presses/releases (Shift, Ctrl, Alt,
    Super, CapsLock, AltGr) so they never disturb pending hold state.
    """
    if keyval in MODIFIER_KEYVALS:
        return None

    is_release = bool(state & MOD_RELEASE)

    if state & SHORTCUT_MODIFIERS:
        return KeyEvent(token=KEY_OTHER, is_release=is_release)

    if keyval in (KEYVAL_RETURN, KEYVAL_KP_ENTER):
        return KeyEvent(token=KEY_RETURN, is_release=is_release)
    if keyval == KEYVAL_ESCAPE:
        return KeyEvent(token=KEY_ESCAPE, is_release=is_release)
    if keyval in (KEYVAL_LEFT, KEYVAL_KP_LEFT):
        return KeyEvent(token=KEY_LEFT, is_release=is_release)
    if keyval in (KEYVAL_RIGHT, KEYVAL_KP_RIGHT):
        return KeyEvent(token=KEY_RIGHT, is_release=is_release)

    if len(unicode_char) == 1 and unicode_char.isprintable():
        return KeyEvent(token=unicode_char, is_release=is_release)

    return KeyEvent(token=KEY_OTHER, is_release=is_release)


__all__ = [
    "KEYVAL_ESCAPE",
    "KEYVAL_KP_ENTER",
    "KEYVAL_KP_LEFT",
    "KEYVAL_KP_RIGHT",
    "KEYVAL_LEFT",
    "KEYVAL_RETURN",
    "KEYVAL_RIGHT",
    "MODIFIER_KEYVALS",
    "MOD_CONTROL",
    "MOD_HYPER",
    "MOD_LOCK",
    "MOD_META",
    "MOD_MOD1",
    "MOD_MOD4",
    "MOD_RELEASE",
    "MOD_SHIFT",
    "MOD_SUPER",
    "SHORTCUT_MODIFIERS",
    "KeyEvent",
    "translate_key_event",
]
