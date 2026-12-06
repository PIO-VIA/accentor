# SPDX-License-Identifier: GPL-3.0-or-later
"""End-user setup CLI (``accentor-setup``) for enabling, disabling, and inspecting Accentor.

Pure Python standard library: requires no virtual environment or dev dependencies.
Safely backs up GNOME input sources before making changes and restores them on disable.
"""

from __future__ import annotations

import argparse
import ast
import os
import shutil
import subprocess
import sys
from pathlib import Path

from accentor import __version__
from accentor.constants import APP_NAME, EXTENSION_UUID
from accentor.languages import list_available_languages

GSETTINGS_SCHEMA = "org.gnome.desktop.input-sources"
GSETTINGS_KEY = "sources"
IBUS_SOURCE_ENTRY = ("ibus", APP_NAME)


def input_sources_backup_path() -> Path:
    """Return the user-private path storing the original GNOME input-sources list."""
    state_home = os.environ.get("XDG_STATE_HOME")
    base = Path(state_home) if state_home else Path.home() / ".local" / "state"
    return base / APP_NAME / "input-sources.backup"


def append_input_source(raw_gsettings: str) -> str:
    """Append ``('ibus', 'accentor')`` to a GSettings sources list without overwriting."""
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


def remove_input_source(raw_gsettings: str) -> str:
    """Remove only ``('ibus', 'accentor')`` from a GSettings sources list."""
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


def find_extension_install_dir() -> Path | None:
    """Return the installed GNOME Shell extension directory (user or system), if present."""
    candidates = (
        Path.home() / ".local" / "share" / "gnome-shell" / "extensions" / EXTENSION_UUID,
        Path("/usr/share/gnome-shell/extensions") / EXTENSION_UUID,
    )
    for path in candidates:
        if (path / "metadata.json").is_file():
            return path
    return None


def _run_capture(binary: str, args: list[str]) -> tuple[int, str, str]:
    resolved = shutil.which(binary)
    if resolved is None:
        return 127, "", f"{binary} not found"
    proc = subprocess.run(  # noqa: S603 - fixed local GNOME/IBus CLI invocations, shell=False
        [resolved, *args],
        check=False,
        text=True,
        capture_output=True,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def cmd_status() -> int:
    """Print diagnostic status for the current user session."""
    session = os.environ.get("XDG_SESSION_TYPE", "unknown")
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "unknown")
    print(f"Accentor {__version__}")
    print(f"  Session         : {session} ({desktop})")

    rc_ibus, engines_out, _ = _run_capture("ibus", ["list-engine", "--name-only"])
    ibus_ok = rc_ibus == 0 and APP_NAME in engines_out.splitlines()
    print(f"  IBus engine     : {'registered' if ibus_ok else 'NOT registered'}")

    rc_gs, sources_out, _ = _run_capture("gsettings", ["get", GSETTINGS_SCHEMA, GSETTINGS_KEY])
    in_sources = rc_gs == 0 and f"'{APP_NAME}'" in sources_out
    print(f"  Input source    : {'enabled' if in_sources else 'not added'}")

    ext_dir = find_extension_install_dir()
    print(f"  Extension files : {ext_dir if ext_dir is not None else 'NOT installed'}")

    rc_ext, ext_info, _ = _run_capture("gnome-extensions", ["info", EXTENSION_UUID])
    if rc_ext == 0:
        state_line = next(
            (line.strip() for line in ext_info.splitlines() if "State:" in line or "État" in line),
            "loaded",
        )
        print(f"  GNOME Shell ext : {state_line}")
    elif ext_dir is not None:
        print("  GNOME Shell ext : installed on disk, awaiting logout/login to load on Wayland")
    else:
        print("  GNOME Shell ext : not installed (native IBus fallback still works)")

    langs = ", ".join(f"{code} ({name})" for code, name in list_available_languages())
    print(f"  Language packs  : {langs or 'none'}")
    return 0


