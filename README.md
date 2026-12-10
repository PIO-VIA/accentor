# Accentor

Hold-key accented character input method for **Linux / GNOME / Wayland**.

Hold a key such as `e` to bring up a popup of accented variants (`é è ê ë`) anchored near the text cursor, then pick one with a number key (`1`–`9`), arrow keys + `Enter`, or a mouse click — bringing macOS-style accent entry to QWERTY (or any) keyboards on Linux.

## Features (`v0.3.0`)

- **Android-style Emoji Board** triggered by a configurable key (`Left Alt` hold by default, or `Right Alt / AltGr`, `Right Ctrl`, `Menu`, `F9`, `F12` in hold or tap mode):
  - 8 categories with Recents, scrollable 8-column GNOME Shell grid, bilingual FR/EN live search, multi-emoji insertion, and automatic multi-page native `IBus.LookupTable` fallback.
- **macOS-style press-and-hold** on keys with variants:
  - **5 built-in languages**: French (`fr`), Spanish (`es`), German (`de`, with `ß` → `ẞ`), Italian (`it`), and Portuguese (`pt`).
  - **Standalone GTK4 / libadwaita Language Manager** (`Accentor` in GNOME Applications, `accentor-prefs`, or GNOME Settings → Keyboard → Input Sources → `⋮` → *Preferences*): switch languages live without restarting, preview every key's variants, create new custom language packs in the GUI, or import/delete `.toml` packs in `~/.config/accentor/languages/`.
- **Zero disruption to normal typing**: short taps commit immediately, overlapping fast keystrokes are preserved, and `Ctrl`/`Alt`/`Super` shortcuts are never intercepted.
- **Native GNOME / Wayland architecture**:
  - **IBus engine** (Python 3.11+ + system PyGObject; verified at **`17.0 MiB Pss`** and **`0.44 ms` live p99 latency**) acting as the single source of truth for key handling and text commit.
  - **GNOME Shell 50 extension** (GJS) rendering a light/dark theme-aware popup anchored to the cursor rectangle, with top-edge flipping, multi-monitor clamping, HiDPI scaling, and disableable animations.
  - **Automatic fallback**: if the GNOME Shell extension is disabled or unavailable, Accentor automatically falls back to IBus's native candidate window (`IBus.LookupTable`).
- **Live GSettings configuration**: hold threshold (`50–2000 ms`), active language, theme (`Follow System` / `Light` / `Dark`), and animations apply immediately without restarting.
- **Privacy by design**: typed characters are **never** logged, printed, or transmitted over any network (enforced by automated non-leak tests and `0600` timing-only logs).
- **Open/Closed extensibility**: add languages via TOML files or plug in custom `Ranker` / `PopupPresenter` implementations without modifying `HoldCore`.

## Prerequisites

- Linux with **GNOME** (Wayland) — developed and verified on **Ubuntu 26.04 LTS / GNOME Shell 50.1 / IBus 1.5.34**.
- Python **≥ 3.11** (stdlib-only core; system `python3-gi` + `gir1.2-ibus-1.0` for the engine; `gir1.2-gtk-4.0` + `gir1.2-adw-1` for the standalone Language Manager GUI).
- System packages on Ubuntu / Debian:

```bash
sudo apt install ibus python3-gi gir1.2-ibus-1.0 gjs libglib2.0-bin gir1.2-gtk-4.0 gir1.2-adw-1
```

## Installation

### Option 1 — Ubuntu / Debian (Recommended, All-in-One `.deb`)

