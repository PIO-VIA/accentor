# SPDX-License-Identifier: GPL-3.0-or-later
"""Property-based tests (Hypothesis) proving the 6 HoldCore invariants (spec section 6.4)."""

from __future__ import annotations

from typing import Literal

from hypothesis import given, settings
from hypothesis import strategies as st

from accent_hold.constants import KEY_ESCAPE, KEY_LEFT, KEY_OTHER, KEY_RETURN, KEY_RIGHT
from accent_hold.core import Commit, Hide, HoldCore, Preedit, State
from accent_hold.languages import default_languages_dir, load_language_pack
from accent_hold.ranking import StaticRanker

_FRENCH_PACK = load_language_pack(default_languages_dir() / "fr.toml")

_VARIANT_KEYS = ("a", "e", "i", "o", "u", "c", "y", "E", "O")
_NORMAL_KEYS = ("t", "x", " ", "0", "9", KEY_OTHER)
_ALL_TYPED_KEYS = (*_VARIANT_KEYS, *_NORMAL_KEYS)
_CONTROL_KEYS = ("1", "2", "3", "4", "5", KEY_LEFT, KEY_RIGHT, KEY_RETURN, KEY_ESCAPE)

Event = (
    tuple[Literal["press"], str]
    | tuple[Literal["release"], str]
    | tuple[Literal["timeout"]]
    | tuple[Literal["pick"], int]
    | tuple[Literal["abort"]]
)

_TYPING_EVENT_ST: st.SearchStrategy[Event] = st.one_of(
    st.tuples(st.just("press"), st.sampled_from((*_ALL_TYPED_KEYS, *_CONTROL_KEYS))),
    st.tuples(st.just("release"), st.sampled_from((*_ALL_TYPED_KEYS, *_CONTROL_KEYS))),
    st.tuples(st.just("timeout")),
)

_FULL_EVENT_ST: st.SearchStrategy[Event] = st.one_of(
    _TYPING_EVENT_ST,
    st.tuples(st.just("pick"), st.integers(min_value=-1, max_value=10)),
    st.tuples(st.just("abort")),
)


def _new_core() -> HoldCore:
    return HoldCore(language_provider=_FRENCH_PACK, ranker=StaticRanker())


def _is_popup_control(token: str, variant_count: int) -> bool:
    if token in (KEY_LEFT, KEY_RIGHT, KEY_RETURN, KEY_ESCAPE):
        return True
    return len(token) == 1 and "1" <= token <= "9" and (ord(token) - ord("1")) < variant_count


@settings(max_examples=200)
@given(events=st.lists(_TYPING_EVENT_ST, max_size=80))
def test_invariant_1_no_keystroke_lost_or_duplicated(events: list[Event]) -> None:
    """Invariant 1: No keystroke is ever dropped or duplicated across arbitrary event sequences."""
    core = _new_core()
    expected_keys: list[str] = []
    output_stream: list[str] = []

    for event in events:
        if event[0] == "timeout":
            actions = core.timeout()
            for action in actions:
                if isinstance(action, Commit):
                    output_stream.append(action.text)
            continue

        if event[0] == "release":
            _, token = event
            _, actions = core.release(token)
            for action in actions:
                if isinstance(action, Commit):
                    output_stream.append(action.text)
            continue

        if event[0] == "press":
            _, token = event
            prev_state = core.state
            prev_base = core.base_key
            prev_n_variants = len(core.variants)

            is_autorepeat = prev_state is not State.IDLE and token == prev_base
            is_popup_ctrl = prev_state is State.POPUP and _is_popup_control(token, prev_n_variants)

            if not is_autorepeat and not is_popup_ctrl:
                expected_keys.append(token)

            handled, actions = core.press(token)
            for action in actions:
                if isinstance(action, Commit):
                    output_stream.append(action.text)
            if not handled:
                output_stream.append(token)

    # Final flush of any open PENDING/POPUP character.
    if core.state is State.PENDING and core.base_key is not None:
        _, actions = core.release(core.base_key)
        for action in actions:
            if isinstance(action, Commit):
                output_stream.append(action.text)
    elif core.state is State.POPUP:
        _, actions = core.press(KEY_ESCAPE)
        for action in actions:
            if isinstance(action, Commit):
                output_stream.append(action.text)

    assert core.state is State.IDLE
    assert len(output_stream) == len(expected_keys)

    for actual, expected in zip(output_stream, expected_keys, strict=True):
        allowed = (expected, *_FRENCH_PACK.variants_for(expected))
        assert actual in allowed


