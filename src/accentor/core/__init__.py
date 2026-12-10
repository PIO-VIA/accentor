# SPDX-License-Identifier: GPL-3.0-or-later
"""Pure, dependency-free hold-key state machine and contracts."""

from __future__ import annotations

from accentor.core.actions import (
    Action,
    Actions,
    Commit,
    Hide,
    KeyResult,
    Preedit,
    Select,
    Show,
)
from accentor.core.config import CursorRect, HoldConfig, RankContext
from accentor.core.hold import HoldCore, State
from accentor.core.protocols import EmojiPresenter, LanguageProvider, PopupPresenter, Ranker

__all__ = [
    "Action",
    "Actions",
    "Commit",
    "CursorRect",
    "EmojiPresenter",
    "Hide",
    "HoldConfig",
    "HoldCore",
    "KeyResult",
    "LanguageProvider",
    "PopupPresenter",
    "Preedit",
    "RankContext",
    "Ranker",
    "Select",
    "Show",
    "State",
]
