# Manual Testing Checklist

Because real-world keyboard handling under Wayland depends on each toolkit's IBus client implementation, automated tests must be complemented by manual verification across representative applications.

## Target Applications

- [x] **GTK text editor** (e.g. GNOME Text Editor) — *Phase 2 verified with `NativePresenter` on 2026-12-06*
- [ ] **Web browser** (Firefox)
- [ ] **Electron application** (e.g. VS Code)
- [ ] **Terminal emulator** (e.g. GNOME Terminal / Ptyxis)
- [ ] **GNOME Shell search entry** (Activities overview)

## Scenarios per Application

For each application above, verify every scenario below and mark its result (`PASS` / `FAIL` / `N/A` + notes):

| # | Scenario | Expected Behavior | GTK Editor | Firefox | Electron | Terminal | Shell Search |
|---|---|---|---|---|---|---|---|
| 1 | Short tap on `e` | Commits `e` immediately without popup | [ ] | [ ] | [ ] | [ ] | [ ] |
| 2 | Hold `e` past threshold (> 300 ms) | Popup appears with `é è ê ë`; no auto-repeated `eeee` | [ ] | [ ] | [ ] | [ ] | [ ] |
| 3 | Pick by digit (`2`) | Popup closes, `è` committed | [ ] | [ ] | [ ] | [ ] | [ ] |
| 4 | Pick by `Right` / `Left` + `Return` | Selection wraps cyclically; `Return` commits selected variant | [ ] | [ ] | [ ] | [ ] | [ ] |
| 5 | Cancel with `Escape` | Popup closes, base letter `e` committed | [ ] | [ ] | [ ] | [ ] | [ ] |
| 6 | Out-of-range digit (e.g. `9` for 4 variants) | Popup closes, base letter committed, `9` passed through | [ ] | [ ] | [ ] | [ ] | [ ] |
| 7 | Uppercase hold (`Shift+e`) | Popup shows `É È Ê Ë`; selected uppercase variant committed | [ ] | [ ] | [ ] | [ ] | [ ] |
| 8 | Fast overlapping typing (`e` then `t` before releasing `e`) | Both `e` and `t` appear in order; no dropped or duplicated keys | [ ] | [ ] | [ ] | [ ] | [ ] |
| 9 | Shortcuts (`Ctrl+C`, `Ctrl+V`, `Alt+Tab`, `Super`) | Never intercepted; pending base letter committed first if any | [ ] | [ ] | [ ] | [ ] | [ ] |
| 10 | Focus change while pending or popup open | Popup hides cleanly, no orphan popup or stuck preedit | [ ] | [ ] | [ ] | [ ] | [ ] |
| 11 | Extension disabled (fallback check) | Native `IBus.LookupTable` appears and works identically | [ ] | [ ] | [ ] | [ ] | [ ] |
| 12 | Popup positioning near screen edges / multi-monitor | Popup flips cleanly inside screen bounds; fallback position if cursor rect missing | [ ] | [ ] | [ ] | [ ] | [ ] |
| 13 | Language Manager GUI (`accentor-prefs` / Settings `⋮` → Preferences) | Switching language (`fr` → `es`/`de`), hold threshold, theme, and animations apply live without restart | [ ] | [ ] | [ ] | [ ] | [ ] |

## Test Runs Log

### 2026-12-06 — IBus Engine + `NativePresenter` Fallback

- **Tester**: PIO on Ubuntu 26.04 LTS / GNOME Shell 50.1 (Wayland) / IBus `1.5.34-rc2`
- **Application**: GTK text editor (real Wayland session)
- **Result**: **PASS** — short tap, hold popup (`IBus.LookupTable`), variant selection, and normal typing verified smoothly; `735` live key events logged with `0` `fail_open` errors and `0` typed characters in `~/.local/state/accentor/engine.log`.
- **Pending manual sweeps**: GNOME Shell 50 popup extension, GTK4/Adw Language Manager GUI, Firefox, Electron, Terminal, and GNOME Shell search entry.
