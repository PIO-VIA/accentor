# Manual Testing Checklist

Because real-world keyboard handling under Wayland depends on each toolkit's IBus client implementation, automated tests must be complemented by manual verification across representative applications.

## Target Applications

- [ ] **GTK text editor** (e.g. GNOME Text Editor)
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
| 12 | Popup positioning near screen edges / multi-monitor (Phase 4+) | Popup flips cleanly inside screen bounds; fallback position if cursor rect missing | [ ] | [ ] | [ ] | [ ] | [ ] |

## Test Runs Log

*No manual application runs executed yet (Phase 0).*
