# SPDX-License-Identifier: GPL-3.0-or-later
"""PyGObject GDBus client and bus-name watcher connecting to the GNOME Shell extension.

Uses strictly asynchronous GDBus calls (never blocking on the key-handling path)
and automatically falls back to NativePresenter whenever the extension vanishes
or exposes an incompatible InterfaceVersion.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import gi

from accentor.constants import (
    DBUS_INTERFACE,
    DBUS_INTERFACE_VERSION,
    DBUS_OBJECT_PATH,
    DBUS_POPUP_BUS_NAME,
)
from accentor.core.protocols import PopupPresenter
from accentor.engine.dbus_presenter import DBusPresenter, load_dbus_interface_xml
from accentor.engine.logging_utils import PrivacySafeLogger

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib  # noqa: E402 - gi.require_version must precede import

_DBUS_CALL_TIMEOUT_MS = 500


class GioDBusTransport:
    """Asynchronous GDBus transport wrapping a live ``Gio.DBusProxy``."""

    __slots__ = ("_logger", "_on_failure", "_proxy")

    def __init__(
        self,
        proxy: Any,
        *,
        on_failure: Callable[[], None],
        logger: PrivacySafeLogger,
    ) -> None:
        self._proxy = proxy
        self._on_failure = on_failure
        self._logger = logger

    def call_show(
        self,
        variants: Sequence[str],
        selected: int,
        x: int,
        y: int,
        w: int,
        h: int,
    ) -> None:
        """Send non-blocking ``Show`` call to the GNOME Shell extension."""
        params = GLib.Variant("(asiiiii)", (list(variants), int(selected), x, y, w, h))
        self._invoke_async("Show", params)

    def call_select(self, index: int) -> None:
        """Send non-blocking ``Select`` call to the GNOME Shell extension."""
        params = GLib.Variant("(i)", (int(index),))
        self._invoke_async("Select", params)

    def call_hide(self) -> None:
        """Send non-blocking ``Hide`` call to the GNOME Shell extension."""
        self._invoke_async("Hide", None)

    def call_show_emoji(self, x: int, y: int, w: int, h: int) -> None:
        """Send non-blocking ``ShowEmoji`` call to the GNOME Shell extension."""
        params = GLib.Variant("(iiii)", (x, y, w, h))
        self._invoke_async("ShowEmoji", params)

    def call_hide_emoji(self) -> None:
        """Send non-blocking ``HideEmoji`` call to the GNOME Shell extension."""
        self._invoke_async("HideEmoji", None)

    def call_emoji_key(self, action: str, text: str) -> None:
        """Send non-blocking ``EmojiKey`` call to the GNOME Shell extension."""
        params = GLib.Variant("(ss)", (action, text))
        self._invoke_async("EmojiKey", params)

    def _invoke_async(self, method: str, params: Any) -> None:
        self._proxy.call(
            method,
            params,
            Gio.DBusCallFlags.NO_AUTO_START,
            _DBUS_CALL_TIMEOUT_MS,
            None,
            self._on_call_finished,
            method,
        )

    def _on_call_finished(self, proxy: Any, result: Any, method: str) -> None:
        try:
            proxy.call_finish(result)
        except Exception as exc:
            self._logger.log_fail_open(f"dbus_async_{method.lower()}", exc)
            self._on_failure()


class ExtensionBusWatcher:
    """Watches session D-Bus for the GNOME Shell extension and manages presenter availability."""

    def __init__(
        self,
        *,
        on_available: Callable[[PopupPresenter], None],
        on_unavailable: Callable[[], None],
        on_variant_clicked: Callable[[int], None],
        on_emoji_picked: Callable[[str], None] | None = None,
        on_emoji_closed: Callable[[], None] | None = None,
        logger: PrivacySafeLogger,
    ) -> None:
        self._on_available = on_available
        self._on_unavailable = on_unavailable
        self._on_variant_clicked = on_variant_clicked
        self._on_emoji_picked = on_emoji_picked
        self._on_emoji_closed = on_emoji_closed
        self._logger = logger

        self._watch_id: int = 0
        self._proxy: Any = None
        self._signal_handler_id: int = 0
        self._cancellable: Any = None

        node_info = Gio.DBusNodeInfo.new_for_xml(load_dbus_interface_xml())
        self._iface_info: Any = node_info.lookup_interface(DBUS_INTERFACE)

    def start(self) -> None:
        """Begin watching the session bus for the extension's well-known bus name."""
        if self._watch_id != 0:
            return
        self._watch_id = int(
            Gio.bus_watch_name(
                Gio.BusType.SESSION,
                DBUS_POPUP_BUS_NAME,
                Gio.BusNameWatcherFlags.NONE,
                self._on_name_appeared,
                self._on_name_vanished,
            )
        )

    def stop(self) -> None:
        """Stop watching D-Bus and clean up any active proxy or signal subscriptions."""
        self._teardown_proxy()
        if self._watch_id != 0:
            Gio.bus_unwatch_name(self._watch_id)
            self._watch_id = 0

    def _on_name_appeared(self, _connection: Any, _name: str, _owner: str) -> None:
        self._teardown_proxy()
        self._cancellable = Gio.Cancellable()
        Gio.DBusProxy.new_for_bus(
            Gio.BusType.SESSION,
            Gio.DBusProxyFlags.DO_NOT_AUTO_START,
            self._iface_info,
            DBUS_POPUP_BUS_NAME,
            DBUS_OBJECT_PATH,
            DBUS_INTERFACE,
            self._cancellable,
            self._on_proxy_ready,
            None,
        )

    def _on_proxy_ready(self, _source: Any, result: Any, _user_data: Any) -> None:
        try:
            proxy = Gio.DBusProxy.new_for_bus_finish(result)
        except Exception as exc:
            self._logger.log_fail_open("dbus_proxy_init", exc)
            self._on_unavailable()
            return

        version_var = proxy.get_cached_property("InterfaceVersion")
        version = int(version_var.unpack()) if version_var is not None else -1
        if version != DBUS_INTERFACE_VERSION:
            self._logger.log_lifecycle(
                f"dbus_version_mismatch_got_{version}_expected_{DBUS_INTERFACE_VERSION}",
                state="fallback",
            )
            self._on_unavailable()
            return

        self._proxy = proxy
        self._signal_handler_id = int(proxy.connect("g-signal", self._on_g_signal))
        transport = GioDBusTransport(
            proxy,
            on_failure=self._handle_runtime_failure,
            logger=self._logger,
        )
        presenter = DBusPresenter(
            transport,
            on_failure=self._handle_runtime_failure,
            logger=self._logger,
        )
        self._on_available(presenter)

    def _on_name_vanished(self, _connection: Any, _name: str) -> None:
        self._teardown_proxy()
        self._on_unavailable()

    def _handle_runtime_failure(self) -> None:
        self._teardown_proxy()
        self._on_unavailable()

    def _on_g_signal(
        self,
        _proxy: Any,
        _sender_name: str | None,
        signal_name: str,
        parameters: Any,
    ) -> None:
        if signal_name == "VariantClicked":
            try:
                (index,) = parameters.unpack()
                self._on_variant_clicked(int(index))
            except Exception as exc:
                self._logger.log_fail_open("dbus_signal_variant_clicked", exc)
        elif signal_name == "EmojiPicked" and self._on_emoji_picked is not None:
            try:
                (emoji,) = parameters.unpack()
                self._on_emoji_picked(str(emoji))
            except Exception as exc:
                self._logger.log_fail_open("dbus_signal_emoji_picked", exc)
        elif signal_name == "EmojiClosed" and self._on_emoji_closed is not None:
            try:
                self._on_emoji_closed()
            except Exception as exc:
                self._logger.log_fail_open("dbus_signal_emoji_closed", exc)

    def _teardown_proxy(self) -> None:
        if self._cancellable is not None:
            self._cancellable.cancel()
            self._cancellable = None
        if self._proxy is not None and self._signal_handler_id != 0:
            self._proxy.disconnect(self._signal_handler_id)
        self._signal_handler_id = 0
        self._proxy = None


__all__ = [
    "ExtensionBusWatcher",
    "GioDBusTransport",
]
