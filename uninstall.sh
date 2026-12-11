#!/usr/bin/env sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Clean, reversible uninstaller matching install.sh.

set -eu

APP_NAME="accentor"
GSETTINGS_SCHEMA="org.gnome.shell.extensions.accentor"
EXT_UUID="accentor@pio-via.github.io"

USER_SHARE="$HOME/.local/share/$APP_NAME"
USER_LIBEXEC="$HOME/.local/libexec"
USER_BIN="$HOME/.local/bin"
USER_APPS="$HOME/.local/share/applications"
USER_EXT_DIR="$HOME/.local/share/gnome-shell/extensions/$EXT_UUID"
USER_GLIB_SCHEMAS="$HOME/.local/share/glib-2.0/schemas"
SYSTEM_IBUS_XML="/usr/share/ibus/component/$APP_NAME.xml"

echo "==> [1/4] Disabling Accentor and restoring backed-up GNOME input sources"
if [ -x "$USER_BIN/accentor-setup" ]; then
    "$USER_BIN/accentor-setup" disable
elif command -v accentor-setup >/dev/null 2>&1; then
    accentor-setup disable
else
    gnome-extensions disable "$EXT_UUID" 2>/dev/null || true
fi

echo "==> [2/4] Removing system IBus component XML ($SYSTEM_IBUS_XML)"
if [ -f "$SYSTEM_IBUS_XML" ]; then
    sudo rm -f "$SYSTEM_IBUS_XML"
    ibus write-cache 2>/dev/null || true
fi

echo "==> [3/4] Removing user-space Accentor files and GNOME extension"
rm -rf "$USER_EXT_DIR" "$USER_SHARE"
rm -f "$USER_LIBEXEC/ibus-engine-$APP_NAME" "$USER_LIBEXEC/ibus-setup-$APP_NAME" "$USER_BIN/accentor-setup" "$USER_BIN/accentor-prefs" "$USER_APPS/$GSETTINGS_SCHEMA.desktop"
if [ -f "$USER_GLIB_SCHEMAS/$GSETTINGS_SCHEMA.gschema.xml" ]; then
    rm -f "$USER_GLIB_SCHEMAS/$GSETTINGS_SCHEMA.gschema.xml"
    glib-compile-schemas "$USER_GLIB_SCHEMAS" 2>/dev/null || true
fi

echo "==> [4/4] Restarting IBus"
ibus restart 2>/dev/null || true
echo "Accentor has been cleanly uninstalled."
