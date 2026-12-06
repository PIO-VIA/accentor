# SPDX-License-Identifier: GPL-3.0-or-later
"""Testable, fail-open controller bridging IBus events, GLib timer, HoldCore, and presenters."""

from __future__ import annotations

import contextlib
import time
from collections.abc import Callable
from typing import Protocol

from accentor.core.actions import Actions, Commit, Hide, Preedit, Select, Show
from accentor.core.config import CursorRect, HoldConfig
from accentor.core.hold import HoldCore, State
from accentor.core.protocols import LanguageProvider, PopupPresenter
from accentor.engine.keymap import translate_key_event
from accentor.engine.logging_utils import PrivacySafeLogger


class TextSink(Protocol):
    """Minimal text output surface required from an input framework engine."""

    def update_preedit(self, text: str) -> None:
        """Display underlined provisional preedit text."""
        ...

    def hide_preedit(self) -> None:
        """Clear and hide provisional preedit text."""
        ...

    def commit_text(self, text: str) -> None:
        """Commit final text to the focused application."""
        ...


class TimerScheduler(Protocol):
    """Minimal one-shot timer scheduler (backed by GLib.timeout_add in production)."""

    def schedule(self, delay_ms: int, callback: Callable[[], bool]) -> int:
        """Schedule ``callback`` after ``delay_ms`` ms and return a cancellable timer handle."""
        ...

    def cancel(self, timer_id: int) -> None:
        """Cancel a previously scheduled timer handle."""
        ...


