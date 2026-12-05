# ADR 0008: Engine Is the Single Source of Truth for Keys and Commits

- **Status**: Accepted (migrated from D8)
- **Date**: 2026-12-05

## Context

Splitting key handling between the IBus engine and the GNOME Shell extension would create race conditions, duplicate state, and breakage if the extension crashes or is disabled.

## Decision

The **IBus engine is the single source of truth**. It reads all key events (letters, digits, arrows, `Return`, `Escape`), updates state, and commits text. The GNOME Shell extension only renders UI state and emits a mouse-click signal (`VariantClicked`) back to the engine.

## Consequences

- Typed text remains accurate even if the extension crashes or is unavailable.
- The extension stays minimal, easier to review for extensions.gnome.org, and simpler to maintain across GNOME versions.
