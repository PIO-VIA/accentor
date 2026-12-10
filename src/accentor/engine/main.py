# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point for the Accentor IBus engine process."""

from __future__ import annotations

import argparse
import signal
import sys
from typing import Any

import gi

from accentor import __version__
from accentor.constants import APP_NAME, DBUS_BUS_NAME, DEFAULT_HOLD_MS, DEFAULT_LANGUAGE
from accentor.engine.dbus_bridge import ExtensionBusWatcher
from accentor.engine.ibus_engine import AccentorEngine
from accentor.engine.logging_utils import PrivacySafeLogger, configure_file_logger
from accentor.engine.settings import GSettingsMonitor
from accentor.ranking import StaticRanker

gi.require_version("IBus", "1.0")
from gi.repository import GLib, IBus  # noqa: E402 - gi.require_version must precede import


class _EngineApplication:
    """Manages IBus bus connection, factory registration, and GLib main loop."""

    def __init__(self, *, exec_by_ibus: bool, language: str, hold_ms: int) -> None:
        self._mainloop: Any = GLib.MainLoop()
        self._logger = PrivacySafeLogger(configure_file_logger())

        self._settings_monitor = GSettingsMonitor(
            on_change=lambda prov, cfg: AccentorEngine.reconfigure_all(
                language_provider=prov,
                config=cfg,
            ),
            logger=self._logger,
            fallback_language=language,
            fallback_hold_ms=hold_ms,
        )
        provider, config = self._settings_monitor.load_initial()
        AccentorEngine.configure_factory_defaults(
            language_provider=provider,
            ranker=StaticRanker(),
            config=config,
            logger=self._logger,
        )
        self._settings_monitor.start()

        self._bus: Any = IBus.Bus.new()
        self._bus.connect("disconnected", self._on_disconnected)

        self._factory: Any = IBus.Factory.new(self._bus.get_connection())
        self._factory.add_engine(APP_NAME, AccentorEngine.__gtype__)

        if exec_by_ibus:
            self._bus.request_name(DBUS_BUS_NAME, 0)
        else:
            component = IBus.Component.new(
                DBUS_BUS_NAME,
                "Hold-key accented character input method",
                __version__,
                "GPL-3.0-or-later",
                "PIO",
                "https://github.com/PIO-VIA/accentor",
                "",
                APP_NAME,
            )
            engine_desc = IBus.EngineDesc.new(
                APP_NAME,
                "Accentor",
                "Hold keys to pick accented variants",
                provider.code,
                "GPL-3.0-or-later",
                "PIO",
                "input-keyboard",
                "default",
            )
            component.add_engine(engine_desc)
            self._bus.register_component(component)

        self._watcher = ExtensionBusWatcher(
            on_available=AccentorEngine.set_external_presenter,
            on_unavailable=lambda: AccentorEngine.set_external_presenter(None),
            on_variant_clicked=AccentorEngine.dispatch_variant_clicked,
            on_emoji_picked=AccentorEngine.dispatch_emoji_picked,
            on_emoji_closed=AccentorEngine.dispatch_emoji_closed,
            logger=self._logger,
        )
        self._watcher.start()

        self._logger.log_lifecycle("engine_started", state="idle")

    def _on_disconnected(self, _bus: Any) -> None:
        self._logger.log_lifecycle("bus_disconnected", state="idle")
        self._settings_monitor.stop()
        self._watcher.stop()
        self._mainloop.quit()

    def run(self) -> None:
        """Start the GLib event loop until SIGINT/SIGTERM or IBus disconnect."""
        try:
            self._mainloop.run()
        finally:
            self._settings_monitor.stop()
            self._watcher.stop()

    def quit(self) -> None:
        """Quit the GLib event loop gracefully."""
        if self._mainloop.is_running():
            self._mainloop.quit()


def main(argv: list[str] | None = None) -> int:
    """Parse CLI flags and start the IBus engine."""
    parser = argparse.ArgumentParser(description="Accentor IBus input method engine")
    parser.add_argument(
        "--ibus",
        action="store_true",
        help="Executed by ibus-daemon (request well-known D-Bus component name).",
    )
    parser.add_argument(
        "--language",
        default=DEFAULT_LANGUAGE,
        help=f"Language pack code to load (default: {DEFAULT_LANGUAGE}).",
    )
    parser.add_argument(
        "--hold-ms",
        type=int,
        default=DEFAULT_HOLD_MS,
        help=f"Hold threshold in milliseconds (default: {DEFAULT_HOLD_MS}).",
    )
    args = parser.parse_args(argv)

    IBus.init()
    app = _EngineApplication(
        exec_by_ibus=args.ibus,
        language=args.language,
        hold_ms=args.hold_ms,
    )

    def _handle_signal(_signum: int, _frame: Any) -> None:
        app.quit()

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
