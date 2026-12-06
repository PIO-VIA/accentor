# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for IBus component XML rendering and reversible GSettings helpers."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

import pytest
from scripts.build_packages import build_deb_package, build_extension_zip
from scripts.install import append_input_source, install_extension, render_component_xml
from scripts.uninstall import remove_input_source

from accentor.constants import APP_NAME, DBUS_BUS_NAME, DBUS_INTERFACE, GSETTINGS_SCHEMA_ID


def test_render_component_xml_substitutes_all_placeholders() -> None:
    """Template renders valid XML with bus name, engine name, and executable path."""
    template = (
        Path(__file__).resolve().parents[2] / "data" / "ibus" / f"{APP_NAME}.xml.in"
    ).read_text(encoding="utf-8")
    rendered = render_component_xml(
        template, exec_path=Path("/home/user/.local/libexec/ibus-engine-accentor")
    )

    assert "@" not in rendered
    assert f"<name>{DBUS_BUS_NAME}</name>" in rendered
    assert f"<name>{APP_NAME}</name>" in rendered
    assert "<exec>/home/user/.local/libexec/ibus-engine-accentor --ibus</exec>" in rendered
    assert "<layout>default</layout>" in rendered


def test_append_and_remove_input_source_preserves_existing_layouts() -> None:
    """Appending and removing accentor never overwrites existing GNOME layouts."""
    original = "[('xkb', 'us'), ('ibus', 'typing-booster'), ('xkb', 'fr+azerty')]"
    added = append_input_source(original)
    assert added == (
        "[('xkb', 'us'), ('ibus', 'typing-booster'), ('xkb', 'fr+azerty'), ('ibus', 'accentor')]"
    )
    # Idempotent append.
    assert append_input_source(added) == added
    # Exact clean removal restores original list.
    assert remove_input_source(added) == original


def test_install_extension_bundles_shared_dbus_xml(tmp_path: Path) -> None:
    """Extension installer copies GJS modules, prefs, CSS, metadata, D-Bus XML, and schema."""
    root = Path(__file__).resolve().parents[2]
    dest = tmp_path / "ext"
    install_extension(root, dest, dry_run=False)

    for filename in (
        "metadata.json",
        "extension.js",
        "popup.js",
        "positioning.js",
        "prefs.js",
        "stylesheet.css",
    ):
        assert (dest / filename).is_file()
    assert (dest / "dbus" / f"{DBUS_INTERFACE}.xml").is_file()
    assert (dest / "schemas" / f"{GSETTINGS_SCHEMA_ID}.gschema.xml").is_file()
    assert (dest / "schemas" / "gschemas.compiled").is_file()


def test_build_packages_produces_valid_zip_and_deb(tmp_path: Path) -> None:
    """Release packager builds a valid EGO .zip bundle and .deb package."""
    root = Path(__file__).resolve().parents[2]

    if shutil.which("glib-compile-schemas"):
        zip_path = build_extension_zip(root, tmp_path, version="0.1.0")
        assert zip_path.is_file()
        with zipfile.ZipFile(zip_path) as zf:
            names = set(zf.namelist())
        assert {
            "metadata.json",
            "extension.js",
            "popup.js",
            "positioning.js",
            "prefs.js",
            "stylesheet.css",
            "LICENSE",
            f"dbus/{DBUS_INTERFACE}.xml",
            f"schemas/{GSETTINGS_SCHEMA_ID}.gschema.xml",
            "schemas/gschemas.compiled",
        } <= names

    if shutil.which("dpkg-deb"):
        deb_path = build_deb_package(root, tmp_path, version="0.1.0")
        assert deb_path.is_file()
        assert deb_path.stat().st_size > 1024


def test_invalid_gsettings_format_raises_value_error() -> None:
    """Malformed GSettings output raises ValueError rather than corrupting user settings."""
    with pytest.raises(ValueError, match="Unexpected gsettings sources format"):
        append_input_source("('not', 'a-list')")
    with pytest.raises(ValueError, match="Unexpected gsettings sources format"):
        remove_input_source("('not', 'a-list')")
