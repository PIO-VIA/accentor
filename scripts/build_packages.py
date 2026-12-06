#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build release artifacts for Accentor: Debian .deb package and GNOME Shell extension .zip."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from accentor import __version__
from accentor.constants import (
    APP_NAME,
    DBUS_BUS_NAME,
    DBUS_INTERFACE,
    EXTENSION_UUID,
    GSETTINGS_SCHEMA_ID,
)

EXTENSION_FILES = (
    "metadata.json",
    "extension.js",
    "popup.js",
    "positioning.js",
    "prefs.js",
    "stylesheet.css",
)


def _render_component_xml(template: str, *, exec_path: Path, version: str) -> str:
    return (
        template.replace("@DBUS_BUS_NAME@", DBUS_BUS_NAME)
        .replace("@APP_NAME@", APP_NAME)
        .replace("@EXEC_PATH@", str(exec_path))
        .replace("@VERSION@", version)
    )


def _which(binary: str) -> str:
    resolved = shutil.which(binary)
    if resolved is None:
        msg = f"Required build tool not found in PATH: {binary}"
        raise FileNotFoundError(msg)
    return resolved


def build_extension_zip(root: Path, out_dir: Path, *, version: str) -> Path:
    """Build an extensions.gnome.org-ready zip bundle with compiled GSettings schema."""
    out_dir.mkdir(parents=True, exist_ok=True)
    archive_path = out_dir / f"{EXTENSION_UUID}-{version}.shell-extension.zip"
    glib_compile = _which("glib-compile-schemas")

    with tempfile.TemporaryDirectory(prefix="accentor-ext-") as tmp:
        stage = Path(tmp)
        for name in EXTENSION_FILES:
            shutil.copy2(root / "extension" / name, stage / name)
        shutil.copy2(root / "LICENSE", stage / "LICENSE")

        dbus_dst = stage / "dbus" / f"{DBUS_INTERFACE}.xml"
        dbus_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / "data" / "dbus" / f"{DBUS_INTERFACE}.xml", dbus_dst)

        schema_dir = stage / "schemas"
        schema_dir.mkdir(parents=True, exist_ok=True)
        schema_src = root / "data" / "schemas" / f"{GSETTINGS_SCHEMA_ID}.gschema.xml"
        shutil.copy2(schema_src, schema_dir / schema_src.name)

        subprocess.run(  # noqa: S603 - fixed local glib-compile-schemas invocation
            [glib_compile, "--strict", str(schema_dir)],
            check=True,
        )

        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for file_path in sorted(stage.rglob("*")):
                if file_path.is_file():
                    zf.write(file_path, file_path.relative_to(stage))

    return archive_path


