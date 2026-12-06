#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reversible uninstaller for the accentor IBus engine.

Restores the backed-up GNOME input-sources value (or removes only ('ibus', 'accentor')
if no backup exists), removes the IBus component XML and user-space files, and restarts IBus.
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

from accentor.constants import APP_ID, APP_NAME, EXTENSION_UUID

SYSTEM_IBUS_COMPONENT_XML = Path("/usr/share/ibus/component") / f"{APP_NAME}.xml"
GSETTINGS_SCHEMA = "org.gnome.desktop.input-sources"
GSETTINGS_KEY = "sources"
IBUS_SOURCE_ENTRY = ("ibus", APP_NAME)


def backup_path() -> Path:
    """Return the path of the input-sources backup written by install.py."""
    state_home = os.environ.get("XDG_STATE_HOME")
    base = Path(state_home) if state_home else Path.home() / ".local" / "state"
    return base / APP_NAME / "input-sources.backup"


def remove_input_source(raw_gsettings: str) -> str:
    """Remove only ``('ibus', 'accentor')`` from a GSettings sources string."""
    parsed = ast.literal_eval(raw_gsettings.strip())
    if not isinstance(parsed, list):
        msg = f"Unexpected gsettings sources format: {raw_gsettings!r}"
        raise ValueError(msg)
    filtered = [
        (str(kind), str(name))
        for kind, name in parsed
        if (str(kind), str(name)) != IBUS_SOURCE_ENTRY
    ]
    return repr(filtered)


def _which(binary: str) -> str:
    resolved = shutil.which(binary)
    if resolved is None:
        msg = f"Required system command not found in PATH: {binary}"
        raise FileNotFoundError(msg)
    return resolved


def _run(cmd: list[str], *, dry_run: bool) -> None:
    print(f"$ {' '.join(cmd)}")
    if not dry_run:
        subprocess.run(cmd, check=True)  # noqa: S603 - fixed local system tool arguments, shell=False


def _system_user_site_packages() -> Path:
    if sys.executable == "/usr/bin/python3":
        return Path(site.getusersitepackages())
    out = subprocess.run(
        ["/usr/bin/python3", "-c", "import site; print(site.getusersitepackages())"],
        check=True,
        text=True,
        capture_output=True,
    ).stdout.strip()
    return Path(out)


def main(argv: list[str] | None = None) -> int:
    """Uninstall accentor and restore the user's prior GNOME input sources."""
    parser = argparse.ArgumentParser(description="Uninstall the accentor IBus engine.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print actions without modifying files or system configuration.",
    )
    args = parser.parse_args(argv)

    gsettings_bin = _which("gsettings")
    sudo_bin = _which("sudo")
    ibus_bin = _which("ibus")

    # 1. Restore GNOME input sources first so IBus is no longer pointing to accentor.
    bkp = backup_path()
    if bkp.exists():
        restored = bkp.read_text(encoding="utf-8").strip()
        print(f"[1/3] Restore GNOME input sources from backup ({bkp}): {restored}")
        _run(
            [gsettings_bin, "set", GSETTINGS_SCHEMA, GSETTINGS_KEY, restored], dry_run=args.dry_run
        )
        if not args.dry_run:
            bkp.unlink()
    else:
        current = subprocess.run(  # noqa: S603 - fixed gsettings read command, shell=False
            [gsettings_bin, "get", GSETTINGS_SCHEMA, GSETTINGS_KEY],
            check=True,
            text=True,
            capture_output=True,
        ).stdout.strip()
        cleaned = remove_input_source(current)
        if cleaned != current:
            print(f"[1/3] Remove {IBUS_SOURCE_ENTRY} from GNOME input sources: {cleaned}")
            _run(
                [gsettings_bin, "set", GSETTINGS_SCHEMA, GSETTINGS_KEY, cleaned],
                dry_run=args.dry_run,
            )
        else:
            print("[1/3] GNOME input sources already clean.")

    # 2. Remove system IBus component XML if installed.
    print(f"[2/3] Remove system IBus component XML: {SYSTEM_IBUS_COMPONENT_XML}")
    if SYSTEM_IBUS_COMPONENT_XML.exists():
        _run([sudo_bin, "rm", "-f", str(SYSTEM_IBUS_COMPONENT_XML)], dry_run=args.dry_run)
        _run([ibus_bin, "write-cache"], dry_run=args.dry_run)
    else:
        print("  (not present)")

    # 3. Disable and remove user-space GNOME Shell extension if installed.
    ext_dir = Path.home() / ".local" / "share" / "gnome-shell" / "extensions" / EXTENSION_UUID
    gnome_ext_bin = shutil.which("gnome-extensions")
    print(f"[3/4] Remove user-space GNOME Shell extension: {ext_dir}")
    if ext_dir.exists():
        if gnome_ext_bin is not None:
            print(f"$ {gnome_ext_bin} disable {EXTENSION_UUID}")
            if not args.dry_run:
                subprocess.run(  # noqa: S603 - fixed local gnome-extensions disable command
                    [gnome_ext_bin, "disable", EXTENSION_UUID],
                    check=False,
                )
        if not args.dry_run:
            shutil.rmtree(ext_dir)
    else:
        print("  (not present)")

    # 4. Remove user-space launcher, setup helper, .desktop entry, XML copy, and .pth link.
    user_files = (
        Path.home() / ".local" / "libexec" / f"ibus-engine-{APP_NAME}",
        Path.home() / ".local" / "libexec" / f"ibus-setup-{APP_NAME}",
        Path.home() / ".local" / "bin" / f"{APP_NAME}-prefs",
        Path.home() / ".local" / "share" / "applications" / f"{APP_ID}.desktop",
        Path.home() / ".local" / "share" / APP_NAME / f"{APP_NAME}.xml",
        _system_user_site_packages() / f"{APP_NAME}.pth",
    )
    print("[4/4] Remove user-space launcher and .pth link")
    for path in user_files:
        if path.exists():
            print(f"  rm {path}")
            if not args.dry_run:
                path.unlink()

    _run([ibus_bin, "restart"], dry_run=args.dry_run)
    print("Uninstall complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
