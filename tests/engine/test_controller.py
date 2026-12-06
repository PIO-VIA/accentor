# SPDX-License-Identifier: GPL-3.0-or-later
"""Headless unit tests for EngineController, NativePresenter, hot-swap, and fail-open."""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from accentor.core import CursorRect, HoldConfig, HoldCore, State
from accentor.engine import EngineController, NativePresenter, PrivacySafeLogger
from accentor.engine.keymap import (
    KEYVAL_RIGHT,
    MOD_CONTROL,
    MOD_RELEASE,
    MOD_SHIFT,
)
from accentor.languages import default_languages_dir, load_language_pack
from accentor.ranking import StaticRanker


@dataclass
class FakeTextSink:
    """In-memory TextSink recording preedit and commit operations."""

    preedits: list[str] = field(default_factory=list)
    hide_preedit_count: int = 0
    commits: list[str] = field(default_factory=list)
    fail_on_preedit: bool = False
    fail_on_hide: bool = False

    def update_preedit(self, text: str) -> None:
        if self.fail_on_preedit:
            msg = "simulated preedit sink failure"
            raise RuntimeError(msg)
        self.preedits.append(text)

    def hide_preedit(self) -> None:
        self.hide_preedit_count += 1
        if self.fail_on_hide:
            msg = "simulated hide_preedit failure"
            raise RuntimeError(msg)

    def commit_text(self, text: str) -> None:
        self.commits.append(text)


@dataclass
class FakeLookupSink:
    """In-memory LookupSink backing NativePresenter in headless tests."""

    shown: list[tuple[tuple[str, ...], int]] = field(default_factory=list)
    selected: list[int] = field(default_factory=list)
    hidden_count: int = 0

    def show_lookup(self, variants: Sequence[str], selected: int) -> None:
        self.shown.append((tuple(variants), selected))

    def select_lookup(self, index: int) -> None:
        self.selected.append(index)

    def hide_lookup(self) -> None:
        self.hidden_count += 1


class FakeScheduler:
    """Deterministic fake GLib timer scheduler."""

    def __init__(self, *, fail_on_cancel: bool = False) -> None:
        self._next_id = 1
        self._callbacks: dict[int, Callable[[], bool]] = {}
        self.cancelled: list[int] = []
        self.fail_on_cancel = fail_on_cancel

    @property
    def active_timer_ids(self) -> tuple[int, ...]:
        return tuple(self._callbacks.keys())

    def schedule(self, delay_ms: int, callback: Callable[[], bool]) -> int:
        del delay_ms
        timer_id = self._next_id
        self._next_id += 1
        self._callbacks[timer_id] = callback
        return timer_id

    def cancel(self, timer_id: int) -> None:
        self.cancelled.append(timer_id)
        self._callbacks.pop(timer_id, None)
        if self.fail_on_cancel:
            msg = "simulated cancel failure"
            raise RuntimeError(msg)

    def fire_latest(self) -> bool:
        assert self._callbacks
        timer_id = next(reversed(self._callbacks))
        cb = self._callbacks.pop(timer_id)
        return cb()


class RecordingPresenter:
    """Fake secondary PopupPresenter (simulating DBusPresenter for hot-swap tests)."""

    def __init__(self, *, fail_on_show: bool = False, fail_on_hide: bool = False) -> None:
        self.shows: list[tuple[tuple[str, ...], int, CursorRect | None]] = []
        self.selects: list[int] = []
        self.hides = 0
        self.fail_on_show = fail_on_show
        self.fail_on_hide = fail_on_hide

    def show(self, variants: Sequence[str], selected: int, anchor: CursorRect | None) -> None:
        if self.fail_on_show:
            msg = "simulated presenter show failure"
            raise RuntimeError(msg)
        self.shows.append((tuple(variants), selected, anchor))

    def select(self, index: int) -> None:
        self.selects.append(index)

    def hide(self) -> None:
        self.hides += 1
        if self.fail_on_hide:
            msg = "simulated presenter hide failure"
            raise RuntimeError(msg)


