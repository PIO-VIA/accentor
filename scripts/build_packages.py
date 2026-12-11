#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build end-user release artifacts for Accentor:
1. All-in-one Debian package (.deb) with IBus engine, GNOME Shell 50 extension, and accentor-setup.
2. GNOME Shell extension bundle (.shell-extension.zip) for extensions.gnome.org.
3. Universal standalone Linux tarball (.tar.gz) with install.sh / uninstall.sh (Fedora, Arch, etc.).
4. SHA256SUMS.txt integrity manifest for all release artifacts.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import tarfile
import tempfile
import zipfile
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


def _render_component_xml(
    template: str,
    *,
    exec_path: Path,
    setup_path: Path,
    version: str,
) -> str:
    return (
        template.replace("@DBUS_BUS_NAME@", DBUS_BUS_NAME)
        .replace("@APP_NAME@", APP_NAME)
        .replace("@EXEC_PATH@", str(exec_path))
        .replace("@SETUP_PATH@", str(setup_path))
        .replace("@VERSION@", version)
    )


def _which(binary: str) -> str:
    resolved = shutil.which(binary)
    if resolved is None:
        msg = f"Required build tool not found in PATH: {binary}"
        raise FileNotFoundError(msg)
    return resolved


def _populate_extension_tree(
    root: Path,
    dest_dir: Path,
    *,
    compile_schemas: bool = True,
) -> None:
    """Copy GNOME Shell extension files, shared D-Bus XML, and GSettings schema."""
    glib_compile = _which("glib-compile-schemas")
    dest_dir.mkdir(parents=True, exist_ok=True)
    for name in EXTENSION_FILES:
        shutil.copy2(root / "extension" / name, dest_dir / name)
    shutil.copy2(root / "LICENSE", dest_dir / "LICENSE")

    dbus_dst = dest_dir / "dbus" / f"{DBUS_INTERFACE}.xml"
    dbus_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(root / "data" / "dbus" / f"{DBUS_INTERFACE}.xml", dbus_dst)

    schema_dir = dest_dir / "schemas"
    schema_dir.mkdir(parents=True, exist_ok=True)
    schema_src = root / "data" / "schemas" / f"{GSETTINGS_SCHEMA_ID}.gschema.xml"
    shutil.copy2(schema_src, schema_dir / schema_src.name)

    cmd = [glib_compile, "--strict"]
    if not compile_schemas:
        cmd.append("--dry-run")
    cmd.append(str(schema_dir))
    subprocess.run(  # noqa: S603 - fixed local glib-compile-schemas invocation
        cmd,
        check=True,
    )


