# SPDX-License-Identifier: GPL-3.0-or-later
"""Privacy non-leak tests verifying ADR 0013 (zero typed characters in logs)."""

from __future__ import annotations

import logging
import stat
from pathlib import Path

from tests.engine.test_controller import FakeLookupSink, FakeScheduler, FakeTextSink

from accent_hold.core import HoldCore
from accent_hold.engine import (
    EngineController,
    NativePresenter,
    PrivacySafeLogger,
    configure_file_logger,
    default_log_path,
)
from accent_hold.engine.keymap import MOD_CONTROL, MOD_RELEASE
from accent_hold.languages import default_languages_dir, load_language_pack
from accent_hold.ranking import StaticRanker


class _MemoryLogHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(self.format(record))


class _LeakingErrorSink(FakeTextSink):
    """Simulates a buggy exception whose message accidentally contains secret typed text."""

    def commit_text(self, text: str) -> None:
        msg = f"SECRET_PAYLOAD_LEAK:{text}:MySecretPassw0rd"
        raise RuntimeError(msg)


def test_logs_never_contain_typed_characters_or_exception_messages() -> None:
    """Capturing all logs during typing + fail-open proves zero typed characters leak."""
    raw_logger = logging.getLogger("test.privacy.non_leak")
    raw_logger.setLevel(logging.DEBUG)
    raw_logger.propagate = False
    handler = _MemoryLogHandler()
    raw_logger.handlers.clear()
    raw_logger.addHandler(handler)

    pack = load_language_pack(default_languages_dir() / "fr.toml")
    core = HoldCore(language_provider=pack, ranker=StaticRanker())
    sink = _LeakingErrorSink()
    presenter = NativePresenter(FakeLookupSink())
    scheduler = FakeScheduler()
    ctrl = EngineController(
        core=core,
        text_sink=sink,
        presenter=presenter,
        scheduler=scheduler,
        logger=PrivacySafeLogger(raw_logger),
    )

    sample_input = "MySensitiveText09! ZQXJ café"
    for ch in sample_input:
        ctrl.process_key_event(ord(ch), 0, 0, ch)
        ctrl.process_key_event(ord(ch), 0, MOD_RELEASE, ch)

    # Also exercise hold -> timeout -> digit pick (which triggers _LeakingErrorSink!).
    ctrl.process_key_event(ord("e"), 26, 0, "e")
    scheduler.fire_latest()
    ctrl.process_key_event(ord("2"), 11, 0, "2")

    # Exercise shortcut + lifecycle events.
    ctrl.process_key_event(ord("c"), 54, MOD_CONTROL, "c")
    ctrl.on_focus_out()

    # Ensure logs were actually emitted so the check cannot pass vacuously.
    assert len(handler.messages) > 10
    combined = "\n".join(handler.messages)

    forbidden_tokens = (
        "MySensitiveText09",
        "MySecretPassw0rd",
        "SECRET_PAYLOAD_LEAK",
        "ZQXJ",
        "café",
        "é",
        "è",
        "ê",
        "ë",
        "ç",
        "!",
    )
    for secret in forbidden_tokens:
        assert secret not in combined

    # Confirm only sanitized error type was recorded during fail-open.
    assert "event=fail_open context=process_key_event error_type=RuntimeError" in combined


def test_file_logger_creates_private_permissions(tmp_path: Path) -> None:
    """File logger uses 0700 directory and 0600 log file permissions under user state dir."""
    log_file = tmp_path / "state_dir" / "engine.log"
    logger = logging.getLogger("accent_hold.engine")
    logger.handlers.clear()

    configured = configure_file_logger(log_file)
    PrivacySafeLogger(configured).log_lifecycle("startup_check", state="idle")
    for h in list(configured.handlers):
        h.close()
        configured.removeHandler(h)

    assert log_file.exists()
    dir_mode = stat.S_IMODE(log_file.parent.stat().st_mode)
    file_mode = stat.S_IMODE(log_file.stat().st_mode)
    assert dir_mode == 0o700
    assert file_mode == 0o600
    assert default_log_path().name == "engine.log"
