# SPDX-License-Identifier: GPL-3.0-or-later
"""Immutable, strongly-typed actions emitted by HoldCore (ADR 0019)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypeAlias


@dataclass(frozen=True, slots=True)
class Preedit:
    """Display provisional underlined text (or clear it when ``text == ""``).

    When ``text`` is non-empty, the adapter should start the hold timer.
    When ``text`` is empty, the adapter should cancel any pending timer and hide preedit.
    """

    text: str


@dataclass(frozen=True, slots=True)
class Commit:
    """Cancel any pending timer, clear preedit, and commit final text to the application."""

    text: str


@dataclass(frozen=True, slots=True)
class Show:
    """Show the accent popup with the given variants and initially highlighted index."""

    variants: tuple[str, ...]
    selected: int


@dataclass(frozen=True, slots=True)
class Select:
    """Move the popup highlight to ``index``."""

    index: int


@dataclass(frozen=True, slots=True)
class Hide:
    """Hide the accent popup."""


Action: TypeAlias = Preedit | Commit | Show | Select | Hide
Actions: TypeAlias = tuple[Action, ...]
KeyResult: TypeAlias = tuple[bool, Actions]

__all__ = [
    "Action",
    "Actions",
    "Commit",
    "Hide",
    "KeyResult",
    "Preedit",
    "Select",
    "Show",
]
