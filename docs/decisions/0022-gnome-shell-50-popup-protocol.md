# ADR 0022: GNOME Shell 50 Popup D-Bus Contract, Positioning, and St CSS

- **Status**: Accepted
- **Date**: 2026-12-06

## Context

Phase 4 introduces the session D-Bus interface and GNOME Shell 50 extension (`extension/`). Live inspection of GNOME Shell 50.1 (`libshell-18.so`, `ibusCandidatePopup.js`, `gnome-shell-theme.gresource`) established three concrete constraints:

1. **D-Bus bus name isolation**: The IBus engine already claims `io.github.pio_via.AccentHold` as its IBus component name; the extension should own a distinct session bus name (`io.github.pio_via.AccentHold.Popup`) to avoid collisions.
2. **St CSS limitations**: GNOME Shell's `St` stylesheet engine does **not** support browser CSS custom properties (`var(--*)`). Styling must use explicit CSS classes (`.accent-hold-dark` / `.accent-hold-light`) toggled from `org.gnome.desktop.interface color-scheme`.
3. **GNOME 50 St/Clutter & Wayland APIs**: `St.BoxLayout` uses `orientation: Clutter.Orientation.HORIZONTAL/VERTICAL` and `add_child()`; cursor coordinates from IBus clients are converted to stage coordinates via `focusWindow.protocol_to_stage_rect(rect)` (matching GNOME Shell's own `ibusCandidatePopup.js`).

## Decision

1. Define a single shared introspection XML file `data/dbus/io.github.pio_via.AccentHold.Popup.xml` (with read-only `InterfaceVersion = 1`, methods `Show`, `Select`, `Hide`, and signal `VariantClicked`) loaded by both Python (`Gio.DBusNodeInfo`) and GJS (`Gio.DBusExportedObject.wrapJSObject`).
2. Use strictly asynchronous GDBus calls (`Gio.DBusProxy.call`) from Python with `Gio.bus_watch_name` automatic fallback to `NativePresenter` on absence, version mismatch, or async call failure.
3. Isolate pure popup geometry (top-edge flipping, multi-monitor clamping, HiDPI `scaleFactor`, and fallback window/monitor placement when cursor rect is missing or invalid) into `extension/positioning.js`, tested directly with `node --test`.

## Consequences

- Zero blocking calls on the keyboard path; zero drift between Python and GJS D-Bus signatures.
- Popup works reliably across light/dark GNOME themes, multi-monitor setups, HiDPI displays, and applications that omit cursor rectangles.
- Automatic, transparent fallback to `IBus.LookupTable` whenever the extension is disabled or incompatible.
