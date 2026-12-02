"""Long-duration incremental FOG storage stress test.

Examples:
  python scripts/stress_workbench_realtime.py --minutes 1
  python scripts/stress_workbench_realtime.py --minutes 5
  python scripts/stress_workbench_realtime.py --minutes 10

This writes one completed run to the configured ROG workbench history database.
Use a dedicated ROG_WORKBENCH_HOME for isolated stress runs.
"""
from __future__ import annotations

import argparse
import json
import os
import time
import tracemalloc
from datetime import datetime, timezone

from fog_simulation.config.config import FOGConfig
from fog_simulation.workbench import WorkbenchRunRequest
from fog_simulation.workbench.history import append_run_chunk, delete_run_chunks, history_stats, save_run
from fog_simulation.workbench.streaming import iter_workbench_frames


def process_rss_mb() -> float | None:
    try:
        import psutil
        return psutil.Process().memory_info().rss / (1024 * 1024)
    except ImportError:
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Stress test incremental ROG realtime storage")
    parser.add_argument("--minutes", type=int, choices=(1, 5, 10), required=True)
    parser.add_argument("--frame-cycles", type=int, default=20)
    parser.add_argument("--random-seed", type=int, default=20261201)
    args = parser.parse_args()

    duration_s = args.minutes * 60.0
    config = FOGConfig()
    fs = float(config.demodulator_params["sampling_rate"])
    expected_samples = int(duration_s * fs)
    if expected_samples > 6_000_000:
        parser.error("requested duration exceeds realtime sample cap (6,000,000)")

    request = WorkbenchRunRequest(
        duration_s=duration_s,
        random_seed=args.random_seed,
        max_sample_count=6_000_000,
    )
    run_id = None
    chunk_count = 0
    last_progress = 0.0
    phase_sum = 0.0
    phase_count = 0
    tracemalloc.start()
    rss_before = process_rss_mb()
    started = time.perf_counter()
    result = None

    try:
        for item in iter_workbench_frames(
            request, config, frame_cycles=args.frame_cycles, collect_signals=False
        ):
            if item["type"] == "frame":
                run_id = item["run_id"]
                chunk = {
                    key: item[key] for key in (
                        "start_sample", "chunk_index", "time_s",
                        "angular_velocity_rad_s", "sagnac_phase_rad",
                        "modulated_phase_rad", "interference_power_w",
                        "noisy_power_w", "filtered_power_w",
                        "demodulation_time_s", "demodulated_phase_rad",
                        "estimated_angular_velocity_rad_s",
                    )
                }
                append_run_chunk(run_id, int(item["chunk_index"]), chunk)
                chunk_count += 1
                last_progress = float(item["progress"])
            elif item["type"] == "result":
                result = item["result"]
        elapsed = time.perf_counter() - started
        current_bytes, peak_bytes = tracemalloc.get_traced_memory()
        rss_after = process_rss_mb()
        if result is None or run_id is None:
            raise RuntimeError("stress run ended without a completed result")

        result["diagnostics"]["storage_mode"] = "chunked_sqlite"
        result["diagnostics"]["chunk_count"] = chunk_count
        result["diagnostics"]["stress_test"] = True
        result["signals"] = {}
        save_run(result)

        report = {
            "run_id": run_id,
            "requested_duration_s": duration_s,
            "actual_duration_s": result["input"]["duration_s"],
            "expected_sample_count": expected_samples,
            "actual_sample_count": result["input"]["sample_count"],
            "frame_cycles": args.frame_cycles,
            "chunk_count": chunk_count,
            "progress": last_progress,
            "wall_compute_and_storage_s": elapsed,
            "samples_per_wall_second": result["input"]["sample_count"] / elapsed,
            "tracemalloc_current_mb": current_bytes / 1048576,
            "tracemalloc_peak_mb": peak_bytes / 1048576,
            "process_rss_before_mb": rss_before,
            "process_rss_after_mb": rss_after,
            "history_storage": history_stats(),
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "limitations": [
                "This is a compute-and-SQLite stress test, not a paced WebSocket/browser end-to-end test.",
                "RSS is reported only when optional psutil is installed.",
                "The run is persisted as a real history entry; use a dedicated ROG_WORKBENCH_HOME for isolation.",
            ],
        }
        rendered = json.dumps(report, ensure_ascii=False, indent=2)
        print(rendered)
        report_path = os.environ.get("ROG_STRESS_REPORT")
        if report_path:
            from pathlib import Path
            destination = Path(report_path)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(rendered, encoding="utf-8")
    except Exception:
        if run_id is not None:
            delete_run_chunks(run_id)
        raise
    finally:
        tracemalloc.stop()


if __name__ == "__main__":
    main()
