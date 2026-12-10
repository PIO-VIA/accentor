# SPDX-License-Identifier: GPL-3.0-or-later
"""Non-blocking D-Bus PopupPresenter with automatic fallback hook (ADR 0010)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Protocol

from accentor.constants import DBUS_INTERFACE
from accentor.core.config import CursorRect
from accentor.engine.logging_utils import PrivacySafeLogger

# Sentinel coordinates transmitted when the input framework has not reported a cursor rect.
NO_CURSOR_RECT = (-1, -1, 0, 0)


class DBusTransport(Protocol):
    """Asynchronous, non-blocking transport sending popup commands over session D-Bus."""

    def call_show(
        self,
        variants: Sequence[str],
        selected: int,
        x: int,
        y: int,
        w: int,
        h: int,
    ) -> None:
        """Asynchronously invoke ``Show(as, i, i, i, i, i)`` on the GNOME extension."""
        ...

    def call_select(self, index: int) -> None:
        """Asynchronously invoke ``Select(i)`` on the GNOME extension."""
        ...

    def call_hide(self) -> None:
        """Asynchronously invoke ``Hide()`` on the GNOME extension."""
        ...

    def call_show_emoji(self, x: int, y: int, w: int, h: int) -> None:
        """Asynchronously invoke ``ShowEmoji(i, i, i, i)`` on the GNOME extension."""
        ...

    def call_hide_emoji(self) -> None:
        """Asynchronously invoke ``HideEmoji()`` on the GNOME extension."""
        ...

    def call_emoji_key(self, action: str, text: str) -> None:
        """Asynchronously invoke ``EmojiKey(s, s)`` on the GNOME extension."""
        ...


class DBusPresenter:
    """PopupPresenter forwarding UI commands to the GNOME Shell extension over session D-Bus.

    Never blocks the key-handling path. Any transport failure logs a sanitized error
    and invokes ``on_failure`` so the engine automatically switches back to NativePresenter.
    """

    __slots__ = ("_logger", "_on_failure", "_transport")

    def __init__(
        self,
        transport: DBusTransport,
        *,
        on_failure: Callable[[], None] | None = None,
        logger: PrivacySafeLogger | None = None,
    ) -> None:
        self._transport = transport
        self._on_failure = on_failure
        self._logger = logger if logger is not None else PrivacySafeLogger()

    def show(self, variants: Sequence[str], selected: int, anchor: CursorRect | None) -> None:
        """Display ``variants`` near ``anchor`` via the GNOME Shell extension."""
        x, y, w, h = (
            (anchor.x, anchor.y, anchor.w, anchor.h) if anchor is not None else NO_CURSOR_RECT
        )
        try:
            self._transport.call_show(tuple(variants), selected, x, y, w, h)
        except Exception as exc:
            self._handle_failure("dbus_show", exc)

    def select(self, index: int) -> None:
        """Update highlighted variant index in the GNOME Shell extension."""
        try:
            self._transport.call_select(index)
        except Exception as exc:
            self._handle_failure("dbus_select", exc)

    def hide(self) -> None:
        """Hide the GNOME Shell extension popup."""
        try:
            self._transport.call_hide()
        except Exception as exc:
            self._handle_failure("dbus_hide", exc)

    def show_emoji(self, anchor: CursorRect | None) -> None:
        """Display the Android-style emoji board near ``anchor``."""
        x, y, w, h = (
            (anchor.x, anchor.y, anchor.w, anchor.h) if anchor is not None else NO_CURSOR_RECT
        )
        try:
            self._transport.call_show_emoji(x, y, w, h)
        except Exception as exc:
            self._handle_failure("dbus_show_emoji", exc)

    def hide_emoji(self) -> None:
        """Hide the GNOME Shell extension emoji board."""
        try:
            self._transport.call_hide_emoji()
        except Exception as exc:
            self._handle_failure("dbus_hide_emoji", exc)

    def send_emoji_key(self, action: str, text: str = "") -> None:
        """Forward keyboard navigation or live search input to the emoji board."""
        try:
            self._transport.call_emoji_key(action, text)
        except Exception as exc:
            self._handle_failure("dbus_emoji_key", exc)

    def _handle_failure(self, context: str, exc: BaseException) -> None:
        self._logger.log_fail_open(context, exc)
        if self._on_failure is not None:
            self._on_failure()


def default_dbus_xml_path() -> Path:
    """Return the path to the shared D-Bus XML (source tree, user share, or ``/usr/share``)."""
    repo_path = Path(__file__).resolve().parents[3] / "data" / "dbus" / f"{DBUS_INTERFACE}.xml"
    if repo_path.is_file():
        return repo_path
    user_path = Path.home() / ".local" / "share" / "accentor" / "dbus" / f"{DBUS_INTERFACE}.xml"
    if user_path.is_file():
        return user_path
    return Path("/usr/share/accentor/dbus") / f"{DBUS_INTERFACE}.xml"


def load_dbus_interface_xml(path: Path | None = None) -> str:
    """Read the shared D-Bus interface XML used by both engine and GNOME extension."""
    target = path if path is not None else default_dbus_xml_path()
    return target.read_text(encoding="utf-8")


__all__ = [
    "NO_CURSOR_RECT",
    "DBusPresenter",
    "DBusTransport",
    "default_dbus_xml_path",
    "load_dbus_interface_xml",
]
