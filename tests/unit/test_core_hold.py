# SPDX-License-Identifier: GPL-3.0-or-later
"""Unit tests for HoldCore, HoldConfig, actions, and StaticRanker."""

from __future__ import annotations

from collections.abc import Sequence

import pytest

from accentor.constants import (
    DEFAULT_HOLD_MS,
    KEY_ESCAPE,
    KEY_LEFT,
    KEY_OTHER,
    KEY_RETURN,
    KEY_RIGHT,
)
from accentor.core import (
    Commit,
    CursorRect,
    Hide,
    HoldConfig,
    HoldCore,
    Preedit,
    RankContext,
    Select,
    Show,
    State,
)
from accentor.languages import default_languages_dir, load_language_pack
from accentor.ranking import StaticRanker


@pytest.fixture
def french_core() -> HoldCore:
    """Return a HoldCore loaded with the real French TOML language pack."""
    pack = load_language_pack(default_languages_dir() / "fr.toml")
    return HoldCore(language_provider=pack, ranker=StaticRanker())


class _ReverseRanker:
    """Custom ranker verifying Open/Closed injection without modifying HoldCore."""

    def __init__(self) -> None:
        self.last_ctx: RankContext | None = None

    def rank(self, base: str, variants: Sequence[str], ctx: RankContext) -> list[str]:
        del base
        self.last_ctx = ctx
        return list(reversed(variants))


class _EmptyRanker:
    """Misbehaving ranker returning an empty list to verify defensive fallback."""

    def rank(self, base: str, variants: Sequence[str], ctx: RankContext) -> list[str]:
        del base, variants, ctx
        return []


class _DynamicEmptyProvider:
    """Provider that drops variants mid-hold to verify defensive timeout fallback."""

    code = "test"

    def __init__(self) -> None:
        self.enabled = True

    def variants_for(self, ch: str) -> tuple[str, ...]:
        if self.enabled and ch == "e":
            return ("é", "è")
        return ()


def _assert_state(core: HoldCore, expected: State) -> None:
    """Assert core state (helper avoids mypy narrowing read-only properties across mutations)."""
    assert core.state is expected


def _assert_variants(core: HoldCore, expected: tuple[str, ...]) -> None:
    """Assert active variants (helper avoids mypy narrowing read-only properties across calls)."""
    assert core.variants == expected


def test_tap_commits_base_letter(french_core: HoldCore) -> None:
    """Short tap on a key with variants shows preedit, then commits base on release."""
    handled, actions = french_core.press("e")
    assert handled is True
    assert actions == (Preedit("e"),)
    _assert_state(french_core, State.PENDING)
    assert french_core.base_key == "e"

    handled, actions = french_core.release("e")
    assert handled is True
    assert actions == (Commit("e"),)
    _assert_state(french_core, State.IDLE)
    assert french_core.base_key is None


def test_hold_then_pick_by_digit(french_core: HoldCore) -> None:
    """Holding past timeout shows variants; releasing base keeps popup; digit picks variant."""
    assert french_core.press("e") == (True, (Preedit("e"),))

    assert french_core.timeout() == (Show(("é", "è", "ê", "ë"), 0),)
    _assert_state(french_core, State.POPUP)
    _assert_variants(french_core, ("é", "è", "ê", "ë"))
    assert french_core.selected_index == 0

    # Releasing the base key keeps the popup open.
    assert french_core.release("e") == (True, ())
    _assert_state(french_core, State.POPUP)

    # Pressing '2' commits 'è' and hides the popup.
    assert french_core.press("2") == (True, (Hide(), Commit("è")))
    _assert_state(french_core, State.IDLE)
    _assert_variants(french_core, ())


def test_autorepeat_is_ignored_in_pending_and_popup(french_core: HoldCore) -> None:
    """OS auto-repeat events of the held key have no effect in PENDING or POPUP."""
    assert french_core.press("e") == (True, (Preedit("e"),))
    assert french_core.press("e") == (True, ())
    assert french_core.press("e") == (True, ())
    _assert_state(french_core, State.PENDING)

    assert french_core.timeout() == (Show(("é", "è", "ê", "ë"), 0),)
    assert french_core.press("e") == (True, ())
    assert french_core.press("e") == (True, ())
    _assert_state(french_core, State.POPUP)


def test_fast_typing_rollover_to_normal_key(french_core: HoldCore) -> None:
    """Pressing a normal key while PENDING commits base first and passes new key through."""
    assert french_core.press("e") == (True, (Preedit("e"),))
    assert french_core.press("t") == (False, (Commit("e"),))
    _assert_state(french_core, State.IDLE)

    # Late release of 'e' after returning to IDLE passes through cleanly.
    assert french_core.release("e") == (False, ())
    _assert_state(french_core, State.IDLE)


