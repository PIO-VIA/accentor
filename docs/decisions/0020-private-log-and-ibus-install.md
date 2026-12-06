# ADR 0020: User-Private Log Path and IBus Component Installation

- **Status**: Accepted
- **Date**: 2026-12-06

## Context

Two system-integration details emerged during Phase 2 introspection on Ubuntu 26.04 LTS (IBus 1.5.34-rc2):

1. **Log file location**: `docs/PROJECT.md` originally suggested `/tmp/accent-hold.log`. Writing to a predictable path inside world-writable `/tmp` is vulnerable to symlink races and exposes metadata to other local users.
2. **IBus component discovery**: Inspecting `libibus-1.0.so.5` and running `ibus-daemon` verified that IBus scans `/usr/share/ibus/component/` (and `IBUS_COMPONENT_PATH` if explicitly set in the session environment), **not** `~/.local/share/ibus/component/`. Meanwhile, system `/usr/bin/python3` has `ENABLE_USER_SITE = True` (`~/.local/lib/python3.14/site-packages`).

## Decision

1. Write engine timing logs to `$XDG_STATE_HOME/accent-hold/engine.log` (default `~/.local/state/accent-hold/engine.log`) with `0700` directory and `0600` file permissions.
2. Keep the executable launcher (`~/.local/libexec/ibus-engine-accent-hold`) and Python `.pth` link (`~/.local/lib/python3.X/site-packages/accent-hold.pth`) in user space, installing only the declarative XML descriptor to `/usr/share/ibus/component/accent-hold.xml`.
3. Provide reversible `scripts/install.py` and `scripts/uninstall.py` (`make install` / `make uninstall`) that back up `org.gnome.desktop.input-sources sources` before appending `('ibus', 'accent-hold')` and restore the exact backup on uninstall.

## Consequences

- Stronger local security posture for engine logs (`0600` in user state dir).
- Minimal root footprint during development (one declarative XML file in `/usr/share/ibus/component/`).
- Zero `sys.path` manipulation in `main.py`.
- Full, one-command rollback via `make uninstall`.
