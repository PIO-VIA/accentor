# ADR 0006: Implement Engine in Python First with Measured Budgets

- **Status**: Accepted (migrated from D6)
- **Date**: 2026-12-05

## Context

Rust would offer a smaller memory footprint than Python (~a few MiB vs. ~15 MiB `Pss` / ~30 MiB `Rss`), but starting in Rust introduces unknown binding maturity for IBus (`zbus` or C FFI) at the same time as validating Wayland/IBus behavior. Furthermore, end-to-end latency is dominated by the intentional ~300 ms hold threshold, `ibus-daemon` IPC, and compositor frame time (~16 ms at 60 Hz), not Python state-machine execution.

## Decision

Implement the initial engine in **Python (≥ 3.11) + PyGObject**, governed by explicit, measured budgets:

- Idle engine memory: `< 50 MiB Pss` (`/proc/<pid>/smaps_rollup`).
- Key event processing latency (p99): `< 1 ms`.

## Consequences

- Faster, safer iteration on IBus and Wayland edge cases.
- If real measurements sustainably exceed either budget, a follow-up ADR backed by benchmark data will evaluate porting the engine to Rust.