def build_extension_zip(root: Path, out_dir: Path, *, version: str) -> Path:
    """Build an extensions.gnome.org-ready zip bundle (GNOME 45+ compiles schemas on install)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    archive_path = out_dir / f"{EXTENSION_UUID}-{version}.shell-extension.zip"

    with tempfile.TemporaryDirectory(prefix="accentor-ext-") as tmp:
        stage = Path(tmp)
        _populate_extension_tree(root, stage, compile_schemas=False)
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for file_path in sorted(stage.rglob("*")):
                if file_path.is_file():
                    zf.write(file_path, file_path.relative_to(stage))

    return archive_path


def build_deb_package(root: Path, out_dir: Path, *, version: str) -> Path:
    """Build an all-in-one .deb with the IBus engine, GNOME extension, and accentor-setup."""
    out_dir.mkdir(parents=True, exist_ok=True)
    deb_path = out_dir / f"{APP_NAME}_{version}_all.deb"
    dpkg_deb = _which("dpkg-deb")

    with tempfile.TemporaryDirectory(prefix="accentor-deb-") as tmp:
        pkg = Path(tmp) / f"{APP_NAME}_{version}_all"
        debian_dir = pkg / "DEBIAN"
        py_dst = pkg / "usr" / "lib" / "python3" / "dist-packages" / APP_NAME
        bin_dir = pkg / "usr" / "bin"
        libexec_dir = pkg / "usr" / "libexec"
        ibus_dir = pkg / "usr" / "share" / "ibus" / "component"
        lang_dir = pkg / "usr" / "share" / APP_NAME / "languages"
        dbus_dir = pkg / "usr" / "share" / APP_NAME / "dbus"
        apps_dir = pkg / "usr" / "share" / "applications"
        ext_dir = pkg / "usr" / "share" / "gnome-shell" / "extensions" / EXTENSION_UUID
        schema_dir = pkg / "usr" / "share" / "glib-2.0" / "schemas"
        doc_dir = pkg / "usr" / "share" / "doc" / APP_NAME

        for directory in (
            debian_dir,
            bin_dir,
            libexec_dir,
            ibus_dir,
            lang_dir,
            dbus_dir,
            apps_dir,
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

        # 2. Engine launcher, GNOME Settings setup helper, and accentor-setup CLI executables.
        launcher = libexec_dir / f"ibus-engine-{APP_NAME}"
        launcher.write_text(
            "#!/bin/sh\n"
            "# SPDX-License-Identifier: GPL-3.0-or-later\n"
            'exec /usr/bin/python3 -m accentor.engine.main "$@"\n',
            encoding="utf-8",
        )
        launcher.chmod(0o755)

        setup_helper = libexec_dir / f"ibus-setup-{APP_NAME}"
        prefs_script = (
            "#!/bin/sh\n"
            "# SPDX-License-Identifier: GPL-3.0-or-later\n"
            'exec /usr/bin/python3 -m accentor.ui.app "$@"\n'
        )
        setup_helper.write_text(prefs_script, encoding="utf-8")
        setup_helper.chmod(0o755)

        prefs_cli = bin_dir / f"{APP_NAME}-prefs"
        prefs_cli.write_text(prefs_script, encoding="utf-8")
        prefs_cli.chmod(0o755)

        setup_cli = bin_dir / f"{APP_NAME}-setup"
        setup_cli.write_text(
            "#!/bin/sh\n"
            "# SPDX-License-Identifier: GPL-3.0-or-later\n"
            'exec /usr/bin/python3 -m accentor.cli "$@"\n',
            encoding="utf-8",
        )
        setup_cli.chmod(0o755)

        desktop_tpl = (root / "data" / "desktop" / f"{APP_ID}.desktop.in").read_text(
            encoding="utf-8"
        )
        (apps_dir / f"{APP_ID}.desktop").write_text(
            desktop_tpl.replace("@PREFS_EXEC@", f"/usr/bin/{APP_NAME}-prefs"),
            encoding="utf-8",
        )

        # 3. IBus component XML pointing to /usr/libexec/ibus-{engine,setup}-accentor.
        template = (root / "data" / "ibus" / f"{APP_NAME}.xml.in").read_text(encoding="utf-8")
        rendered_xml = _render_component_xml(
            template,
            exec_path=Path(f"/usr/libexec/ibus-engine-{APP_NAME}"),
            setup_path=Path(f"/usr/libexec/ibus-setup-{APP_NAME}"),
            version=version,
        )
        (ibus_dir / f"{APP_NAME}.xml").write_text(rendered_xml, encoding="utf-8")

        # 4. Data assets and system-wide GNOME Shell 50 extension.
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
        _populate_extension_tree(root, ext_dir)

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
            "Recommends: gjs, gnome-shell (>= 50), gir1.2-gtk-4.0, gir1.2-adw-1\n"
            "Homepage: https://github.com/PIO-VIA/accentor\n"
            "Description: Hold-key accented character input method for Linux / GNOME / Wayland\n"
            " Accentor reproduces macOS-style press-and-hold accented character selection\n"
            " via an IBus input engine bundled with a GNOME Shell 50 popup extension.\n"
            " Run 'accentor-setup enable' after installation to activate for your user.\n"
        )
        (debian_dir / "control").write_text(control, encoding="utf-8")

        postinst = (
            "#!/bin/sh\n"
            "set -e\n"
            "if command -v glib-compile-schemas >/dev/null 2>&1; then\n"
            "  glib-compile-schemas /usr/share/glib-2.0/schemas || true\n"
            "fi\n"
            "echo 'Accentor installed. Run: accentor-setup enable'\n"
        )
        postrm = (
            "#!/bin/sh\n"
            "set -e\n"
            "if command -v glib-compile-schemas >/dev/null 2>&1; then\n"
            "  glib-compile-schemas /usr/share/glib-2.0/schemas || true\n"
            "fi\n"
        )
        for hook_name, script in (("postinst", postinst), ("postrm", postrm)):
            hook_path = debian_dir / hook_name
            hook_path.write_text(script, encoding="utf-8")
            hook_path.chmod(0o755)

        subprocess.run(  # noqa: S603 - fixed local dpkg-deb build invocation
            [dpkg_deb, "--root-owner-group", "--build", str(pkg), str(deb_path)],
            check=True,
            capture_output=True,
        )

    return deb_path


def build_universal_tarball(root: Path, out_dir: Path, *, version: str) -> Path:
    """Build a standalone Linux tarball (.tar.gz) with install.sh / uninstall.sh for any distro."""
    out_dir.mkdir(parents=True, exist_ok=True)
    tar_path = out_dir / f"{APP_NAME}-{version}-linux.tar.gz"
    prefix = f"{APP_NAME}-{version}"

    with tempfile.TemporaryDirectory(prefix="accentor-tar-") as tmp:
        stage = Path(tmp) / prefix
        stage.mkdir(parents=True)

        for top_file in ("install.sh", "uninstall.sh", "LICENSE", "README.md", "CHANGELOG.md"):
            dst = stage / top_file
            shutil.copy2(root / top_file, dst)
            if top_file.endswith(".sh"):
                dst.chmod(0o755)

        shutil.copytree(
            root / "src" / APP_NAME,
            stage / "src" / APP_NAME,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
        )
        shutil.copytree(
            root / "data",
            stage / "data",
            ignore=shutil.ignore_patterns("gschemas.compiled"),
        )
        shutil.copytree(root / "extension", stage / "extension")

        with tarfile.open(tar_path, "w:gz") as tf:
            tf.add(stage, arcname=prefix)

    return tar_path


def write_sha256sums(artifacts: list[Path], out_dir: Path) -> Path:
    """Generate ``SHA256SUMS.txt`` for all built release artifacts."""
    sums_path = out_dir / "SHA256SUMS.txt"
    lines: list[str] = []
    for artifact in sorted(artifacts, key=lambda p: p.name):
        digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
        lines.append(f"{digest}  {artifact.name}")
    sums_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return sums_path


def main(argv: list[str] | None = None) -> int:
    """Build all end-user release artifacts into ``dist/``."""
    parser = argparse.ArgumentParser(
        description="Build Accentor .deb, GNOME extension .zip, universal .tar.gz, and SHA256SUMS."
    )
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
    tarball = build_universal_tarball(root, args.out_dir, version=args.version)
    sums = write_sha256sums([ext_zip, deb_pkg, tarball], args.out_dir)

    print(f"Built Debian package (all-in-one) : {deb_pkg}")
    print(f"Built GNOME extension archive     : {ext_zip}")
    print(f"Built universal Linux tarball     : {tarball}")
    print(f"Built checksum manifest           : {sums}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
