# ADR 0003: Use an IBus Input Engine

- **Status**: Accepted (migrated from D3)
- **Date**: 2026-12-05

## Context

Under Wayland, regular applications cannot globally intercept keyboard events. Options evaluated were:

1. **IBus engine**: native to GNOME, standard input protocol, supports preedit and commit cleanly.
2. **fcitx5 C++ addon**: strong KDE support, but higher C++ complexity and still needs an extension (kimpanel) on GNOME.
3. **`evdev`/`uinput` daemon**: requires elevated privileges, fragile under Wayland, poor security posture.

## Decision

Implement the input mechanism as an **IBus engine**.

## Consequences

- Clean preedit (underlined provisional base letter) and commit lifecycle across Wayland apps without elevated permissions.
- Relies on GNOME's native IBus integration.
- Because only one IBus engine can be active at a time, switching between input sources must be clearly documented.