def cmd_enable(*, dry_run: bool) -> int:
    """Safely enable Accentor input source and GNOME Shell extension for the current user."""
    rc_gs, current, err_gs = _run_capture("gsettings", ["get", GSETTINGS_SCHEMA, GSETTINGS_KEY])
    if rc_gs != 0:
        print(f"Error reading GNOME input sources: {err_gs}", file=sys.stderr)
        return 1

    updated = append_input_source(current)
    bkp = input_sources_backup_path()
    print(f"[1/3] GNOME input sources: {current} -> {updated}")
    if not dry_run:
        bkp.parent.mkdir(parents=True, exist_ok=True)
        bkp.parent.chmod(0o700)
        if not bkp.exists():
            bkp.write_text(current + "\n", encoding="utf-8")
            bkp.chmod(0o600)
        if updated != current:
            rc_set, _, err_set = _run_capture(
                "gsettings",
                ["set", GSETTINGS_SCHEMA, GSETTINGS_KEY, updated],
            )
            if rc_set != 0:
                print(f"Error updating GNOME input sources: {err_set}", file=sys.stderr)
                return 1

    print("[2/3] Refresh IBus engine cache and restart IBus")
    if not dry_run:
        _run_capture("ibus", ["write-cache"])
        _run_capture("ibus", ["restart"])

    print(f"[3/3] Enable GNOME Shell extension ({EXTENSION_UUID})")
    needs_relogin = False
    if not dry_run:
        rc_ext, _, _ = _run_capture("gnome-extensions", ["enable", EXTENSION_UUID])
        if rc_ext != 0 and find_extension_install_dir() is not None:
            needs_relogin = True

    print("\nAccentor is ready!")
    print("  • Press Super+Space to switch to 'Accentor' (é).")
    if needs_relogin:
        print(
            "  • Note (GNOME Wayland): log out and log back in once so GNOME Shell discovers\n"
            f"    the new extension, then run: gnome-extensions enable {EXTENSION_UUID}"
        )
        print("    (Until then, Accentor already works automatically with the native IBus popup.)")
    else:
        print(f"  • Open preferences anytime: gnome-extensions prefs {EXTENSION_UUID}")
    print("  • Revert anytime: accentor-setup disable")
    return 0


def cmd_disable(*, dry_run: bool) -> int:
    """Disable Accentor and restore the user's prior GNOME input sources."""
    bkp = input_sources_backup_path()
    if bkp.exists():
        restored = bkp.read_text(encoding="utf-8").strip()
        print(f"[1/2] Restore GNOME input sources from backup: {restored}")
        if not dry_run:
            _run_capture("gsettings", ["set", GSETTINGS_SCHEMA, GSETTINGS_KEY, restored])
            bkp.unlink()
    else:
        rc_gs, current, _ = _run_capture("gsettings", ["get", GSETTINGS_SCHEMA, GSETTINGS_KEY])
        if rc_gs == 0:
            cleaned = remove_input_source(current)
            if cleaned != current:
                print(f"[1/2] Remove Accentor from GNOME input sources: {cleaned}")
                if not dry_run:
                    _run_capture("gsettings", ["set", GSETTINGS_SCHEMA, GSETTINGS_KEY, cleaned])
            else:
                print("[1/2] GNOME input sources already clean.")

    print(f"[2/2] Disable GNOME Shell extension ({EXTENSION_UUID}) and restart IBus")
    if not dry_run:
        _run_capture("gnome-extensions", ["disable", EXTENSION_UUID])
        _run_capture("ibus", ["restart"])

    print("Accentor disabled for this user.")
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for ``accentor-setup``."""
    parser = argparse.ArgumentParser(
        prog="accentor-setup",
        description="Enable, disable, or inspect Accentor in your GNOME session.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="Show installation and runtime status for Accentor.")

    p_enable = sub.add_parser(
        "enable",
        help="Back up input sources, add Accentor, restart IBus, and enable the extension.",
    )
    p_enable.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without modifying settings.",
    )

    p_disable = sub.add_parser(
        "disable",
        help="Disable the extension and restore prior GNOME input sources.",
    )
    p_disable.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without modifying settings.",
    )

    args = parser.parse_args(argv)
    if args.command == "status":
        return cmd_status()
    if args.command == "enable":
        return cmd_enable(dry_run=bool(args.dry_run))
    return cmd_disable(dry_run=bool(args.dry_run))


if __name__ == "__main__":
    raise SystemExit(main())
