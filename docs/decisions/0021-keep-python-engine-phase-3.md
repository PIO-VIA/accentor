# ADR 0021: Retain Python Engine After Phase 3 Live Measurements

- **Status**: Accepted
- **Date**: 2026-12-06

## Context

ADR 0006 established explicit performance budgets to decide whether the IBus engine should remain in Python or be ported to Rust:

- Live engine idle memory: `< 50 MiB Pss`
- Key-event processing latency (p99): `< 1 ms` (`< 1000 µs`)
- Normal typing perception: no perceptible degradation

## Measured Evidence (Ubuntu 26.04 LTS / GNOME 50.1 / Python 3.14.4 / IBus 1.5.34-rc2)

Collected via `.venv/bin/python scripts/measure.py --live` on the running engine (`PID 678232`, `735` real desktop key events):

- **Memory**: `Pss = 17.0 MiB` (`17,437 kB`), `Rss = 33.7 MiB` — nearly **3× below** the `50 MiB` budget.
- **Latency (all 735 live events)**: `p50 = 58.5 µs`, `p95 = 381.2 µs`, **`p99 = 436.1 µs` (`0.44 ms`)** — more than **2× below** the `1 ms` budget.
- **Normal passthrough keys (`handled=False`, 225 events)**: `p50 = 49.1 µs`, **`p99 = 169.1 µs` (`0.17 ms`)**.
- **Cold engine startup** (median of 5 runs): `196.7 ms`.
- **Stability**: `0` `fail_open` events; manual GTK typing verified smooth.

## Decision

**Keep the IBus engine in Python** for `0.1.0` and proceed to Phase 4 (D-Bus interface and GNOME Shell extension). Do not port to Rust at this stage.

## Consequences

- Avoids premature complexity from immature Rust IBus bindings (`R9`) while delivering sub-millisecond p99 latency and `17 MiB Pss`.
- Re-measure after adding v2 dictionaries / contextual ranking; the pure `HoldCore` specification and 100%-covered test suite remain ready if a future Rust port is ever warranted.
