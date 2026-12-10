# SPDX-License-Identifier: GPL-3.0-or-later
"""PyGObject IBus.Engine adapter bridging live IBus 1.5 events to EngineController.

All IBus API calls in this module were verified by live introspection against
IBus 1.5.34-rc2 / PyGObject 3.56.2 on Ubuntu 26.04 LTS.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any, ClassVar
from weakref import WeakSet

import gi

from accentor.constants import DEFAULT_HOLD_MS, DEFAULT_LANGUAGE, MAX_VARIANTS_PER_KEY
from accentor.core import HoldConfig, HoldCore, LanguageProvider, PopupPresenter, Ranker
from accentor.engine.controller import EngineController
from accentor.engine.logging_utils import PrivacySafeLogger, configure_file_logger
from accentor.engine.native_presenter import NativePresenter
from accentor.languages import resolve_language_pack
from accentor.ranking import StaticRanker

gi.require_version("IBus", "1.0")
from gi.repository import GLib, IBus  # noqa: E402 - gi.require_version must precede import


class GLibTimerScheduler:
    """TimerScheduler backed by ``GLib.timeout_add`` and ``GLib.source_remove``."""

    def schedule(self, delay_ms: int, callback: Callable[[], bool]) -> int:
        """Schedule a one-shot callback on the GLib main loop."""
        return int(GLib.timeout_add(delay_ms, callback))

    def cancel(self, timer_id: int) -> None:
        """Cancel a pending GLib timer source."""
        GLib.source_remove(timer_id)


class IBusTextSink:
    """TextSink delegating preedit and commit calls to a live ``IBus.Engine``."""

    __slots__ = ("_engine",)

    def __init__(self, engine: IBus.Engine) -> None:
        self._engine = engine

    def update_preedit(self, text: str) -> None:
        """Show underlined provisional text using non-deprecated ``IBus.Attribute.new``."""
        ibus_text = IBus.Text.new_from_string(text)
        attrs = IBus.AttrList()
        attrs.append(
            IBus.Attribute.new(
                IBus.AttrType.UNDERLINE,
                IBus.AttrUnderline.SINGLE,
                0,
                len(text),
            )
        )
        ibus_text.set_attributes(attrs)
        self._engine.update_preedit_text_with_mode(
            ibus_text,
            len(text),
            True,
            IBus.PreeditFocusMode.CLEAR,
        )

    def hide_preedit(self) -> None:
        """Clear and hide provisional preedit text."""
        self._engine.hide_preedit_text()

    def commit_text(self, text: str) -> None:
        """Commit final text into the focused Wayland/X11 client."""
        self._engine.commit_text(IBus.Text.new_from_string(text))


class IBusLookupSink:
    """LookupSink backed by a horizontal ``IBus.LookupTable`` with 1..9 digit labels."""

    __slots__ = ("_engine", "_table")

    def __init__(self, engine: IBus.Engine) -> None:
        self._engine = engine
        self._table: Any = IBus.LookupTable.new(MAX_VARIANTS_PER_KEY, 0, True, True)
        self._table.set_orientation(IBus.Orientation.HORIZONTAL)

    def show_lookup(self, variants: Sequence[str], selected: int) -> None:
        """Populate labels 1..n and candidate variants, then display the lookup table."""
        self._table.clear()
        self._table.set_page_size(max(1, len(variants)))
        for idx, variant in enumerate(variants, start=1):
            self._table.append_label(IBus.Text.new_from_string(str(idx)))
            self._table.append_candidate(IBus.Text.new_from_string(variant))
        self._table.set_cursor_pos(selected)
        self._engine.update_lookup_table(self._table, True)

    def select_lookup(self, index: int) -> None:
        """Move the active cursor in the visible lookup table."""
        self._table.set_cursor_pos(index)
        self._engine.update_lookup_table(self._table, True)

    def hide_lookup(self) -> None:
        """Hide and clear the lookup table."""
        self._table.clear()
        self._engine.hide_lookup_table()


def _load_default_provider(language: str = DEFAULT_LANGUAGE) -> LanguageProvider:
    return resolve_language_pack(language)


class AccentorEngine(IBus.Engine):
    """Concrete ``IBus.Engine`` subclass instantiated by ``IBus.Factory``."""

    __gtype_name__ = "AccentorEngine"

    # Shared dependencies configured by main.py before the factory spawns engines.
    _shared_provider: LanguageProvider | None = None
    _shared_ranker: Ranker | None = None
    _shared_config: HoldConfig | None = None
    _shared_logger: PrivacySafeLogger | None = None
    _external_presenter: PopupPresenter | None = None
    _instances: ClassVar[WeakSet[AccentorEngine]] = WeakSet()

    @classmethod
    def configure_factory_defaults(
        cls,
        *,
        language_provider: LanguageProvider,
        ranker: Ranker,
        config: HoldConfig,
        logger: PrivacySafeLogger,
    ) -> None:
        """Inject shared read-only dependencies used when ``IBus.Factory`` constructs engines."""
        cls._shared_provider = language_provider
        cls._shared_ranker = ranker
        cls._shared_config = config
        cls._shared_logger = logger

    @classmethod
    def set_external_presenter(cls, presenter: PopupPresenter | None) -> None:
        """Switch all live engines to an external presenter (or back to NativePresenter if None)."""
        cls._external_presenter = presenter
        for instance in list(cls._instances):
            target = presenter if presenter is not None else instance._native_presenter
            instance._controller.set_presenter(target)

    @classmethod
    def reconfigure_all(
        cls,
        *,
        language_provider: LanguageProvider,
        config: HoldConfig,
    ) -> None:
        """Update shared defaults and reconfigure all live engine instances in place."""
        cls._shared_provider = language_provider
        cls._shared_config = config
        for instance in list(cls._instances):
            instance._controller.reconfigure(
                language_provider=language_provider,
                config=config,
            )

    @classmethod
    def dispatch_variant_clicked(cls, index: int) -> None:
        """Route a D-Bus ``VariantClicked`` signal to active engine instances."""
        for instance in list(cls._instances):
            instance._controller.on_variant_clicked(index)

    @classmethod
    def dispatch_emoji_picked(cls, emoji: str) -> None:
        """Route a D-Bus ``EmojiPicked`` signal to active engine instances."""
        for instance in list(cls._instances):
            instance._controller.on_emoji_picked(emoji)

    @classmethod
    def dispatch_emoji_closed(cls) -> None:
        """Route a D-Bus ``EmojiClosed`` signal to active engine instances."""
        for instance in list(cls._instances):
            instance._controller.on_emoji_closed()

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        provider = self._shared_provider or _load_default_provider()
        ranker = self._shared_ranker or StaticRanker()
        config = self._shared_config or HoldConfig(
            hold_ms=DEFAULT_HOLD_MS,
            language=provider.code,
        )
        logger = self._shared_logger or PrivacySafeLogger(configure_file_logger())

        core = HoldCore(language_provider=provider, ranker=ranker, config=config)
        text_sink = IBusTextSink(self)
        native_presenter = NativePresenter(IBusLookupSink(self))
        self._native_presenter: PopupPresenter = native_presenter
        active_presenter = (
            self._external_presenter
            if self._external_presenter is not None
            else self._native_presenter
        )
        scheduler = GLibTimerScheduler()

        self._controller = EngineController(
            core=core,
            text_sink=text_sink,
            presenter=active_presenter,
            scheduler=scheduler,
            logger=logger,
        )
        native_presenter.set_emoji_picked_callback(self._controller.on_emoji_picked)
        self._instances.add(self)

    @property
    def controller(self) -> EngineController:
        """Expose controller for presenter hot-swapping (Phase 4 D-Bus integration)."""
        return self._controller

    def do_process_key_event(self, keyval: int, keycode: int, state: int) -> bool:
        """Handle incoming IBus key events (delegated with fail-open to EngineController)."""
        unicode_char = str(IBus.keyval_to_unicode(keyval))
        return self._controller.process_key_event(keyval, keycode, state, unicode_char)

    def do_set_cursor_location(self, x: int, y: int, w: int, h: int) -> None:
        """Store text cursor rectangle reported by the client application."""
        self._controller.on_cursor_location(x, y, w, h)

    def do_candidate_clicked(self, index: int, button: int, state: int) -> None:
        """Commit clicked variant when the user clicks in the native LookupTable."""
        del button, state
        self._controller.on_variant_clicked(index)

    def do_focus_out(self) -> None:
        """Clean up pending preedit, timers, and popups on focus loss."""
        self._controller.on_focus_out()

    def do_reset(self) -> None:
        """Clean up state on IBus reset."""
        self._controller.on_reset()

    def do_disable(self) -> None:
        """Clean up state when the user switches away from Accentor."""
        self._controller.on_disable()

    def do_destroy(self) -> None:
        """Clean up state and unregister instance when IBus destroys this engine."""
        self._controller.on_disable()
        self._instances.discard(self)
        super().do_destroy()


__all__ = [
    "AccentorEngine",
    "GLibTimerScheduler",
    "IBusLookupSink",
    "IBusTextSink",
]
