# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Renamed the project, Python package (`src/accentor/`), IBus engine (`accentor`), D-Bus identifiers (`io.github.pio_via.Accentor.Popup`), GNOME Shell extension (`accentor@pio-via.github.io`), and St CSS classes (`.accentor-*`) from working name `accent-hold` to **Accentor** (ADR 0023).

### Added

- Initial repository foundation (`src/` layout, PEP 621 `pyproject.toml`, `Makefile`, `ruff`, `mypy --strict`, `pytest`, `pre-commit`, GitHub Actions CI).
- Open-source governance and documentation (`LICENSE`, `README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `docs/architecture.md`, `docs/performance.md`, `docs/manual-testing.md`).
- Architecture Decision Records (`docs/decisions/0001` through `0019`), migrating decisions D1–D15 and recording package layout, build backend, D-Bus naming, and typed immutable core actions.
- Pure-Python core (`HoldCore` state machine, immutable typed actions, `HoldConfig`, `RankContext`, `CursorRect`, `LanguageProvider`/`Ranker`/`PopupPresenter` protocols, centralized `constants.py`).
- Strict TOML language pack loader with single-code-point uppercase validation (`ß` trap) and bundled French language pack (`data/languages/fr.toml`).
- `StaticRanker`, unit tests, Hypothesis property tests proving all 6 state-machine invariants (100% branch coverage), and reproducible core benchmark (`scripts/measure.py`).
- IBus engine adapter (`keymap`, `PrivacySafeLogger`, fail-open `EngineController`, `NativePresenter` fallback, PyGObject `AccentHoldEngine`, `main.py`), headless engine + privacy non-leak tests, IBus component XML template (`data/ibus/accent-hold.xml.in`), and reversible `scripts/install.py` / `scripts/uninstall.py` (`make install` / `make uninstall`).
- Live engine profiling (`scripts/measure.py --live`) and Phase 3 performance verification (`17.0 MiB Pss`, `0.44 ms` live p99 latency, `196.7 ms` cold startup; Python retained via ADR 0021).
- Shared D-Bus interface XML (`data/dbus/io.github.pio_via.AccentHold.Popup.xml`), non-blocking `DBusPresenter`, `Gio.bus_watch_name` automatic fallback to `NativePresenter`, and GNOME Shell 50 extension (`extension/` with cursor-anchored popup, edge flipping, multi-monitor & HiDPI support, light/dark theme tracking, disableable Clutter animations, ESLint, and Node.js geometry tests).
