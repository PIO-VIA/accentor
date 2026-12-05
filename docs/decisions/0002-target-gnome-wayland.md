# ADR 0002: Target GNOME on Wayland

- **Status**: Accepted (migrated from D2)
- **Date**: 2026-12-05

## Context

Linux desktops differ widely in how compositors and input method popups work (GNOME/Mutter, KDE/KWin, wlroots compositors). Focusing on one mainstream desktop keeps complexity manageable and maximizes open-source reach.

## Decision

Target **GNOME on Wayland** (reference environment: Ubuntu 26.04 LTS, GNOME Shell 50.1).

## Consequences

- Packaging, extension APIs, and manual testing focus on GNOME Shell on Wayland.
- X11-specific positioning workarounds are not used.
- Other desktops (e.g., KDE Plasma via fcitx5) remain feasible later thanks to the portable core (ADR 0005).
