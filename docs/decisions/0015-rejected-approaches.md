# ADR 0015: Rejected Approaches

- **Status**: Accepted (migrated from D15)
- **Date**: 2026-12-05

## Context

Several alternative architectures were considered early in the project and must not be re-introduced without compelling new evidence.

## Decision

Explicitly reject:

1. **Independent popup process (Electron, Tauri, or standalone GTK window)**: cannot position itself at cursor coordinates under GNOME/Wayland (Mutter does not support `wlr-layer-shell`).
2. **Low-level `evdev`/`uinput` keylogger daemon**: fragile under Wayland, requires elevated device permissions, creates security and trust issues.
3. **Flatpak packaging for the IBus engine**: an IBus engine runs integrated with the session's `ibus-daemon` and does not fit Flatpak sandboxing.

## Consequences

- Keeps engineering effort focused on the supported IBus + GNOME Shell extension architecture.
- Packaging will target system/user installation (`make install`), `.deb`, and `extensions.gnome.org`.