def test_fast_typing_rollover_to_another_variant_key(french_core: HoldCore) -> None:
    """Pressing another variant key while PENDING commits first and enters PENDING for second."""
    assert french_core.press("e") == (True, (Preedit("e"),))
    assert french_core.press("a") == (True, (Commit("e"), Preedit("a")))
    _assert_state(french_core, State.PENDING)
    assert french_core.base_key == "a"

    # Releasing the previous key 'e' while PENDING on 'a' does not commit 'a'.
    assert french_core.release("e") == (False, ())
    _assert_state(french_core, State.PENDING)
    assert french_core.base_key == "a"

    assert french_core.release("a") == (True, (Commit("a"),))
    _assert_state(french_core, State.IDLE)


def test_uppercase_variants(french_core: HoldCore) -> None:
    """Uppercase base letters yield derived uppercase variants."""
    assert french_core.press("E") == (True, (Preedit("E"),))
    assert french_core.timeout() == (Show(("É", "È", "Ê", "Ë"), 0),)
    assert french_core.press("1") == (True, (Hide(), Commit("É")))

    assert french_core.press("O") == (True, (Preedit("O"),))
    assert french_core.timeout() == (Show(("Ô", "Œ"), 0),)
    assert french_core.press("2") == (True, (Hide(), Commit("Œ")))


def test_arrows_cyclic_and_enter(french_core: HoldCore) -> None:
    """Left/Right wrap around cyclically and Return commits the selected variant."""
    french_core.press("e")
    french_core.timeout()

    assert french_core.press(KEY_RIGHT) == (True, (Select(1),))
    assert french_core.selected_index == 1
    assert french_core.press(KEY_LEFT) == (True, (Select(0),))
    assert french_core.press(KEY_LEFT) == (True, (Select(3),))
    assert french_core.selected_index == 3
    assert french_core.press(KEY_RIGHT) == (True, (Select(0),))
    assert french_core.press(KEY_RIGHT) == (True, (Select(1),))
    assert french_core.press(KEY_RETURN) == (True, (Hide(), Commit("è")))
    assert french_core.state == State.IDLE


def test_escape_keeps_base_letter(french_core: HoldCore) -> None:
    """Escape hides the popup and commits the original base letter."""
    french_core.press("e")
    french_core.timeout()
    assert french_core.press(KEY_ESCAPE) == (True, (Hide(), Commit("e")))
    assert french_core.state == State.IDLE


def test_normal_key_passes_through(french_core: HoldCore) -> None:
    """Keys without variants are never intercepted in IDLE."""
    assert french_core.press("t") == (False, ())
    assert french_core.release("t") == (False, ())
    assert french_core.state == State.IDLE


def test_other_token_commits_pending_and_passes_through(french_core: HoldCore) -> None:
    """Shortcuts mapped to 'Other' never get swallowed in IDLE, PENDING, or POPUP."""
    assert french_core.press(KEY_OTHER) == (False, ())

    french_core.press("e")
    assert french_core.press(KEY_OTHER) == (False, (Commit("e"),))
    assert french_core.state == State.IDLE

    french_core.press("e")
    french_core.timeout()
    assert french_core.press(KEY_OTHER) == (False, (Hide(), Commit("e")))
    assert french_core.state == State.IDLE


def test_out_of_range_digit_and_letter_in_popup(french_core: HoldCore) -> None:
    """Out-of-range digits or new letters close popup, commit base, and process the new key."""
    french_core.press("e")
    french_core.timeout()

    # 'e' has 4 variants -> '5' is out of range and passes through after committing 'e'.
    assert french_core.press("5") == (False, (Hide(), Commit("e")))
    _assert_state(french_core, State.IDLE)

    # '0' is never a valid selection digit.
    french_core.press("e")
    french_core.timeout()
    assert french_core.press("0") == (False, (Hide(), Commit("e")))

    # Unicode superscript '²' is not an ASCII selection digit 1..9.
    french_core.press("e")
    french_core.timeout()
    assert french_core.press("²") == (False, (Hide(), Commit("e")))

    # Pressing another variant letter 'a' while popup is open commits 'e' and starts PENDING 'a'.
    french_core.press("e")
    french_core.timeout()
    assert french_core.press("a") == (True, (Hide(), Commit("e"), Preedit("a")))
    _assert_state(french_core, State.PENDING)
    assert french_core.base_key == "a"


def test_unrelated_release_in_popup_passes_through(french_core: HoldCore) -> None:
    """Releasing a non-base key while POPUP is open does not close the popup."""
    french_core.press("e")
    french_core.timeout()
    assert french_core.release("t") == (False, ())
    _assert_state(french_core, State.POPUP)


