# Performance Budgets and Measurements

This document tracks non-functional performance budgets and reproducible measurements over time.

## Budgets

| Metric | Target Budget | Measurement Method |
|---|---|---|
| Engine idle memory | **< 50 MiB** (`Pss`) | `/proc/<pid>/smaps_rollup` on the running engine |
| Key event processing latency (p99) | **< 1 ms** | Event durations recorded inside `do_process_key_event` |
| Normal typing perception | No perceptible degradation | Multi-application manual testing |

> **Decision rule (ADR 0006)**: if a budget is sustainably exceeded, evaluate porting the engine to Rust via a data-backed ADR. The pure Python core and its test suite serve as the executable specification.

## Baseline Environment Measurements

### 2026-12-05 — Phase 0 (Pre-Implementation Baseline)

- **OS**: Ubuntu 26.04 LTS (`resolute`)
- **Session**: GNOME 50.1 on Wayland (`XDG_SESSION_TYPE=wayland`)
- **IBus**: `1.5.34-rc2` (`gir1.2-ibus-1.0 1.5.34~rc2-1`)
- **Python**: `3.14.4` with `PyGObject 3.56.2`

| Measurement | Result | Notes |
|---|---|---|
| `python3` importing `gi.repository.IBus` — `Rss` | `30,348 kB` (≈ 29.6 MiB) | Includes shared library pages |
| `python3` importing `gi.repository.IBus` — `Pss` | `14,907 kB` (≈ 14.6 MiB) | Proportional Set Size via `/proc/<pid>/smaps_rollup`; well below the 50 MiB budget |
| `HoldCore` benchmark (`scripts/measure.py`) | *Pending Phase 1* | To be recorded once `HoldCore` is implemented |
| Live IBus engine `Pss` and p99 latency | *Pending Phase 3* | To be recorded once `AccentHoldEngine` is running |
