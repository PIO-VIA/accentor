# SPDX-License-Identifier: GPL-3.0-or-later
"""Live GSettings configuration reader for the Accentor IBus engine (ADR 0011).

Degrades gracefully to defaults if the compiled GSettings schema is not yet installed.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import gi

from accentor.constants import (
    DEFAULT_EMOJI_ENABLED,
    DEFAULT_EMOJI_KEY,
    DEFAULT_EMOJI_TRIGGER,
    DEFAULT_HOLD_MS,
    DEFAULT_LANGUAGE,
    EXTENSION_UUID,
    GSETTINGS_SCHEMA_ID,
    MAX_HOLD_MS,
    MIN_HOLD_MS,
    VALID_EMOJI_KEYS,
    VALID_EMOJI_TRIGGERS,
)
from accentor.core import HoldConfig, LanguageProvider
from accentor.engine.logging_utils import PrivacySafeLogger
from accentor.languages import LanguagePackError, resolve_language_pack

gi.require_version("Gio", "2.0")
from gi.repository import Gio  # noqa: E402 - gi.require_version must precede import


def clamp_hold_ms(value: int) -> int:
    """Clamp hold threshold within valid bounds."""
    return max(MIN_HOLD_MS, min(MAX_HOLD_MS, int(value)))


def _candidate_schema_dirs() -> tuple[Path, ...]:
    home = Path.home()
    return (
        home / ".local" / "share" / "gnome-shell" / "extensions" / EXTENSION_UUID / "schemas",
        home / ".local" / "share" / "glib-2.0" / "schemas",
        Path(__file__).resolve().parents[3] / "data" / "schemas",
    )


def _open_gsettings() -> Any | None:
    """Open ``io.github.pio_via.Accentor`` from default or local compiled schema directories."""
    default_source = Gio.SettingsSchemaSource.get_default()
    if default_source is not None:
        schema = default_source.lookup(GSETTINGS_SCHEMA_ID, True)
        if schema is not None:
            return Gio.Settings.new_full(schema, None, None)

    for directory in _candidate_schema_dirs():
        if not (directory / "gschemas.compiled").is_file():
            continue
        try:
            source = Gio.SettingsSchemaSource.new_from_directory(
                str(directory),
                default_source,
                False,
            )
            schema = source.lookup(GSETTINGS_SCHEMA_ID, True)
            if schema is not None:
                return Gio.Settings.new_full(schema, None, None)
        except Exception:  # noqa: S112 - try next compiled schema directory on lookup error
            continue
    return None


class GSettingsMonitor:
    """Watches GSettings keys (``hold-ms``, ``language``) and triggers live engine updates."""

    def __init__(
        self,
        *,
        on_change: Callable[[LanguageProvider, HoldConfig], None],
        logger: PrivacySafeLogger,
        fallback_language: str = DEFAULT_LANGUAGE,
        fallback_hold_ms: int = DEFAULT_HOLD_MS,
    ) -> None:
        self._on_change = on_change
        self._logger = logger
        self._fallback_language = fallback_language
        self._fallback_hold_ms = clamp_hold_ms(fallback_hold_ms)
        self._settings: Any = _open_gsettings()
        self._handler_ids: list[int] = []

    @property
    def active(self) -> bool:
        """Whether a compiled GSettings schema was found and attached."""
        return self._settings is not None

    def load_initial(self) -> tuple[LanguageProvider, HoldConfig]:
        """Read initial provider and HoldConfig from GSettings (or CLI/default fallback)."""
        hold_ms = self._fallback_hold_ms
        language = self._fallback_language
        emoji_enabled = DEFAULT_EMOJI_ENABLED
        emoji_trigger = DEFAULT_EMOJI_TRIGGER
        emoji_key = DEFAULT_EMOJI_KEY

        if self._settings is not None:
            hold_ms = clamp_hold_ms(self._settings.get_int("hold-ms"))
            configured_lang = str(self._settings.get_string("language")).strip()
            if configured_lang:
                language = configured_lang
            schema = self._settings.props.settings_schema
            if schema is not None and schema.has_key("emoji-enabled"):
                emoji_enabled = bool(self._settings.get_boolean("emoji-enabled"))
            if schema is not None and schema.has_key("emoji-trigger"):
                raw_trigger = str(self._settings.get_string("emoji-trigger")).strip()
                if raw_trigger in VALID_EMOJI_TRIGGERS:
                    emoji_trigger = raw_trigger
            if schema is not None and schema.has_key("emoji-key"):
                raw_key = str(self._settings.get_string("emoji-key")).strip()
                if raw_key in VALID_EMOJI_KEYS:
                    emoji_key = raw_key

        try:
            provider = resolve_language_pack(language)
        except LanguagePackError as exc:
            self._logger.log_fail_open("gsettings_load_language", exc)
            provider = resolve_language_pack(self._fallback_language)

        return provider, HoldConfig(
            hold_ms=hold_ms,
            language=provider.code,
            emoji_enabled=emoji_enabled,
            emoji_trigger=emoji_trigger,
            emoji_key=emoji_key,
        )

    def start(self) -> None:
        """Subscribe to live GSettings key changes."""
        if self._settings is None or self._handler_ids:
            return
        schema = self._settings.props.settings_schema
        keys = ["hold-ms", "language"]
        for optional_key in ("emoji-enabled", "emoji-trigger", "emoji-key"):
            if schema is not None and schema.has_key(optional_key):
                keys.append(optional_key)
        for key in keys:
            hid = int(self._settings.connect(f"changed::{key}", self._on_setting_changed))
            self._handler_ids.append(hid)

    def stop(self) -> None:
        """Disconnect GSettings signal handlers cleanly."""
        if self._settings is not None:
            for hid in self._handler_ids:
                self._settings.disconnect(hid)
        self._handler_ids.clear()

    def _on_setting_changed(self, _settings: Any, _key: str) -> None:
        try:
            provider, config = self.load_initial()
            self._on_change(provider, config)
        except Exception as exc:
            self._logger.log_fail_open("gsettings_reload", exc)


__all__ = [
    "GSettingsMonitor",
    "clamp_hold_ms",
]
