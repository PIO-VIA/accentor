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
| `HoldCore` benchmark (`scripts/measure.py`) | *See Phase 1 below* | Measured on 2026-12-06 |
| Live IBus engine `Pss` and p99 latency | *See Phase 3 below* | Measured on 2026-12-06 |

### 2026-12-06 — Phase 1 (`HoldCore` Pure Python Benchmark)

- **Command**: `.venv/bin/python scripts/measure.py` (10,000 cycles = 110,000 mixed key events: normal pass-through, short taps, hold + auto-repeat + timeout + digit pick, fast-typing rollovers)
- **OS / Kernel**: Ubuntu 26.04 LTS (`Linux-7.0.0-44-generic-x86_64-with-glibc2.43`)
- **Python**: `3.14.4`

| Metric | Result | Budget | Status |
|---|---|---|---|
| `HoldCore` mean latency | `0.906 µs` | — | — |
| `HoldCore` p50 latency | `0.743 µs` | — | — |
| `HoldCore` p95 latency | `2.232 µs` | — | — |
| `HoldCore` p99 latency | **`3.259 µs` (0.003 ms)** | `< 1000 µs` (`< 1 ms`) | Well within budget (~300× headroom) |
| `HoldCore` max latency (110k events) | `2034.442 µs` | — | Isolated OS/GC tail outlier |
| Benchmark process memory (`Pss` / `Rss`) | `13.9 MiB` / `21.6 MiB` | `< 50 MiB Pss` (engine) | Pure core only (see live engine below) |

### 2026-12-06 — Phase 3 (Live IBus Engine Measurements)

- **Command**: `.venv/bin/python scripts/measure.py --live`
- **OS / Session**: Ubuntu 26.04 LTS (`Linux-7.0.0-44-generic-x86_64`), GNOME Shell `50.1` (Wayland), IBus `1.5.34-rc2`, Python `3.14.4` (`python3-gi 3.56.2`)
- **Live process**: `/usr/bin/python3 -m accent_hold.engine.main --ibus` (PID `678232`), after `735` real typed key events in a live desktop session.

| Metric | Measured Result | Budget | Status |
|---|---|---|---|
| Idle / active live engine memory (`Pss`) | **`17.0 MiB`** (`17,437 kB`) | `< 50.0 MiB` | **PASS** (~2.9× headroom) |
| Live engine `Rss` (informational) | `33.7 MiB` (`34,544 kB`) | — | Shared pages included |
| Live key event latency — overall `p99` (`735` events) | **`436.1 µs` (`0.44 ms`)** | `< 1000 µs` (`< 1 ms`) | **PASS** (~2.3× headroom) |
| Live key event latency — overall `mean` / `p50` / `p95` | `110.0 µs` / `58.5 µs` / `381.2 µs` | — | — |
| Passthrough keys (`handled=False`, `225` events) `p50` / `p99` / `max` | `49.1 µs` / **`169.1 µs`** / `361.6 µs` | `< 1000 µs` | **PASS** (~5.9× headroom) |
| Intercepted keys (`handled=True`, `510` events) `p50` / `p99` / `max` | `60.8 µs` / **`461.0 µs`** / `1835.2 µs` | `< 1000 µs` | **PASS** (includes IBus preedit/commit IPC) |
| Fail-open recoveries (`fail_open`) | **`0`** | `0` | **PASS** |
| Cold engine startup (median of 5 runs) | **`196.7 ms`** | — | Sub-200 ms cold import + pack load |

#### Decision (ADR 0006 & ADR 0021)

Every non-functional budget is satisfied with substantial headroom (`17.0 MiB Pss` vs `50 MiB`, `0.44 ms p99` vs `1 ms`, zero perceived typing latency). **Keep the engine in Python**; revisit only if future v2 dictionary/contextual ranking workloads exceed the budgets.