Download `accentor_0.3.0_all.deb` from [GitHub Releases](https://github.com/PIO-VIA/accentor/releases) (or build locally with `make dist`):

**100% Graphical (no terminal required)**:
1. Double-click `accentor_0.3.0_all.deb` to install it via Ubuntu App Center / Software.
2. Log out and log back in once (required on GNOME Wayland so IBus and GNOME Shell load the new files).
3. Open **Settings → Keyboard → Input Sources → `+ Add Input Source` → French → Accentor**.
4. Enable **Accentor** in the **Extensions** app for the styled popup (otherwise the native IBus popup works automatically), and open **Accentor** from your Applications menu (or `⋮` → *Preferences* next to Accentor in Keyboard Settings) to pick any language.

**Or via Terminal (2 commands)**:

```bash
sudo apt install ./accentor_0.3.0_all.deb
accentor-setup enable
```

> **GNOME Wayland note**: after the first install, **log out and log back in once** so GNOME Shell discovers the new extension, then run `gnome-extensions enable accentor@pio-via.github.io`. Even before logging out, Accentor works immediately with IBus's native fallback popup.

Check installation status anytime with `accentor-setup status`, or uninstall cleanly with:

```bash
accentor-setup disable
sudo apt remove accentor
```

### Option 2 — Any Linux / GNOME Distribution (Fedora, Arch, openSUSE, Ubuntu…)

Download and extract `accentor-0.3.0-linux.tar.gz` from [GitHub Releases](https://github.com/PIO-VIA/accentor/releases) (no `git`, `pip`, or `venv` required):

```bash
tar -xzf accentor-0.3.0-linux.tar.gz
cd accentor-0.3.0
./install.sh
```

`install.sh` checks prerequisites (printing the exact `apt` / `dnf` / `pacman` command if anything is missing), installs a standalone copy into `~/.local/`, compiles GSettings, registers the IBus component and desktop entry, and runs `accentor-setup enable`. To revert completely, run `./uninstall.sh`.

### Option 3 — GNOME Shell Extension Bundle

Install or update only the GNOME Shell extension archive:

```bash
gnome-extensions install --force accentor@pio-via.github.io-0.3.0.shell-extension.zip
```

### Option 4 — From Source (Developers)

```bash
make venv
npm install
make check
make install
```

Available targets (`make help`):

- `make lint` / `make lint-js` — run `ruff` and `eslint`
- `make typecheck` — run `mypy --strict`
- `make test` / `make test-js` — run Python `pytest` (106 tests) and Node.js extension geometry tests (7 tests)
- `make cov` — run `pytest` with branch coverage report
- `make check` — run all Python and JS checks
- `make dist` — build `.deb`, `extensions.gnome.org` `.zip`, universal `.tar.gz`, and `SHA256SUMS.txt` into `dist/`
- `make install` / `make install-extension` / `make uninstall` — install or cleanly revert a dev build

## Managing Languages & Custom Packs

Open the **Accentor** Language Manager from your Applications menu, from **Settings → Keyboard → Input Sources → `⋮` → Preferences**, or via `accentor-prefs`.

You can also drop any valid `.toml` file into `~/.config/accentor/languages/` (following `data/languages/fr.toml` or `data/languages/de.toml`) to add a new language or override a built-in pack without modifying any code.

## Emergency Recovery Procedure

An input method engine sits directly in the keyboard path. Although Accentor is designed to **fail open** (catching internal errors, resetting state, and passing keys through to the application), keep these recovery commands handy if something ever goes wrong:

1. **Switch back immediately** to your standard keyboard layout with `Super+Space` (or via the GNOME top bar input indicator).
2. **Disable Accentor safely** (restores your backed-up input sources):

```bash
accentor-setup disable
```

3. **Manual fallback from a terminal or TTY (`Ctrl+Alt+F3`)**:

```bash
gsettings get org.gnome.desktop.input-sources sources
gsettings set org.gnome.desktop.input-sources sources "[('xkb', 'us')]"
gnome-extensions disable accentor@pio-via.github.io
ibus restart
```

## Known Limitations

- Verified on **GNOME 50 on Wayland** (Ubuntu 26.04 LTS). Other desktops (such as KDE Plasma via fcitx5) are not yet packaged, though the pure-Python `HoldCore` is structurally portable.
- Applications that omit or report invalid cursor rectangles to IBus (notably some Electron or XWayland apps) fall back to centering the popup cleanly inside the focused window or active monitor.
- `ibus-daemon` reads component descriptors from `/usr/share/ibus/component/`, so registering the IBus XML requires `sudo` (or installing the `.deb` package).
- Only one IBus input engine can be active at a time (`Super+Space` switches between Accentor and other layouts/engines).
- Context-aware / frequency-based variant ranking and per-application exclusion lists are planned for future `1.x`/`2.x` releases.

## Architecture & Documentation

- [Architecture overview](docs/architecture.md)
- [Architecture Decision Records (ADRs)](docs/decisions/README.md)
- [Performance budgets and live measurements](docs/performance.md)
- [Manual testing checklist](docs/manual-testing.md)
- [Project reference (FR)](docs/PROJECT.md)
- [Contributing guide](CONTRIBUTING.md)
- [Security & privacy policy](SECURITY.md)

## License

Accentor is licensed under the **GNU General Public License v3.0 or later** (`GPL-3.0-or-later`). See [LICENSE](LICENSE) for the full text.
