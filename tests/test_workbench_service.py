import json

import pytest

from fog_simulation.config.config import FOGConfig
from fog_simulation.workbench import WorkbenchRunRequest, run_workbench_simulation


def test_workbench_service_returns_real_serializable_signal_series():
    config = FOGConfig()
    result = run_workbench_simulation(
        WorkbenchRunRequest(
            duration_s=0.02,
            angular_velocity_rad_s=0.5,
            noise_level=0.0,
            random_seed=7,
        ),
        config,
    )

    assert result["status"] == "completed"
    assert result["output"]["demodulator_output_kind"] == "phase_estimate_per_modulation_cycle"
    assert len(result["signals"]["time_s"]) == result["input"]["sample_count"]
    assert len(result["signals"]["angular_velocity_rad_s"]) == result["input"]["sample_count"]
    assert len(result["signals"]["interference_power_w"]) == result["input"]["sample_count"]
    assert result["metrics"]["allan_variance"]["status"] == "unavailable"
    json.dumps(result)


def test_workbench_service_supports_sine_input():
    result = run_workbench_simulation(
        WorkbenchRunRequest(
            duration_s=0.2,
            angular_velocity_rad_s=1.0,
            angular_velocity_type="sine",
            sine_frequency_hz=5.0,
            noise_level=0.0,
            random_seed=1,
        )
    )
    values = result["signals"]["angular_velocity_rad_s"]
    assert max(values) > 0
    assert min(values) < 0


@pytest.mark.parametrize(
    "run_request",
    [
        WorkbenchRunRequest(duration_s=0),
        WorkbenchRunRequest(duration_s=0.02, noise_level=-0.1),
        WorkbenchRunRequest(duration_s=0.02, low_pass_cutoff_hz=5000),
        WorkbenchRunRequest(duration_s=1000, max_sample_count=100),
    ],
)
def test_workbench_service_rejects_invalid_or_unbounded_requests(run_request):
    with pytest.raises(ValueError):
        run_workbench_simulation(run_request)



def test_workbench_service_rejects_modulation_above_nyquist():
    config = FOGConfig()
    config.demodulator_params["sampling_rate"] = 1000
    config.modulator_params["modulation_frequency"] = 600
    with pytest.raises(ValueError, match="Nyquist"):
        run_workbench_simulation(
            WorkbenchRunRequest(duration_s=0.1, low_pass_cutoff_hz=100),
            config,
        )



@pytest.mark.parametrize("modulation_type", ["square", "sine"])
def test_cycle_synchronous_demodulator_recovers_known_phase(modulation_type):
    import numpy as np

    from fog_simulation.core.interferometer import Interferometer
    from fog_simulation.core.modulation import Demodulator, PhaseModulator

    sampling_rate = 10000
    modulation_frequency = 1000
    duration = 0.1
    phase_true = 0.2
    time = np.arange(0, duration, 1 / sampling_rate)
    modulator = PhaseModulator(
        modulation_frequency=modulation_frequency,
        modulation_amplitude=1.0,
        modulation_type=modulation_type,
    )
    modulated = modulator.apply_modulation(
        np.full_like(time, phase_true), time
    )
    _, optical_signal = Interferometer(input_power=1e-3).generate_interference_signal(
        modulated, duration=duration, sampling_rate=sampling_rate
    )
    demodulator = Demodulator(
        modulation_frequency=modulation_frequency,
        sampling_rate=sampling_rate,
    )
    centers, estimates = demodulator.demodulate_phase_series(
        optical_signal,
        time,
        input_power=1e-3,
        modulation_amplitude=1.0,
        modulation_type=modulation_type,
    )

    assert len(centers) == 100
    assert np.allclose(estimates, phase_true, atol=1e-6)


