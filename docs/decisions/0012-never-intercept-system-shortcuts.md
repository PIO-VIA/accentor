# ADR 0012: Never Intercept Ctrl / Alt / Super Shortcuts

- **Status**: Accepted (migrated from D12)
- **Date**: 2026-12-05

## Context

Intercepting keyboard shortcuts (`Ctrl+C`, `Alt+Tab`, `Super+Space`, etc.) would break desktop workflows and make the input method unusable.

## Decision

Any key event carrying `Ctrl`, `Alt`, or `Super` modifiers is never consumed as a variant letter. The adapter maps such combinations to the `"Other"` token so `HoldCore` commits any pending base letter and returns `handled = False`. Standalone modifier presses (`Shift`, `Ctrl`, `Alt`, `Super`, `CapsLock`) are ignored without changing state.

## Consequences

- System and application shortcuts continue to work reliably even mid-hold.
- No pending character is swallowed before a shortcut runs.
