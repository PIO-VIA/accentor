# Accentor

Hold-key accented character input method for **Linux / GNOME / Wayland**.

Hold a key such as `e` to bring up a popup of accented variants (`é è ê ë`) anchored near the text cursor, then pick one with a number key (`1`–`9`), arrow keys + `Enter`, or a mouse click — bringing macOS-style accent entry to QWERTY keyboards on Linux.

> **Status**: `0.1.0` release candidate — core engine, French & Spanish packs, user packs, IBus adapter with native fallback, GNOME Shell 50 extension, libadwaita preferences, and `.deb`/`.zip` packaging implemented and verified in CI. Full multi-app manual checklist ongoing.

## Features (`0.1.0`)

- **macOS-style press-and-hold** on keys with variants (French `fr.toml` and Spanish `es.toml` included; add or override languages via TOML files in `~/.config/accentor/languages/` without touching code).
- **Zero disruption to normal typing**: short taps commit immediately, overlapping fast keystrokes are preserved, and `Ctrl`/`Alt`/`Super` shortcuts are never intercepted.
- **Native GNOME / Wayland architecture**:
  - **IBus engine** (Python 3.11+ + system PyGObject; measured at `17.0 MiB Pss` and `0.44 ms` live p99 latency) acting as the single source of truth for key handling and text commit.
  - **GNOME Shell 50 extension** (GJS) rendering a light/dark theme-aware popup anchored to the cursor rectangle, with top-edge flipping, multi-monitor clamping, HiDPI scaling, and disableable animations.
  - **Mandatory fallback**: if the GNOME Shell extension is disabled or incompatible after a GNOME upgrade, the engine automatically switches back to IBus's native candidate window (`IBus.LookupTable`).
- **Live configuration**: GSettings (`io.github.pio_via.Accentor`) + libadwaita preferences window (`gnome-extensions prefs accentor@pio-via.github.io`) for hold threshold, language, theme (`auto` / `light` / `dark`), and animations — applied immediately without restarting.
- **Privacy by design**: typed characters are **never** logged, printed, or transmitted over any network (enforced by automated non-leak tests and `0600` timing-only logs).
- **Open/Closed extensibility**: add a new language via a TOML file, or plug in custom `Ranker` and `PopupPresenter` implementations without modifying `HoldCore`.

## Prerequisites

- Linux with **GNOME** (Wayland) — developed and verified on **Ubuntu 26.04 LTS / GNOME Shell 50.1 / IBus 1.5.34**.
- Python **≥ 3.11** (stdlib only for the core; system `python3-gi` and `gir1.2-ibus-1.0` for the IBus engine).
- System packages on Ubuntu 26.04:

```bash
sudo apt install ibus python3-gi gir1.2-ibus-1.0 gjs libglib2.0-bin
```

## Installation

### From Release Packages (`.deb` + Extension `.zip`)

Build release packages locally with `make dist` (outputs to `dist/`):

```bash
# 1. Install the IBus engine (.deb)
sudo apt install ./dist/accentor_0.1.0_all.deb
ibus write-cache && ibus restart

# 2. Install and enable the GNOME Shell 50 extension
gnome-extensions install --force dist/accentor@pio-via.github.io-0.1.0.shell-extension.zip
gnome-extensions enable accentor@pio-via.github.io

# 3. Add Accentor to GNOME input sources (appending without overwriting!)
# Or add "Accentor" via GNOME Settings → Keyboard → Input Sources
```

### From Source (Reversible Dev Install)

```bash
make venv
make check
make install
gnome-extensions enable accentor@pio-via.github.io
ibus restart
```

Open preferences anytime with:

```bash
gnome-extensions prefs accentor@pio-via.github.io
```

Available targets (`make help`):

- `make lint` / `make lint-js` — run `ruff` and `eslint`
- `make typecheck` — run `mypy --strict`
- `make test` / `make test-js` — run Python `pytest` and Node.js extension geometry tests
- `make cov` — run `pytest` with branch coverage report
- `make check` — run all Python and JS checks
- `make dist` — build `.deb` engine package and `extensions.gnome.org` `.zip` bundle in `dist/`
- `make install` / `make install-extension` / `make uninstall` — install or cleanly revert engine & extension

## Custom Language Packs

Drop any `.toml` file into `~/.config/accentor/languages/` (following `data/languages/fr.toml` or `data/languages/es.toml`) to add a new language or override a bundled one — no code changes required.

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

- Target environment is **GNOME 50 on Wayland** (IBus + GNOME Shell extension). Other desktops (such as KDE Plasma via fcitx5) are out of scope for `0.1.0` but supported structurally by the portable pure-Python core (`HoldCore`).
- Some applications (notably certain Electron or legacy XWayland apps) may report missing or inaccurate cursor rectangles to IBus; Accentor falls back to centering the popup cleanly inside the focused window (or active monitor).
- `ibus-daemon` on Ubuntu 26.04 reads component descriptors from `/usr/share/ibus/component/`, so installing the IBus XML requires `sudo` (or installing the `.deb` package); the GNOME Shell extension itself installs purely in user space (`~/.local/share/gnome-shell/extensions/`).
- Only one IBus input engine can be active at a time (`Super+Space` switches between Accentor and other layouts/engines).
- Context-aware / frequency-based variant ranking and per-application exclusion lists are planned for future releases after `0.1.0`.

## Architecture & Documentation

- [Architecture overview](docs/architecture.md)
- [Architecture Decision Records (ADRs)](docs/decisions/README.md)
- [Performance budgets and measurements](docs/performance.md)
- [Manual testing checklist](docs/manual-testing.md)
- [Contributing guide](CONTRIBUTING.md)
- [Security & privacy policy](SECURITY.md)

## License

`accentor` is licensed under the **GNU General Public License v3.0 or later** (`GPL-3.0-or-later`). See [LICENSE](LICENSE) for the full text.
