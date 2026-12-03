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
