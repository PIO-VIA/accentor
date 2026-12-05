# ADR 0005: Keep a Portable, Dependency-Free Pure Core

- **Status**: Accepted (migrated from D5)
- **Date**: 2026-12-05

## Context

Tightly coupling state transitions to IBus callbacks or GLib timers makes unit testing slow, flaky, and impossible without a desktop session, and locks the logic to a single input framework.

## Decision

Keep all press-and-hold state machine logic, language loading, and variant ranking inside pure Python modules (`src/accent_hold/core/`, `languages/`, `ranking/`) with **zero** dependencies on `gi`, IBus, GNOME, or the wall clock.

## Consequences

- Deterministic unit and property-based testing (`hypothesis`) runs in milliseconds in headless CI.
- Future desktop adapters (e.g., fcitx5) can reuse `HoldCore` directly.
- If performance budgets ever require porting the engine to Rust (ADR 0006), the core and its tests act as an exact specification.
