# ADR 0016: Adopt Standard `src/` Package Layout

- **Status**: Accepted
- **Date**: 2026-12-05

## Context

The initial prototype design in `docs/PROJECT.md` placed top-level `core/` and `engine/` directories at the repository root and relied on `sys.path.insert` inside `engine/main.py`. While convenient for a throwaway prototype, manipulating `sys.path` is fragile in open-source packaging, allows accidental imports from the working directory during tests instead of the installed package, and complicates namespace cleanliness.

## Decision

Adopt the standard Python **`src/` layout**:

- Place all Python modules under `src/accent_hold/` (`core/`, `languages/`, `ranking/`, `engine/`).
- Place non-code assets in `data/` (`languages/`, `dbus/`, `ibus/`, `schemas/`).
- Install the package cleanly in editable mode (`pip install -e ".[dev]"`) for development, with no `sys.path` manipulation.

## Consequences

- Clean, unambiguous imports (`from accent_hold.core import ...`).
- `pytest` tests always run against the packaged distribution structure.
- `docs/PROJECT.md` section 9 is updated to reflect this layout.
