# ADR 0001: Target Linux First

- **Status**: Accepted (migrated from D1)
- **Date**: 2026-12-05

## Context

`accent-hold` aims to bring macOS-style press-and-hold accented character input to QWERTY keyboards. Supporting Windows, macOS, and Linux simultaneously would require completely different OS input architectures (TSF on Windows, already built-in on macOS, IBus/fcitx5 on Linux).

## Decision

Target **Linux** first.

## Consequences

- Input integration relies on Linux desktop input method frameworks.
- Windows and macOS are explicitly out of scope for `0.1.0`.
