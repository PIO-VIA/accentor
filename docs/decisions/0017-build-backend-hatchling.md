# ADR 0017: Use `hatchling` as the PEP 621 Build Backend

- **Status**: Accepted
- **Date**: 2026-12-05

## Context

`pyproject.toml` follows PEP 621 and requires a standards-compliant build backend. Options considered:

1. **`hatchling`**: modern PyPA-maintained backend, zero legacy `setup.py` baggage, native `src/` layout support, fast builds, full PEP 621 and PEP 639 (`license` SPDX expression) support, clean shared-data packaging options for future `.deb` / Linux data files.
2. **`setuptools`**: ubiquitous, but carries decades of legacy behavior and heavier configuration for simple pure-Python packages.
3. **`flit_core`**: minimal and fast, but less flexible when packaging extra non-Python assets (`data/`) alongside wheels/sdists.
4. **`meson-python`**: great for C/C++ extensions, unnecessary complexity for a pure-Python core + PyGObject script.

## Decision

Use **`hatchling`** (`hatchling>=1.25`) as the PEP 621 build backend in `pyproject.toml`.

## Consequences

- Minimal, declarative `[build-system]` and `[tool.hatch.build.targets.wheel]` configuration.
- Works seamlessly with `pip`, `uv`, `build`, and standard Linux packaging tools (`pybuild` / `dh-python`).
- Zero impact on runtime dependencies (`hatchling` is build-time only).
