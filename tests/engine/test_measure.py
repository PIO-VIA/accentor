# SPDX-License-Identifier: GPL-3.0-or-later
"""Unit tests for Phase 3 measurement log parsing and summary helpers."""

from __future__ import annotations

from scripts.measure import parse_engine_log, summarize_durations


def test_parse_engine_log_computes_overall_and_split_stats() -> None:
    """Log parser separates handled vs passthrough durations and counts fail_open events."""
    sample_log = "\n".join(
        [
            "2026-12-06 04:22:06,801 INFO event=engine_started state=idle",
            "2026-12-06 04:22:06,801 INFO event=key duration_us=40.00 handled=False state=idle",
            "2026-12-06 04:22:06,920 INFO event=key duration_us=300.00 handled=True state=pending",
            "2026-12-06 04:22:07,055 INFO event=key duration_us=60.00 handled=False state=pending",
            "2026-12-06 04:22:07,080 INFO event=key duration_us=200.00 handled=True state=idle",
            "2026-12-06 04:22:07,090 ERROR event=fail_open context=timeout error_type=RuntimeError",
        ]
    )
    stats = parse_engine_log(sample_log)

    assert stats.overall is not None
    assert stats.overall.count == 4
    assert stats.overall.max_us == 300.0
    assert stats.handled_false is not None
    assert stats.handled_false.count == 2
    assert stats.handled_false.mean_us == 50.0
    assert stats.handled_true is not None
    assert stats.handled_true.count == 2
    assert stats.handled_true.mean_us == 250.0
    assert stats.fail_open_count == 1


def test_summarize_durations_empty_returns_none() -> None:
    """Empty duration list returns None rather than raising StatisticsError."""
    assert summarize_durations([]) is None
