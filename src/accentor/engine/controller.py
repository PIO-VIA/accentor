# SPDX-License-Identifier: GPL-3.0-or-later
"""Testable, fail-open controller bridging IBus events, GLib timer, HoldCore, and presenters."""

from __future__ import annotations

import contextlib
import time
from collections.abc import Callable
from typing import Protocol

from accentor.constants import DEFAULT_EMOJI_KEY, EMOJI_TRIGGER_HOLD, EMOJI_TRIGGER_TAP
from accentor.core.actions import Actions, Commit, Hide, Preedit, Select, Show
from accentor.core.config import CursorRect, HoldConfig
from accentor.core.hold import HoldCore, State
from accentor.core.protocols import EmojiPresenter, LanguageProvider, PopupPresenter
from accentor.engine.keymap import (
    EMOJI_KEY_BINDINGS,
    KEYVAL_BACKSPACE,
    KEYVAL_DOWN,
    KEYVAL_ESCAPE,
    KEYVAL_KP_DOWN,
    KEYVAL_KP_ENTER,
    KEYVAL_KP_LEFT,
    KEYVAL_KP_RIGHT,
    KEYVAL_KP_UP,
    KEYVAL_LEFT,
    KEYVAL_RETURN,
    KEYVAL_RIGHT,
    KEYVAL_TAB,
    KEYVAL_UP,
    MOD_RELEASE,
    MODIFIER_KEYVALS,
    SHORTCUT_MODIFIERS,
    translate_key_event,
)
from accentor.engine.logging_utils import PrivacySafeLogger
from accentor.engine.native_presenter import NativePresenter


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
        "_alt_contaminated",
        "_alt_down",
        "_alt_opened_emoji",
        "_core",
        "_cursor_rect",
        "_emoji_open",
        "_emoji_search_len",
        "_emoji_timer_id",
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
        self._emoji_timer_id: int | None = None
        self._alt_down: bool = False
        self._alt_contaminated: bool = False
        self._alt_opened_emoji: bool = False
        self._emoji_open: bool = False
        self._emoji_search_len: int = 0

    @property
    def emoji_open(self) -> bool:
        """Whether the Android-style emoji board is currently open."""
        return self._emoji_open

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
        if self._emoji_open:
            self._close_emoji_board()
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
            emoji_handled = self._process_emoji_key_event(keyval, state, unicode_char)
            if emoji_handled is not None:
                handled = emoji_handled
                return handled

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
                state="emoji" if self._emoji_open else self._core.state.value,
            )

    def on_emoji_timeout(self) -> bool:
        """One-shot timer firing when Left Alt has been held cleanly for ``hold_ms``."""
        self._emoji_timer_id = None
        try:
            cfg = self._core.config
            if (
                cfg.emoji_enabled
                and cfg.emoji_trigger == EMOJI_TRIGGER_HOLD
                and self._alt_down
                and not self._alt_contaminated
                and not self._emoji_open
                and self._core.state is State.IDLE
            ):
                self._alt_opened_emoji = True
                self._open_emoji_board()
        except Exception as exc:
            self._fail_open("emoji_timeout", exc)
        return False

    def on_emoji_picked(self, emoji: str) -> None:
        """Commit an emoji selected from the board while keeping the board open for multi-insert."""
        try:
            if not emoji:
                return
            self._text_sink.commit_text(emoji)
            self._logger.log_lifecycle("emoji_picked", state="emoji")
        except Exception as exc:
            self._fail_open("emoji_picked", exc)

    def on_emoji_closed(self) -> None:
        """Sync engine state when the user dismisses the emoji board via its UI close button."""
        self._emoji_open = False
        self._alt_opened_emoji = False
        self._emoji_search_len = 0
        self._logger.log_lifecycle("emoji_closed", state=self._core.state.value)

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
            if self._emoji_open and isinstance(self._presenter, NativePresenter):
                self._presenter.pick_emoji_at(index)
                return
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
            self._cancel_emoji_timer()
            self._reset_alt_tracking()
            if self._emoji_open:
                self._close_emoji_board()
            self._active_keycode = None
            cleanup = self._core.reconfigure(
                language_provider=language_provider,
                config=config,
            )
            self._apply_actions(cleanup)
            self._logger.log_lifecycle("reconfigured", state=self._core.state.value)
        except Exception as exc:
            self._fail_open("reconfigure", exc)

    def _active_emoji_presenter(self) -> EmojiPresenter | None:
        if isinstance(self._presenter, EmojiPresenter):
            return self._presenter
        return None

    def _cancel_emoji_timer(self) -> None:
        if self._emoji_timer_id is not None:
            timer_id = self._emoji_timer_id
            self._emoji_timer_id = None
            self._scheduler.cancel(timer_id)

    def _reset_alt_tracking(self) -> None:
        self._alt_down = False
        self._alt_contaminated = False
        self._alt_opened_emoji = False

    def _open_emoji_board(self) -> None:
        emoji_presenter = self._active_emoji_presenter()
        if emoji_presenter is None:
            return
        self._emoji_open = True
        self._emoji_search_len = 0
        emoji_presenter.show_emoji(self._cursor_rect)
        self._logger.log_lifecycle("emoji_open", state="emoji")

    def _close_emoji_board(self) -> None:
        was_open = self._emoji_open
        self._emoji_open = False
        self._alt_opened_emoji = False
        self._emoji_search_len = 0
        if was_open:
            emoji_presenter = self._active_emoji_presenter()
            if emoji_presenter is not None:
                emoji_presenter.hide_emoji()
            self._logger.log_lifecycle("emoji_close", state=self._core.state.value)

    def _emoji_binding(self) -> tuple[frozenset[int], int]:
        return EMOJI_KEY_BINDINGS.get(
            self._core.config.emoji_key,
            EMOJI_KEY_BINDINGS[DEFAULT_EMOJI_KEY],
        )

    def _process_emoji_key_event(
        self,
        keyval: int,
        state: int,
        unicode_char: str,
    ) -> bool | None:
        """Handle configurable emoji trigger key and open emoji board navigation.

        Returns ``True``/``False`` when the event is completely handled here, or
        ``None`` to continue normal accent-hold processing.
        """
        is_release = bool(state & MOD_RELEASE)
        trigger_keyvals, own_mod_mask = self._emoji_binding()
        is_trigger_key = keyval in trigger_keyvals
        is_modifier_trigger = own_mod_mask != 0
        other_shortcut_mods = SHORTCUT_MODIFIERS & ~own_mod_mask

        if self._emoji_open:
            return self._handle_key_while_emoji_open(
                keyval,
                state,
                unicode_char,
                is_release,
                is_trigger_key=is_trigger_key,
                is_modifier_trigger=is_modifier_trigger,
                other_shortcut_mods=other_shortcut_mods,
            )

        if is_trigger_key:
            cfg = self._core.config
            if not is_release:
                if (
                    cfg.emoji_enabled
                    and self._core.state is State.IDLE
                    and not (state & other_shortcut_mods)
                    and self._active_emoji_presenter() is not None
                    and not self._alt_down
                ):
                    self._alt_down = True
                    self._alt_contaminated = False
                    if cfg.emoji_trigger == EMOJI_TRIGGER_HOLD:
                        self._emoji_timer_id = self._scheduler.schedule(
                            cfg.hold_ms,
                            self.on_emoji_timeout,
                        )
                    elif not is_modifier_trigger:
                        # Non-modifier key (Menu/F9/F12) in tap mode: swallow press cleanly.
                        return True
                return not is_modifier_trigger and self._alt_down

            # Trigger key released while board is closed.
            self._cancel_emoji_timer()
            was_clean = self._alt_down and not self._alt_contaminated
            self._reset_alt_tracking()
            if (
                was_clean
                and cfg.emoji_enabled
                and cfg.emoji_trigger == EMOJI_TRIGGER_TAP
                and self._core.state is State.IDLE
            ):
                self._open_emoji_board()
                return not is_modifier_trigger
            return False

        # Any other key press while trigger key is held cancels it (preserves Alt+Tab/Ctrl+C).
        if self._alt_down and not is_release:
            self._alt_contaminated = True
            self._cancel_emoji_timer()

        return None

    def _handle_key_while_emoji_open(
        self,
        keyval: int,
        state: int,
        unicode_char: str,
        is_release: bool,
        *,
        is_trigger_key: bool,
        is_modifier_trigger: bool,
        other_shortcut_mods: int,
    ) -> bool:
        if is_trigger_key:
            if is_release:
                self._alt_down = False
                self._alt_contaminated = False
                self._alt_opened_emoji = False
                return not is_modifier_trigger
            if self._alt_opened_emoji:
                # Ignore hardware auto-repeat of the trigger hold that just opened the board.
                return not is_modifier_trigger
            self._close_emoji_board()
            return not is_modifier_trigger

        if keyval in MODIFIER_KEYVALS or is_release:
            return False

        if state & other_shortcut_mods:
            self._close_emoji_board()
            return False

        if keyval == KEYVAL_ESCAPE:
            self._close_emoji_board()
            return True

        emoji_presenter = self._active_emoji_presenter()
        if emoji_presenter is None:
            self._emoji_open = False
            return False

        nav_actions = {
            KEYVAL_LEFT: "left",
            KEYVAL_KP_LEFT: "left",
            KEYVAL_RIGHT: "right",
            KEYVAL_KP_RIGHT: "right",
            KEYVAL_UP: "up",
            KEYVAL_KP_UP: "up",
            KEYVAL_DOWN: "down",
            KEYVAL_KP_DOWN: "down",
            KEYVAL_RETURN: "return",
            KEYVAL_KP_ENTER: "return",
            KEYVAL_TAB: "tab",
        }
        action = nav_actions.get(keyval)
        if action is not None:
            emoji_presenter.send_emoji_key(action)
            return True

        if keyval == KEYVAL_BACKSPACE:
            if self._emoji_search_len > 0:
                self._emoji_search_len -= 1
                emoji_presenter.send_emoji_key("backspace")
                return True
            return False

        if (
            len(unicode_char) == 1
            and unicode_char.isprintable()
            and not (state & SHORTCUT_MODIFIERS)
        ):
            self._emoji_search_len += 1
            emoji_presenter.send_emoji_key("char", unicode_char)
            return True

        return False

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
            self._cancel_emoji_timer()
            self._reset_alt_tracking()
            if self._emoji_open:
                self._close_emoji_board()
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
        with contextlib.suppress(Exception):
            self._cancel_emoji_timer()
        self._reset_alt_tracking()
        was_emoji = self._emoji_open
        self._emoji_open = False
        self._emoji_search_len = 0
        self._active_keycode = None
        self._core.abort()
        with contextlib.suppress(Exception):
            self._text_sink.hide_preedit()
        with contextlib.suppress(Exception):
            self._presenter.hide()
        if was_emoji:
            emoji_presenter = self._active_emoji_presenter()
            if emoji_presenter is not None:
                with contextlib.suppress(Exception):
                    emoji_presenter.hide_emoji()


__all__ = [
    "EngineController",
    "TextSink",
    "TimerScheduler",
]