class EngineController:
    """Coordinates HoldCore with framework I/O, timer lifecycle, presenter switching, and fail-open.

    Keeping this orchestration separate from ``gi.repository.IBus`` allows thorough headless
    unit testing (including fail-open and privacy non-leak checks) in CI without a desktop session.
    """

    __slots__ = (
        "_active_keycode",
        "_core",
        "_cursor_rect",
        "_logger",
        "_presenter",
        "_scheduler",
        "_text_sink",
        "_timer_id",
    )

    def __init__(
        self,
        core: HoldCore,
        text_sink: TextSink,
        presenter: PopupPresenter,
        scheduler: TimerScheduler,
        logger: PrivacySafeLogger | None = None,
    ) -> None:
        self._core = core
        self._text_sink = text_sink
        self._presenter = presenter
        self._scheduler = scheduler
        self._logger = logger if logger is not None else PrivacySafeLogger()
        self._timer_id: int | None = None
        self._active_keycode: int | None = None
        self._cursor_rect: CursorRect | None = None

    @property
    def presenter(self) -> PopupPresenter:
        """Currently active popup presenter."""
        return self._presenter

    @property
    def cursor_rect(self) -> CursorRect | None:
        """Most recently reported text cursor rectangle, if any."""
        return self._cursor_rect

    def set_presenter(self, new_presenter: PopupPresenter) -> None:
        """Hot-swap the active popup presenter (e.g. automatic fallback on D-Bus loss)."""
        if new_presenter is self._presenter:
            return
        was_popup = self._core.state is State.POPUP
        if was_popup:
            try:
                self._presenter.hide()
            except Exception as exc:
                self._logger.log_fail_open("presenter_hide_on_switch", exc)
        self._presenter = new_presenter
        self._logger.log_presenter_switch(type(new_presenter).__name__)
        if was_popup:
            try:
                self._presenter.show(
                    self._core.variants,
                    self._core.selected_index,
                    self._cursor_rect,
                )
            except Exception as exc:
                self._fail_open("presenter_show_on_switch", exc)

    def process_key_event(
        self,
        keyval: int,
        keycode: int,
        state: int,
        unicode_char: str,
    ) -> bool:
        """Process a key event with fail-open error containment and duration logging."""
        t0 = time.perf_counter_ns()
        handled = False
        try:
            event = translate_key_event(keyval, state, unicode_char)
            if event is None:
                return False

            token = event.token
            # If the user released Shift before releasing the held physical key (e.g. Shift+e),
            # XKB/IBus reports lowercase 'e' for the same hardware keycode; normalize back to
            # the active base key so PENDING/POPUP release and auto-repeat stay consistent.
            if keycode != 0 and self._active_keycode == keycode and self._core.base_key is not None:
                token = self._core.base_key

            if event.is_release:
                handled, actions = self._core.release(token)
            else:
                handled, actions = self._core.press(token)

            self._sync_active_keycode(keycode, actions)
            self._apply_actions(actions)
            return handled
        except Exception as exc:
            self._fail_open("process_key_event", exc)
            return False
        finally:
            duration_us = (time.perf_counter_ns() - t0) / 1000.0
            self._logger.log_key_timing(
                duration_us,
                handled=handled,
                state=self._core.state.value,
            )

    def on_timeout(self) -> bool:
        """Timer callback invoked after ``hold_ms``. Always returns False (one-shot GLib timer)."""
        self._timer_id = None
        try:
            actions = self._core.timeout()
            self._apply_actions(actions)
        except Exception as exc:
            self._fail_open("timeout", exc)
        return False

    def on_variant_clicked(self, index: int) -> None:
        """Handle a mouse click on variant ``index`` from native LookupTable or GNOME extension."""
        try:
            actions = self._core.pick(index)
            if self._core.state is State.IDLE:
                self._active_keycode = None
            self._apply_actions(actions)
        except Exception as exc:
            self._fail_open("variant_clicked", exc)

    def on_cursor_location(self, x: int, y: int, w: int, h: int) -> None:
        """Record the latest text cursor geometry reported by IBus."""
        self._cursor_rect = CursorRect(x=x, y=y, w=w, h=h)

    def on_focus_out(self) -> None:
        """Reset state cleanly when the focused application loses focus."""
        self._abort_with_cleanup("focus_out")

    def on_reset(self) -> None:
        """Reset state cleanly on IBus reset."""
        self._abort_with_cleanup("reset")

    def on_disable(self) -> None:
        """Reset state cleanly when the user switches away from this input source."""
        self._abort_with_cleanup("disable")

    def reconfigure(
        self,
        *,
        language_provider: LanguageProvider | None = None,
        config: HoldConfig | None = None,
    ) -> None:
        """Apply updated language pack and/or hold threshold live without restarting."""
        try:
            self._cancel_timer()
            self._active_keycode = None
            cleanup = self._core.reconfigure(
                language_provider=language_provider,
                config=config,
            )
            self._apply_actions(cleanup)
            self._logger.log_lifecycle("reconfigured", state=self._core.state.value)
        except Exception as exc:
            self._fail_open("reconfigure", exc)

    def _sync_active_keycode(self, keycode: int, actions: Actions) -> None:
        if self._core.state is State.IDLE:
            self._active_keycode = None
            return
        if any(isinstance(action, Preedit) and action.text != "" for action in actions):
            self._active_keycode = keycode if keycode != 0 else None

    def _cancel_timer(self) -> None:
        if self._timer_id is not None:
            timer_id = self._timer_id
            self._timer_id = None
            self._scheduler.cancel(timer_id)

    def _apply_actions(self, actions: Actions) -> None:
        for action in actions:
            match action:
                case Preedit(text=""):
                    self._cancel_timer()
                    self._text_sink.hide_preedit()
                case Preedit(text=text):
                    self._cancel_timer()
                    self._text_sink.update_preedit(text)
                    self._timer_id = self._scheduler.schedule(
                        self._core.config.hold_ms,
                        self.on_timeout,
                    )
                case Commit(text=text):
                    self._cancel_timer()
                    self._text_sink.hide_preedit()
                    self._text_sink.commit_text(text)
                case Show(variants=variants, selected=selected):
                    self._presenter.show(variants, selected, self._cursor_rect)
                case Select(index=index):
                    self._presenter.select(index)
                case Hide():
                    self._presenter.hide()

    def _abort_with_cleanup(self, reason: str) -> None:
        try:
            self._cancel_timer()
            self._active_keycode = None
            actions = self._core.abort()
            self._apply_actions(actions)
            self._logger.log_lifecycle(reason, state=self._core.state.value)
        except Exception as exc:
            self._fail_open(reason, exc)

    def _fail_open(self, context: str, exc: BaseException) -> None:
        """Contain any unexpected failure so keyboard input is never blocked."""
        self._logger.log_fail_open(context, exc)
        with contextlib.suppress(Exception):
            self._cancel_timer()
        self._active_keycode = None
        self._core.abort()
        with contextlib.suppress(Exception):
            self._text_sink.hide_preedit()
        with contextlib.suppress(Exception):
            self._presenter.hide()


__all__ = [
    "EngineController",
    "TextSink",
    "TimerScheduler",
]
