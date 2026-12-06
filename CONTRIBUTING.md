# Contributing to Accentor

Thank you for your interest in contributing to **Accentor**! This guide explains how to set up your development environment, follow project conventions, and extend the project cleanly.

## Code of Conduct

All contributors are expected to follow our [Code of Conduct](CODE_OF_CONDUCT.md).

## Security & Privacy Rule (Non-Negotiable)

Because Accentor handles live keyboard input:

- **Never log, print, persist, or transmit typed characters** — including in debug messages, exception tracebacks, or telemetry.
- Only anonymous timing metrics (event processing durations) and non-sensitive structural diagnostics (state names, exception class names) may be logged.
- Every pull request touching the engine adapter must keep the privacy non-leak test (`tests/engine/test_privacy.py`) passing.

## Development Environment

### Prerequisites

- Python ≥ 3.11, `git`, `make`, Node.js (for ESLint and JS geometry tests)
- Engine runtime: `ibus`, `python3-gi`, `gir1.2-ibus-1.0`, `libglib2.0-bin`
- GNOME Shell extension: `gjs`, `gnome-shell` (50+)
- Standalone Language Manager GUI: `gir1.2-gtk-4.0`, `gir1.2-adw-1`

### Setup

```bash
git clone https://github.com/PIO-VIA/accentor.git
cd accentor
make venv
npm install
.venv/bin/pre-commit install
make check
```

## Coding Standards

- **Language**: code, identifiers, comments, docstrings, commit messages, and reference docs are written in **English**.
- **SPDX header**: every source file begins with `# SPDX-License-Identifier: GPL-3.0-or-later` (or `// SPDX-License-Identifier: GPL-3.0-or-later` for JS).
- **Formatting & linting**: `ruff` (`make lint`, `make format`) and `eslint` (`make lint-js`). Do not suppress lint rules without a short comment justifying why.
- **Type checking**: `mypy --strict` (`make typecheck`).
- **Runtime dependencies**: keep `src/accentor/core/`, `languages/`, `ranking/`, `cli.py`, and `ui/language_manager.py` strictly Python stdlib-only.
- **Tests**:
  - Core coverage must stay **≥ 95%**.
  - State machine invariants are verified with property-based tests (`hypothesis`).
  - Extension positioning geometry is verified with `node --test` (`make test-js`).
- **Commit messages**: use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`, `ci:`, `build:`). Keep commits small and atomic.
- **Architecture decisions**: any new structural decision requires an ADR in `docs/decisions/`.

## Extension Points (Open/Closed Principle)

Accentor is designed so you can extend it **without modifying the core state machine**:

### 1. Adding a Language Pack

Language packs are pure TOML files in `data/languages/` (or user overrides in `~/.config/accentor/languages/`):

```toml
# SPDX-License-Identifier: GPL-3.0-or-later

[meta]
code = "de"
name = "Deutsch"

[variants]
a = ["ä"]
o = ["ö"]
u = ["ü"]
s = ["ß"]

[uppercase_overrides]
# Required whenever str.upper() yields more than one Unicode code point
"ß" = "ẞ"
```

Validation rules enforced by the loader:

- `meta.code` matches a valid BCP-47 language tag and `meta.name` is non-empty.
- Keys and variants must each be a single Unicode code point.
- No duplicate variants in a list (before or after uppercase derivation).
- At most 9 variants per key (for digits `1`–`9`).
- Every derived uppercase character must be a single Unicode code point (provide `[uppercase_overrides]` otherwise).

### 2. Adding a `Ranker`

Implement the `Ranker` protocol (`rank(base, variants, ctx) -> Sequence[str]`) in a new module under `src/accentor/ranking/`. Inject it into `HoldCore` via its constructor without touching `HoldCore`.

### 3. Adding a `PopupPresenter`

Implement the `PopupPresenter` protocol (`show`, `select`, `hide`) under `src/accentor/engine/` (or a new desktop adapter package).

## Pull Request Process

1. Create a feature branch from `main`.
2. Make focused, atomic commits following Conventional Commits.
3. Run `make check` locally and ensure all checks pass.
4. For engine, extension, or GUI changes, run the relevant checks in [docs/manual-testing.md](docs/manual-testing.md) and report what was actually tested.
5. Open a pull request using the PR template and link any relevant issue or ADR.
