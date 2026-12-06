# Security Policy

## Privacy Commitment

Because **Accentor** operates as an input method engine, it observes keyboard events system-wide while active. Handling keyboard input is a high-trust responsibility. Accordingly, Accentor enforces the following strict commitments:

1. **Zero keystroke logging**: Typed characters, composed strings, preedit buffers, selected variants, and exception messages are **never** written to log files, standard output/error, crash reports, or diagnostic messages. Engine timing logs live in `~/.local/state/accentor/engine.log` with user-only `0600` permissions and record only microsecond durations and structural event/error types.
2. **Zero network access**: The engine, GNOME Shell extension, and Language Manager GUI make **no** network connections, send **no** telemetry, and do not contact any external service. All processing is strictly local.
3. **Fail-open safety**: Internal errors in key event processing must never lock out keyboard input; the engine resets to `IDLE`, hides any preedit/popup, and passes the event through to the application.
4. **No privileged keyboard hooks**: Accentor uses the standard IBus input method framework rather than `evdev`/`uinput` device access.

Any violation of commitments (1) or (2) is treated as a **high-severity security vulnerability**.

## Supported Versions

| Version | Supported |
|---|---|
| `0.2.x` | Yes |
| `0.1.x` | Upgrade to `0.2.x` |

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for security or privacy vulnerabilities (especially accidental keystroke logging, D-Bus spoofing, or input lockout bugs).

Instead:

1. Use GitHub's **Private Vulnerability Reporting** ("Security" → "Report a vulnerability") on the repository, or contact the maintainer directly.
2. Include a clear description of the issue, affected versions, and minimal reproduction steps.
3. Do **not** attach logs or screen recordings containing personal passwords or private text.

We aim to acknowledge reports within 72 hours and provide a fix or mitigation plan as quickly as possible.
