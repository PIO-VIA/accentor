# SPDX-License-Identifier: GPL-3.0-or-later
"""Headless unit tests for DBusPresenter, shared XML contract, and automatic fallback."""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from collections.abc import Sequence

from tests.engine.test_controller import (
    FakeLookupSink,
    FakeScheduler,
    FakeTextSink,
    _assert_presenter,
)

from accentor.constants import DBUS_INTERFACE
from accentor.core import CursorRect, HoldCore
from accentor.engine import (
    NO_CURSOR_RECT,
    DBusPresenter,
    EngineController,
    NativePresenter,
    PrivacySafeLogger,
    load_dbus_interface_xml,
)
from accentor.languages import default_languages_dir, load_language_pack
from accentor.ranking import StaticRanker


class _FakeDBusTransport:
    def __init__(self, *, fail_on: str | None = None) -> None:
        self.shows: list[tuple[tuple[str, ...], int, int, int, int, int]] = []
        self.selects: list[int] = []
        self.hides = 0
        self.emoji_shows: list[tuple[int, int, int, int]] = []
        self.emoji_hides = 0
        self.emoji_keys: list[tuple[str, str]] = []
        self.fail_on = fail_on

    def call_show(
        self,
        variants: Sequence[str],
        selected: int,
        x: int,
        y: int,
        w: int,
        h: int,
    ) -> None:
        if self.fail_on == "show":
            msg = f"simulated D-Bus error with leaked variant {variants[0]}"
            raise RuntimeError(msg)
        self.shows.append((tuple(variants), selected, x, y, w, h))

    def call_select(self, index: int) -> None:
        if self.fail_on == "select":
            msg = "simulated D-Bus select error"
            raise RuntimeError(msg)
        self.selects.append(index)

    def call_hide(self) -> None:
        if self.fail_on == "hide":
            msg = "simulated D-Bus hide error"
            raise RuntimeError(msg)
        self.hides += 1

    def call_show_emoji(self, x: int, y: int, w: int, h: int) -> None:
        if self.fail_on == "show_emoji":
            msg = "simulated D-Bus show_emoji error"
            raise RuntimeError(msg)
        self.emoji_shows.append((x, y, w, h))

    def call_hide_emoji(self) -> None:
        if self.fail_on == "hide_emoji":
            msg = "simulated D-Bus hide_emoji error"
            raise RuntimeError(msg)
        self.emoji_hides += 1

    def call_emoji_key(self, action: str, text: str) -> None:
        if self.fail_on == "emoji_key":
            msg = f"simulated D-Bus emoji_key error {text}"
            raise RuntimeError(msg)
        self.emoji_keys.append((action, text))


class _ListHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(self.format(record))


def test_shared_dbus_xml_declares_required_contract() -> None:
    """Shared D-Bus XML defines InterfaceVersion, Show, Select, Hide, and VariantClicked."""
    xml_text = load_dbus_interface_xml()
    root = ET.fromstring(xml_text)  # noqa: S314 - local trusted repository XML file
    iface = root.find(f"interface[@name='{DBUS_INTERFACE}']")
    assert iface is not None

    methods = {m.attrib["name"] for m in iface.findall("method")}
    signals = {s.attrib["name"] for s in iface.findall("signal")}
    props = {p.attrib["name"] for p in iface.findall("property")}

    assert {"Show", "Select", "Hide", "ShowEmoji", "HideEmoji", "EmojiKey"} <= methods
    assert {"VariantClicked", "EmojiPicked", "EmojiClosed"} <= signals
    assert "InterfaceVersion" in props


def test_dbus_presenter_forwards_calls_and_sentinel_rect() -> None:
    """DBusPresenter forwards Show/Select/Hide and uses NO_CURSOR_RECT when anchor is None."""
    transport = _FakeDBusTransport()
    presenter = DBusPresenter(transport)

    presenter.show(("é", "è"), 0, CursorRect(100, 200, 2, 18))
    presenter.show(("à", "â"), 1, None)
    presenter.select(1)
    presenter.hide()
    presenter.show_emoji(CursorRect(50, 60, 2, 20))
    presenter.show_emoji(None)
    presenter.send_emoji_key("right")
    presenter.send_emoji_key("char", "f")
    presenter.hide_emoji()

    assert transport.shows == [
        (("é", "è"), 0, 100, 200, 2, 18),
        (("à", "â"), 1, *NO_CURSOR_RECT),
    ]
    assert transport.selects == [1]
    assert transport.hides == 1
    assert transport.emoji_shows == [(50, 60, 2, 20), NO_CURSOR_RECT]
    assert transport.emoji_keys == [("right", ""), ("char", "f")]
    assert transport.emoji_hides == 1


def test_dbus_failure_triggers_automatic_fallback_without_logging_variants() -> None:
    """Any D-Bus transport error triggers automatic fallback to NativePresenter safely."""
    raw_logger = logging.getLogger("test.dbus.fallback")
    raw_logger.setLevel(logging.DEBUG)
    raw_logger.propagate = False
    handler = _ListHandler()
    raw_logger.handlers.clear()
    raw_logger.addHandler(handler)
    safe_logger = PrivacySafeLogger(raw_logger)

    pack = load_language_pack(default_languages_dir() / "fr.toml")
    core = HoldCore(language_provider=pack, ranker=StaticRanker())
    sink = FakeTextSink()
    lookup = FakeLookupSink()
    native = NativePresenter(lookup)
    sched = FakeScheduler()

    ctrl = EngineController(
        core=core,
        text_sink=sink,
        presenter=native,
        scheduler=sched,
        logger=safe_logger,
    )

    broken_transport = _FakeDBusTransport(fail_on="show")
    dbus_presenter = DBusPresenter(
        broken_transport,
        on_failure=lambda: ctrl.set_presenter(native),
        logger=safe_logger,
    )
    ctrl.set_presenter(dbus_presenter)
    _assert_presenter(ctrl, dbus_presenter)

    # Hold 'e' -> timeout calls DBusPresenter.show -> fails -> auto-switches to NativePresenter!
    ctrl.process_key_event(ord("e"), 26, 0, "e")
    sched.fire_latest()

    _assert_presenter(ctrl, native)
    assert native.visible is True
    assert lookup.shown == [(("é", "è", "ê", "ë"), 0)]

    # Verify zero variant characters leaked from the simulated exception message.
    combined = "\n".join(handler.records)
    assert "event=fail_open context=dbus_show error_type=RuntimeError" in combined
    assert "é" not in combined

    # Select and hide failure paths also trigger on_failure cleanly.
    failures: list[str] = []
    DBusPresenter(
        _FakeDBusTransport(fail_on="select"), on_failure=lambda: failures.append("sel")
    ).select(0)
    DBusPresenter(
        _FakeDBusTransport(fail_on="hide"), on_failure=lambda: failures.append("hid")
    ).hide()
    DBusPresenter(
        _FakeDBusTransport(fail_on="show_emoji"), on_failure=lambda: failures.append("eshow")
    ).show_emoji(None)
    DBusPresenter(
        _FakeDBusTransport(fail_on="emoji_key"), on_failure=lambda: failures.append("ekey")
    ).send_emoji_key("char", "x")
    DBusPresenter(
        _FakeDBusTransport(fail_on="hide_emoji"), on_failure=lambda: failures.append("ehide")
    ).hide_emoji()
    assert failures == ["sel", "hid", "eshow", "ekey", "ehide"]
