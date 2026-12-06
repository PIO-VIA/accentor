# ADR 0023: Rename Project to Accentor

- **Status**: Accepted (supersedes naming in [ADR 0018](0018-project-and-dbus-naming.md))
- **Date**: 2026-12-06

## Context

`accent-hold` was chosen as an initial working name during early conception (`docs/PROJECT.md`). Prior to public release, PIO selected **Accentor** as the definitive, more memorable brand and package name.

## Decision

Rename the project and all public identifiers consistently to **Accentor**:

| Element | Identifier |
|---|---|
| Display / brand name | `Accentor` |
| CLI / PyPI / IBus engine name | `accentor` |
| Python package (`src/`) | `src/accentor/` (`import accentor`) |
| Reverse-DNS App / GSettings / IBus Component ID | `io.github.pio_via.Accentor` |
| Session D-Bus popup bus name & interface | `io.github.pio_via.Accentor.Popup` |
| D-Bus object path | `/io/github/pio_via/Accentor/Popup` |
| Shared D-Bus XML file | `data/dbus/io.github.pio_via.Accentor.Popup.xml` |
| IBus component template | `data/ibus/accentor.xml.in` |
| GNOME Shell extension UUID | `accentor@pio-via.github.io` |
| Engine GType / Extension JS class | `AccentorEngine` / `AccentorExtension` |
| St CSS class prefix | `.accentor-*` |

Performance budgets confirmed in ADR 0018 (`< 50 MiB Pss`, `< 1 ms p99`) remain unchanged.

## Consequences

- Single consistent brand across Python packaging, IBus, D-Bus, GSettings, and `extensions.gnome.org`.
- Any prior local installation under the working name `accent-hold` should be uninstalled before running `make install` for `accentor`.
