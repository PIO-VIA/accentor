# SPDX-License-Identifier: GPL-3.0-or-later
"""Unit tests for pure IBus key-event translation."""

from __future__ import annotations

import pytest

from accent_hold.constants import KEY_ESCAPE, KEY_LEFT, KEY_OTHER, KEY_RETURN, KEY_RIGHT
from accent_hold.engine.keymap import (
    KEYVAL_ESCAPE,
    KEYVAL_KP_ENTER,
    KEYVAL_KP_LEFT,
    KEYVAL_KP_RIGHT,
    KEYVAL_LEFT,
    KEYVAL_RETURN,
    KEYVAL_RIGHT,
    MOD_CONTROL,
    MOD_HYPER,
    MOD_META,
    MOD_MOD1,
    MOD_MOD4,
    MOD_RELEASE,
    MOD_SHIFT,
    MOD_SUPER,
    MODIFIER_KEYVALS,
    KeyEvent,
    translate_key_event,
)


@pytest.mark.parametrize("keyval", sorted(MODIFIER_KEYVALS))
def test_standalone_modifiers_are_ignored(keyval: int) -> None:
    """Pressing or releasing standalone modifier keys returns None (ADR 0012)."""
    assert translate_key_event(keyval, 0, "") is None
    assert translate_key_event(keyval, MOD_RELEASE, "") is None


@pytest.mark.parametrize(
    "modifier_mask",
    [MOD_CONTROL, MOD_MOD1, MOD_MOD4, MOD_SUPER, MOD_HYPER, MOD_META],
)
def test_shortcut_modifiers_map_to_other(modifier_mask: int) -> None:
    """Any Ctrl/Alt/Super/Meta/Hyper combination is mapped to KEY_OTHER (ADR 0012)."""
    assert translate_key_event(ord("e"), modifier_mask, "e") == KeyEvent(KEY_OTHER, False)
    assert translate_key_event(ord("e"), modifier_mask | MOD_RELEASE, "e") == KeyEvent(
        KEY_OTHER, True
    )


@pytest.mark.parametrize(
    ("keyval", "expected_token"),
    [
        (KEYVAL_RETURN, KEY_RETURN),
        (KEYVAL_KP_ENTER, KEY_RETURN),
        (KEYVAL_ESCAPE, KEY_ESCAPE),
        (KEYVAL_LEFT, KEY_LEFT),
        (KEYVAL_KP_LEFT, KEY_LEFT),
        (KEYVAL_RIGHT, KEY_RIGHT),
        (KEYVAL_KP_RIGHT, KEY_RIGHT),
    ],
)
def test_navigation_and_control_keysyms(keyval: int, expected_token: str) -> None:
    """Navigation and confirm/cancel keys map to canonical HoldCore tokens."""
    assert translate_key_event(keyval, 0, "") == KeyEvent(expected_token, False)
    assert translate_key_event(keyval, MOD_RELEASE, "") == KeyEvent(expected_token, True)


def test_printable_and_non_printable_characters() -> None:
    """Printable single chars pass through; Shift is allowed; control chars map to Other."""
    assert translate_key_event(ord("e"), 0, "e") == KeyEvent("e", False)
    assert translate_key_event(ord("E"), MOD_SHIFT, "E") == KeyEvent("E", False)
    assert translate_key_event(ord("e"), MOD_RELEASE, "e") == KeyEvent("e", True)
    assert translate_key_event(0xFF08, 0, "\x08") == KeyEvent(KEY_OTHER, False)
    assert translate_key_event(0xFFBE, 0, "") == KeyEvent(KEY_OTHER, False)
