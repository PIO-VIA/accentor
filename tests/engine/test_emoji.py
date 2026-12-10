# SPDX-License-Identifier: GPL-3.0-or-later
"""Headless unit tests for Left Alt Android-style emoji board orchestration and privacy."""

from __future__ import annotations

import logging
from collections.abc import Sequence

import pytest
from tests.engine.test_controller import FakeLookupSink, FakeScheduler, FakeTextSink

from accentor.core import CursorRect, HoldConfig, HoldCore
from accentor.engine import EngineController, NativePresenter, PrivacySafeLogger
from accentor.engine.keymap import (
    KEYVAL_ALT_L,
    KEYVAL_ALT_R,
    KEYVAL_ALTGR,
    KEYVAL_BACKSPACE,
    KEYVAL_CONTROL_R,
    KEYVAL_DOWN,
    KEYVAL_ESCAPE,
    KEYVAL_F9,
    KEYVAL_LEFT,
    KEYVAL_RETURN,
    KEYVAL_RIGHT,
    KEYVAL_TAB,
    KEYVAL_UP,
    MOD_CONTROL,
    MOD_MOD1,
    MOD_RELEASE,
)
from accentor.engine.native_presenter import NATIVE_EMOJI_PAGES
from accentor.languages import default_languages_dir, load_language_pack
from accentor.ranking import StaticRanker


class FakeEmojiCapablePresenter:
    """In-memory PopupPresenter + EmojiPresenter recording all accent and emoji calls."""

    def __init__(self) -> None:
        self.shows: list[tuple[tuple[str, ...], int, CursorRect | None]] = []
        self.selects: list[int] = []
        self.hides = 0
        self.emoji_shows: list[CursorRect | None] = []
        self.emoji_hides = 0
        self.emoji_keys: list[tuple[str, str]] = []

    def show(self, variants: Sequence[str], selected: int, anchor: CursorRect | None) -> None:
        self.shows.append((tuple(variants), selected, anchor))

    def select(self, index: int) -> None:
        self.selects.append(index)

    def hide(self) -> None:
        self.hides += 1

    def show_emoji(self, anchor: CursorRect | None) -> None:
        self.emoji_shows.append(anchor)

    def hide_emoji(self) -> None:
        self.emoji_hides += 1

    def send_emoji_key(self, action: str, text: str = "") -> None:
        self.emoji_keys.append((action, text))


def _make_controller(
    *,
    emoji_enabled: bool = True,
    emoji_trigger: str = "hold",
    emoji_key: str = "alt_l",
    logger: PrivacySafeLogger | None = None,
) -> tuple[EngineController, FakeTextSink, FakeEmojiCapablePresenter, FakeScheduler]:
    pack = load_language_pack(default_languages_dir() / "fr.toml")
    cfg = HoldConfig(
        hold_ms=300,
        language="fr",
        emoji_enabled=emoji_enabled,
        emoji_trigger=emoji_trigger,
        emoji_key=emoji_key,
    )
    core = HoldCore(language_provider=pack, ranker=StaticRanker(), config=cfg)
    sink = FakeTextSink()
    presenter = FakeEmojiCapablePresenter()
    scheduler = FakeScheduler()
    ctrl = EngineController(
        core=core,
        text_sink=sink,
        presenter=presenter,
        scheduler=scheduler,
        logger=logger,
    )
    return ctrl, sink, presenter, scheduler


def _assert_emoji_open(ctrl: EngineController, expected: bool) -> None:
    assert ctrl.emoji_open is expected


def _assert_timer_count(sched: FakeScheduler, count: int) -> None:
    assert len(sched.active_timer_ids) == count


def test_hold_config_rejects_invalid_emoji_trigger() -> None:
    """HoldConfig enforces valid emoji_trigger and emoji_key choices."""
    with pytest.raises(ValueError, match="emoji_trigger"):
        HoldConfig(emoji_trigger="double_tap")
    with pytest.raises(ValueError, match="emoji_key"):
        HoldConfig(emoji_key="space")


