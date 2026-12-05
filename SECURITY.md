# Security Policy

## Privacy Commitment

Because `accent-hold` operates as an input method engine, it observes keyboard events system-wide while active. Handling keyboard input is a high-trust responsibility. Accordingly, `accent-hold` makes the following strict commitments:

1. **Zero keystroke logging**: Typed characters, composed strings, preedit buffers, and selected variants are **never** written to log files, standard output/error, crash reports, or diagnostic messages.
2. **Zero network access**: The engine and GNOME Shell extension make **no** network connections, send **no** telemetry, and do not contact any external service. All processing is strictly local.
3. **Fail-open safety**: Internal errors in key event processing must never lock out keyboard input; the engine resets to `IDLE` and passes the event through to the application.
4. **No privileged keyboard hooks**: `accent-hold` uses the standard IBus input method framework rather than `evdev`/`uinput` device access.

Any violation of commitments (1) or (2) is treated as a **high-severity security vulnerability**.

## Supported Versions

| Version | Supported |
|---|---|
| `0.1.x` (in development) | Yes |

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for security or privacy vulnerabilities (especially accidental keystroke logging, D-Bus spoofing, or input lockout bugs).

Instead:

1. Use GitHub's **Private Vulnerability Reporting** ("Security" → "Report a vulnerability") once the repository is hosted on GitHub, or contact the maintainer directly.
2. Include a clear description of the issue, affected versions, and minimal reproduction steps.
3. Do **not** attach logs or screen recordings containing personal passwords or private text.

We aim to acknowledge reports within 72 hours and provide a fix or mitigation plan as quickly as possible.
