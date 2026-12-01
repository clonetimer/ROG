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
