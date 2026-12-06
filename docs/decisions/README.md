# Architecture Decision Records (ADRs)

This directory records all structural decisions for **Accentor** (originally developed under the working name `accent-hold`). Decisions 0001–0015 were migrated from `docs/PROJECT.md` (D1–D15); subsequent numbers record new decisions made during implementation.

| ADR | Title | Status |
|---|---|---|
| [0001](0001-target-linux-first.md) | Target Linux first | Accepted |
| [0002](0002-target-gnome-wayland.md) | Target GNOME on Wayland | Accepted |
| [0003](0003-ibus-input-engine.md) | Use an IBus input engine | Accepted |
| [0004](0004-gnome-shell-extension-popup.md) | Render popup via a GNOME Shell extension | Accepted |
| [0005](0005-portable-pure-core.md) | Keep a portable, dependency-free pure core | Accepted |
| [0006](0006-python-first-with-budgets.md) | Implement engine in Python first with measured budgets | Accepted |
| [0007](0007-timer-in-adapter.md) | Place the hold timer in the adapter, not the core | Accepted |
| [0008](0008-engine-as-source-of-truth.md) | Engine is the single source of truth for keys and commits | Accepted |
| [0009](0009-native-ibus-lookup-fallback.md) | Mandatory fallback to native IBus LookupTable | Accepted |
| [0010](0010-session-dbus-ipc.md) | Communicate between engine and extension over session D-Bus | Accepted |
| [0011](0011-gsettings-configuration.md) | Use GSettings and libadwaita `prefs.js` for configuration | Accepted |
| [0012](0012-never-intercept-system-shortcuts.md) | Never intercept Ctrl / Alt / Super shortcuts | Accepted |
| [0013](0013-zero-keystroke-logging.md) | Privacy by design: never log typed characters | Accepted |
| [0014](0014-gpl-3-or-later-license.md) | License under GPL-3.0-or-later | Accepted |
| [0015](0015-rejected-approaches.md) | Rejected approaches (independent popup, evdev, Flatpak engine) | Accepted |
| [0016](0016-src-package-layout.md) | Adopt standard `src/` package layout | Accepted |
| [0017](0017-build-backend-hatchling.md) | Use `hatchling` as the PEP 621 build backend | Accepted |
| [0018](0018-project-and-dbus-naming.md) | Project name, D-Bus identifiers, and confirmed budgets | Superseded by 0023 (naming) |
| [0019](0019-typed-immutable-core-actions.md) | Typed immutable dataclasses for core actions | Accepted |
| [0020](0020-private-log-and-ibus-install.md) | User-private log path and IBus component installation | Accepted |
| [0021](0021-keep-python-engine-phase-3.md) | Retain Python engine after Phase 3 live measurements | Accepted |
| [0022](0022-gnome-shell-50-popup-protocol.md) | GNOME Shell 50 popup D-Bus contract, positioning, and St CSS | Accepted |
| [0023](0023-rename-to-accentor.md) | Rename project to Accentor | Accepted |
