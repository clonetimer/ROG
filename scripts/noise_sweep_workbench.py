"""Reproducible batch noise-level sweep for the ROG FOG workbench.

Runs the batch simulation engine with identical physical settings and a
controlled set of random seeds for each noise level. This is an offline
sensitivity experiment, not a realtime-stream equivalence test.
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
from pathlib import Path
from typing import Any

import numpy as np

from fog_simulation.config.config import FOGConfig
from fog_simulation.workbench.service import WorkbenchRunRequest, run_workbench_simulation


def rms(values: np.ndarray) -> float:
    finite = np.asarray(values, dtype=float)
    finite = finite[np.isfinite(finite)]
    return float(np.sqrt(np.mean(np.square(finite)))) if finite.size else float("nan")


def run_metrics(result: dict[str, Any]) -> dict[str, float]:
    signals = result["signals"]
    input_time = np.asarray(signals["time_s"], dtype=float)
    truth = np.asarray(signals["angular_velocity_rad_s"], dtype=float)
    demod_time = np.asarray(signals["demodulation_time_s"], dtype=float)
    estimate = np.asarray(signals["estimated_angular_velocity_rad_s"], dtype=float)
    common_start = max(float(input_time[0]), float(demod_time[0]))
    common_end = min(float(input_time[-1]), float(demod_time[-1]))
    if common_end <= common_start:
        raise ValueError("input and demodulation signals have no common time interval")
    truth_aligned = np.interp(demod_time, input_time, truth)
    valid = np.isfinite(estimate) & np.isfinite(truth_aligned)
    angular_error_rms = rms(estimate[valid] - truth_aligned[valid])

    clean = np.asarray(signals["interference_power_w"], dtype=float)
    noisy = np.asarray(signals["noisy_power_w"], dtype=float)
    filtered = np.asarray(signals["filtered_power_w"], dtype=float)
    residual_before = rms(noisy - clean)
    residual_after = rms(filtered - clean)
    signal_rms = rms(clean)
    snr_before = 20.0 * np.log10(signal_rms / residual_before) if residual_before > 0 else float("inf")
    snr_after = 20.0 * np.log10(signal_rms / residual_after) if residual_after > 0 else float("inf")
    return {
        "angular_velocity_error_rms_rad_s": angular_error_rms,
        "optical_residual_rms_before_w": residual_before,
        "optical_residual_rms_after_w": residual_after,
        "snr_before_db": float(snr_before),
        "snr_after_db": float(snr_after),
        "snr_improvement_db": float(snr_after - snr_before),
        "comparison_start_s": common_start,
        "comparison_end_s": common_end,
    }


def parse_csv_floats(value: str, name: str) -> list[float]:
    try:
        values = [float(part.strip()) for part in value.split(",") if part.strip()]
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{name} must be comma-separated numbers") from exc
    if not values or any(not np.isfinite(v) or v < 0 for v in values):
        raise argparse.ArgumentTypeError(f"{name} must contain finite non-negative values")
    return values


def parse_seeds(value: str) -> list[int]:
    try:
        seeds = [int(part.strip()) for part in value.split(",") if part.strip()]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("seeds must be comma-separated integers") from exc
    if not seeds or any(seed < 0 or seed > 2**32 - 1 for seed in seeds):
        raise argparse.ArgumentTypeError("seeds must be in [0, 2**32 - 1]")
    return seeds


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a reproducible ROG noise-level sensitivity sweep")
    parser.add_argument("--noise-levels", default="0,0.1,0.25,0.5,1.0")
    parser.add_argument("--seeds", default="11,23,37,51,79")
    parser.add_argument("--duration", type=float, default=0.1)
    parser.add_argument("--omega", type=float, default=0.05)
    parser.add_argument("--cutoff", type=float, default=2000.0)
    parser.add_argument("--output", type=Path, default=Path("artifacts/rog-noise-sweep"))
    args = parser.parse_args()
    try:
        noise_levels = parse_csv_floats(args.noise_levels, "noise-levels")
        seeds = parse_seeds(args.seeds)
    except argparse.ArgumentTypeError as exc:
        parser.error(str(exc))
    if args.duration <= 0 or not np.isfinite(args.duration) or not np.isfinite(args.omega):
        parser.error("duration must be positive and omega must be finite")

    config = FOGConfig()
    rows: list[dict[str, Any]] = []
    for noise_level in noise_levels:
        for seed in seeds:
            request = WorkbenchRunRequest(
                duration_s=args.duration,
                angular_velocity_rad_s=args.omega,
                angular_velocity_type="constant",
                noise_level=noise_level,
                low_pass_cutoff_hz=args.cutoff,
                random_seed=seed,
                max_sample_count=6_000_000,
            )
            result = run_workbench_simulation(request, config)
            metrics = run_metrics(result)
            rows.append({
                "run_id": result["run_id"],
                "noise_level": noise_level,
                "random_seed": seed,
                "input_angular_velocity_rad_s": args.omega,
                "sampling_rate_hz": result["input"]["sampling_rate_hz"],
                "sample_count": result["input"]["sample_count"],
                **metrics,
            })

    grouped: list[dict[str, Any]] = []
    for level in noise_levels:
        selected = [row for row in rows if row["noise_level"] == level]
        summary: dict[str, Any] = {"noise_level": level, "replicate_count": len(selected)}
        for key in (
            "angular_velocity_error_rms_rad_s",
            "optical_residual_rms_before_w",
            "optical_residual_rms_after_w",
            "snr_improvement_db",
        ):
            values = [float(row[key]) for row in selected if np.isfinite(float(row[key]))]
            summary[key + "_mean"] = statistics.fmean(values) if values else None
            summary[key + "_std"] = statistics.stdev(values) if len(values) > 1 else (0.0 if values else None)
        grouped.append(summary)

    args.output.mkdir(parents=True, exist_ok=True)
    raw_path = args.output / "noise-sweep-replicates.csv"
    summary_path = args.output / "noise-sweep-summary.csv"
    json_path = args.output / "noise-sweep-report.json"
    with raw_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with summary_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(grouped[0]))
        writer.writeheader()
        writer.writerows(grouped)
    report = {
        "experiment": "ROG batch noise-level sensitivity sweep",
        "execution_mode": "batch_zero_phase_filter",
        "fixed_conditions": {
            "duration_s": args.duration,
            "input_angular_velocity_rad_s": args.omega,
            "low_pass_cutoff_hz": args.cutoff,
            "noise_levels": noise_levels,
            "random_seeds": seeds,
            "sampling_rate_hz": rows[0]["sampling_rate_hz"],
        },
        "replicate_count_total": len(rows),
        "replicates": rows,
        "summary_by_noise_level": grouped,
        "interpretation_note": (
            "Batch engine uses zero-phase filtering. Do not directly equate these results "
            "with realtime causal SOS filtering; report execution mode when comparing."
        ),
    }
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "replicate_count_total": len(rows),
        "raw_csv": str(raw_path),
        "summary_csv": str(summary_path),
        "report_json": str(json_path),
        "summary_by_noise_level": grouped,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
