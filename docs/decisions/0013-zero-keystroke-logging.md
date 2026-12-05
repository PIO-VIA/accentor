# ADR 0013: Privacy by Design — Never Log Typed Characters

- **Status**: Accepted (migrated from D13)
- **Date**: 2026-12-05

## Context

An input method engine observes every keystroke typed by the user, including passwords, messages, and private notes. Accidentally logging characters in debug logs or exception reports would constitute a severe privacy breach.

## Decision

**Never log, print, persist, or transmit typed characters** anywhere in the engine or extension. Logs may record only non-sensitive timing durations and structural state/error types. Automated tests must assert that captured logs during keystroke sequences contain none of the typed characters.

## Consequences

- Strong privacy guarantee suitable for an open-source input method.
- `ruff` rule `T20` (no stray `print`) and a dedicated privacy non-leak test enforce this continuously in CI.
