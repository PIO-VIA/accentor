# SPDX-License-Identifier: GPL-3.0-or-later
"""Smoke tests for package structure and metadata."""

from __future__ import annotations

import accentor


def test_package_exposes_version() -> None:
    """Package defines a non-empty version string."""
    assert isinstance(accentor.__version__, str)
    assert accentor.__version__ != ""
