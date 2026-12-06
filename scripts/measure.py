#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reproducible performance benchmark and live engine profiler for accent-hold.

Supports:
1. Synthetic HoldCore benchmark (latency distribution over mixed key workloads).
2. Live engine inspection (--live): reads Pss/Rss of the running IBus engine process
   via /proc/<pid>/smaps_rollup, summarizes real key-event durations from
   ~/.local/state/accent-hold/engine.log, and measures cold engine import/startup time.
"""

from __future__ import annotations

import argparse
import os
import platform
import re
import statistics
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from accent_hold.core import HoldCore
from accent_hold.engine.logging_utils import default_log_path
from accent_hold.languages import default_languages_dir, load_language_pack
from accent_hold.ranking import StaticRanker

_KEY_EVENT_RE = re.compile(r"event=key\s+duration_us=([0-9]+(?:\.[0-9]+)?)\s+handled=(True|False)")
_FAIL_OPEN_RE = re.compile(r"event=fail_open\b")


@dataclass(frozen=True, slots=True)
class LatencySummary:
    """Summary statistics in microseconds for a sample of durations."""

    count: int
    mean_us: float
    p50_us: float
    p95_us: float
    p99_us: float
    max_us: float


@dataclass(frozen=True, slots=True)
class EngineLogStats:
    """Aggregated timing and safety metrics parsed from the privacy-safe engine log."""

    overall: LatencySummary | None
    handled_true: LatencySummary | None
    handled_false: LatencySummary | None
    fail_open_count: int


def read_smaps_rollup_kb(pid: int) -> dict[str, int]:
    """Read Rss and Pss in kB from ``/proc/<pid>/smaps_rollup`` (Linux)."""
    rollup = Path(f"/proc/{pid}/smaps_rollup")
    if not rollup.exists():
        return {}
    metrics: dict[str, int] = {}
    for line in rollup.read_text(encoding="utf-8").splitlines():
        for key in ("Rss:", "Pss:"):
            if line.startswith(key):
                parts = line.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    metrics[key.rstrip(":")] = int(parts[1])
    return metrics


def find_running_engine_pid() -> int | None:
    """Locate the PID of a running ``accent_hold.engine.main`` process via ``/proc``."""
    proc_root = Path("/proc")
    if not proc_root.exists():
        return None
    own_pid = os.getpid()
    for entry in proc_root.iterdir():
        if not entry.name.isdigit():
            continue
        pid = int(entry.name)
        if pid == own_pid:
            continue
        try:
            cmdline = (entry / "cmdline").read_bytes().decode("utf-8", errors="ignore")
        except OSError:
            continue
        if "accent_hold.engine.main" in cmdline:
            return pid
    return None


def _percentile(sorted_samples: list[float], pct: float) -> float:
    if not sorted_samples:
        return 0.0
    idx = min(len(sorted_samples) - 1, int(len(sorted_samples) * pct))
    return sorted_samples[idx]


def summarize_durations(samples: list[float]) -> LatencySummary | None:
    """Compute mean/p50/p95/p99/max summary for a list of microsecond durations."""
    if not samples:
        return None
    ordered = sorted(samples)
    return LatencySummary(
        count=len(ordered),
        mean_us=statistics.fmean(ordered),
        p50_us=_percentile(ordered, 0.50),
        p95_us=_percentile(ordered, 0.95),
        p99_us=_percentile(ordered, 0.99),
        max_us=ordered[-1],
    )


def parse_engine_log(log_text: str) -> EngineLogStats:
    """Parse key-event durations and fail-open counts from privacy-safe engine log text."""
    all_us: list[float] = []
    handled_us: list[float] = []
    passthrough_us: list[float] = []
    fail_open_count = 0

    for line in log_text.splitlines():
        if _FAIL_OPEN_RE.search(line):
            fail_open_count += 1
        match = _KEY_EVENT_RE.search(line)
        if match is None:
            continue
        dur = float(match.group(1))
        is_handled = match.group(2) == "True"
        all_us.append(dur)
        if is_handled:
            handled_us.append(dur)
        else:
            passthrough_us.append(dur)

    return EngineLogStats(
        overall=summarize_durations(all_us),
        handled_true=summarize_durations(handled_us),
        handled_false=summarize_durations(passthrough_us),
        fail_open_count=fail_open_count,
    )


def measure_engine_startup_ms(runs: int = 5) -> float:
    """Measure median cold startup time (ms) of system Python importing IBus + loading fr.toml."""
    snippet = (
        "import gi; gi.require_version('IBus', '1.0'); "
        "from accent_hold.engine.ibus_engine import AccentHoldEngine; "
        "from accent_hold.languages import default_languages_dir, load_language_pack; "
        "load_language_pack(default_languages_dir() / 'fr.toml')"
    )
    samples_ms: list[float] = []
    for _ in range(runs):
        t0 = time.perf_counter_ns()
        subprocess.run(  # noqa: S603 - fixed local python3 startup probe, shell=False
            ["/usr/bin/python3", "-c", snippet],
            check=True,
            capture_output=True,
        )
        samples_ms.append((time.perf_counter_ns() - t0) / 1_000_000.0)
    return statistics.median(samples_ms)


def benchmark_core(iterations: int) -> LatencySummary:
    """Run mixed typing scenarios through HoldCore and return latency stats in microseconds."""
    pack = load_language_pack(default_languages_dir() / "fr.toml")
    core = HoldCore(language_provider=pack, ranker=StaticRanker())

    # Warm up bytecode / caches before recording timings.
    for _ in range(500):
        core.press("e")
        core.release("e")

    samples_us: list[float] = []
    perf = time.perf_counter_ns

    for _ in range(iterations):
        # 1. Normal key pass-through
        t0 = perf()
        core.press("t")
        samples_us.append((perf() - t0) / 1000.0)

        t0 = perf()
        core.release("t")
        samples_us.append((perf() - t0) / 1000.0)

        # 2. Short tap on a variant key
        t0 = perf()
        core.press("e")
        samples_us.append((perf() - t0) / 1000.0)

        t0 = perf()
        core.release("e")
        samples_us.append((perf() - t0) / 1000.0)

        # 3. Hold + auto-repeat + timeout + digit selection
        t0 = perf()
        core.press("e")
        samples_us.append((perf() - t0) / 1000.0)

        t0 = perf()
        core.press("e")
        samples_us.append((perf() - t0) / 1000.0)

        t0 = perf()
        core.timeout()
        samples_us.append((perf() - t0) / 1000.0)

        t0 = perf()
        core.release("e")
        samples_us.append((perf() - t0) / 1000.0)

        t0 = perf()
        core.press("2")
        samples_us.append((perf() - t0) / 1000.0)

        # 4. Fast-typing rollover
        t0 = perf()
        core.press("a")
        samples_us.append((perf() - t0) / 1000.0)

        t0 = perf()
        core.press("x")
        samples_us.append((perf() - t0) / 1000.0)

    summary = summarize_durations(samples_us)
    if summary is None:
        return LatencySummary(0, 0.0, 0.0, 0.0, 0.0, 0.0)
    return summary


def _print_summary(label: str, summary: LatencySummary, *, budget_us: float | None = None) -> None:
    budget_note = f"  (budget: < {budget_us:.3f} us)" if budget_us is not None else ""
    print(f"{label} ({summary.count:,} events):")
    print(f"  mean : {summary.mean_us:.3f} us")
    print(f"  p50  : {summary.p50_us:.3f} us")
    print(f"  p95  : {summary.p95_us:.3f} us")
    print(f"  p99  : {summary.p99_us:.3f} us{budget_note}")
    print(f"  max  : {summary.max_us:.3f} us")


def main(argv: list[str] | None = None) -> int:
    """Entry point for synthetic HoldCore benchmark and live engine profiling."""
    parser = argparse.ArgumentParser(
        description="Measure accent-hold core and live engine metrics."
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=10_000,
        help="Number of HoldCore scenario cycles (11 events per cycle, default: 10000).",
    )
    parser.add_argument(
        "--pid",
        type=int,
        default=None,
        help="Optional PID to inspect Rss/Pss via /proc/<pid>/smaps_rollup.",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Inspect running engine Pss/Rss, engine.log latency stats, and cold startup time.",
    )
    parser.add_argument(
        "--log-path",
        type=Path,
        default=None,
        help="Override path to engine.log when using --live.",
    )
    args = parser.parse_args(argv)

    print(f"Python: {platform.python_version()} ({platform.platform()})")
    core_stats = benchmark_core(args.iterations)
    _print_summary("HoldCore synthetic benchmark", core_stats, budget_us=1000.0)

    if args.live:
        engine_pid = args.pid if args.pid is not None else find_running_engine_pid()
        if engine_pid is not None:
            mem = read_smaps_rollup_kb(engine_pid)
            rss_mib = mem.get("Rss", 0) / 1024.0
            pss_mib = mem.get("Pss", 0) / 1024.0
            print(
                f"Live IBus engine memory (PID {engine_pid}): "
                f"Rss={mem.get('Rss', 0)} kB ({rss_mib:.1f} MiB), "
                f"Pss={mem.get('Pss', 0)} kB ({pss_mib:.1f} MiB)  (budget: < 50.0 MiB)"
            )
        else:
            print("Live IBus engine memory: no running accent_hold.engine.main process found.")

        log_file = args.log_path if args.log_path is not None else default_log_path()
        if log_file.exists():
            log_stats = parse_engine_log(log_file.read_text(encoding="utf-8"))
            if log_stats.overall is not None:
                _print_summary(
                    f"Live engine log ({log_file})",
                    log_stats.overall,
                    budget_us=1000.0,
                )
            if log_stats.handled_false is not None:
                _print_summary("  passthrough (handled=False)", log_stats.handled_false)
            if log_stats.handled_true is not None:
                _print_summary("  intercepted (handled=True)", log_stats.handled_true)
            print(f"  fail_open events: {log_stats.fail_open_count}")
        else:
            print(f"Live engine log: {log_file} not found.")

        startup_ms = measure_engine_startup_ms(runs=5)
        print(f"Cold engine startup (median of 5 runs): {startup_ms:.1f} ms")
    else:
        target_pid = args.pid if args.pid is not None else os.getpid()
        mem = read_smaps_rollup_kb(target_pid)
        if mem:
            rss_mib = mem.get("Rss", 0) / 1024.0
            pss_mib = mem.get("Pss", 0) / 1024.0
            print(
                f"Memory (PID {target_pid}): "
                f"Rss={mem.get('Rss', 0)} kB ({rss_mib:.1f} MiB), "
                f"Pss={mem.get('Pss', 0)} kB ({pss_mib:.1f} MiB)  (budget: < 50.0 MiB)"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
