# ADR 0007: Place the Hold Timer in the Adapter, Not the Core

- **Status**: Accepted (migrated from D7)
- **Date**: 2026-12-05

## Context

Detecting a key hold requires measuring elapsed time (default 300 ms). Embedding real timers or wall-clock calls inside `HoldCore` would couple the core to GLib's main loop and make tests slow or non-deterministic.

## Decision

`HoldCore` exposes an explicit `timeout()` method. The IBus adapter manages the actual timer via `GLib.timeout_add` and cancels it on commit, focus loss, reset, or disable. Late timers arriving outside `PENDING` are ignored by `HoldCore`.

## Consequences

- Tests simulate arbitrary hold durations instantaneously without sleeping.
- Timer lifecycle bugs are isolated to the thin adapter layer.
