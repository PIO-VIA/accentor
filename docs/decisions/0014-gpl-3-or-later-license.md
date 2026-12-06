# ADR 0014: License Under GPL-3.0-or-later

- **Status**: Accepted (migrated from D14; confirmed by PIO on 2026-12-06)
- **Date**: 2026-12-05

## Context

The project will be published as open source and its GNOME Shell extension is intended for submission to `extensions.gnome.org`, which requires a GPLv2+ compatible license.

## Decision

License `accent-hold` under **GNU General Public License v3.0 or later** (`GPL-3.0-or-later`), with SPDX headers in all source files.

## Consequences

- Compatible with `extensions.gnome.org` guidelines (pure ES modules, no obfuscation, no subprocesses, complete `disable()` cleanup).
- Confirmed by PIO as the project license.
