# ADR 0011: Use GSettings and libadwaita `prefs.js` for Configuration

- **Status**: Accepted (migrated from D11)
- **Date**: 2026-12-05

## Context

Both the IBus engine and the GNOME Shell extension need live access to user preferences (hold threshold, active language, theme, animations) and a standard GNOME settings UI.

## Decision

Store user configuration in a compiled **GSettings** schema (`data/schemas/`) and expose a **libadwaita** preferences window via `prefs.js`. The pure core receives a plain immutable `HoldConfig` dataclass populated by the adapter.

## Consequences

- Live configuration updates without restarting the engine or shell when reasonable.
- Core stays completely decoupled from GSettings and GLib.
- Build and install scripts must compile the schema with `glib-compile-schemas` (`libglib2.0-bin`).