def _make_harness() -> tuple[
    EngineController,
    HoldCore,
    FakeTextSink,
    FakeLookupSink,
    NativePresenter,
    FakeScheduler,
]:
    pack = load_language_pack(default_languages_dir() / "fr.toml")
    core = HoldCore(language_provider=pack, ranker=StaticRanker())
    sink = FakeTextSink()
    lookup_sink = FakeLookupSink()
    presenter = NativePresenter(lookup_sink)
    scheduler = FakeScheduler()
    logger = PrivacySafeLogger(logging.getLogger("test.engine.controller"))
    controller = EngineController(
        core=core,
        text_sink=sink,
        presenter=presenter,
        scheduler=scheduler,
        logger=logger,
    )
    return controller, core, sink, lookup_sink, presenter, scheduler


def _assert_state(core: HoldCore, expected: State) -> None:
    assert core.state is expected


def _assert_visible(presenter: NativePresenter, expected: bool) -> None:
    assert presenter.visible is expected


def _assert_presenter(ctrl: EngineController, expected: object) -> None:
    assert ctrl.presenter is expected


def _assert_active_timers(sched: FakeScheduler, count: int) -> None:
    assert len(sched.active_timer_ids) == count


def test_short_tap_schedules_and_cancels_timer() -> None:
    """Short tap starts timer on press, cancels it and commits base on release."""
    ctrl, core, sink, _, _, sched = _make_harness()

    assert ctrl.process_key_event(ord("e"), 26, 0, "e") is True
    assert sink.preedits == ["e"]
    _assert_active_timers(sched, 1)

    assert ctrl.process_key_event(ord("e"), 26, MOD_RELEASE, "e") is True
    _assert_active_timers(sched, 0)
    assert sink.commits == ["e"]
    _assert_state(core, State.IDLE)


def test_hold_arrow_and_click_with_native_presenter() -> None:
    """Hold -> timeout -> NativePresenter.show -> Right -> mouse click commits variant."""
    ctrl, core, sink, lookup, presenter, sched = _make_harness()
    ctrl.on_cursor_location(120, 340, 2, 18)
    assert ctrl.cursor_rect == CursorRect(120, 340, 2, 18)

    assert ctrl.process_key_event(ord("e"), 26, 0, "e") is True
    assert sched.fire_latest() is False
    _assert_visible(presenter, True)
    assert lookup.shown == [(("é", "è", "ê", "ë"), 0)]

    assert ctrl.process_key_event(KEYVAL_RIGHT, 114, 0, "") is True
    assert lookup.selected == [1]

    ctrl.on_variant_clicked(2)
    _assert_visible(presenter, False)
    assert lookup.hidden_count == 1
    assert sink.commits == ["ê"]
    _assert_state(core, State.IDLE)


def test_shift_released_before_letter_uses_hardware_keycode() -> None:
    """Holding Shift+e, releasing Shift first, then releasing e still commits 'E'."""
    ctrl, core, sink, _, _, sched = _make_harness()

    # Standalone Shift press ignored.
    assert ctrl.process_key_event(0xFFE1, 50, 0, "") is False
    # Press Shift+e (keycode 26 -> 'E').
    assert ctrl.process_key_event(ord("E"), 26, MOD_SHIFT, "E") is True
    assert sink.preedits == ["E"]
    # Release Shift (standalone modifier ignored).
    assert ctrl.process_key_event(0xFFE1, 50, MOD_RELEASE, "") is False
    # Auto-repeat of physical key 26 now reports lowercase 'e' -> normalized to 'E' and ignored!
    assert ctrl.process_key_event(ord("e"), 26, 0, "e") is True
    _assert_state(core, State.PENDING)
    # Release of physical key 26 reports lowercase 'e' -> normalized to 'E' and commits 'E'!
    assert ctrl.process_key_event(ord("e"), 26, MOD_RELEASE, "e") is True
    assert sink.commits == ["E"]
    _assert_active_timers(sched, 0)
    _assert_state(core, State.IDLE)


def test_shortcut_commits_pending_and_passes_through() -> None:
    """Ctrl+C while PENDING commits base letter and returns False."""
    ctrl, core, sink, _, _, sched = _make_harness()

    assert ctrl.process_key_event(ord("e"), 26, 0, "e") is True
    assert ctrl.process_key_event(ord("c"), 54, MOD_CONTROL, "c") is False
    assert sink.commits == ["e"]
    _assert_active_timers(sched, 0)
    _assert_state(core, State.IDLE)