def test_left_alt_hold_opens_emoji_board_and_stays_open_for_multi_insert() -> None:
    """Holding Left Alt opens the emoji board; picking multiple emojis keeps it open."""
    ctrl, sink, presenter, sched = _make_controller(emoji_trigger="hold")
    ctrl.on_cursor_location(120, 240, 2, 18)

    # Press Left Alt -> never swallowed, schedules hold timer.
    assert ctrl.process_key_event(KEYVAL_ALT_L, 64, 0, "") is False
    _assert_timer_count(sched, 1)

    # Hardware auto-repeat while holding Left Alt does not create extra timers.
    assert ctrl.process_key_event(KEYVAL_ALT_L, 64, MOD_MOD1, "") is False
    _assert_timer_count(sched, 1)

    # Hold timer fires -> emoji board opens at cursor rect.
    sched.fire_latest()
    _assert_emoji_open(ctrl, True)
    assert presenter.emoji_shows == [CursorRect(120, 240, 2, 18)]

    # Releasing the Left Alt that opened the board keeps it open.
    assert ctrl.process_key_event(KEYVAL_ALT_L, 64, MOD_MOD1 | MOD_RELEASE, "") is False
    _assert_emoji_open(ctrl, True)
    assert presenter.emoji_hides == 0

    # Pick multiple emojis in a row (Android Gboard behavior).
    ctrl.on_emoji_picked("😂")
    ctrl.on_emoji_picked("🔥")
    ctrl.on_emoji_picked("❤️")
    assert sink.commits == ["😂", "🔥", "❤️"]
    _assert_emoji_open(ctrl, True)

    # Escape closes the board cleanly.
    assert ctrl.process_key_event(KEYVAL_ESCAPE, 9, 0, "") is True
    _assert_emoji_open(ctrl, False)
    assert presenter.emoji_hides == 1


def test_alt_shortcuts_cancel_emoji_hold_without_interference() -> None:
    """Alt+Tab, Alt+F4, and Right Alt / AltGr never trigger the emoji board."""
    ctrl, _sink, presenter, sched = _make_controller(emoji_trigger="hold")

    # Left Alt followed by Tab -> cancels timer immediately.
    assert ctrl.process_key_event(KEYVAL_ALT_L, 64, 0, "") is False
    _assert_timer_count(sched, 1)
    assert ctrl.process_key_event(KEYVAL_TAB, 23, MOD_MOD1, "") is False
    _assert_timer_count(sched, 0)
    assert ctrl.process_key_event(KEYVAL_ALT_L, 64, MOD_MOD1 | MOD_RELEASE, "") is False
    _assert_emoji_open(ctrl, False)
    assert presenter.emoji_shows == []

    # Quick release before hold_ms in 'hold' mode does not open.
    assert ctrl.process_key_event(KEYVAL_ALT_L, 64, 0, "") is False
    assert ctrl.process_key_event(KEYVAL_ALT_L, 64, MOD_MOD1 | MOD_RELEASE, "") is False
    _assert_timer_count(sched, 0)
    _assert_emoji_open(ctrl, False)

    # Right Alt and AltGr never schedule a timer or open the board.
    assert ctrl.process_key_event(KEYVAL_ALT_R, 108, 0, "") is False
    assert ctrl.process_key_event(KEYVAL_ALTGR, 108, 0, "") is False
    _assert_timer_count(sched, 0)


def test_tap_trigger_mode_opens_on_clean_release_only() -> None:
    """In 'tap' mode, clean Left Alt tap opens the board; Alt+Tab does not."""
    ctrl, _sink, presenter, sched = _make_controller(emoji_trigger="tap")

    # Clean tap -> opens on release.
    assert ctrl.process_key_event(KEYVAL_ALT_L, 64, 0, "") is False
    _assert_timer_count(sched, 0)
    assert ctrl.process_key_event(KEYVAL_ALT_L, 64, MOD_MOD1 | MOD_RELEASE, "") is False
    _assert_emoji_open(ctrl, True)
    assert len(presenter.emoji_shows) == 1

    # Fresh Left Alt press toggles the board closed.
    assert ctrl.process_key_event(KEYVAL_ALT_L, 64, 0, "") is False
    _assert_emoji_open(ctrl, False)
    assert presenter.emoji_hides == 1
    assert ctrl.process_key_event(KEYVAL_ALT_L, 64, MOD_MOD1 | MOD_RELEASE, "") is False

    # Alt + Tab in tap mode does NOT open on Alt release.
    assert ctrl.process_key_event(KEYVAL_ALT_L, 64, 0, "") is False
    assert ctrl.process_key_event(KEYVAL_TAB, 23, MOD_MOD1, "") is False
    assert ctrl.process_key_event(KEYVAL_ALT_L, 64, MOD_MOD1 | MOD_RELEASE, "") is False
    _assert_emoji_open(ctrl, False)


