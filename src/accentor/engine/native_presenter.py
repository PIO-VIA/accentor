# SPDX-License-Identifier: GPL-3.0-or-later
"""Native IBus LookupTable presenter (mandatory fallback, ADR 0009)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Final, Protocol

from accentor.core.config import CursorRect

# Curated multi-page emoji fallback (9 per page, selectable via 1..9, arrows, Tab, or click)
# used automatically whenever the GNOME Shell extension is disabled or unavailable.
NATIVE_EMOJI_PAGES: Final[tuple[tuple[str, ...], ...]] = (
    ("😂", "❤️", "🔥", "👍", "😊", "✨", "🎉", "🙏", "😍"),
    ("😀", "😄", "😉", "😎", "🤩", "🥳", "🤔", "😭", "🤯"),
    ("👋", "👌", "✌️", "👏", "🙌", "🤝", "💪", "🧠", "👀"),
    ("🧡", "💛", "💚", "💙", "💜", "💯", "✅", "❌", "⚡"),
    ("🐶", "🐱", "🐧", "🦊", "🌸", "🌍", "☀️", "🌈", "❄️"),
    ("☕", "🍕", "🍔", "🥐", "🍰", "🍫", "🍺", "🍷", "🥂"),
    ("🚀", "✈️", "💻", "📱", "💡", "🎯", "🎮", "🎵", "🎁"),
)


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
    """PopupPresenter + EmojiPresenter backed by IBus's native candidate window.

    Always remains available even when the GNOME Shell extension is absent, disabled,
    or incompatible with a new GNOME release.
    """

    __slots__ = (
        "_emoji_index",
        "_emoji_mode",
        "_emoji_page",
        "_on_emoji_picked",
        "_sink",
        "_visible",
    )

    def __init__(
        self,
        sink: LookupSink,
        *,
        on_emoji_picked: Callable[[str], None] | None = None,
    ) -> None:
        self._sink = sink
        self._on_emoji_picked = on_emoji_picked
        self._visible = False
        self._emoji_mode = False
        self._emoji_page = 0
        self._emoji_index = 0

    @property
    def visible(self) -> bool:
        """Whether the native lookup table is currently displayed."""
        return self._visible

    def set_emoji_picked_callback(self, callback: Callable[[str], None] | None) -> None:
        """Attach callback invoked when an emoji is picked from the native lookup table."""
        self._on_emoji_picked = callback

    def show(self, variants: Sequence[str], selected: int, anchor: CursorRect | None) -> None:
        """Display ``variants`` in the native IBus lookup table with ``selected`` highlighted."""
        del anchor  # IBus positions its native LookupTable automatically from cursor location.
        self._emoji_mode = False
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
        self._emoji_mode = False
        self._sink.hide_lookup()

    def show_emoji(self, anchor: CursorRect | None) -> None:
        """Display multi-page native emoji picker via IBus LookupTable."""
        del anchor
        self._emoji_mode = True
        self._emoji_page = 0
        self._emoji_index = 0
        self._visible = True
        self._sink.show_lookup(NATIVE_EMOJI_PAGES[self._emoji_page], self._emoji_index)

    def hide_emoji(self) -> None:
        """Hide the native emoji lookup table if currently showing emojis."""
        if not self._emoji_mode:
            return
        self.hide()

    def pick_emoji_at(self, index: int) -> str | None:
        """Return and emit the emoji at ``index`` on the active page (for mouse clicks)."""
        if not self._emoji_mode:
            return None
        page = NATIVE_EMOJI_PAGES[self._emoji_page]
        if not (0 <= index < len(page)):
            return None
        self._emoji_index = index
        self._sink.select_lookup(index)
        emoji = page[index]
        if self._on_emoji_picked is not None:
            self._on_emoji_picked(emoji)
        return emoji

    def send_emoji_key(self, action: str, text: str = "") -> None:
        """Handle navigation, page switching, digits 1..9, and Return on the native emoji table."""
        if not self._emoji_mode:
            return
        page = NATIVE_EMOJI_PAGES[self._emoji_page]
        count = len(page)

        if action == "right":
            if self._emoji_index + 1 < count:
                self._emoji_index += 1
                self._sink.select_lookup(self._emoji_index)
            else:
                self._emoji_page = (self._emoji_page + 1) % len(NATIVE_EMOJI_PAGES)
                self._emoji_index = 0
                self._sink.show_lookup(NATIVE_EMOJI_PAGES[self._emoji_page], self._emoji_index)
        elif action == "left":
            if self._emoji_index > 0:
                self._emoji_index -= 1
                self._sink.select_lookup(self._emoji_index)
            else:
                self._emoji_page = (self._emoji_page - 1) % len(NATIVE_EMOJI_PAGES)
                self._emoji_index = len(NATIVE_EMOJI_PAGES[self._emoji_page]) - 1
                self._sink.show_lookup(NATIVE_EMOJI_PAGES[self._emoji_page], self._emoji_index)
        elif action in ("down", "tab"):
            self._emoji_page = (self._emoji_page + 1) % len(NATIVE_EMOJI_PAGES)
            self._emoji_index = 0
            self._sink.show_lookup(NATIVE_EMOJI_PAGES[self._emoji_page], self._emoji_index)
        elif action == "up":
            self._emoji_page = (self._emoji_page - 1) % len(NATIVE_EMOJI_PAGES)
            self._emoji_index = 0
            self._sink.show_lookup(NATIVE_EMOJI_PAGES[self._emoji_page], self._emoji_index)
        elif action == "return":
            self.pick_emoji_at(self._emoji_index)
        elif action == "char" and len(text) == 1 and "1" <= text <= "9":
            idx = int(text) - 1
            if idx < count:
                self.pick_emoji_at(idx)


__all__ = [
    "NATIVE_EMOJI_PAGES",
    "LookupSink",
    "NativePresenter",
]
