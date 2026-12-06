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

### Option 1 — Ubuntu / Debian (Recommended, All-in-One `.deb`)

Download `accentor_<version>_all.deb` from the [GitHub Releases](https://github.com/PIO-VIA/accentor/releases) page (or build it locally with `make dist`), then run:

```bash
sudo apt install ./accentor_0.1.0_all.deb
accentor-setup enable
```

The `.deb` package installs the IBus engine, language packs, GSettings schema, the `accentor-setup` command, **and** the GNOME Shell 50 extension in one step.

> **Important on GNOME Wayland**: after the first install, **log out and log back in once** so GNOME Shell loads the new extension, then run `gnome-extensions enable accentor@pio-via.github.io`. (Even before logging out, Accentor already works immediately with IBus's native fallback popup!)

Switch to **Accentor** (`é`) with `Super+Space`, and open preferences anytime with:

```bash
gnome-extensions prefs accentor@pio-via.github.io
```

Check your installation status at any time:

```bash
accentor-setup status
```

To uninstall cleanly:

```bash
accentor-setup disable
sudo apt remove accentor
```

### Option 2 — Any Linux / GNOME Distribution (Fedora, Arch, openSUSE, Ubuntu…)

Download and extract `accentor-<version>-linux.tar.gz` from GitHub Releases (no `git`, `pip`, or `venv` required):

```bash
tar -xzf accentor-0.1.0-linux.tar.gz
cd accentor-0.1.0
./install.sh
```

`install.sh` checks your system prerequisites (showing the exact `apt` / `dnf` / `pacman` command if anything is missing), installs a standalone copy into `~/.local/`, compiles GSettings, registers the IBus component, and safely enables Accentor.

To revert completely:

```bash
./uninstall.sh
```

### Option 3 — GNOME Shell Extension Standalone (extensions.gnome.org)

If you installed only the engine or want to install the extension bundle manually:

```bash
gnome-extensions install --force accentor@pio-via.github.io-0.1.0.shell-extension.zip
```

### Option 4 — From Source (Developers)

```bash
make venv
make check
make install
```

Available targets (`make help`):

- `make lint` / `make lint-js` — run `ruff` and `eslint`
- `make typecheck` — run `mypy --strict`
- `make test` / `make test-js` — run Python `pytest` and Node.js extension geometry tests
- `make cov` — run `pytest` with branch coverage report
- `make check` — run all Python and JS checks
- `make dist` — build `.deb`, `extensions.gnome.org` `.zip`, universal `.tar.gz`, and `SHA256SUMS.txt` into `dist/`
- `make install` / `make install-extension` / `make uninstall` — install or cleanly revert dev build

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
