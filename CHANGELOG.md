# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.3.0] - 2026-12-10

### Added

- **Android-style Emoji Board** anchored near the text cursor (`extension/emoji_popup.js`, `extension/emoji_data.js`):
  - 8 curated categories (**Recents**, Smileys, Gestures, Symbols, Nature, Food, Activities, Objects) with bottom category tab bar, scrollable 8-column grid, dynamic session recents, and light/dark GNOME Adwaita theming.
  - Bilingual **French + English live search** (type directly while the board is open, e.g. `coeur`, `feu`, `cafe`, `linux`, `heart`, `fire`) plus full keyboard (`← ↑ ↓ →`, `Tab`, `Enter`, `Escape`) and mouse navigation.
  - **Multi-emoji insertion**: stays open after picking an emoji so you can insert several in a row; closes on `Escape`, toggling the trigger key, clicking `✕`, or focus loss.
- **Configurable trigger key & mode** in GSettings (`emoji-enabled`, `emoji-key`, `emoji-trigger`), live-configurable from both the standalone GTK4/libadwaita **Accentor** Preferences app and GNOME Shell extension prefs:
  - Choose trigger key: `Left Alt` (default), `Right Alt / AltGr`, `Right Ctrl`, `Menu Key`, `F9`, or `F12`.
  - Choose trigger mode: **Hold Key** (default, preserves `Alt+Tab` / `Alt+F4` / `Ctrl+C` shortcuts) or **Tap Key**.
- **Native IBus emoji fallback**: `NativePresenter` now provides a 7-page emoji picker via `IBus.LookupTable` whenever the GNOME Shell extension is disabled or unavailable.
- Shared D-Bus interface bumped to `InterfaceVersion = 2` with `ShowEmoji`, `HideEmoji`, `EmojiKey`, `EmojiPicked`, and `EmojiClosed`.

### Fixed

- **GNOME Shell 50 compatibility**: removed deprecated `affectsInputRegion` option passed to `Main.layoutManager.addTopChrome()` in `extension/popup.js` and `extension/emoji_popup.js`, fixing extension initialization on GNOME Shell 50.

## [0.2.0] - 2026-12-06

### Added

- Standalone **GTK4 + libadwaita Language Manager & Preferences app** (`accentor-prefs`, desktop entry `Accentor` in GNOME Applications menu, and direct launch from GNOME Settings → Keyboard → Input Sources → `⋮` → Preferences):
  - One-click live switching between all bundled and custom user languages without restarting the engine.
  - Interactive key-variants preview for the active language (`1:é  2:è  3:ê  4:ë`, etc.).
  - Built-in **Create New Language Pack** dialog and **Import `.toml`** picker with strict validation (including single-code-point uppercase verification) and safe removal of custom user packs.
  - Live controls for hold threshold (`50–2000 ms`), popup color theme (`Follow System` / `Light` / `Dark`), and popup animations.
- Three new bundled language packs added purely via TOML data files (zero core code changes):
  - **Deutsch** (`data/languages/de.toml`, with `"ß" = "ẞ"` uppercase override)
  - **Italiano** (`data/languages/it.toml`)
  - **Português** (`data/languages/pt.toml`)
- Automated release notes extraction from `CHANGELOG.md` in GitHub Releases workflow.

### Changed

- `ibus-setup-accentor` now launches the standalone GTK4/libadwaita app directly so preferences open reliably even before GNOME Shell reloads or without the GNOME Shell extension enabled.

## [0.1.1] - 2026-12-06

### Added

- `<setup>` hook (`ibus-setup-accentor`) in IBus component XML, `.deb` package, `install.sh`, and `make install` so users can open Accentor preferences directly from GNOME Settings → Keyboard → Input Sources (`⋮` → Preferences) without using the terminal.

## [0.1.0] - 2026-12-06

### Changed

- Renamed the project, Python package (`src/accentor/`), IBus engine (`accentor`), D-Bus identifiers (`io.github.pio_via.Accentor.Popup`), GNOME Shell extension (`accentor@pio-via.github.io`), and St CSS classes (`.accentor-*`) from working name `accent-hold` to **Accentor** (ADR 0023).

### Added

- Initial repository foundation (`src/` layout, PEP 621 `pyproject.toml`, `Makefile`, `ruff`, `mypy --strict`, `pytest`, `pre-commit`, GitHub Actions CI).
- Open-source governance and documentation (`LICENSE`, `README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `docs/architecture.md`, `docs/performance.md`, `docs/manual-testing.md`).
- Architecture Decision Records (`docs/decisions/0001` through `0023`).
- Pure-Python core (`HoldCore` state machine with live `reconfigure()`, immutable typed actions, `HoldConfig`, `RankContext`, `CursorRect`, `LanguageProvider`/`Ranker`/`PopupPresenter` protocols, centralized `constants.py`).
- Strict TOML language pack loader with single-code-point uppercase validation (`ß` trap), bundled French (`data/languages/fr.toml`) and Spanish (`data/languages/es.toml`) packs, and user pack discovery/override in `~/.config/accentor/languages/`.
- `StaticRanker`, unit tests, Hypothesis property tests proving all 6 state-machine invariants (100% branch coverage on core/languages/ranking), and reproducible benchmark (`scripts/measure.py`).
- IBus engine adapter (`keymap`, `PrivacySafeLogger`, fail-open `EngineController`, `NativePresenter` fallback, PyGObject `AccentorEngine`, `main.py`), headless engine + privacy non-leak tests, IBus component XML template (`data/ibus/accentor.xml.in`), and reversible `scripts/install.py` / `scripts/uninstall.py`.
- Live engine profiling (`scripts/measure.py --live`) and Phase 3 performance verification (`17.0 MiB Pss`, `0.44 ms` live p99 latency, `196.7 ms` cold startup; Python retained via ADR 0021).
- Shared D-Bus interface XML (`data/dbus/io.github.pio_via.Accentor.Popup.xml`), non-blocking `DBusPresenter`, `Gio.bus_watch_name` automatic fallback to `NativePresenter`, and GNOME Shell 50 extension (`extension/` with cursor-anchored popup, edge flipping, multi-monitor & HiDPI support, light/dark theme tracking, disableable Clutter animations, ESLint, and Node.js geometry tests).
- GSettings schema (`data/schemas/io.github.pio_via.Accentor.gschema.xml`), live engine & extension reconfiguration without restart, and libadwaita preferences window (`extension/prefs.js`).
- Release packaging (`scripts/build_packages.py`, `make dist`) generating `dist/accentor_0.1.0_all.deb` and `dist/accentor@pio-via.github.io-0.1.0.shell-extension.zip`.
