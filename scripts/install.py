#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reversible installer for the accentor IBus engine.

Installs user-space launcher & editable .pth link under ~/.local/, renders the IBus
component XML, optionally installs it into /usr/share/ibus/component/ (required by
ibus-daemon on Ubuntu 26.04), backs up GNOME input-sources, and appends ('ibus', 'accentor')
without overwriting existing sources.
"""

from __future__ import annotations

import argparse
import ast
import os
import shutil
import site
import subprocess
import sys
from pathlib import Path

from accentor import __version__
from accentor.constants import (
    APP_ID,
    APP_NAME,
    DBUS_BUS_NAME,
    DBUS_INTERFACE,
    EXTENSION_UUID,
    GSETTINGS_SCHEMA_ID,
)

SYSTEM_IBUS_COMPONENT_DIR = Path("/usr/share/ibus/component")
GSETTINGS_SCHEMA = "org.gnome.desktop.input-sources"
GSETTINGS_KEY = "sources"
IBUS_SOURCE_ENTRY = ("ibus", APP_NAME)
EXTENSION_FILES = (
    "metadata.json",
    "extension.js",
    "emoji_data.js",
    "emoji_popup.js",
    "popup.js",
    "positioning.js",
    "prefs.js",
    "stylesheet.css",
)


def repo_root() -> Path:
    """Return the repository root directory."""
    return Path(__file__).resolve().parents[1]


def backup_path() -> Path:
    """Return the user-private path storing the original GNOME input-sources list."""
    state_home = os.environ.get("XDG_STATE_HOME")
    base = Path(state_home) if state_home else Path.home() / ".local" / "state"
    return base / APP_NAME / "input-sources.backup"


def render_component_xml(
    template: str,
    *,
    exec_path: Path,
    setup_path: Path | None = None,
) -> str:
    """Substitute placeholders in ``data/ibus/accentor.xml.in``."""
    resolved_setup = (
        setup_path if setup_path is not None else exec_path.with_name(f"ibus-setup-{APP_NAME}")
    )
    return (
        template.replace("@DBUS_BUS_NAME@", DBUS_BUS_NAME)
        .replace("@APP_NAME@", APP_NAME)
        .replace("@EXEC_PATH@", str(exec_path))
        .replace("@SETUP_PATH@", str(resolved_setup))
        .replace("@VERSION@", __version__)
    )


def append_input_source(raw_gsettings: str) -> str:
    """Append ``('ibus', 'accentor')`` to a GSettings sources string without overwriting."""
    parsed = ast.literal_eval(raw_gsettings.strip())
    if not isinstance(parsed, list):
        msg = f"Unexpected gsettings sources format: {raw_gsettings!r}"
        raise ValueError(msg)
    sources: list[tuple[str, str]] = [
        (str(kind), str(name)) for kind, name in parsed if isinstance(kind, str)
    ]
    if IBUS_SOURCE_ENTRY not in sources:
        sources.append(IBUS_SOURCE_ENTRY)
    return repr(sources)


def _which(binary: str) -> str:
    resolved = shutil.which(binary)
    if resolved is None:
        msg = f"Required system command not found in PATH: {binary}"
        raise FileNotFoundError(msg)
    return resolved


def _run(cmd: list[str], *, dry_run: bool) -> str:
    print(f"$ {' '.join(cmd)}")
    if dry_run:
        return ""
    result = subprocess.run(  # noqa: S603 - fixed local system tool arguments, shell=False
        cmd,
        check=True,
        text=True,
        capture_output=True,
    )
    return result.stdout.strip()


def _system_user_site_packages() -> Path:
    """Query system /usr/bin/python3 for its user site-packages directory."""
    if sys.executable == "/usr/bin/python3":
        return Path(site.getusersitepackages())
    out = subprocess.run(
        ["/usr/bin/python3", "-c", "import site; print(site.getusersitepackages())"],
        check=True,
        text=True,
        capture_output=True,
    ).stdout.strip()
    return Path(out)


def user_extension_dir() -> Path:
    """Return the user-space GNOME Shell extension directory."""
    return Path.home() / ".local" / "share" / "gnome-shell" / "extensions" / EXTENSION_UUID


def install_extension(root: Path, dest_dir: Path, *, dry_run: bool) -> None:
    """Copy extension files, shared D-Bus XML, and compiled GSettings schema into dest_dir."""
    print(f"[ext] Install GNOME Shell extension to {dest_dir}")
    src_ext = root / "extension"
    dbus_xml_src = root / "data" / "dbus" / f"{DBUS_INTERFACE}.xml"
    dbus_xml_dst = dest_dir / "dbus" / f"{DBUS_INTERFACE}.xml"
    schema_src = root / "data" / "schemas" / f"{GSETTINGS_SCHEMA_ID}.gschema.xml"
    schema_dir = dest_dir / "schemas"
    schema_dst = schema_dir / schema_src.name

    if dry_run:
        for name in EXTENSION_FILES:
            print(f"  copy {src_ext / name} -> {dest_dir / name}")
        print(f"  copy {dbus_xml_src} -> {dbus_xml_dst}")
        print(f"  copy {schema_src} -> {schema_dst} && glib-compile-schemas {schema_dir}")
        return

    dest_dir.mkdir(parents=True, exist_ok=True)
    for name in EXTENSION_FILES:
        shutil.copy2(src_ext / name, dest_dir / name)
    dbus_xml_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(dbus_xml_src, dbus_xml_dst)
    schema_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(schema_src, schema_dst)
    glib_compile = _which("glib-compile-schemas")
    _run([glib_compile, "--strict", str(schema_dir)], dry_run=False)


def main(argv: list[str] | None = None) -> int:
    """Install accentor IBus engine and/or GNOME Shell extension cleanly and reversibly."""
    parser = argparse.ArgumentParser(
        description="Install the accentor IBus engine and GNOME Shell extension."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print actions without modifying files or system configuration.",
    )
    parser.add_argument(
        "--skip-gsettings",
        action="store_true",
        help="Do not modify org.gnome.desktop.input-sources.",
    )
    parser.add_argument(
        "--extension-only",
        action="store_true",
        help="Install only the user-space GNOME Shell extension (no sudo, no gsettings change).",
    )
    args = parser.parse_args(argv)

    root = repo_root()
    ext_dir = user_extension_dir()
    install_extension(root, ext_dir, dry_run=args.dry_run)
    if args.extension_only:
        print(
            "Extension files installed. Test in a nested shell first (gnome-shell --devkit), "
            f"then enable with: gnome-extensions enable {EXTENSION_UUID}"
        )
        return 0
    local_libexec = Path.home() / ".local" / "libexec"
    local_bin = Path.home() / ".local" / "bin"
    local_apps = Path.home() / ".local" / "share" / "applications"
    launcher_path = local_libexec / f"ibus-engine-{APP_NAME}"
    setup_path = local_libexec / f"ibus-setup-{APP_NAME}"
    prefs_bin = local_bin / f"{APP_NAME}-prefs"
    desktop_path = local_apps / f"{APP_ID}.desktop"
    user_xml_dir = Path.home() / ".local" / "share" / APP_NAME
    user_xml_path = user_xml_dir / f"{APP_NAME}.xml"
    system_xml_path = SYSTEM_IBUS_COMPONENT_DIR / f"{APP_NAME}.xml"
    user_site = _system_user_site_packages()
    pth_path = user_site / f"{APP_NAME}.pth"

    template = (root / "data" / "ibus" / f"{APP_NAME}.xml.in").read_text(encoding="utf-8")
    rendered_xml = render_component_xml(template, exec_path=launcher_path, setup_path=setup_path)
    desktop_tpl = (root / "data" / "desktop" / f"{APP_ID}.desktop.in").read_text(encoding="utf-8")
    rendered_desktop = desktop_tpl.replace("@PREFS_EXEC@", str(prefs_bin))
    launcher_script = (
        "#!/bin/sh\n"
        "# SPDX-License-Identifier: GPL-3.0-or-later\n"
        'exec /usr/bin/python3 -m accentor.engine.main "$@"\n'
    )
    setup_script = (
        "#!/bin/sh\n"
        "# SPDX-License-Identifier: GPL-3.0-or-later\n"
        'exec /usr/bin/python3 -m accentor.ui.app "$@"\n'
    )

    print(f"[1/4] Link src/ into system Python user site-packages: {pth_path}")
    if not args.dry_run:
        user_site.mkdir(parents=True, exist_ok=True)
        pth_path.write_text(f"{root / 'src'}\n", encoding="utf-8")

    print(f"[2/4] Write launcher, Language Manager GUI, and .desktop entry: {desktop_path}")
    if not args.dry_run:
        local_libexec.mkdir(parents=True, exist_ok=True)
        local_bin.mkdir(parents=True, exist_ok=True)
        local_apps.mkdir(parents=True, exist_ok=True)
        launcher_path.write_text(launcher_script, encoding="utf-8")
        launcher_path.chmod(0o755)
        setup_path.write_text(setup_script, encoding="utf-8")
        setup_path.chmod(0o755)
        prefs_bin.write_text(setup_script, encoding="utf-8")
        prefs_bin.chmod(0o755)
        desktop_path.write_text(rendered_desktop, encoding="utf-8")
        user_xml_dir.mkdir(parents=True, exist_ok=True)
        user_xml_path.write_text(rendered_xml, encoding="utf-8")

    sudo_bin = _which("sudo")
    ibus_bin = _which("ibus")
    gsettings_bin = _which("gsettings")

    print(f"[3/4] Install IBus component XML to {system_xml_path} (requires sudo)")
    _run(
        [sudo_bin, "install", "-Dm644", str(user_xml_path), str(system_xml_path)],
        dry_run=args.dry_run,
    )
    _run([ibus_bin, "write-cache"], dry_run=args.dry_run)
    _run([ibus_bin, "restart"], dry_run=args.dry_run)

    if not args.skip_gsettings:
        print(f"[4/4] Back up and append {IBUS_SOURCE_ENTRY} to {GSETTINGS_SCHEMA} {GSETTINGS_KEY}")
        current = subprocess.run(  # noqa: S603 - fixed gsettings read command, shell=False
            [gsettings_bin, "get", GSETTINGS_SCHEMA, GSETTINGS_KEY],
            check=True,
            text=True,
            capture_output=True,
        ).stdout.strip()
        updated = append_input_source(current)
        bkp = backup_path()
        print(f"  Current sources : {current}")
        print(f"  Updated sources : {updated}")
        print(f"  Backup path     : {bkp}")
        if not args.dry_run:
            bkp.parent.mkdir(parents=True, exist_ok=True)
            bkp.parent.chmod(0o700)
            if not bkp.exists():
                bkp.write_text(current + "\n", encoding="utf-8")
                bkp.chmod(0o600)
            if updated != current:
                _run(
                    [gsettings_bin, "set", GSETTINGS_SCHEMA, GSETTINGS_KEY, updated], dry_run=False
                )

    print("Done. Switch input source with Super+Space to select 'Accentor'.")
    print("To revert everything cleanly, run: make uninstall")
    return 0


if __name__ == "__main__":
    sys.exit(main())
