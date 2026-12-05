# ADR 0009: Mandatory Fallback to Native IBus LookupTable

- **Status**: Accepted (migrated from D9)
- **Date**: 2026-12-05

## Context

GNOME Shell extensions may be disabled by the user or temporarily broken after a GNOME upgrade. Users must still be able to type accented characters reliably.

## Decision

Always maintain a working `NativePresenter` backed by `IBus.LookupTable`. When the GNOME Shell extension is absent, disabled, or disappears from D-Bus, the engine automatically switches to `NativePresenter`.

## Consequences

- `accent-hold` works out of the box even before installing the extension (Phase 2).
- The `PopupPresenter` protocol cleanly separates presentation from input logic.
