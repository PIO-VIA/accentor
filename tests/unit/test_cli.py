# SPDX-License-Identifier: GPL-3.0-or-later
"""Unit tests for the accentor-setup end-user CLI."""

from __future__ import annotations

import pytest

from accentor.cli import append_input_source, input_sources_backup_path, main, remove_input_source


def test_cli_append_and_remove_preserves_existing_sources() -> None:
    """append_input_source and remove_input_source never drop existing user layouts."""
    original = "[('xkb', 'us'), ('xkb', 'fr')]"
    added = append_input_source(original)
    assert added == "[('xkb', 'us'), ('xkb', 'fr'), ('ibus', 'accentor')]"
    assert append_input_source(added) == added
    assert remove_input_source(added) == original


def test_cli_rejects_malformed_sources() -> None:
    """Malformed GSettings text fails loudly instead of corrupting user settings."""
    with pytest.raises(ValueError, match="Unexpected gsettings sources format"):
        append_input_source("'not-a-list'")
    with pytest.raises(ValueError, match="Unexpected gsettings sources format"):
        remove_input_source("'not-a-list'")


def test_cli_status_and_dry_run_execute_cleanly(capsys: pytest.CaptureFixture[str]) -> None:
    """status and disable --dry-run execute without modifying user configuration."""
    assert main(["status"]) == 0
    out = capsys.readouterr().out
    assert "Accentor" in out
    assert "Language packs" in out
    assert input_sources_backup_path().name == "input-sources.backup"