def test_abort_in_all_states(french_core: HoldCore) -> None:
    """abort() cleanly resets to IDLE and emits cleanup actions only when needed."""
    assert french_core.abort() == ()
    _assert_state(french_core, State.IDLE)

    french_core.press("e")
    assert french_core.abort() == (Preedit(""),)
    _assert_state(french_core, State.IDLE)
    assert french_core.base_key is None

    french_core.press("e")
    french_core.timeout()
    assert french_core.abort() == (Hide(), Preedit(""))
    _assert_state(french_core, State.IDLE)
    assert french_core.variants == ()


def test_late_timeout_is_ignored(french_core: HoldCore) -> None:
    """timeout() outside PENDING is a complete no-op."""
    assert french_core.timeout() == ()
    _assert_state(french_core, State.IDLE)

    french_core.press("e")
    assert french_core.timeout() == (Show(("é", "è", "ê", "ë"), 0),)
    # Second timeout while already in POPUP is ignored.
    assert french_core.timeout() == ()
    _assert_state(french_core, State.POPUP)


def test_pick_by_index_for_mouse_clicks(french_core: HoldCore) -> None:
    """pick(index) commits the clicked variant in POPUP and is a no-op otherwise."""
    assert french_core.pick(0) == ()

    french_core.press("e")
    assert french_core.pick(0) == ()
    _assert_state(french_core, State.PENDING)

    french_core.timeout()
    assert french_core.pick(-1) == ()
    assert french_core.pick(99) == ()
    _assert_state(french_core, State.POPUP)

    assert french_core.pick(2) == (Hide(), Commit("ê"))
    _assert_state(french_core, State.IDLE)


def test_custom_ranker_and_preceding_text() -> None:
    """Injecting a custom Ranker reorders variants without touching HoldCore."""
    pack = load_language_pack(default_languages_dir() / "fr.toml")
    ranker = _ReverseRanker()
    core = HoldCore(language_provider=pack, ranker=ranker)

    core.press("e", preceding_text="caf")
    assert core.timeout() == (Show(("ë", "ê", "è", "é"), 0),)
    assert ranker.last_ctx == RankContext(language="fr", preceding_text="caf")


def test_default_identity_ranker_and_defensive_fallbacks() -> None:
    """Default ranker, empty-returning ranker, and shrinking provider degrade safely."""
    pack = load_language_pack(default_languages_dir() / "fr.toml")
    core_default = HoldCore(language_provider=pack)
    assert core_default.config == HoldConfig(hold_ms=DEFAULT_HOLD_MS, language="fr")
    core_default.press("i")
    assert core_default.timeout() == (Show(("î", "ï"), 0),)

    core_empty_ranker = HoldCore(language_provider=pack, ranker=_EmptyRanker())
    core_empty_ranker.press("i")
    assert core_empty_ranker.timeout() == (Show(("î", "ï"), 0),)

    dyn = _DynamicEmptyProvider()
    core_dyn = HoldCore(language_provider=dyn)
    core_dyn.press("e")
    dyn.enabled = False
    assert core_dyn.timeout() == (Commit("e"),)
    assert core_dyn.state == State.IDLE


def test_config_and_cursor_rect_validation() -> None:
    """HoldConfig rejects invalid thresholds or empty languages; CursorRect holds geometry."""
    cfg = HoldConfig(hold_ms=250, language="fr")
    assert cfg.hold_ms == 250
    assert cfg.language == "fr"

    with pytest.raises(ValueError, match="hold_ms"):
        HoldConfig(hold_ms=10)

    with pytest.raises(ValueError, match="hold_ms"):
        HoldConfig(hold_ms=5000)

    with pytest.raises(ValueError, match="language"):
        HoldConfig(language="   ")

    rect = CursorRect(x=100, y=200, w=2, h=18)
    assert (rect.x, rect.y, rect.w, rect.h) == (100, 200, 2, 18)


def test_core_live_reconfigure_switches_language_and_aborts_popup(french_core: HoldCore) -> None:
    """reconfigure() cleanly aborts any active popup and swaps language pack + config live."""
    es_pack = load_language_pack(default_languages_dir() / "es.toml")
    french_core.press("e")
    french_core.timeout()

    cleanup = french_core.reconfigure(
        language_provider=es_pack,
        config=HoldConfig(hold_ms=450, language="es"),
    )
    assert cleanup == (Hide(), Preedit(""))
    _assert_state(french_core, State.IDLE)
    assert french_core.config == HoldConfig(hold_ms=450, language="es")

    assert french_core.press("n") == (True, (Preedit("n"),))
    assert french_core.timeout() == (Show(("ñ",), 0),)
