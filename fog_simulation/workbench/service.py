"""Structured simulation adapter for the local ROG workbench.

This layer deliberately delegates physics and signal processing to the existing
FOG modules. It does not reinterpret a single demodulated phase estimate as a
continuous angular-rate series.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

import numpy as np

from fog_simulation import (
    Demodulator,
    FOGConfig,
    Interferometer,
    PhaseModulator,
    Sagnac,
    SignalProcessor,
)


@dataclass(frozen=True)
class WorkbenchRunRequest:
    duration_s: float | None = None
    angular_velocity_rad_s: float | None = None
    angular_velocity_type: str = "constant"
    sine_frequency_hz: float = 10.0
    noise_level: float | None = None
    low_pass_cutoff_hz: float = 2000.0
    random_seed: int | None = None
    max_sample_count: int = 200_000


def _finite_positive(name: str, value: float) -> None:
    if not np.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a finite positive number")


def run_workbench_simulation(
    request: WorkbenchRunRequest | None = None,
    config: FOGConfig | None = None,
) -> dict[str, Any]:
    """Run one real FOG simulation and return JSON-serializable arrays + metadata."""
    request = request or WorkbenchRunRequest()
    config = config or FOGConfig()

    duration = (
        request.duration_s
        if request.duration_s is not None
        else float(config.simulation_params["duration"])
    )
    omega = (
        request.angular_velocity_rad_s
        if request.angular_velocity_rad_s is not None
        else float(config.simulation_params["angular_velocity"])
    )
    noise_level = (
        request.noise_level
        if request.noise_level is not None
        else float(config.simulation_params["noise_level"])
    )
    sampling_rate = float(config.demodulator_params["sampling_rate"])
    modulation_frequency = float(config.modulator_params["modulation_frequency"])
    cutoff = float(request.low_pass_cutoff_hz)

    _finite_positive("duration_s", duration)
    _finite_positive("sampling_rate_hz", sampling_rate)
    _finite_positive("modulation_frequency_hz", modulation_frequency)
    _finite_positive("low_pass_cutoff_hz", cutoff)
    if not np.isfinite(omega):
        raise ValueError("angular_velocity_rad_s must be finite")
    if not np.isfinite(noise_level) or noise_level < 0:
        raise ValueError("noise_level must be finite and non-negative")
    if request.angular_velocity_type not in {"constant", "sine"}:
        raise ValueError("angular_velocity_type must be 'constant' or 'sine'")
    if request.angular_velocity_type == "sine":
        _finite_positive("sine_frequency_hz", request.sine_frequency_hz)
        if request.sine_frequency_hz >= modulation_frequency / 2:
            raise ValueError(
                "sine_frequency_hz must be below half the modulation frequency "
                "to avoid aliasing in the cycle-rate output"
            )
    if cutoff >= sampling_rate / 2:
        raise ValueError("low_pass_cutoff_hz must be below the Nyquist frequency")
    if modulation_frequency >= sampling_rate / 2:
        raise ValueError("modulation_frequency_hz must be below the Nyquist frequency")

    sample_count = int(np.ceil(duration * sampling_rate))
    if sample_count < 16:
        raise ValueError("duration and sampling rate must produce at least 16 samples")
    if sample_count > request.max_sample_count:
        raise ValueError(
            f"sample count {sample_count} exceeds limit {request.max_sample_count}"
        )

    if request.random_seed is not None:
        # Isolate this run's noise generation from unrelated random calls.
        rng = np.random.default_rng(request.random_seed)
    else:
        rng = np.random.default_rng()

    time_s = np.arange(sample_count, dtype=float) / sampling_rate
    if request.angular_velocity_type == "constant":
        angular_velocity = np.full(sample_count, omega, dtype=float)
    else:
        angular_velocity = omega * np.sin(
            2 * np.pi * request.sine_frequency_hz * time_s
        )

    sagnac = Sagnac(**config.sagnac_params)
    interferometer = Interferometer(**config.interferometer_params)
    modulator = PhaseModulator(**config.modulator_params)
    demodulator = Demodulator(**config.demodulator_params)
    processor = SignalProcessor(sampling_rate=sampling_rate)

    sagnac_phase = np.asarray(
        sagnac.calculate_phase_difference(angular_velocity), dtype=float
    )
    if np.max(np.abs(sagnac_phase)) >= np.pi:
        raise ValueError(
            "Sagnac phase exceeds the unambiguous (-pi, pi) range of the current "
            "single-channel interferometer model; reduce angular velocity or "
            "extend the optical bias/quadrature model."
        )
    modulated_phase = np.asarray(
        modulator.apply_modulation(sagnac_phase, time_s), dtype=float
    )
    fiber_length_m = float(config.sagnac_params["fiber_length"])
    coupling_ratio = float(config.interferometer_params["coupling_ratio"])
    fringe_visibility = 2.0 * np.sqrt(coupling_ratio * (1.0 - coupling_ratio))
    input_power = float(config.interferometer_params["input_power"])
    fiber_loss_db = float(config.interferometer_params["loss"]) * fiber_length_m / 1000.0
    loss_factor = 10.0 ** (-fiber_loss_db / 10.0)
    detector_power_w = input_power * loss_factor
    _, interference_power = interferometer.generate_interference_signal(
        modulated_phase,
        duration=duration,
        sampling_rate=sampling_rate,
        fiber_length_m=fiber_length_m,
    )

    signal_std = float(np.std(interference_power))
    noisy_power = interference_power + rng.normal(
        0.0, signal_std * noise_level, size=sample_count
    )
    filtered_power = processor.low_pass_filter(noisy_power, cutoff)
    # Demodulate raw detector samples; the display low-pass filter can distort
    # the modulation waveform and is therefore not used as estimator input.
    demod_time_s, demodulated_phase_series = demodulator.demodulate_phase_series(
        noisy_power,
        time_s,
        input_power=detector_power_w,
        modulation_amplitude=float(config.modulator_params["modulation_amplitude"]),
        fringe_visibility=fringe_visibility,
        modulation_type=str(config.modulator_params["modulation_type"]),
    )
    demodulated_phase = float(np.mean(demodulated_phase_series))
    sagnac_scale_factor = (
        4 * np.pi
        * float(config.sagnac_params["coil_area"])
        * int(config.sagnac_params["num_turns"])
        / (float(config.sagnac_params["wavelength"]) * 299792458.0)
    )
    estimated_angular_velocity = demodulated_phase_series / sagnac_scale_factor

    # One calibrated phase estimate is produced per complete modulation cycle.
    # Convert phase to angular rate using the forward Sagnac scale factor.
    # Allan analysis is gated on a minimum contiguous record length.
    allan_min_samples = 1000
    if estimated_angular_velocity.size >= allan_min_samples:
        from fog_simulation.data_processing.error_analysis import ErrorAnalyzer

        allan_analyzer = ErrorAnalyzer(sampling_rate=modulation_frequency)
        allan_tau, allan_variance = allan_analyzer.calculate_allan_variance(
            estimated_angular_velocity
        )
        allan_metric = {
            "status": "available",
            "tau_s": allan_tau.tolist(),
            "variance_rad2_s2": allan_variance.tolist(),
            "sample_rate_hz": modulation_frequency,
            "input_sample_count": int(estimated_angular_velocity.size),
            "definition": "0.5 * mean((adjacent non-overlapping cluster means difference)^2)",
        }
    else:
        allan_metric = {
            "status": "unavailable",
            "reason": (
                f"At least {allan_min_samples} complete modulation cycles are required; "
                f"this run produced {estimated_angular_velocity.size}."
            ),
        }

    result = {
        "run_id": str(uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "completed",
        "config": config.get_config_dict(),
        "input": {
            "duration_s": duration,
            "angular_velocity_type": request.angular_velocity_type,
            "angular_velocity_rad_s": omega,
            "sine_frequency_hz": (
                request.sine_frequency_hz
                if request.angular_velocity_type == "sine"
                else None
            ),
            "sampling_rate_hz": sampling_rate,
            "sample_count": sample_count,
            "noise_level": noise_level,
            "random_seed": request.random_seed,
        },
        "signals": {
            "time_s": time_s.tolist(),
            "angular_velocity_rad_s": angular_velocity.tolist(),
            "sagnac_phase_rad": sagnac_phase.tolist(),
            "modulated_phase_rad": modulated_phase.tolist(),
            "interference_power_w": np.asarray(interference_power).tolist(),
            "noisy_power_w": np.asarray(noisy_power).tolist(),
            "filtered_power_w": np.asarray(filtered_power).tolist(),
            "demodulation_time_s": demod_time_s.tolist(),
            "demodulated_phase_rad": demodulated_phase_series.tolist(),
            "estimated_angular_velocity_rad_s": estimated_angular_velocity.tolist(),
        },
        "output": {
            "demodulated_phase_rad": demodulated_phase,
            "demodulator_output_kind": "phase_estimate_per_modulation_cycle",
            "demodulation_sample_rate_hz": modulation_frequency,
            "sagnac_scale_factor_rad_per_rad_s": sagnac_scale_factor,
        },
        "metrics": {
            "allan_variance": allan_metric,
            "bias_instability": {
                "status": "unavailable",
                "reason": "R1 does not yet fit the standard bias-instability coefficient from a validated Allan-deviation plateau.",
            },
            "angular_random_walk": {
                "status": "unavailable",
                "reason": "R1 does not yet validate the -1/2 Allan-deviation slope region and unit conversion.",
            },
        },
        "diagnostics": {
            "sample_count": sample_count,
            "sampling_rate_hz": sampling_rate,
            "nyquist_frequency_hz": sampling_rate / 2,
            "low_pass_cutoff_hz": cutoff,
            "fringe_visibility": fringe_visibility,
            "fiber_loss_db": fiber_loss_db,
            "detector_power_w": detector_power_w,
            "warnings": [
                "One synchronous estimate is produced per modulation cycle; "
                "Allan analysis is withheld for records shorter than 1000 cycles."
            ],
        },
    }
    return result