@settings(max_examples=200)
@given(events=st.lists(_TYPING_EVENT_ST, max_size=60))
def test_invariant_2_handled_false_commits_pending_first(events: list[Event]) -> None:
    """Invariant 2: handled=False only occurs when key passes through after committing pending."""
    core = _new_core()

    for event in events:
        if event[0] == "timeout":
            core.timeout()
        elif event[0] == "release":
            core.release(event[1])
        elif event[0] == "press":
            prev_state = core.state
            prev_base = core.base_key
            handled, actions = core.press(event[1])

            if not handled:
                assert core.state is State.IDLE
                assert not any(isinstance(a, Preedit) for a in actions)
                if prev_state is State.PENDING:
                    assert prev_base is not None
                    assert actions == (Commit(prev_base),)
                elif prev_state is State.POPUP:
                    assert prev_base is not None
                    assert actions == (Hide(), Commit(prev_base))
                else:
                    assert actions == ()


@settings(max_examples=150)
@given(
    prefix=st.lists(_TYPING_EVENT_ST, max_size=40),
    repeat_count=st.integers(min_value=1, max_value=10),
)
def test_invariant_3_autorepeat_has_no_effect(prefix: list[Event], repeat_count: int) -> None:
    """Invariant 3: Repeated presses of the active base key never alter state or emit actions."""
    core = _new_core()
    for event in prefix:
        if event[0] == "press":
            core.press(event[1])
        elif event[0] == "release":
            core.release(event[1])
        elif event[0] == "timeout":
            core.timeout()

    if core.state in (State.PENDING, State.POPUP) and core.base_key is not None:
        base = core.base_key
        snapshot = (core.state, core.base_key, core.variants, core.selected_index)
        for _ in range(repeat_count):
            assert core.press(base) == (True, ())
            assert (core.state, core.base_key, core.variants, core.selected_index) == snapshot


@settings(max_examples=150)
@given(prefix=st.lists(_FULL_EVENT_ST, max_size=50))
def test_invariant_4_abort_always_resets_to_idle(prefix: list[Event]) -> None:
    """Invariant 4: After abort(), state is IDLE and no provisional text or popup remains."""
    core = _new_core()
    for event in prefix:
        if event[0] == "press":
            core.press(event[1])
        elif event[0] == "release":
            core.release(event[1])
        elif event[0] == "timeout":
            core.timeout()
        elif event[0] == "pick":
            core.pick(event[1])
        elif event[0] == "abort":
            core.abort()

    prev_state = core.state
    actions = core.abort()

    assert core.state is State.IDLE
    assert core.base_key is None
    assert core.variants == ()
    assert core.selected_index == 0

    if prev_state is State.IDLE:
        assert actions == ()
    elif prev_state is State.PENDING:
        assert actions == (Preedit(""),)
    else:
        assert actions == (Hide(), Preedit(""))


@settings(max_examples=150)
@given(events=st.lists(_FULL_EVENT_ST, max_size=50))
def test_invariant_5_timeout_outside_pending_is_noop(events: list[Event]) -> None:
    """Invariant 5: timeout() outside PENDING never changes state or emits actions."""
    core = _new_core()
    for event in events:
        if core.state is not State.PENDING:
            snapshot = (core.state, core.base_key, core.variants, core.selected_index)
            assert core.timeout() == ()
            assert (core.state, core.base_key, core.variants, core.selected_index) == snapshot

        if event[0] == "press":
            core.press(event[1])
        elif event[0] == "release":
            core.release(event[1])
        elif event[0] == "timeout":
            core.timeout()
        elif event[0] == "pick":
            core.pick(event[1])
        elif event[0] == "abort":
            core.abort()


@settings(max_examples=150)
@given(events=st.lists(_FULL_EVENT_ST, max_size=60))
def test_invariant_6_core_is_deterministic(events: list[Event]) -> None:
    """Invariant 6: Identical input sequences always produce identical outputs and states."""
    core_a = _new_core()
    core_b = _new_core()

    for event in events:
        if event[0] == "press":
            res_a: object = core_a.press(event[1])
            res_b: object = core_b.press(event[1])
        elif event[0] == "release":
            res_a = core_a.release(event[1])
            res_b = core_b.release(event[1])
        elif event[0] == "timeout":
            res_a = core_a.timeout()
            res_b = core_b.timeout()
        elif event[0] == "pick":
            res_a = core_a.pick(event[1])
            res_b = core_b.pick(event[1])
        else:
            res_a = core_a.abort()
            res_b = core_b.abort()

        assert res_a == res_b
        assert (core_a.state, core_a.base_key, core_a.variants, core_a.selected_index) == (
            core_b.state,
            core_b.base_key,
            core_b.variants,
            core_b.selected_index,
        )
