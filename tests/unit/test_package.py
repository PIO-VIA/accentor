# SPDX-License-Identifier: GPL-3.0-or-later
"""Smoke tests for package structure and metadata."""

from __future__ import annotations

import accent_hold


def test_package_exposes_version() -> None:
    """Package defines a non-empty version string."""
    assert isinstance(accent_hold.__version__, str)
    assert accent_hold.__version__ != ""
