import json

import numpy as np
import pytest

from fog_simulation.config.config import FOGConfig
from fog_simulation.workbench.service import WorkbenchRunRequest, run_workbench_simulation


@pytest.mark.parametrize("profile", ["step", "sine"])
def test_clean_input_matches_window_estimates(profile):
    result = run_workbench_simulation(
        WorkbenchRunRequest(
            duration_s=0.2, angular_velocity_rad_s=0.14, angular_velocity_type=profile,
            sine_frequency_hz=2, noise_level=0, window_cycles=4, modulation_type="sine",
        ), FOGConfig(),
    )
    windows = result["windows"]
    json.dumps(result, allow_nan=False)
    assert len(windows) == 50
    assert windows[0]["time_s"] == pytest.approx(0.00195)
    if profile == "step":
        assert windows[0]["estimated_angular_velocity_rad_s"] == pytest.approx(-0.14)
        assert windows[-1]["estimated_angular_velocity_rad_s"] == pytest.approx(0.14)
    error = [w["estimated_angular_velocity_rad_s"] - w["reference_angular_velocity_rad_s"] for w in windows]
    assert np.max(np.abs(error)) < 0.004
    assert all(w["quality"] == "valid" for w in windows)


def test_square_measurement_flags_simulated_reference_outside_the_principal_branch():
    result = run_workbench_simulation(
        WorkbenchRunRequest(duration_s=0.04, angular_velocity_rad_s=0.8, modulation_type="square", noise_level=0),
        FOGConfig(),
    )
    assert all(w["quality"] == "outside_principal_range" for w in result["windows"])
    assert all(abs(w["estimated_phase_rad"]) <= np.pi / 2 for w in result["windows"])


@pytest.mark.parametrize("modulation", ["sine", "square"])
@pytest.mark.parametrize("omega", [-0.14, 0.14])
def test_fiber_loss_attenuates_detected_power_without_biasing_calibrated_phase(modulation, omega):
    request = WorkbenchRunRequest(
        duration_s=0.04, angular_velocity_rad_s=omega,
        angular_velocity_type="constant", modulation_type=modulation,
    )
    config = FOGConfig()
    config.interferometer_params["loss"] = 0.0
    clear = run_workbench_simulation(request, config)
    config.interferometer_params["loss"] = 10.0
    attenuated = run_workbench_simulation(request, config)
    np.testing.assert_allclose(
        attenuated["signals"]["interference_power_w"],
        0.1 * np.asarray(clear["signals"]["interference_power_w"]),
        atol=1e-16, rtol=1e-12,
    )
    assert attenuated["input"]["received_peak_power_w"] == pytest.approx(1e-4)
    for window in attenuated["windows"]:
        assert window["estimated_angular_velocity_rad_s"] == pytest.approx(omega, abs=1e-12)


def test_workbench_loss_override_records_actual_setting_and_repeats_seeded_noise():
    config = FOGConfig()
    clean = run_workbench_simulation(WorkbenchRunRequest(fiber_loss_db_per_km=6), config)
    request = WorkbenchRunRequest(fiber_loss_db_per_km=6, noise_level=0.2, random_seed=197)
    first = run_workbench_simulation(request, config)
    second = run_workbench_simulation(request, config)
    assert first["input"]["fiber_loss_db_per_km"] == 6
    assert first["input"]["fiber_length_m"] == 1000
    assert first["input"]["received_peak_power_w"] == pytest.approx(1e-3 * 10 ** -0.6)
    assert first["signals"] == second["signals"]
    assert first["windows"] == second["windows"]
    assert first["signals"]["noisy_power_w"] != clean["signals"]["interference_power_w"]
    assert config.interferometer_params["loss"] == 0.2
