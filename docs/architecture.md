# Architecture

`accent-hold` separates **pure input state logic** from **desktop integration** so that the core remains deterministic, fast, thoroughly testable without a graphical session, and portable to other input frameworks or languages.

## High-Level Component Diagram

```mermaid
flowchart TB
    App["Application (GTK, Qt, Firefox, Electron)"] <-->|"IBus protocol"| Adapter
    subgraph EngineProcess["Engine Process (Python + PyGObject)"]
        Adapter["IBus Adapter"] --> Core["HoldCore (pure Python)"]
        Core --> Prov["LanguageProvider"]
        Core --> Rank["Ranker"]
        Adapter --> Pres{"PopupPresenter"}
        Pres --> Native["NativePresenter (IBus.LookupTable)"]
        Pres --> DBus["DBusPresenter (GDBus)"]
    end
    DBus <-->|"Session D-Bus"| Ext["GNOME Shell Extension (GJS)"]
    Cfg[("GSettings")] --> Adapter
    Cfg --> Ext
```

## Design Principles

1. **Dependencies point inward**: `accent_hold.core`, `accent_hold.languages`, and `accent_hold.ranking` have **zero** runtime dependencies outside the Python standard library (no `gi`, no GNOME APIs, no wall clock).
2. **Constructor dependency injection & protocols**: replaceable capabilities (`LanguageProvider`, `Ranker`, `PopupPresenter`) are defined as minimal `typing.Protocol` interfaces.
3. **Data over code**: languages are declared in TOML data files (`data/languages/`) rather than Python modules.
4. **Single source of truth for input**: the engine reads all keys and commits text; the GNOME Shell extension only renders UI and emits click signals.
5. **Fail-open safety**: any unexpected error in the engine adapter resets `HoldCore` to `IDLE`, hides any popup, logs a sanitized diagnostic without keystrokes, and returns `False` so the application receives the keystroke.

## State Machine (`HoldCore`)

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> PENDING: press key with variants
    PENDING --> IDLE: release before timeout (commit base)
    PENDING --> POPUP: timeout() (show variants)
    PENDING --> IDLE: press other key (commit base, handle new key)
    POPUP --> POPUP: auto-repeat / base release / Left / Right
    POPUP --> IDLE: digit 1..n or Return (hide, commit variant)
    POPUP --> IDLE: Escape (hide, commit base)
    POPUP --> IDLE: other key (hide, commit base, handle new key)
    PENDING --> IDLE: abort() (focus out / reset / disable)
    POPUP --> IDLE: abort() (focus out / reset / disable)
```

## Module Layout

```text
src/accent_hold/
├── core/        # Pure state machine, immutable actions, config, protocols
├── languages/   # TOML language pack loader and strict validator
├── ranking/     # Variant rankers (static order first; extensible later)
└── engine/      # IBus adapter, GLib timer, NativePresenter, DBusPresenter, fail-open
```

## Shared Contracts

- **D-Bus XML (`data/dbus/`)**: single source of truth shared between the Python engine (`DBusPresenter`) and the GJS GNOME Shell extension, including an interface version to detect mismatches.
- **GSettings schema (`data/schemas/`)**: read by both the engine and the extension, edited via `prefs.js` (libadwaita).
