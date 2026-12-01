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
    assert result["output"]["demodulator_output_kind"] == "single_record_estimate"
    assert len(result["signals"]["time_s"]) == result["input"]["sample_count"]
    assert len(result["signals"]["angular_velocity_rad_s"]) == result["input"]["sample_count"]
    assert len(result["signals"]["interference_power_w"]) == result["input"]["sample_count"]
    assert result["metrics"]["allan_variance"]["status"] == "unavailable"
    json.dumps(result)


def test_workbench_service_supports_sine_input():
    result = run_workbench_simulation(
        WorkbenchRunRequest(
            duration_s=0.02,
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
    "request",
    [
        WorkbenchRunRequest(duration_s=0),
        WorkbenchRunRequest(duration_s=0.02, noise_level=-0.1),
        WorkbenchRunRequest(duration_s=0.02, low_pass_cutoff_hz=5000),
        WorkbenchRunRequest(duration_s=1000, max_sample_count=100),
    ],
)
def test_workbench_service_rejects_invalid_or_unbounded_requests(request):
    with pytest.raises(ValueError):
        run_workbench_simulation(request)



def test_workbench_service_rejects_modulation_above_nyquist():
    config = FOGConfig()
    config.demodulator_params["sampling_rate"] = 1000
    config.modulator_params["modulation_frequency"] = 600
    with pytest.raises(ValueError, match="Nyquist"):
        run_workbench_simulation(
            WorkbenchRunRequest(duration_s=0.1, low_pass_cutoff_hz=100),
            config,
        )
