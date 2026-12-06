# SPDX-License-Identifier: GPL-3.0-or-later
"""Immutable configuration and value objects exchanged across extension boundaries."""

from __future__ import annotations

from dataclasses import dataclass

from accent_hold.constants import DEFAULT_HOLD_MS, DEFAULT_LANGUAGE, MAX_HOLD_MS, MIN_HOLD_MS


@dataclass(frozen=True, slots=True)
class HoldConfig:
    """Runtime configuration passed from the adapter into the core.

    Keeping configuration as a plain dataclass decouples the core from GSettings.
    """

    hold_ms: int = DEFAULT_HOLD_MS
    language: str = DEFAULT_LANGUAGE

    def __post_init__(self) -> None:
        if not (MIN_HOLD_MS <= self.hold_ms <= MAX_HOLD_MS):
            msg = f"hold_ms must be between {MIN_HOLD_MS} and {MAX_HOLD_MS}, got {self.hold_ms}"
            raise ValueError(msg)
        if not self.language or not self.language.strip():
            msg = "language must be a non-empty language code"
            raise ValueError(msg)


@dataclass(frozen=True, slots=True)
class RankContext:
    """Context provided to a Ranker when ordering variants for a held key."""

    language: str
    preceding_text: str = ""


@dataclass(frozen=True, slots=True)
class CursorRect:
    """Screen-space bounding rectangle of the text cursor reported by the input framework."""

    x: int
    y: int
    w: int
    h: int


__all__ = [
    "CursorRect",
    "HoldConfig",
    "RankContext",
]
