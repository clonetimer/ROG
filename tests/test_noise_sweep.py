import math

import numpy as np
import pytest

from scripts.noise_sweep_workbench import parse_csv_floats, parse_seeds, run_metrics


def test_noise_sweep_metrics_align_demodulation_to_input_timestamps():
    result = {
        "signals": {
            "time_s": [0.0, 1.0, 2.0],
            "angular_velocity_rad_s": [0.0, 1.0, 2.0],
            "demodulation_time_s": [0.5, 1.5],
            "estimated_angular_velocity_rad_s": [0.6, 1.4],
            "interference_power_w": [1.0, 1.0, 1.0],
            "noisy_power_w": [1.0, 2.0, 1.0],
            "filtered_power_w": [1.0, 1.5, 1.0],
        }
    }
    metrics = run_metrics(result)
    assert metrics["angular_velocity_error_rms_rad_s"] == pytest.approx(0.1)
    assert metrics["optical_residual_rms_before_w"] == pytest.approx(math.sqrt(1 / 3))
    assert metrics["optical_residual_rms_after_w"] == pytest.approx(math.sqrt(0.25 / 3))
    assert metrics["snr_improvement_db"] > 0
    assert metrics["comparison_start_s"] == 0.5
    assert metrics["comparison_end_s"] == 1.5


def test_noise_sweep_parsers_validate_levels_and_seeds():
    assert parse_csv_floats("0, 0.1, 0.25", "noise-levels") == [0.0, 0.1, 0.25]
    assert parse_seeds("11,23,37") == [11, 23, 37]
    with pytest.raises(Exception):
        parse_csv_floats("-0.1,0.2", "noise-levels")
    with pytest.raises(Exception):
        parse_seeds("-1,2")
