# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for IBus component XML rendering and reversible GSettings helpers."""

from __future__ import annotations

from pathlib import Path

import pytest
from scripts.install import append_input_source, install_extension, render_component_xml
from scripts.uninstall import remove_input_source

from accent_hold.constants import APP_NAME, DBUS_BUS_NAME, DBUS_INTERFACE


def test_render_component_xml_substitutes_all_placeholders() -> None:
    """Template renders valid XML with bus name, engine name, and executable path."""
    template = (
        Path(__file__).resolve().parents[2] / "data" / "ibus" / f"{APP_NAME}.xml.in"
    ).read_text(encoding="utf-8")
    rendered = render_component_xml(
        template, exec_path=Path("/home/user/.local/libexec/ibus-engine-accent-hold")
    )

    assert "@" not in rendered
    assert f"<name>{DBUS_BUS_NAME}</name>" in rendered
    assert f"<name>{APP_NAME}</name>" in rendered
    assert "<exec>/home/user/.local/libexec/ibus-engine-accent-hold --ibus</exec>" in rendered
    assert "<layout>default</layout>" in rendered


def test_append_and_remove_input_source_preserves_existing_layouts() -> None:
    """Appending and removing accent-hold never overwrites existing GNOME layouts."""
    original = "[('xkb', 'us'), ('ibus', 'typing-booster'), ('xkb', 'fr+azerty')]"
    added = append_input_source(original)
    assert added == (
        "[('xkb', 'us'), ('ibus', 'typing-booster'), ('xkb', 'fr+azerty'), ('ibus', 'accent-hold')]"
    )
    # Idempotent append.
    assert append_input_source(added) == added
    # Exact clean removal restores original list.
    assert remove_input_source(added) == original


def test_install_extension_bundles_shared_dbus_xml(tmp_path: Path) -> None:
    """Extension installer copies all GJS modules, CSS, metadata, and shared D-Bus XML."""
    root = Path(__file__).resolve().parents[2]
    dest = tmp_path / "ext"
    install_extension(root, dest, dry_run=False)

    for filename in (
        "metadata.json",
        "extension.js",
        "popup.js",
        "positioning.js",
        "stylesheet.css",
    ):
        assert (dest / filename).is_file()
    assert (dest / "dbus" / f"{DBUS_INTERFACE}.xml").is_file()


def test_invalid_gsettings_format_raises_value_error() -> None:
    """Malformed GSettings output raises ValueError rather than corrupting user settings."""
    with pytest.raises(ValueError, match="Unexpected gsettings sources format"):
        append_input_source("('not', 'a-list')")
    with pytest.raises(ValueError, match="Unexpected gsettings sources format"):
        remove_input_source("('not', 'a-list')")