def test_emoji_board_keyboard_navigation_search_and_backspace() -> None:
    """Open emoji board forwards arrows/tab/return/search chars and handles backspace cleanly."""
    ctrl, _sink, presenter, sched = _make_controller(emoji_trigger="hold")

    ctrl.process_key_event(KEYVAL_ALT_L, 64, 0, "")
    sched.fire_latest()
    ctrl.process_key_event(KEYVAL_ALT_L, 64, MOD_MOD1 | MOD_RELEASE, "")

    assert ctrl.process_key_event(KEYVAL_RIGHT, 114, 0, "") is True
    assert ctrl.process_key_event(KEYVAL_DOWN, 116, 0, "") is True
    assert ctrl.process_key_event(KEYVAL_LEFT, 113, 0, "") is True
    assert ctrl.process_key_event(KEYVAL_UP, 111, 0, "") is True
    assert ctrl.process_key_event(KEYVAL_TAB, 23, 0, "") is True
    assert ctrl.process_key_event(KEYVAL_RETURN, 36, 0, "") is True

    # Empty search -> Backspace passes through to delete last emoji in target app.
    assert ctrl.process_key_event(KEYVAL_BACKSPACE, 22, 0, "") is False

    # Typing search chars forwards them; Backspace consumes them while non-empty.
    assert ctrl.process_key_event(ord("f"), 41, 0, "f") is True
    assert ctrl.process_key_event(ord("e"), 26, 0, "e") is True
    assert ctrl.process_key_event(KEYVAL_BACKSPACE, 22, 0, "") is True
    assert ctrl.process_key_event(KEYVAL_BACKSPACE, 22, 0, "") is True
    # Now search is empty again -> passes through.
    assert ctrl.process_key_event(KEYVAL_BACKSPACE, 22, 0, "") is False

    assert presenter.emoji_keys == [
        ("right", ""),
        ("down", ""),
        ("left", ""),
        ("up", ""),
        ("tab", ""),
        ("return", ""),
        ("char", "f"),
        ("char", "e"),
        ("backspace", ""),
        ("backspace", ""),
    ]

    # Ctrl shortcut closes the board and passes through.
    assert ctrl.process_key_event(ord("c"), 54, MOD_CONTROL, "c") is False
    assert ctrl.emoji_open is False


def test_emoji_disabled_and_lifecycle_cleanup_and_privacy() -> None:
    """Disabled config prevents opening; focus_out/UI close clean up; zero emoji text logged."""

    class _MemHandler(logging.Handler):
        def __init__(self) -> None:
            super().__init__()
            self.lines: list[str] = []

        def emit(self, record: logging.LogRecord) -> None:
            self.lines.append(self.format(record))

    raw = logging.getLogger("test.emoji.privacy")
    raw.setLevel(logging.DEBUG)
    raw.propagate = False
    handler = _MemHandler()
    raw.handlers.clear()
    raw.addHandler(handler)

    # Disabled config -> does nothing.
    ctrl_off, _s, pres_off, sched_off = _make_controller(emoji_enabled=False)
    ctrl_off.process_key_event(KEYVAL_ALT_L, 64, 0, "")
    assert sched_off.active_timer_ids == ()
    assert pres_off.emoji_shows == []

    # Enabled + privacy check + focus_out + UI close callback.
    ctrl, _sink, presenter, sched = _make_controller(logger=PrivacySafeLogger(raw))
    ctrl.process_key_event(KEYVAL_ALT_L, 64, 0, "")
    sched.fire_latest()
    ctrl.process_key_event(ord("z"), 52, 0, "z")
    ctrl.on_emoji_picked("🚀")
    ctrl.on_emoji_closed()
    _assert_emoji_open(ctrl, False)

    # Open again and verify focus_out hides cleanly.
    ctrl.process_key_event(KEYVAL_ALT_L, 64, MOD_MOD1 | MOD_RELEASE, "")
    ctrl.process_key_event(KEYVAL_ALT_L, 64, 0, "")
    sched.fire_latest()
    _assert_emoji_open(ctrl, True)
    ctrl.on_focus_out()
    _assert_emoji_open(ctrl, False)
    assert presenter.emoji_hides == 1

    combined = "\n".join(handler.lines)
    assert "🚀" not in combined
    assert "z" not in combined.replace("emoji", "").replace("focus", "")


