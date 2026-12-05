# ADR 0010: Communicate Between Engine and Extension over Session D-Bus

- **Status**: Accepted (migrated from D10)
- **Date**: 2026-12-05

## Context

The Python IBus engine runs in its own process, while the GNOME Shell extension runs inside `gnome-shell` (GJS). They need low-latency, non-blocking local IPC with presence monitoring.

## Decision

Use **session D-Bus** via GDBus (`Gio`) on both sides, defined in a single shared XML interface under `data/dbus/` with an explicit interface version. The engine monitors extension presence via `Gio.bus_watch_name` and avoids synchronous D-Bus calls on the key-handling path.

## Consequences

- Native to GNOME with zero extra dependencies.
- Automatic fallback to `NativePresenter` when the extension's bus name vanishes.
- Shared XML file prevents protocol drift between Python and GJS.
