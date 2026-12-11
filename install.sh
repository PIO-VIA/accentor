#!/usr/bin/env sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Standalone, reversible installer for Accentor on any Linux / GNOME distribution
# (Ubuntu, Debian, Fedora, Arch, openSUSE). Requires no pip, venv, or git.

set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
APP_NAME="accentor"
DBUS_BUS_NAME="io.github.pio_via.Accentor"
DBUS_INTERFACE="io.github.pio_via.Accentor.Popup"
GSETTINGS_SCHEMA="org.gnome.shell.extensions.accentor"
EXT_UUID="accentor@pio-via.github.io"
VERSION="0.3.0"

USER_SHARE="$HOME/.local/share/$APP_NAME"
USER_PY_DIR="$USER_SHARE/python"
USER_LIBEXEC="$HOME/.local/libexec"
USER_BIN="$HOME/.local/bin"
USER_APPS="$HOME/.local/share/applications"
USER_EXT_DIR="$HOME/.local/share/gnome-shell/extensions/$EXT_UUID"
USER_GLIB_SCHEMAS="$HOME/.local/share/glib-2.0/schemas"
SYSTEM_IBUS_XML="/usr/share/ibus/component/$APP_NAME.xml"

print_dep_hint() {
    echo "" >&2
    echo "Install missing dependencies for your distribution:" >&2
    if command -v apt >/dev/null 2>&1; then
        echo "  sudo apt install ibus python3-gi gir1.2-ibus-1.0 gjs libglib2.0-bin" >&2
    elif command -v dnf >/dev/null 2>&1; then
        echo "  sudo dnf install ibus python3-gobject ibus-libs gjs glib2" >&2
    elif command -v pacman >/dev/null 2>&1; then
        echo "  sudo pacman -S ibus python-gobject gjs glib2" >&2
    else
        echo "  Required: python3 (>=3.11), ibus, PyGObject (IBus 1.0 typelib), gjs, glib-compile-schemas" >&2
    fi
}

echo "==> Checking system prerequisites..."
if ! command -v python3 >/dev/null 2>&1 || ! command -v ibus >/dev/null 2>&1 || ! command -v glib-compile-schemas >/dev/null 2>&1; then
    echo "Error: missing python3, ibus, or glib-compile-schemas." >&2
    print_dep_hint
    exit 1
fi

if ! /usr/bin/python3 -c "import sys, gi; assert sys.version_info >= (3, 11); gi.require_version('IBus', '1.0'); from gi.repository import IBus" >/dev/null 2>&1; then
    echo "Error: /usr/bin/python3 (>= 3.11) with PyGObject IBus 1.0 typelib is required." >&2
    print_dep_hint
    exit 1
fi

echo "==> [1/5] Installing standalone Accentor Python package & data to $USER_SHARE"
rm -rf "$USER_PY_DIR/$APP_NAME" "$USER_SHARE/languages" "$USER_SHARE/dbus"
mkdir -p "$USER_PY_DIR" "$USER_SHARE/languages" "$USER_SHARE/dbus" "$USER_LIBEXEC" "$USER_BIN"
cp -R "$SCRIPT_DIR/src/$APP_NAME" "$USER_PY_DIR/$APP_NAME"
find "$USER_PY_DIR/$APP_NAME" -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null || true
cp "$SCRIPT_DIR/data/languages/"*.toml "$USER_SHARE/languages/"
cp "$SCRIPT_DIR/data/dbus/$DBUS_INTERFACE.xml" "$USER_SHARE/dbus/"

echo "==> [2/5] Creating launchers ($USER_LIBEXEC/ibus-{engine,setup}-$APP_NAME, $USER_BIN/accentor-{setup,prefs})"
cat > "$USER_LIBEXEC/ibus-engine-$APP_NAME" <<EOF
#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
export PYTHONPATH="$USER_PY_DIR\${PYTHONPATH:+:\$PYTHONPATH}"
exec /usr/bin/python3 -m accentor.engine.main "\$@"
EOF
chmod 0755 "$USER_LIBEXEC/ibus-engine-$APP_NAME"

cat > "$USER_LIBEXEC/ibus-setup-$APP_NAME" <<EOF
#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
export PYTHONPATH="$USER_PY_DIR\${PYTHONPATH:+:\$PYTHONPATH}"
exec /usr/bin/python3 -m accentor.ui.app "\$@"
EOF
chmod 0755 "$USER_LIBEXEC/ibus-setup-$APP_NAME"

cp "$USER_LIBEXEC/ibus-setup-$APP_NAME" "$USER_BIN/accentor-prefs"
chmod 0755 "$USER_BIN/accentor-prefs"

mkdir -p "$USER_APPS"
sed -e "s|@PREFS_EXEC@|$USER_BIN/accentor-prefs|g" \
    "$SCRIPT_DIR/data/desktop/$DBUS_BUS_NAME.desktop.in" > "$USER_APPS/$DBUS_BUS_NAME.desktop"

cat > "$USER_BIN/accentor-setup" <<EOF
#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
export PYTHONPATH="$USER_PY_DIR\${PYTHONPATH:+:\$PYTHONPATH}"
exec /usr/bin/python3 -m accentor.cli "\$@"
EOF
chmod 0755 "$USER_BIN/accentor-setup"

echo "==> [3/5] Installing GNOME Shell extension & compiled GSettings schema to $USER_EXT_DIR"
rm -rf "$USER_EXT_DIR"
mkdir -p "$USER_EXT_DIR/dbus" "$USER_EXT_DIR/schemas" "$USER_GLIB_SCHEMAS"
for f in metadata.json extension.js emoji_data.js emoji_popup.js popup.js positioning.js prefs.js stylesheet.css; do
    cp "$SCRIPT_DIR/extension/$f" "$USER_EXT_DIR/$f"
done
cp "$SCRIPT_DIR/data/dbus/$DBUS_INTERFACE.xml" "$USER_EXT_DIR/dbus/"
cp "$SCRIPT_DIR/data/schemas/$GSETTINGS_SCHEMA.gschema.xml" "$USER_EXT_DIR/schemas/"
cp "$SCRIPT_DIR/data/schemas/$GSETTINGS_SCHEMA.gschema.xml" "$USER_GLIB_SCHEMAS/"
glib-compile-schemas --strict "$USER_EXT_DIR/schemas"
glib-compile-schemas --strict "$USER_GLIB_SCHEMAS"

echo "==> [4/5] Registering IBus component XML ($SYSTEM_IBUS_XML — requires sudo)"
RENDERED_XML="$USER_SHARE/$APP_NAME.xml"
sed \
    -e "s|@DBUS_BUS_NAME@|$DBUS_BUS_NAME|g" \
    -e "s|@APP_NAME@|$APP_NAME|g" \
    -e "s|@EXEC_PATH@|$USER_LIBEXEC/ibus-engine-$APP_NAME|g" \
    -e "s|@SETUP_PATH@|$USER_LIBEXEC/ibus-setup-$APP_NAME|g" \
    -e "s|@VERSION@|$VERSION|g" \
    "$SCRIPT_DIR/data/ibus/$APP_NAME.xml.in" > "$RENDERED_XML"
sudo install -Dm644 "$RENDERED_XML" "$SYSTEM_IBUS_XML"

echo "==> [5/5] Enabling Accentor in your GNOME session (backing up prior input sources)"
"$USER_BIN/accentor-setup" enable

echo ""
echo "To uninstall cleanly at any time, run: ./uninstall.sh"
