#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reproducible performance benchmark for accent-hold.

Measures HoldCore event-processing latency (mean, p50, p95, p99, max) across
representative key-event workloads and reports process Pss/Rss from
``/proc/<pid>/smaps_rollup`` when available.
"""

from __future__ import annotations

import argparse
import os
import platform
import statistics
import time
from pathlib import Path

from accent_hold.core import HoldCore
from accent_hold.languages import default_languages_dir, load_language_pack
from accent_hold.ranking import StaticRanker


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


def _percentile(sorted_samples: list[float], pct: float) -> float:
    if not sorted_samples:
        return 0.0
    idx = min(len(sorted_samples) - 1, int(len(sorted_samples) * pct))
    return sorted_samples[idx]


def benchmark_core(iterations: int) -> dict[str, float]:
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

    samples_us.sort()
    return {
        "events": float(len(samples_us)),
        "mean_us": statistics.fmean(samples_us),
        "p50_us": _percentile(samples_us, 0.50),
        "p95_us": _percentile(samples_us, 0.95),
        "p99_us": _percentile(samples_us, 0.99),
        "max_us": samples_us[-1],
    }


def main() -> None:
    """Entry point for CLI benchmark and optional PID memory inspection."""
    parser = argparse.ArgumentParser(description="Measure accent-hold core latency and memory.")
    parser.add_argument(
        "--iterations",
        type=int,
        default=10_000,
        help="Number of scenario cycles (11 events per cycle, default: 10000).",
    )
    parser.add_argument(
        "--pid",
        type=int,
        default=None,
        help="Optional PID to inspect Rss/Pss via /proc/<pid>/smaps_rollup (default: self).",
    )
    args = parser.parse_args()

    stats = benchmark_core(args.iterations)
    target_pid = args.pid if args.pid is not None else os.getpid()
    mem = read_smaps_rollup_kb(target_pid)

    print(f"Python: {platform.python_version()} ({platform.platform()})")
    print(f"HoldCore benchmark ({int(stats['events']):,} events):")
    print(f"  mean : {stats['mean_us']:.3f} us")
    print(f"  p50  : {stats['p50_us']:.3f} us")
    print(f"  p95  : {stats['p95_us']:.3f} us")
    print(f"  p99  : {stats['p99_us']:.3f} us  (budget: < 1000.000 us)")
    print(f"  max  : {stats['max_us']:.3f} us")
    if mem:
        rss_mib = mem.get("Rss", 0) / 1024.0
        pss_mib = mem.get("Pss", 0) / 1024.0
        print(
            f"Memory (PID {target_pid}): "
            f"Rss={mem.get('Rss', 0)} kB ({rss_mib:.1f} MiB), "
            f"Pss={mem.get('Pss', 0)} kB ({pss_mib:.1f} MiB)  (budget: < 50.0 MiB)"
        )


if __name__ == "__main__":
    main()