def test_configurable_emoji_keys_ctrl_r_alt_r_and_f9() -> None:
    """Users can select Right Ctrl, Right Alt/AltGr, or non-modifier keys like F9."""
    # Right Ctrl in hold mode: Ctrl+C cancels cleanly, clean hold opens board.
    ctrl_r, _s, pres_r, sched_r = _make_controller(emoji_key="ctrl_r", emoji_trigger="hold")
    assert ctrl_r.process_key_event(KEYVAL_CONTROL_R, 105, 0, "") is False
    assert ctrl_r.process_key_event(ord("c"), 54, MOD_CONTROL, "c") is False
    _assert_timer_count(sched_r, 0)
    ctrl_r.process_key_event(KEYVAL_CONTROL_R, 105, MOD_CONTROL | MOD_RELEASE, "")

    assert ctrl_r.process_key_event(KEYVAL_CONTROL_R, 105, 0, "") is False
    sched_r.fire_latest()
    _assert_emoji_open(ctrl_r, True)
    assert len(pres_r.emoji_shows) == 1

    # Right Alt / AltGr in tap mode opens on AltGr release.
    ctrl_ar, _s2, _pres_ar, _sched_ar = _make_controller(emoji_key="alt_r", emoji_trigger="tap")
    assert ctrl_ar.process_key_event(KEYVAL_ALTGR, 108, 0, "") is False
    assert ctrl_ar.process_key_event(KEYVAL_ALTGR, 108, MOD_MOD1 | MOD_RELEASE, "") is False
    _assert_emoji_open(ctrl_ar, True)

    # Non-modifier key F9 in tap mode swallows press/release and toggles cleanly.
    ctrl_f9, _s3, pres_f9, _sched_f9 = _make_controller(emoji_key="f9", emoji_trigger="tap")
    assert ctrl_f9.process_key_event(KEYVAL_F9, 75, 0, "") is True
    assert ctrl_f9.process_key_event(KEYVAL_F9, 75, MOD_RELEASE, "") is True
    _assert_emoji_open(ctrl_f9, True)
    assert len(pres_f9.emoji_shows) == 1
    assert ctrl_f9.process_key_event(KEYVAL_F9, 75, 0, "") is True
    _assert_emoji_open(ctrl_f9, False)


def test_native_presenter_emoji_fallback_works_without_gnome_extension() -> None:
    """When GNOME extension is disabled, NativePresenter provides multi-page emoji selection."""
    pack = load_language_pack(default_languages_dir() / "fr.toml")
    core = HoldCore(
        language_provider=pack,
        ranker=StaticRanker(),
        config=HoldConfig(hold_ms=300, language="fr", emoji_enabled=True, emoji_trigger="hold"),
    )
    sink = FakeTextSink()
    lookup = FakeLookupSink()
    native = NativePresenter(lookup)
    sched = FakeScheduler()
    ctrl = EngineController(core=core, text_sink=sink, presenter=native, scheduler=sched)
    native.set_emoji_picked_callback(ctrl.on_emoji_picked)

    # Hold Left Alt -> opens page 0 in IBus LookupTable.
    ctrl.process_key_event(KEYVAL_ALT_L, 64, 0, "")
    sched.fire_latest()
    ctrl.process_key_event(KEYVAL_ALT_L, 64, MOD_MOD1 | MOD_RELEASE, "")
    _assert_emoji_open(ctrl, True)
    assert lookup.shown[-1] == (NATIVE_EMOJI_PAGES[0], 0)

    # Press digit '3', Return, click candidate 0, and switch page with Tab.
    assert ctrl.process_key_event(ord("3"), 12, 0, "3") is True
    assert ctrl.process_key_event(KEYVAL_RIGHT, 114, 0, "") is True
    assert ctrl.process_key_event(KEYVAL_RETURN, 36, 0, "") is True
    ctrl.on_variant_clicked(0)
    assert ctrl.process_key_event(KEYVAL_TAB, 23, 0, "") is True
    assert lookup.shown[-1] == (NATIVE_EMOJI_PAGES[1], 0)

    assert sink.commits == [
        NATIVE_EMOJI_PAGES[0][2],
        NATIVE_EMOJI_PAGES[0][3],
        NATIVE_EMOJI_PAGES[0][0],
    ]
    _assert_emoji_open(ctrl, True)

    # Escape hides native lookup table cleanly.
    assert ctrl.process_key_event(KEYVAL_ESCAPE, 9, 0, "") is True
    _assert_emoji_open(ctrl, False)
    assert native.visible is False
