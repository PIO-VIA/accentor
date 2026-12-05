# ADR 0004: Render Popup via a GNOME Shell Extension

- **Status**: Accepted (migrated from D4)
- **Date**: 2026-12-05

## Context

A key goal of `accent-hold` is a modern, theme-aware, cursor-anchored popup. An early idea used an independent GTK4 window with the Wayland `layer-shell` protocol, but **Mutter does not support `layer-shell`**, and normal Wayland client windows cannot position themselves at arbitrary screen coordinates.

## Decision

Render the custom popup inside a **GNOME Shell extension** written in GJS (`St`/`Clutter` + CSS).

## Consequences

- Full control over popup positioning (near the text cursor, edge flipping, multi-monitor, scaling), styling, and animations.
- GNOME Shell extensions can break across major GNOME releases; `metadata.json` must declare supported shell versions (starting with `"50"`).
- Requires a mandatory fallback to IBus's native candidate window (ADR 0009).
