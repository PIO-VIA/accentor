# SPDX-License-Identifier: GPL-3.0-or-later
"""Native IBus LookupTable presenter (mandatory fallback, ADR 0009)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from accent_hold.core.config import CursorRect


class LookupSink(Protocol):
    """Minimal IBus LookupTable output surface abstracted for headless unit testing."""

    def show_lookup(self, variants: Sequence[str], selected: int) -> None:
        """Populate and display the native candidate lookup table."""
        ...

    def select_lookup(self, index: int) -> None:
        """Update the cursor index on the visible lookup table."""
        ...

    def hide_lookup(self) -> None:
        """Hide and clear the native lookup table."""
        ...


class NativePresenter:
    """PopupPresenter backed by IBus's native candidate window (``IBus.LookupTable``).

    Always remains available even when the GNOME Shell extension is absent, disabled,
    or incompatible with a new GNOME release.
    """

    __slots__ = ("_sink", "_visible")

    def __init__(self, sink: LookupSink) -> None:
        self._sink = sink
        self._visible = False

    @property
    def visible(self) -> bool:
        """Whether the native lookup table is currently displayed."""
        return self._visible

    def show(self, variants: Sequence[str], selected: int, anchor: CursorRect | None) -> None:
        """Display ``variants`` in the native IBus lookup table with ``selected`` highlighted."""
        del anchor  # IBus positions its native LookupTable automatically from cursor location.
        self._sink.show_lookup(variants, selected)
        self._visible = True

    def select(self, index: int) -> None:
        """Move the highlight to ``index`` in the native lookup table."""
        if not self._visible:
            return
        self._sink.select_lookup(index)

    def hide(self) -> None:
        """Hide the native lookup table if visible."""
        if not self._visible:
            return
        self._visible = False
        self._sink.hide_lookup()


__all__ = [
    "LookupSink",
    "NativePresenter",
]