def test_lifecycle_focus_out_reset_disable_cleanup() -> None:
    """focus_out, reset, and disable cancel timers and clear preedit/popup."""
    ctrl, core, sink, lookup, presenter, sched = _make_harness()

    # focus_out during PENDING
    ctrl.process_key_event(ord("e"), 26, 0, "e")
    ctrl.on_focus_out()
    _assert_state(core, State.IDLE)
    _assert_active_timers(sched, 0)
    assert sink.hide_preedit_count >= 1

    # reset during POPUP
    ctrl.process_key_event(ord("e"), 26, 0, "e")
    sched.fire_latest()
    _assert_visible(presenter, True)
    ctrl.on_reset()
    _assert_state(core, State.IDLE)
    _assert_visible(presenter, False)
    assert lookup.hidden_count == 1

    # disable during IDLE is safe
    ctrl.on_disable()
    _assert_state(core, State.IDLE)


def test_presenter_hot_swap_preserves_open_popup() -> None:
    """Switching presenters while POPUP is open hides the old one and shows the new one."""
    ctrl, _, _, lookup, native, sched = _make_harness()
    ctrl.on_cursor_location(10, 20, 2, 16)

    # No-op when setting same presenter.
    ctrl.set_presenter(native)
    _assert_presenter(ctrl, native)

    ctrl.process_key_event(ord("e"), 26, 0, "e")
    sched.fire_latest()
    _assert_visible(native, True)

    dbus_fake = RecordingPresenter()
    ctrl.set_presenter(dbus_fake)
    _assert_presenter(ctrl, dbus_fake)
    _assert_visible(native, False)
    assert lookup.hidden_count == 1
    assert dbus_fake.shows == [(("é", "è", "ê", "ë"), 0, CursorRect(10, 20, 2, 16))]

    # Switching back to NativePresenter (automatic fallback when extension vanishes).
    ctrl.set_presenter(native)
    assert dbus_fake.hides == 1
    _assert_visible(native, True)


def test_fail_open_on_sink_and_presenter_errors() -> None:
    """Internal errors reset to IDLE, hide UI, and return False so typing never locks up."""
    ctrl, core, sink, _, _, sched = _make_harness()

    # 1. TextSink failure during process_key_event -> fail-open returns False and resets core.
    sink.fail_on_preedit = True
    assert ctrl.process_key_event(ord("e"), 26, 0, "e") is False
    assert core.state is State.IDLE
    assert sched.active_timer_ids == ()
    sink.fail_on_preedit = False

    # 2. Presenter failure during timeout -> fail-open resets core and returns False.
    broken_presenter = RecordingPresenter(fail_on_show=True, fail_on_hide=True)
    ctrl.set_presenter(broken_presenter)
    assert ctrl.process_key_event(ord("e"), 26, 0, "e") is True
    assert sched.fire_latest() is False
    assert core.state is State.IDLE

    # 3. Presenter failure during hot-swap hide/show -> safely contained.
    ctrl.set_presenter(RecordingPresenter())
    ctrl.process_key_event(ord("e"), 26, 0, "e")
    sched.fire_latest()
    ctrl.set_presenter(broken_presenter)
    assert core.state is State.IDLE

    # 4. Fail-open even when cleanup hooks (hide_preedit, cancel) themselves raise.
    sink.fail_on_hide = True
    sched.fail_on_cancel = True
    ctrl.set_presenter(broken_presenter)
    ctrl.on_focus_out()
    ctrl.on_variant_clicked(0)
    assert core.state is State.IDLE


def test_native_presenter_noop_select_and_hide_when_hidden() -> None:
    """NativePresenter ignores select() and hide() when not currently visible."""
    lookup = FakeLookupSink()
    presenter = NativePresenter(lookup)
    presenter.select(1)
    presenter.hide()
    assert lookup.selected == []
    assert lookup.hidden_count == 0


def test_controller_live_reconfigure_updates_language_and_threshold() -> None:
    """Controller reconfigure() cancels timer, hides popup, and uses new language live."""
    ctrl, core, _, lookup, presenter, sched = _make_harness()
    es_pack = load_language_pack(default_languages_dir() / "es.toml")

    ctrl.process_key_event(ord("e"), 26, 0, "e")
    sched.fire_latest()
    _assert_visible(presenter, True)

    ctrl.reconfigure(
        language_provider=es_pack,
        config=HoldConfig(hold_ms=450, language="es"),
    )
    _assert_state(core, State.IDLE)
    _assert_visible(presenter, False)

    assert ctrl.process_key_event(ord("n"), 57, 0, "n") is True
    assert sched.fire_latest() is False
    assert lookup.shown[-1] == (("ñ",), 0)
