# ADR 0019: Typed Immutable Dataclasses for Core Actions

- **Status**: Accepted
- **Date**: 2026-12-06

## Context

`docs/PROJECT.md` (section 7.1) originally described actions returned by `HoldCore` as untyped tuples (`("preedit", text)`, `("commit", text)`, `("show", variants, index)`, `("select", index)`, `("hide",)`). While lightweight, untyped string-tagged tuples prevent exhaustive static type checking with `mypy --strict`, invite typos in string tags, and make pattern matching less self-documenting.

## Decision

Represent core actions as frozen, slotted dataclasses in `src/accent_hold/core/actions.py`:

- `Preedit(text: str)`
- `Commit(text: str)`
- `Show(variants: tuple[str, ...], selected: int)`
- `Select(index: int)`
- `Hide()`

Combined as a union type `Action = Preedit | Commit | Show | Select | Hide`, returned in immutable tuples (`tuple[Action, ...]`).

## Consequences

- Exhaustive structural pattern matching (`match action:`) verified by `mypy --strict`.
- Immutability (`frozen=True`, `tuple`) prevents accidental mutation by callers or presenters.
- Minimal memory and CPU overhead thanks to `slots=True`.
