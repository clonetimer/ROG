from fastapi.testclient import TestClient

from fog_simulation.workbench.api import app


client = TestClient(app)


def test_health_endpoint_reports_native_engine():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_defaults_endpoint_exposes_real_fog_config():
    response = client.get("/api/defaults")
    assert response.status_code == 200
    data = response.json()
    assert data["sagnac_params"]["wavelength"] == 1550e-9
    assert data["demodulator_params"]["sampling_rate"] == 10000


def test_simulation_endpoint_returns_signal_arrays():
    response = client.post(
        "/api/simulations",
        json={
            "duration_s": 0.02,
            "angular_velocity_rad_s": 0.5,
            "noise_level": 0,
            "random_seed": 5,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert len(data["signals"]["time_s"]) == data["input"]["sample_count"]
    assert data["metrics"]["allan_variance"]["status"] == "unavailable"


def test_simulation_endpoint_rejects_invalid_parameters():
    response = client.post(
        "/api/simulations",
        json={"duration_s": -1, "angular_velocity_rad_s": 1},
    )
    assert response.status_code == 422

def test_simulation_endpoint_accepts_custom_optical_parameters():
    response = client.post(
        "/api/simulations",
        json={
            "duration_s": 0.02,
            "angular_velocity_rad_s": 0.5,
            "noise_level": 0,
            "random_seed": 5,
            "sagnac_params": {
                "wavelength": 1310e-9,
                "fiber_length": 1500,
                "coil_area": 0.12,
                "num_turns": 1200,
            },
            "interferometer_params": {
                "input_power": 0.002,
                "coupling_ratio": 0.5,
                "loss": 0.15,
            },
            "modulator_params": {
                "modulation_frequency": 800,
                "modulation_amplitude": 1.2,
                "modulation_type": "sine",
            },
            "demodulator_params": {
                "modulation_frequency": 800,
                "sampling_rate": 12000,
            },
            "low_pass_cutoff_hz": 2500,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["config"]["sagnac_params"]["wavelength"] == 1310e-9
    assert data["input"]["sampling_rate_hz"] == 12000


def test_simulation_endpoint_rejects_mismatched_modulation_frequency():
    response = client.post(
        "/api/simulations",
        json={
            "duration_s": 0.02,
            "modulator_params": {"modulation_frequency": 1000},
            "demodulator_params": {"modulation_frequency": 900},
        },
    )
    assert response.status_code == 422