def test_workbench_demodulation_returns_cycle_sampled_rate_series():
    result = run_workbench_simulation(
        WorkbenchRunRequest(
            duration_s=0.1,
            angular_velocity_rad_s=0.05,
            noise_level=0,
            random_seed=4,
        )
    )
    assert result["output"]["demodulator_output_kind"] == "phase_estimate_per_modulation_cycle"
    assert len(result["signals"]["estimated_angular_velocity_rad_s"]) == 100
    assert result["signals"]["estimated_angular_velocity_rad_s"] == pytest.approx(
        [0.05] * 100, abs=1e-6
    )



def test_workbench_applies_coupler_visibility_and_fiber_loss_consistently():
    config = FOGConfig()
    config.interferometer_params["coupling_ratio"] = 0.6
    config.interferometer_params["loss"] = 0.5
    result = run_workbench_simulation(
        WorkbenchRunRequest(
            duration_s=0.1,
            angular_velocity_rad_s=0.05,
            noise_level=0,
            random_seed=10,
        ),
        config,
    )
    assert result["diagnostics"]["fringe_visibility"] == pytest.approx(
        2 * (0.6 * 0.4) ** 0.5
    )
    assert result["diagnostics"]["fiber_loss_db"] == pytest.approx(0.5)
    assert result["signals"]["estimated_angular_velocity_rad_s"] == pytest.approx(
        [0.05] * 100, abs=1e-6
    )


def test_workbench_rejects_sagnac_phase_aliasing():
    with pytest.raises(ValueError, match="unambiguous"):
        run_workbench_simulation(
            WorkbenchRunRequest(
                duration_s=0.02,
                angular_velocity_rad_s=2.0,
                noise_level=0,
            )
        )


def test_workbench_rejects_input_rate_above_demodulated_rate_nyquist():
    with pytest.raises(ValueError, match="aliasing"):
        run_workbench_simulation(
            WorkbenchRunRequest(
                duration_s=0.2,
                angular_velocity_rad_s=0.1,
                angular_velocity_type="sine",
                sine_frequency_hz=600,
                noise_level=0,
            )
        )


def test_incremental_stream_yields_cycle_aligned_frames_before_final_result():
    from fog_simulation.workbench.streaming import iter_workbench_frames

    iterator = iter_workbench_frames(
        WorkbenchRunRequest(
            duration_s=0.2,
            angular_velocity_rad_s=0.05,
            noise_level=0,
            random_seed=21,
        ),
        frame_cycles=10,
    )
    first = next(iterator)
    assert first["type"] == "frame"
    assert first["progress"] == pytest.approx(0.05)
    assert len(first["time_s"]) == 100
    assert len(first["estimated_angular_velocity_rad_s"]) == 10
    assert first["compute_time_ms"] > 0
    assert first["simulated_frame_time_ms"] == pytest.approx(10.0)
    assert first["compute_realtime_factor"] > 0

    frames = [first]
    final = None
    for item in iterator:
        if item["type"] == "frame":
            frames.append(item)
        elif item["type"] == "result":
            final = item["result"]

    assert final is not None
    assert final["diagnostics"]["execution_mode"] == "incremental_cycle_aligned"
    assert final["diagnostics"]["filter_mode"] == "causal_sos_stateful"
    assert final["diagnostics"]["frame_count"] == 20
    assert len(final["signals"]["time_s"]) == 2000
    assert sum(len(frame["time_s"]) for frame in frames) == 2000
    assert final["signals"]["estimated_angular_velocity_rad_s"] == pytest.approx(
        [0.05] * 200, abs=1e-6
    )


def test_incremental_stream_can_disable_full_signal_collection():
    from fog_simulation.workbench.streaming import iter_workbench_frames

    iterator = iter_workbench_frames(
        WorkbenchRunRequest(duration_s=0.2, angular_velocity_rad_s=0.05, noise_level=0, random_seed=23),
        collect_signals=False,
    )
    first = next(iterator)
    assert first["type"] == "frame"
    assert first["chunk_index"] == 0
    final = None
    for item in iterator:
        if item["type"] == "result":
            final = item["result"]
    assert final is not None
    assert final["signals"] == {}
    assert final["diagnostics"]["storage_mode"] == "chunked_sqlite"

