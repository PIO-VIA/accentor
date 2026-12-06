# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point for the accent-hold IBus engine process."""

from __future__ import annotations

import argparse
import signal
import sys
from typing import Any

import gi

from accent_hold import __version__
from accent_hold.constants import APP_NAME, DBUS_BUS_NAME, DEFAULT_HOLD_MS, DEFAULT_LANGUAGE
from accent_hold.core import HoldConfig
from accent_hold.engine.dbus_bridge import ExtensionBusWatcher
from accent_hold.engine.ibus_engine import AccentHoldEngine
from accent_hold.engine.logging_utils import PrivacySafeLogger, configure_file_logger
from accent_hold.languages import default_languages_dir, load_language_pack
from accent_hold.ranking import StaticRanker

gi.require_version("IBus", "1.0")
from gi.repository import GLib, IBus  # noqa: E402 - gi.require_version must precede import


class _EngineApplication:
    """Manages IBus bus connection, factory registration, and GLib main loop."""

    def __init__(self, *, exec_by_ibus: bool, language: str, hold_ms: int) -> None:
        self._mainloop: Any = GLib.MainLoop()
        self._logger = PrivacySafeLogger(configure_file_logger())

        provider = load_language_pack(default_languages_dir() / f"{language}.toml")
        config = HoldConfig(hold_ms=hold_ms, language=provider.code)
        AccentHoldEngine.configure_factory_defaults(
            language_provider=provider,
            ranker=StaticRanker(),
            config=config,
            logger=self._logger,
        )

        self._bus: Any = IBus.Bus.new()
        self._bus.connect("disconnected", self._on_disconnected)

        self._factory: Any = IBus.Factory.new(self._bus.get_connection())
        self._factory.add_engine(APP_NAME, AccentHoldEngine.__gtype__)

        if exec_by_ibus:
            self._bus.request_name(DBUS_BUS_NAME, 0)
        else:
            component = IBus.Component.new(
                DBUS_BUS_NAME,
                "Hold-key accented character input method",
                __version__,
                "GPL-3.0-or-later",
                "PIO",
                "https://github.com/PIO-VIA/accent-hold",
                "",
                APP_NAME,
            )
            engine_desc = IBus.EngineDesc.new(
                APP_NAME,
                "Accent Hold",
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
            on_available=AccentHoldEngine.set_external_presenter,
            on_unavailable=lambda: AccentHoldEngine.set_external_presenter(None),
            on_variant_clicked=AccentHoldEngine.dispatch_variant_clicked,
            logger=self._logger,
        )
        self._watcher.start()

        self._logger.log_lifecycle("engine_started", state="idle")

    def _on_disconnected(self, _bus: Any) -> None:
        self._logger.log_lifecycle("bus_disconnected", state="idle")
        self._watcher.stop()
        self._mainloop.quit()

    def run(self) -> None:
        """Start the GLib event loop until SIGINT/SIGTERM or IBus disconnect."""
        try:
            self._mainloop.run()
        finally:
            self._watcher.stop()

    def quit(self) -> None:
        """Quit the GLib event loop gracefully."""
        if self._mainloop.is_running():
            self._mainloop.quit()


def main(argv: list[str] | None = None) -> int:
    """Parse CLI flags and start the IBus engine."""
    parser = argparse.ArgumentParser(description="accent-hold IBus input method engine")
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
