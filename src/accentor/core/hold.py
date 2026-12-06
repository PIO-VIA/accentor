# SPDX-License-Identifier: GPL-3.0-or-later
"""Pure, deterministic press-and-hold state machine (HoldCore)."""

from __future__ import annotations

from collections.abc import Sequence
from enum import Enum

from accentor.constants import KEY_ESCAPE, KEY_LEFT, KEY_RETURN, KEY_RIGHT
from accentor.core.actions import Actions, Commit, Hide, KeyResult, Preedit, Select, Show
from accentor.core.config import HoldConfig, RankContext
from accentor.core.protocols import LanguageProvider, Ranker


class State(Enum):
    """Finite states of the hold-key state machine."""

    IDLE = "idle"
    PENDING = "pending"
    POPUP = "popup"


class _IdentityRanker:
    """Fallback ranker used when no Ranker is injected (keeps core decoupled from ranking)."""

    def rank(self, base: str, variants: Sequence[str], ctx: RankContext) -> Sequence[str]:
        del base, ctx
        return variants


def _parse_selection_digit(token: str) -> int | None:
    """Return zero-based index (0..8) for ASCII digits '1'..'9', or None otherwise."""
    if len(token) == 1 and "1" <= token <= "9":
        return ord(token) - ord("1")
    return None


