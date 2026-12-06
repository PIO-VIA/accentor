# Accentor

Hold-key accented character input method for **Linux / GNOME / Wayland**.

Hold a key such as `e` to bring up a popup of accented variants (`é è ê ë`) anchored near the text cursor, then pick one with a number key (`1`–`9`), arrow keys + `Enter`, or a mouse click — bringing macOS-style accent entry to QWERTY keyboards on Linux.

> **Status**: Phase 4 complete (core, IBus engine with native fallback, live performance verification, D-Bus bridge, and GNOME Shell 50 extension). Configuration UI (`prefs.js`) coming in Phase 5.

## Features (Planned for `0.1.0`)

- **macOS-style press-and-hold** on keys with variants (French pack included; extensible via TOML data files).
- **Zero disruption to normal typing**: short taps commit immediately, overlapping fast keystrokes are preserved, and `Ctrl`/`Alt`/`Super` shortcuts are never intercepted.
- **Native GNOME / Wayland architecture**:
  - **IBus engine** (Python 3.11+ + system PyGObject) acting as the single source of truth for key handling and text commit.
  - **GNOME Shell extension** (GJS) rendering a theme-aware popup anchored to the cursor rectangle.
  - **Mandatory fallback**: if the GNOME Shell extension is disabled or incompatible after a GNOME upgrade, the engine automatically falls back to IBus's native candidate window (`IBus.LookupTable`).
- **Privacy by design**: typed characters are **never** logged, printed, or transmitted over any network.
- **Open/Closed extensibility**: add a new language via a TOML file, or plug in custom `Ranker` and `PopupPresenter` implementations without modifying the core state machine.

## Prerequisites

- Linux with **GNOME** (Wayland) — developed and verified on **Ubuntu 26.04 LTS / GNOME Shell 50.1 / IBus 1.5.34**.
- Python **≥ 3.11** (stdlib only for the core; system `python3-gi` and `gir1.2-ibus-1.0` for the IBus engine).
- System packages on Ubuntu 26.04:

```bash
sudo apt install ibus python3-gi gir1.2-ibus-1.0 gjs libglib2.0-bin
```

## Development Setup

```bash
make venv
make check
```

Available targets (`make help`):

- `make lint` — run `ruff check` and `ruff format --check`
- `make typecheck` — run `mypy --strict`
- `make test` — run `pytest`
- `make cov` — run `pytest` with branch coverage report
- `make check` — run lint, typecheck, and tests with coverage
- `make install` / `make uninstall` — install or revert the IBus engine and extension (implemented in Phases 2 and 4)

## Emergency Recovery Procedure

An input method engine sits directly in the keyboard path. Although `accentor` is designed to **fail open** (catching internal errors, resetting state, and passing keys through to the application), keep these recovery commands handy if something ever goes wrong:

1. **Switch back immediately** to your standard keyboard layout with `Super+Space` (or via the GNOME top bar input indicator).
2. **Remove `accentor` from GNOME input sources** from a terminal (or TTY via `Ctrl+Alt+F3`):

```bash
# Inspect your current input sources
gsettings get org.gnome.desktop.input-sources sources

# Example: restore a single US QWERTY layout (adjust to match your layout!)
gsettings set org.gnome.desktop.input-sources sources "[('xkb', 'us')]"

# Restart IBus
ibus restart
```

3. **Disable the GNOME Shell extension** (once installed in Phase 4):

```bash
gnome-extensions disable accentor@pio-via.github.io
```

4. **Full revert**: run `make uninstall` (implemented in Phase 2) to restore your saved `input-sources` backup and remove installed files.

## Known Limitations

- Target environment is **GNOME on Wayland** (IBus + GNOME Shell extension). Other desktops (such as KDE Plasma via fcitx5) are out of scope for `0.1.0` but supported structurally by the portable pure-Python core.
- Some applications (notably certain Electron or legacy XWayland apps) may report incomplete cursor coordinates; a fallback popup position is planned.
- Context-aware / frequency-based variant ranking is planned for future releases after `0.1.0`.

## Architecture & Documentation

- [Architecture overview](docs/architecture.md)
- [Architecture Decision Records (ADRs)](docs/decisions/README.md)
- [Performance budgets and measurements](docs/performance.md)
- [Manual testing checklist](docs/manual-testing.md)
- [Contributing guide](CONTRIBUTING.md)
- [Security & privacy policy](SECURITY.md)

## License

`accentor` is licensed under the **GNU General Public License v3.0 or later** (`GPL-3.0-or-later`). See [LICENSE](LICENSE) for the full text.
