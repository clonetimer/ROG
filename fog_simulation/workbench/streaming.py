"""Incremental, cycle-aligned FOG simulation stream for realtime workbench use."""
from __future__ import annotations

from datetime import datetime, timezone
from time import perf_counter
from typing import Any, Iterator
from uuid import uuid4

import numpy as np
from scipy import signal as scipy_signal

from fog_simulation import Demodulator, FOGConfig, Interferometer, PhaseModulator, Sagnac
from fog_simulation.workbench import WorkbenchRunRequest


def iter_workbench_frames(
    request: WorkbenchRunRequest | None = None,
    config: FOGConfig | None = None,
    *,
    frame_cycles: int = 20,
    collect_signals: bool = True,
) -> Iterator[dict[str, Any]]:
    """Compute and yield FOG frames incrementally, then yield a final result.

    Every frame boundary is aligned to a complete modulation cycle. The live
    filter is causal SOS filtering with carried state; batch mode intentionally
    retains its zero-phase filtfilt semantics. Noise is generated per frame
    using that frame's detector-signal RMS. These differences are recorded in
    result metadata rather than hidden from the user.
    """
    request = request or WorkbenchRunRequest()
    config = config or FOGConfig()
    if frame_cycles < 1:
        raise ValueError("frame_cycles must be >= 1")

    duration = request.duration_s if request.duration_s is not None else float(config.simulation_params["duration"])
    omega = request.angular_velocity_rad_s if request.angular_velocity_rad_s is not None else float(config.simulation_params["angular_velocity"])
    noise_level = request.noise_level if request.noise_level is not None else float(config.simulation_params["noise_level"])
    fs = float(config.demodulator_params["sampling_rate"])
    fm = float(config.modulator_params["modulation_frequency"])
    cutoff = float(request.low_pass_cutoff_hz)

    if not np.isfinite(duration) or duration <= 0:
        raise ValueError("duration_s must be finite and positive")
    if not np.isfinite(omega):
        raise ValueError("angular_velocity_rad_s must be finite")
    if not np.isfinite(noise_level) or noise_level < 0:
        raise ValueError("noise_level must be finite and non-negative")
    if request.angular_velocity_type not in {"constant", "sine"}:
        raise ValueError("angular_velocity_type must be constant or sine")
    if request.angular_velocity_type == "sine":
        if not np.isfinite(request.sine_frequency_hz) or request.sine_frequency_hz <= 0:
            raise ValueError("sine_frequency_hz must be finite and positive")
        if request.sine_frequency_hz >= fm / 2:
            raise ValueError("sine_frequency_hz must be below half the modulation frequency")
    if not np.isfinite(fs) or fs <= 0 or not np.isfinite(fm) or fm <= 0:
        raise ValueError("sampling and modulation frequencies must be positive")
    if not np.isfinite(cutoff) or cutoff <= 0 or cutoff >= fs / 2:
        raise ValueError("low_pass_cutoff_hz must be below Nyquist")
    if fm >= fs / 2:
        raise ValueError("modulation_frequency_hz must be below Nyquist")

    samples_per_cycle_float = fs / fm
    samples_per_cycle = int(round(samples_per_cycle_float))
    if samples_per_cycle < 8 or not np.isclose(samples_per_cycle_float, samples_per_cycle, rtol=0, atol=1e-6):
        raise ValueError("sampling_rate / modulation_frequency must be an integer >= 8")
    total_samples = int(np.ceil(duration * fs))
    if total_samples < samples_per_cycle:
        raise ValueError("duration must contain at least one complete modulation cycle")
    if total_samples > request.max_sample_count:
        raise ValueError(f"sample count {total_samples} exceeds limit {request.max_sample_count}")

    # Only complete cycles are emitted; partial tail samples are excluded so
    # every frame and demodulator block share exact cycle boundaries.
    total_cycles = total_samples // samples_per_cycle
    total_samples = total_cycles * samples_per_cycle
    if request.random_seed is None:
        rng = np.random.default_rng()
    else:
        rng = np.random.default_rng(request.random_seed)

    sagnac = Sagnac(**config.sagnac_params)
    interferometer = Interferometer(**config.interferometer_params)
    modulator = PhaseModulator(**config.modulator_params)
    demodulator = Demodulator(**config.demodulator_params)

    coupling_ratio = float(config.interferometer_params["coupling_ratio"])
    visibility = 2.0 * np.sqrt(coupling_ratio * (1.0 - coupling_ratio))
    fiber_length_m = float(config.sagnac_params["fiber_length"])
    fiber_loss_db = float(config.interferometer_params["loss"]) * fiber_length_m / 1000.0
    loss_factor = 10.0 ** (-fiber_loss_db / 10.0)
    detector_power = float(config.interferometer_params["input_power"]) * loss_factor
    scale_factor = (
        4.0 * np.pi * float(config.sagnac_params["coil_area"]) * int(config.sagnac_params["num_turns"])
        / (float(config.sagnac_params["wavelength"]) * 299792458.0)
    )

    sos = scipy_signal.butter(4, cutoff, btype="low", fs=fs, output="sos")
    zi = None
    all_signals: dict[str, list[float]] = {
        "time_s": [],
        "angular_velocity_rad_s": [],
        "sagnac_phase_rad": [],
        "modulated_phase_rad": [],
        "interference_power_w": [],
        "noisy_power_w": [],
        "filtered_power_w": [],
        "demodulation_time_s": [],
        "demodulated_phase_rad": [],
        "estimated_angular_velocity_rad_s": [],
    }
    run_id = str(uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    emitted_cycles = 0
    phase_sum = 0.0
    phase_count = 0

    while emitted_cycles < total_cycles:
        frame_started = perf_counter()
        cycles_this_frame = min(frame_cycles, total_cycles - emitted_cycles)
        count = cycles_this_frame * samples_per_cycle
        start_sample = emitted_cycles * samples_per_cycle
        indices = np.arange(start_sample, start_sample + count, dtype=float)
        time_s = indices / fs

        if request.angular_velocity_type == "constant":
            rate = np.full(count, omega, dtype=float)
        else:
            rate = omega * np.sin(2.0 * np.pi * request.sine_frequency_hz * time_s)

        phase = np.asarray(sagnac.calculate_phase_difference(rate), dtype=float)
        if np.max(np.abs(phase)) >= np.pi:
            raise ValueError("Sagnac phase exceeds the unambiguous (-pi, pi) range")
        modulated = np.asarray(modulator.apply_modulation(phase, time_s), dtype=float)
        optical = np.asarray(interferometer.calculate_intensity(modulated), dtype=float) * loss_factor
        chunk_rms = float(np.std(optical))
        noisy = optical + rng.normal(0.0, chunk_rms * noise_level, size=count)

        if zi is None:
            zi = scipy_signal.sosfilt_zi(sos) * noisy[0]
        filtered, zi = scipy_signal.sosfilt(sos, noisy, zi=zi)

        centers, phase_estimates = demodulator.demodulate_phase_series(
            noisy,
            time_s,
            input_power=detector_power,
            modulation_amplitude=float(config.modulator_params["modulation_amplitude"]),
            fringe_visibility=visibility,
            modulation_type=str(config.modulator_params["modulation_type"]),
        )
        estimated_rate = phase_estimates / scale_factor

        chunk = {
            "time_s": time_s,
            "angular_velocity_rad_s": rate,
            "sagnac_phase_rad": phase,
            "modulated_phase_rad": modulated,
            "interference_power_w": optical,
            "noisy_power_w": noisy,
            "filtered_power_w": filtered,
            "demodulation_time_s": centers,
            "demodulated_phase_rad": phase_estimates,
            "estimated_angular_velocity_rad_s": estimated_rate,
        }
        if collect_signals:
            for key, values in chunk.items():
                all_signals[key].extend(np.asarray(values, dtype=float).tolist())
        else:
            # Constant-memory phase summary; individual estimates live in SQLite chunks.
            phase_sum += float(np.sum(phase_estimates))
            phase_count += int(phase_estimates.size)

        emitted_cycles += cycles_this_frame
        compute_time_s = perf_counter() - frame_started
        simulated_frame_time_s = cycles_this_frame / fm
        compute_realtime_factor = simulated_frame_time_s / compute_time_s if compute_time_s > 0 else 0.0
        yield {
            "type": "frame",
            "run_id": run_id,
            "progress": emitted_cycles / total_cycles,
            "compute_time_ms": compute_time_s * 1000.0,
            "simulated_frame_time_ms": simulated_frame_time_s * 1000.0,
            "compute_realtime_factor": compute_realtime_factor,
            "sim_time_s": float(time_s[-1]),
            "start_sample": int(start_sample),
            "chunk_index": int(start_sample // (samples_per_cycle * frame_cycles)),
            "time_s": time_s.tolist(),
            "angular_velocity_rad_s": rate.tolist(),
            "modulated_phase_rad": modulated.tolist(),
            "demodulation_time_s": centers.tolist(),
            "demodulated_phase_rad": phase_estimates.tolist(),
            "sagnac_phase_rad": phase.tolist(),
            "interference_power_w": optical.tolist(),
            "noisy_power_w": noisy.tolist(),
            "filtered_power_w": filtered.tolist(),
            "estimated_angular_velocity_rad_s": estimated_rate.tolist(),
            "device_state": "running",
        }

    estimated = np.asarray(all_signals["estimated_angular_velocity_rad_s"], dtype=float)
    if estimated.size >= 1000:
        from fog_simulation.data_processing.error_analysis import ErrorAnalyzer
        taus, allan = ErrorAnalyzer(sampling_rate=fm).calculate_allan_variance(estimated)
        allan_metric = {
            "status": "available",
            "tau_s": taus.tolist(),
            "variance_rad2_s2": allan.tolist(),
            "sample_rate_hz": fm,
            "input_sample_count": int(estimated.size),
            "definition": "0.5 * mean((adjacent non-overlapping cluster means difference)^2)",
        }
    else:
        allan_metric = {
            "status": "unavailable",
            "reason": f"At least 1000 complete modulation cycles are required; this run produced {estimated.size}.",
        }

    result = {
        "run_id": run_id,
        "created_at": created_at,
        "status": "completed",
        "config": config.get_config_dict(),
        "input": {
            "duration_s": total_samples / fs,
            "requested_duration_s": duration,
            "angular_velocity_type": request.angular_velocity_type,
            "angular_velocity_rad_s": omega,
            "sine_frequency_hz": request.sine_frequency_hz if request.angular_velocity_type == "sine" else None,
            "sampling_rate_hz": fs,
            "sample_count": total_samples,
            "noise_level": noise_level,
            "random_seed": request.random_seed,
        },
        "signals": all_signals if collect_signals else {},
        "output": {
            "demodulated_phase_rad": (phase_sum / phase_count if not collect_signals and phase_count else float(np.mean(all_signals["demodulated_phase_rad"]))),
            "demodulator_output_kind": "phase_estimate_per_modulation_cycle",
            "demodulation_sample_rate_hz": fm,
            "sagnac_scale_factor_rad_per_rad_s": scale_factor,
        },
        "metrics": {
            "allan_variance": allan_metric,
            "bias_instability": {
                "status": "unavailable",
                "reason": "R1 has not validated the standard Allan-deviation plateau fit and unit conversion.",
            },
            "angular_random_walk": {
                "status": "unavailable",
                "reason": "R1 has not validated the -1/2 Allan-deviation slope region and unit conversion.",
            },
        },
        "diagnostics": {
            "sample_count": total_samples,
            "sampling_rate_hz": fs,
            "nyquist_frequency_hz": fs / 2.0,
            "low_pass_cutoff_hz": cutoff,
            "fringe_visibility": visibility,
            "fiber_loss_db": fiber_loss_db,
            "detector_power_w": detector_power,
            "execution_mode": "incremental_cycle_aligned",
            "storage_mode": "memory" if collect_signals else "chunked_sqlite",
            "filter_mode": "causal_sos_stateful",
            "noise_mode": "per_frame_signal_rms",
            "frame_cycles": frame_cycles,
            "frame_count": int(np.ceil(total_cycles / frame_cycles)),
            "warnings": [
                "Realtime output uses causal stateful filtering; batch output uses zero-phase filtfilt.",
                "Realtime noise is generated per frame using that frame's signal RMS.",
                "Only complete modulation cycles are emitted.",
                "This is software simulation playback, not HIL or physical realtime acquisition.",
            ],
        },
    }
    yield {"type": "result", "result": result}
