# SPDX-License-Identifier: GPL-3.0-or-later
"""Static ranker preserving the language pack's declared variant order."""

from __future__ import annotations

from collections.abc import Sequence

from accent_hold.core.config import RankContext


class StaticRanker:
    """Default ranker that returns variants in their original language-pack order."""

    def rank(self, base: str, variants: Sequence[str], ctx: RankContext) -> list[str]:
        """Return a shallow copy of ``variants`` without reordering."""
        del base, ctx  # Unused by the static baseline ranker.
        return list(variants)


__all__ = ["StaticRanker"]
