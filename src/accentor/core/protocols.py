# SPDX-License-Identifier: GPL-3.0-or-later
"""Structural protocols defining the Open/Closed extension points of accentor."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from accentor.core.config import CursorRect, RankContext


class LanguageProvider(Protocol):
    """Supplies accented variants for a single character in a target language."""

    @property
    def code(self) -> str:
        """Return the language code (e.g. ``'fr'``)."""
        ...

    def variants_for(self, ch: str) -> Sequence[str]:
        """Return ordered variants for ``ch``, or an empty sequence if none exist."""
        ...


class Ranker(Protocol):
    """Orders candidate variants for a base key given optional linguistic context."""

    def rank(self, base: str, variants: Sequence[str], ctx: RankContext) -> Sequence[str]:
        """Return ``variants`` ordered from most to least likely."""
        ...


class PopupPresenter(Protocol):
    """Renders the variant selection UI (native IBus LookupTable or GNOME Shell extension)."""

    def show(self, variants: Sequence[str], selected: int, anchor: CursorRect | None) -> None:
        """Display the popup with ``variants`` and highlight ``selected`` near ``anchor``."""
        ...

    def select(self, index: int) -> None:
        """Move the active selection highlight to ``index``."""
        ...

    def hide(self) -> None:
        """Hide the popup if currently visible."""
        ...


@runtime_checkable
class EmojiPresenter(Protocol):
    """Renders the Android-style emoji picker board (GNOME Shell extension over D-Bus)."""

    def show_emoji(self, anchor: CursorRect | None) -> None:
        """Display the emoji board anchored near ``anchor``."""
        ...

    def hide_emoji(self) -> None:
        """Hide the emoji board if currently visible."""
        ...

    def send_emoji_key(self, action: str, text: str = "") -> None:
        """Forward navigation or live-search input to the open emoji board."""
        ...


__all__ = [
    "EmojiPresenter",
    "LanguageProvider",
    "PopupPresenter",
    "Ranker",
]
