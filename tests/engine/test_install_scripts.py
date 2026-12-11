# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for IBus component XML rendering and reversible GSettings helpers."""

from __future__ import annotations

import shutil
import tarfile
import zipfile
from pathlib import Path

import pytest
from scripts.build_packages import (
    build_deb_package,
    build_extension_zip,
    build_universal_tarball,
    write_sha256sums,
)
from scripts.extract_release_notes import build_release_notes, extract_changelog_section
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
    assert "<setup>/home/user/.local/libexec/ibus-setup-accentor</setup>" in rendered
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


def test_build_packages_produces_valid_zip_deb_tarball_and_sums(tmp_path: Path) -> None:
    """Release packager builds valid EGO .zip, all-in-one .deb, universal .tar.gz, and checksums."""
    root = Path(__file__).resolve().parents[2]
    built: list[Path] = []

    if shutil.which("glib-compile-schemas"):
        zip_path = build_extension_zip(root, tmp_path, version="0.1.0")
        assert zip_path.is_file()
        built.append(zip_path)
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
        } <= names
        assert "schemas/gschemas.compiled" not in names

    if shutil.which("dpkg-deb") and shutil.which("glib-compile-schemas"):
        deb_path = build_deb_package(root, tmp_path, version="0.1.0")
        assert deb_path.is_file()
        assert deb_path.stat().st_size > 1024
        built.append(deb_path)

    tar_path = build_universal_tarball(root, tmp_path, version="0.1.0")
    assert tar_path.is_file()
    built.append(tar_path)
    with tarfile.open(tar_path, "r:gz") as tf:
        tar_names = set(tf.getnames())
    assert {
        "accentor-0.1.0/install.sh",
        "accentor-0.1.0/uninstall.sh",
        "accentor-0.1.0/src/accentor/cli.py",
        "accentor-0.1.0/extension/prefs.js",
        "accentor-0.1.0/data/languages/es.toml",
    } <= tar_names

    sums_path = write_sha256sums(built, tmp_path)
    sums_text = sums_path.read_text(encoding="utf-8")
    for artifact in built:
        assert artifact.name in sums_text


def test_extract_release_notes_reads_changelog_section() -> None:
    """Release notes script extracts exact CHANGELOG section and renders install instructions."""
    changelog = (Path(__file__).resolve().parents[2] / "CHANGELOG.md").read_text(encoding="utf-8")
    section = extract_changelog_section(changelog, "0.2.0")
    assert "Language Manager" in section
    assert "Deutsch" in section
    assert "0.1.1" not in section

    notes = build_release_notes(changelog, "v0.2.0")
    assert "# Accentor v0.2.0" in notes
    assert "accentor_0.2.0_all.deb" in notes
    assert "accentor-0.2.0-linux.tar.gz" in notes


def test_invalid_gsettings_format_raises_value_error() -> None:
    """Malformed GSettings output raises ValueError rather than corrupting user settings."""
    with pytest.raises(ValueError, match="Unexpected gsettings sources format"):
        append_input_source("('not', 'a-list')")
    with pytest.raises(ValueError, match="Unexpected gsettings sources format"):
        remove_input_source("('not', 'a-list')")
