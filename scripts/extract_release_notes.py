#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Extract version-specific release notes from CHANGELOG.md for GitHub Releases."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


def extract_changelog_section(changelog_text: str, version: str) -> str:
    """Return the markdown body under ``## [<version>]`` from Keep a Changelog text."""
    escaped = re.escape(version.lstrip("v"))
    header_re = re.compile(rf"^##\s+\[{escaped}\](?:\s+-\s+.*)?$", re.MULTILINE)
    match = header_re.search(changelog_text)
    if match is None:
        return ""

    start = match.end()
    next_header = re.search(r"^##\s+\[", changelog_text[start:], re.MULTILINE)
    end = start + next_header.start() if next_header is not None else len(changelog_text)
    return changelog_text[start:end].strip()


def build_release_notes(changelog_text: str, version: str) -> str:
    """Compose polished GitHub Release markdown combining CHANGELOG section and install guide."""
    clean_ver = version.lstrip("v")
    section = extract_changelog_section(changelog_text, clean_ver)

    parts: list[str] = [f"# Accentor v{clean_ver}"]
    if section:
        parts.append(section)

    parts.append(
        "## Quick Install\n\n"
        "### Ubuntu / Debian (all-in-one `.deb`)\n"
        "```bash\n"
        f"sudo apt install ./accentor_{clean_ver}_all.deb\n"
        "accentor-setup enable\n"
        "```\n\n"
        "### Any Linux / GNOME distribution (Fedora, Arch, openSUSE…)\n"
        "```bash\n"
        f"tar -xzf accentor-{clean_ver}-linux.tar.gz\n"
        f"cd accentor-{clean_ver}\n"
        "./install.sh\n"
        "```\n\n"
        "> **GNOME Wayland note**: log out and log back in once after the first install "
        "so GNOME Shell loads the popup extension. Verify integrity with "
        "`sha256sum -c SHA256SUMS.txt`."
    )
    return "\n\n".join(parts) + "\n"


def main(argv: list[str] | None = None) -> int:
    """CLI entry point writing release notes markdown to ``--output`` or stdout."""
    parser = argparse.ArgumentParser(description="Generate GitHub Release notes from CHANGELOG.md.")
    parser.add_argument("version", help="Release version (e.g. 0.2.0 or v0.2.0).")
    parser.add_argument(
        "--changelog",
        type=Path,
        default=Path("CHANGELOG.md"),
        help="Path to CHANGELOG.md (default: CHANGELOG.md).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional output markdown path (prints to stdout if omitted).",
    )
    args = parser.parse_args(argv)

    changelog_text = args.changelog.read_text(encoding="utf-8")
    notes = build_release_notes(changelog_text, args.version)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(notes, encoding="utf-8")
    else:
        print(notes, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