def build_deb_package(root: Path, out_dir: Path, *, version: str) -> Path:
    """Build an architecture-independent Debian package (.deb) for the Accentor IBus engine."""
    out_dir.mkdir(parents=True, exist_ok=True)
    deb_path = out_dir / f"{APP_NAME}_{version}_all.deb"
    dpkg_deb = _which("dpkg-deb")

    with tempfile.TemporaryDirectory(prefix="accentor-deb-") as tmp:
        pkg = Path(tmp) / f"{APP_NAME}_{version}_all"
        debian_dir = pkg / "DEBIAN"
        py_dst = pkg / "usr" / "lib" / "python3" / "dist-packages" / APP_NAME
        libexec_dir = pkg / "usr" / "libexec"
        ibus_dir = pkg / "usr" / "share" / "ibus" / "component"
        lang_dir = pkg / "usr" / "share" / APP_NAME / "languages"
        dbus_dir = pkg / "usr" / "share" / APP_NAME / "dbus"
        schema_dir = pkg / "usr" / "share" / "glib-2.0" / "schemas"
        doc_dir = pkg / "usr" / "share" / "doc" / APP_NAME

        for directory in (
            debian_dir,
            libexec_dir,
            ibus_dir,
            lang_dir,
            dbus_dir,
            schema_dir,
            doc_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

        # 1. Python package (exclude bytecode caches).
        shutil.copytree(
            root / "src" / APP_NAME,
            py_dst,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
        )

        # 2. Engine launcher executable.
        launcher = libexec_dir / f"ibus-engine-{APP_NAME}"
        launcher.write_text(
            "#!/bin/sh\n"
            "# SPDX-License-Identifier: GPL-3.0-or-later\n"
            'exec /usr/bin/python3 -m accentor.engine.main "$@"\n',
            encoding="utf-8",
        )
        launcher.chmod(0o755)

        # 3. IBus component XML pointing to /usr/libexec/ibus-engine-accentor.
        template = (root / "data" / "ibus" / f"{APP_NAME}.xml.in").read_text(encoding="utf-8")
        rendered_xml = _render_component_xml(
            template,
            exec_path=Path(f"/usr/libexec/ibus-engine-{APP_NAME}"),
            version=version,
        )
        (ibus_dir / f"{APP_NAME}.xml").write_text(rendered_xml, encoding="utf-8")

        # 4. Data assets (languages, shared D-Bus XML, GSettings schema, docs).
        for toml_file in sorted((root / "data" / "languages").glob("*.toml")):
            shutil.copy2(toml_file, lang_dir / toml_file.name)
        shutil.copy2(
            root / "data" / "dbus" / f"{DBUS_INTERFACE}.xml",
            dbus_dir / f"{DBUS_INTERFACE}.xml",
        )
        shutil.copy2(
            root / "data" / "schemas" / f"{GSETTINGS_SCHEMA_ID}.gschema.xml",
            schema_dir / f"{GSETTINGS_SCHEMA_ID}.gschema.xml",
        )
        shutil.copy2(root / "LICENSE", doc_dir / "copyright")
        shutil.copy2(root / "README.md", doc_dir / "README.md")
        shutil.copy2(root / "CHANGELOG.md", doc_dir / "CHANGELOG.md")

        # 5. Debian control metadata and maintainer hooks.
        control = (
            f"Package: {APP_NAME}\n"
            f"Version: {version}\n"
            "Section: utils\n"
            "Priority: optional\n"
            "Architecture: all\n"
            "Maintainer: PIO <piodjiele@gmail.com>\n"
            "Depends: python3 (>= 3.11), ibus, python3-gi, gir1.2-ibus-1.0, libglib2.0-bin\n"
            "Recommends: gjs, gnome-shell (>= 50)\n"
            "Homepage: https://github.com/PIO-VIA/accentor\n"
            "Description: Hold-key accented character input method for Linux / GNOME / Wayland\n"
            " Accentor reproduces macOS-style press-and-hold accented character selection\n"
            " via an IBus input engine with an optional GNOME Shell 50 popup extension.\n"
        )
        (debian_dir / "control").write_text(control, encoding="utf-8")

        hook_script = (
            "#!/bin/sh\n"
            "set -e\n"
            "if command -v glib-compile-schemas >/dev/null 2>&1; then\n"
            "  glib-compile-schemas /usr/share/glib-2.0/schemas || true\n"
            "fi\n"
        )
        for hook_name in ("postinst", "postrm"):
            hook_path = debian_dir / hook_name
            hook_path.write_text(hook_script, encoding="utf-8")
            hook_path.chmod(0o755)

        subprocess.run(  # noqa: S603 - fixed local dpkg-deb build invocation
            [dpkg_deb, "--root-owner-group", "--build", str(pkg), str(deb_path)],
            check=True,
            capture_output=True,
        )

    return deb_path


def main(argv: list[str] | None = None) -> int:
    """Build both release artifacts into ``dist/``."""
    parser = argparse.ArgumentParser(description="Build Accentor .deb and GNOME extension .zip.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("dist"),
        help="Output directory for release artifacts (default: dist).",
    )
    parser.add_argument(
        "--version",
        default=__version__,
        help=f"Package version string (default: {__version__}).",
    )
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]

    ext_zip = build_extension_zip(root, args.out_dir, version=args.version)
    deb_pkg = build_deb_package(root, args.out_dir, version=args.version)

    print(f"Built GNOME extension archive : {ext_zip}")
    print(f"Built Debian package          : {deb_pkg}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
