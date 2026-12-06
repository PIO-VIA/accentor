# Architecture

**Accentor** separates **pure input state logic** from **desktop integration** so that the core remains deterministic, fast, thoroughly testable without a graphical session, and portable to other input frameworks or languages.

## High-Level Component Diagram

```mermaid
flowchart TB
    App["Application (GTK, Qt, Firefox, Electron)"] <-->|"IBus protocol"| Adapter
    subgraph EngineProcess["Engine Process (Python + PyGObject)"]
        Adapter["IBus Adapter (AccentorEngine + EngineController)"] --> Core["HoldCore (pure Python)"]
        Core --> Prov["LanguageProvider (TOML packs)"]
        Core --> Rank["Ranker (StaticRanker)"]
        Adapter --> Pres{"PopupPresenter"}
        Pres --> Native["NativePresenter (IBus.LookupTable)"]
        Pres --> DBus["DBusPresenter (async GDBus)"]
    end
    DBus <-->|"Session D-Bus (io.github.pio_via.Accentor.Popup)"| Ext["GNOME Shell 50 Extension (GJS)"]
    UI["Language Manager & Preferences (GTK4/Adw + prefs.js)"] --> Cfg[("GSettings (io.github.pio_via.Accentor)")]
    UI --> UserPacks[("~/.config/accentor/languages/*.toml")]
    UserPacks --> Prov
    Cfg --> Adapter
    Cfg --> Ext
```

## Design Principles

1. **Dependencies point inward**: `accentor.core`, `accentor.languages`, `accentor.ranking`, `accentor.cli`, and `accentor.ui.language_manager` have **zero** runtime dependencies outside the Python standard library (no `gi`, no GNOME APIs, no wall clock).
2. **Constructor dependency injection & protocols**: replaceable capabilities (`LanguageProvider`, `Ranker`, `PopupPresenter`) are defined as minimal `typing.Protocol` interfaces.
3. **Data over code**: languages are declared in TOML data files (`data/languages/` and `~/.config/accentor/languages/`) rather than Python modules.
4. **Single source of truth for input**: the IBus engine reads all keys and commits text; the GNOME Shell extension only renders UI and emits `VariantClicked(index)` signals.
5. **Fail-open safety**: any unexpected error in `EngineController` cancels timers, resets `HoldCore` to `IDLE`, hides preedit/popup, logs only the exception class name (never typed characters or `str(exc)`), and returns `False` so the application receives the keystroke.

## State Machine (`HoldCore`)

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> PENDING: press key with variants
    PENDING --> IDLE: release before timeout (commit base)
    PENDING --> POPUP: timeout() (show variants)
    PENDING --> IDLE: press other key (commit base, handle new key)
    POPUP --> POPUP: auto-repeat / base release / Left / Right
    POPUP --> IDLE: digit 1..n, Return, or pick(index) (hide, commit variant)
    POPUP --> IDLE: Escape (hide, commit base)
    POPUP --> IDLE: other key (hide, commit base, handle new key)
    PENDING --> IDLE: abort() / reconfigure()
    POPUP --> IDLE: abort() / reconfigure()
```

## Module Layout

```text
src/accentor/
├── constants.py          # Single source of truth for IDs, D-Bus names, defaults
├── cli.py                # End-user setup CLI (accentor-setup status/enable/disable)
├── core/                 # Pure state machine, immutable actions, config, protocols
├── languages/            # TOML language pack loader, strict validator, user discovery
├── ranking/              # Variant rankers (StaticRanker; extensible for v1/v2)
├── engine/               # Keymap, privacy logger, fail-open controller, Native & D-Bus
│                         # presenters, live GSettings monitor, PyGObject IBus engine
└── ui/                   # Pure language manager service + GTK4/libadwaita GUI app
```

## Shared Contracts & Assets

- **D-Bus XML (`data/dbus/io.github.pio_via.Accentor.Popup.xml`)**: single contract loaded by both Python (`Gio.DBusNodeInfo`) and GJS (`Gio.DBusExportedObject.wrapJSObject`), versioned via `InterfaceVersion = 1`.
- **GSettings schema (`data/schemas/io.github.pio_via.Accentor.gschema.xml`)**: watched live by both the engine (`hold-ms`, `language`) and the GNOME Shell extension (`theme`, `animations`), edited via the standalone GTK4/Adw app (`accentor-prefs`) or `extension/prefs.js`.
- **IBus component (`data/ibus/accentor.xml.in`)**: registers `accentor` with `ibus-daemon` and wires `<setup>` (`ibus-setup-accentor`) to open the GTK4/Adw Language Manager directly from GNOME Settings.
- **Desktop entry (`data/desktop/io.github.pio_via.Accentor.desktop.in`)**: exposes **Accentor** in the GNOME Applications menu.
