# SPDX-License-Identifier: GPL-3.0-or-later
"""Pure, dependency-free hold-key state machine and contracts."""

from __future__ import annotations

from accent_hold.core.actions import (
    Action,
    Actions,
    Commit,
    Hide,
    KeyResult,
    Preedit,
    Select,
    Show,
)
from accent_hold.core.config import CursorRect, HoldConfig, RankContext
from accent_hold.core.hold import HoldCore, State
from accent_hold.core.protocols import LanguageProvider, PopupPresenter, Ranker

__all__ = [
    "Action",
    "Actions",
    "Commit",
    "CursorRect",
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
