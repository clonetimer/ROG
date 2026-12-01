"""Reproducible benchmark for incremental ROG realtime simulation frames.

Run from repository root:
    python scripts/benchmark_workbench_realtime.py --duration 10 --frame-cycles 20
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
import tracemalloc

from fog_simulation.config.config import FOGConfig
from fog_simulation.workbench import WorkbenchRunRequest
from fog_simulation.workbench.streaming import iter_workbench_frames


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * q)))
    return float(ordered[index])


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark incremental ROG realtime frames")
    parser.add_argument("--duration", type=float, default=10.0, help="Requested simulation duration (s)")
    parser.add_argument("--frame-cycles", type=int, default=20, help="Complete modulation cycles per frame")
    parser.add_argument("--playback-speed", type=float, default=1.0, help="Target simulated-time playback speed")
    args = parser.parse_args()

    if args.duration <= 0 or args.frame_cycles < 1 or args.playback_speed <= 0:
        parser.error("duration, frame-cycles and playback-speed must be positive")

    config = FOGConfig()
    request = WorkbenchRunRequest(duration_s=args.duration, random_seed=20261201)
    compute_ms: list[float] = []
    realtime_factors: list[float] = []
    frame_wall_ms: list[float] = []
    frame_count = 0

    tracemalloc.start()
    wall_started = time.perf_counter()
    iterator = iter_workbench_frames(request, config, frame_cycles=args.frame_cycles)
    result = None
    for item in iterator:
        if item["type"] == "frame":
            frame_count += 1
            compute_ms.append(float(item["compute_time_ms"]))
            realtime_factors.append(float(item["compute_realtime_factor"]))
            target_wall_ms = float(item["simulated_frame_time_ms"]) / args.playback_speed
            frame_wall_ms.append(max(target_wall_ms, float(item["compute_time_ms"])))
        elif item["type"] == "result":
            result = item["result"]
    wall_elapsed = time.perf_counter() - wall_started
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    if result is None:
        raise RuntimeError("benchmark completed without final result")

    sim_duration = float(result["input"]["duration_s"])
    report = {
        "execution_mode": result["diagnostics"]["execution_mode"],
        "filter_mode": result["diagnostics"]["filter_mode"],
        "requested_duration_s": args.duration,
        "actual_complete_cycle_duration_s": sim_duration,
        "sample_count": result["input"]["sample_count"],
        "frame_cycles": args.frame_cycles,
        "frame_count": frame_count,
        "playback_speed_target": args.playback_speed,
        "wall_compute_duration_s": wall_elapsed,
        "compute_throughput_samples_per_s": result["input"]["sample_count"] / wall_elapsed,
        "compute_realtime_factor_mean": statistics.fmean(realtime_factors) if realtime_factors else 0.0,
        "compute_realtime_factor_min": min(realtime_factors, default=0.0),
        "frame_compute_ms_p50": percentile(compute_ms, 0.50),
        "frame_compute_ms_p95": percentile(compute_ms, 0.95),
        "frame_compute_ms_max": max(compute_ms, default=0.0),
        "frame_target_wall_ms_mean": statistics.fmean(frame_wall_ms) if frame_wall_ms else 0.0,
        "python_tracemalloc_peak_mb": peak_bytes / (1024 * 1024),
        "note": (
            "Compute-only benchmark: excludes WebSocket transport and browser rendering. "
            "tracemalloc reports Python-tracked allocations, not total process RSS."
        ),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
