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
    modulated_phase = np.asarray(
        modulator.apply_modulation(sagnac_phase, time_s), dtype=float
    )
    _, interference_power = interferometer.generate_interference_signal(
        modulated_phase, duration=duration, sampling_rate=sampling_rate
    )

    signal_std = float(np.std(interference_power))
    noisy_power = interference_power + rng.normal(
        0.0, signal_std * noise_level, size=sample_count
    )
    filtered_power = processor.low_pass_filter(noisy_power, cutoff)
    demodulated_phase = float(demodulator.demodulate(filtered_power, time_s))

    # The current Demodulator returns one scalar estimate for the whole record.
    # It does not return a sampled angular-rate sequence. Allan metrics are
    # therefore explicitly unavailable until a validated estimator is added.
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
        },
        "output": {
            "demodulated_phase_rad": demodulated_phase,
            "demodulator_output_kind": "single_record_estimate",
        },
        "metrics": {
            "allan_variance": {
                "status": "unavailable",
                "reason": (
                    "Current demodulator returns one phase estimate per record; "
                    "a continuous, uniformly sampled angular-rate estimate is required."
                ),
            },
            "bias_instability": {
                "status": "unavailable",
                "reason": "No validated continuous angular-rate output sequence.",
            },
            "angular_random_walk": {
                "status": "unavailable",
                "reason": "No validated continuous angular-rate output sequence.",
            },
        },
        "diagnostics": {
            "sample_count": sample_count,
            "sampling_rate_hz": sampling_rate,
            "nyquist_frequency_hz": sampling_rate / 2,
            "low_pass_cutoff_hz": cutoff,
            "warnings": [
                "Performance stability metrics are withheld until the demodulator "
                "provides a validated sampled angular-rate series."
            ],
        },
    }
    return result
