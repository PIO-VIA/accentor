# Contributing to `accent-hold`

Thank you for your interest in contributing to `accent-hold`! This guide explains how to set up your development environment, follow project conventions, and extend the project cleanly.

## Code of Conduct

All contributors are expected to follow our [Code of Conduct](CODE_OF_CONDUCT.md).

## Security & Privacy Rule (Non-Negotiable)

Because `accent-hold` handles live keyboard input:

- **Never log, print, persist, or transmit typed characters** — including in debug messages, exception tracebacks, or telemetry.
- Only anonymous timing metrics (event processing durations) and non-sensitive structural diagnostics (state names, error types) may be logged.
- Every pull request touching the engine adapter must keep the privacy non-leak test passing.

## Development Environment

### Prerequisites

- Python ≥ 3.11
- `git`, `make`
- For engine work (Phase 2+): `ibus`, `python3-gi`, `gir1.2-ibus-1.0`
- For extension work (Phase 4+): `gjs`, `gnome-shell`, `libglib2.0-bin`, Node.js (for ESLint)

### Setup

```bash
git clone <repository-url>
cd accent-hold
make venv
.venv/bin/pre-commit install
make check
```

## Coding Standards

- **Language**: code, identifiers, comments, docstrings, commit messages, and reference docs are written in **English**. User-facing strings must be prepared for localization (`gettext`).
- **SPDX header**: every source file begins with `# SPDX-License-Identifier: GPL-3.0-or-later` (or `// SPDX-License-Identifier: GPL-3.0-or-later` for JS).
- **Formatting & linting**: `ruff` (`make lint`, `make format`). Do not suppress lint rules without a short comment justifying why.
- **Type checking**: `mypy --strict` (`make typecheck`).
- **Runtime dependencies**: keep the core (`src/accent_hold/core/`, `languages/`, `ranking/`) strictly Python stdlib-only.
- **Tests**:
  - Core coverage must stay **≥ 95%**.
  - State machine invariants are verified with property-based tests (`hypothesis`).
- **Commit messages**: use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`, `ci:`). Keep commits small and atomic.
- **Architecture decisions**: any new structural decision requires an ADR in `docs/decisions/`.

## Extension Points (Open/Closed Principle)

`accent-hold` is designed so you can extend it **without modifying the core state machine**:

### 1. Adding a Language Pack

Language packs are pure TOML files in `data/languages/` (or user overrides in `~/.config/accent-hold/languages/` from Phase 5 onward):

```toml
[meta]
code = "es"
name = "Español"

[variants]
a = ["á"]
e = ["é"]
i = ["í"]
n = ["ñ"]
o = ["ó"]
u = ["ú", "ü"]

[uppercase_overrides]
# Required only when str.upper() yields more than one Unicode code point (e.g. "ß" = "ẞ")
```

Validation rules enforced by the loader:

- Keys must be a single character.
- No duplicate variants in a list.
- At most 9 variants per key (for digits `1`–`9`).
- Every uppercase derivation must be a single Unicode code point (provide `[uppercase_overrides]` otherwise).

### 2. Adding a `Ranker`

Implement the `Ranker` protocol (`rank(base, variants, ctx) -> list[str]`) in a new module under `src/accent_hold/ranking/`. Inject it into `HoldCore` via its constructor without touching `HoldCore`.

### 3. Adding a `PopupPresenter`

Implement the `PopupPresenter` protocol (`show`, `select`, `hide`) under `src/accent_hold/engine/` (or a new desktop adapter package).

## Pull Request Process

1. Create a feature branch from `main`.
2. Make focused, atomic commits following Conventional Commits.
3. Run `make check` locally and ensure all checks pass.
4. For engine or extension changes, run the relevant checks in [docs/manual-testing.md](docs/manual-testing.md) and report what was actually tested.
5. Open a pull request using the PR template and link any relevant issue or ADR.
