# ADR 0018: Project Name, D-Bus Identifiers, and Confirmed Budgets

- **Status**: Superseded by [ADR 0023](0023-rename-to-accentor.md) for naming (budgets remain Accepted)
- **Date**: 2026-12-06

## Context

The project needed a definitive name, a reverse-DNS D-Bus identifier shared across the Python IBus engine, GNOME Shell extension, and GSettings schema, and confirmation of non-functional performance budgets.

## Decision

Confirmed by PIO:

1. **Project / package name**: `accent-hold` (Python package `accent_hold`).
2. **Application & D-Bus reverse-DNS identifier**: `io.github.pio_via.AccentHold`
   - D-Bus bus name: `io.github.pio_via.AccentHold`
   - D-Bus object path: `/io/github/pio_via/AccentHold/Popup`
   - D-Bus interface: `io.github.pio_via.AccentHold.Popup`
   - GSettings schema ID: `io.github.pio_via.AccentHold`
3. **Non-functional performance budgets**:
   - Idle engine memory: `< 50 MiB Pss`
   - Key event processing latency (p99): `< 1 ms`

All identifiers and default thresholds are centralized in `src/accent_hold/constants.py`.

## Consequences

- Zero scattered magic strings across Python modules, D-Bus XML, GSettings schemas, and the GNOME extension.
- Reverse-DNS naming adheres to freedesktop.org and GNOME conventions.