class HoldCore:
    """Pure state machine governing press-and-hold accent selection.

    This class has no dependency on IBus, GNOME, GLib, or the wall clock.
    The surrounding adapter translates hardware/framework events into key tokens,
    schedules the hold timer, and executes the returned immutable actions.

    Internal state invariants make illegal states unrepresentable:
    - ``IDLE``: ``_base is None`` and ``_variants == ()``
    - ``PENDING``: ``_base is not None`` and ``_variants == ()``
    - ``POPUP``: ``_base is not None`` and ``len(_variants) > 0``
    """

    __slots__ = (
        "_base",
        "_config",
        "_preceding_text",
        "_provider",
        "_ranker",
        "_selected",
        "_variants",
    )

    def __init__(
        self,
        language_provider: LanguageProvider,
        ranker: Ranker | None = None,
        config: HoldConfig | None = None,
    ) -> None:
        self._provider: LanguageProvider = language_provider
        self._ranker: Ranker = ranker if ranker is not None else _IdentityRanker()
        self._config: HoldConfig = (
            config if config is not None else HoldConfig(language=language_provider.code)
        )
        self._base: str | None = None
        self._variants: tuple[str, ...] = ()
        self._selected: int = 0
        self._preceding_text: str = ""

    @property
    def state(self) -> State:
        """Current state machine phase derived directly from internal invariants."""
        if self._base is None:
            return State.IDLE
        if not self._variants:
            return State.PENDING
        return State.POPUP

    @property
    def base_key(self) -> str | None:
        """Currently held base letter while in PENDING or POPUP, else None."""
        return self._base

    @property
    def variants(self) -> tuple[str, ...]:
        """Currently displayed variants while in POPUP, else an empty tuple."""
        return self._variants

    @property
    def selected_index(self) -> int:
        """Index of the highlighted variant while in POPUP (0 otherwise)."""
        return self._selected

    @property
    def config(self) -> HoldConfig:
        """Immutable configuration snapshot associated with this core."""
        return self._config

    def _reset(self) -> None:
        self._base = None
        self._variants = ()
        self._selected = 0
        self._preceding_text = ""

    def press(self, token: str, *, preceding_text: str = "") -> KeyResult:
        """Handle a key-press token and return ``(handled, actions)``."""
        if self._base is None:
            return self._press_idle(token, preceding_text)
        if not self._variants:
            return self._press_pending(self._base, token, preceding_text)
        return self._press_popup(self._base, token, preceding_text)

    def _press_idle(self, token: str, preceding_text: str) -> KeyResult:
        if len(token) == 1 and self._provider.variants_for(token):
            self._base = token
            self._preceding_text = preceding_text
            return True, (Preedit(token),)
        return False, ()

    def _press_pending(self, base: str, token: str, preceding_text: str) -> KeyResult:
        if token == base:
            # Ignore OS key auto-repeat while waiting for the hold threshold.
            return True, ()

        # Fast-typing rollover or shortcut: commit the pending letter first,
        # then process the new key from IDLE so no keystroke is ever dropped.
        self._reset()
        handled, next_actions = self._press_idle(token, preceding_text)
        return handled, (Commit(base), *next_actions)

    def _press_popup(self, base: str, token: str, preceding_text: str) -> KeyResult:
        if token == base:
            # Ignore OS key auto-repeat while the popup is visible.
            return True, ()

        digit_idx = _parse_selection_digit(token)
        if digit_idx is not None and digit_idx < len(self._variants):
            chosen = self._variants[digit_idx]
            self._reset()
            return True, (Hide(), Commit(chosen))

        if token == KEY_RETURN:
            chosen = self._variants[self._selected]
            self._reset()
            return True, (Hide(), Commit(chosen))

        if token == KEY_RIGHT:
            self._selected = (self._selected + 1) % len(self._variants)
            return True, (Select(self._selected),)

        if token == KEY_LEFT:
            self._selected = (self._selected - 1) % len(self._variants)
            return True, (Select(self._selected),)

        if token == KEY_ESCAPE:
            self._reset()
            return True, (Hide(), Commit(base))

        # Any other key (including out-of-range digits or shortcuts): close popup,
        # commit the base letter, and forward/process the new key from IDLE.
        self._reset()
        handled, next_actions = self._press_idle(token, preceding_text)
        return handled, (Hide(), Commit(base), *next_actions)

    def release(self, token: str) -> KeyResult:
        """Handle a key-release token and return ``(handled, actions)``."""
        if self._base is None or token != self._base:
            return False, ()

        if self._variants:
            # In POPUP, releasing the held base key keeps the popup open.
            return True, ()

        base = self._base
        self._reset()
        return True, (Commit(base),)

    def timeout(self) -> Actions:
        """Handle expiration of the hold timer managed by the adapter."""
        if self._base is None or self._variants:
            # Late timers arriving outside PENDING are safely ignored.
            return ()

        base = self._base
        raw_variants = tuple(self._provider.variants_for(base))
        if not raw_variants:
            # Defensive guard in case a dynamic provider changed while PENDING.
            self._reset()
            return (Commit(base),)

        ctx = RankContext(
            language=self._provider.code,
            preceding_text=self._preceding_text,
        )
        ranked = tuple(self._ranker.rank(base, raw_variants, ctx))
        variants = ranked if ranked else raw_variants

        self._variants = variants
        self._selected = 0
        return (Show(variants, 0),)

    def pick(self, index: int) -> Actions:
        """Select a variant directly by zero-based index (e.g. from a mouse click signal)."""
        if not self._variants or not (0 <= index < len(self._variants)):
            return ()
        chosen = self._variants[index]
        self._reset()
        return (Hide(), Commit(chosen))

    def abort(self) -> Actions:
        """Cancel any pending or popup interaction (focus loss, reset, disable, or error)."""
        if self._base is None:
            return ()
        was_popup = bool(self._variants)
        self._reset()
        if was_popup:
            return (Hide(), Preedit(""))
        return (Preedit(""),)

    def reconfigure(
        self,
        *,
        language_provider: LanguageProvider | None = None,
        config: HoldConfig | None = None,
    ) -> Actions:
        """Apply updated language pack and/or config live without restarting the engine.

        Any in-progress hold or popup is aborted cleanly before swapping state.
        """
        cleanup = self.abort()
        if language_provider is not None:
            self._provider = language_provider
        if config is not None:
            self._config = config
        return cleanup


__all__ = [
    "HoldCore",
    "State",
]
