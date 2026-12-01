"""Local FastAPI entry point for the ROG workbench."""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from fog_simulation.config.config import FOGConfig
from fog_simulation.workbench import WorkbenchRunRequest, run_workbench_simulation
from fog_simulation.workbench.history import get_run, list_runs, save_run

WEB_DIR = Path(__file__).resolve().parent / "web"

app = FastAPI(title="ROG FOG Simulation Workbench", version="0.1.0")


class SagnacParameters(BaseModel):
    wavelength: float = Field(default=1550e-9, gt=0, le=1e-3)
    fiber_length: float = Field(default=1000, gt=0, le=1e7)
    coil_area: float = Field(default=0.1, gt=0, le=1e5)
    num_turns: int = Field(default=1000, ge=1, le=1_000_000)


class InterferometerParameters(BaseModel):
    input_power: float = Field(default=1e-3, gt=0, le=100)
    coupling_ratio: float = Field(default=0.5, gt=0, lt=1)
    loss: float = Field(default=0.2, ge=0, le=100)


class ModulatorParameters(BaseModel):
    modulation_frequency: float = Field(default=1000, gt=0, le=100000)
    modulation_amplitude: float = Field(default=1.5708, gt=0, le=6.2832)
    modulation_type: Literal["square", "sine"] = "square"


class DemodulatorParameters(BaseModel):
    modulation_frequency: float = Field(default=1000, gt=0, le=100000)
    sampling_rate: float = Field(default=10000, gt=0, le=1_000_000)


class SimulationRequest(BaseModel):
    duration_s: float | None = Field(default=None, gt=0, le=60)
    angular_velocity_rad_s: float | None = Field(default=None, ge=-1000, le=1000)
    angular_velocity_type: Literal["constant", "sine"] = "constant"
    sine_frequency_hz: float = Field(default=10.0, gt=0, le=1000)
    noise_level: float | None = Field(default=None, ge=0, le=10)
    low_pass_cutoff_hz: float = Field(default=2000.0, gt=0, le=100000)
    random_seed: int | None = Field(default=None, ge=0, le=2**32 - 1)
    sagnac_params: SagnacParameters = Field(default_factory=SagnacParameters)
    interferometer_params: InterferometerParameters = Field(default_factory=InterferometerParameters)
    modulator_params: ModulatorParameters = Field(default_factory=ModulatorParameters)
    demodulator_params: DemodulatorParameters = Field(default_factory=DemodulatorParameters)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "engine": "ROG native FOG modules"}


@app.get("/api/defaults")
def defaults():
    config = FOGConfig()
    return config.get_config_dict()


@app.get("/api/simulations")
def simulations(limit: int = 50):
    return {"items": list_runs(limit)}


@app.get("/api/simulations/{run_id}")
def simulation_detail(run_id: str):
    result = get_run(run_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Simulation run not found")
    return result


@app.post("/api/simulations")
def run_simulation(request: SimulationRequest):
    try:
        config = FOGConfig()
        config.sagnac_params.update(request.sagnac_params.model_dump())
        config.interferometer_params.update(request.interferometer_params.model_dump())
        config.modulator_params.update(request.modulator_params.model_dump())
        config.demodulator_params.update(request.demodulator_params.model_dump())
        # Modulator and demodulator must use the same modulation reference frequency.
        if config.modulator_params["modulation_frequency"] != config.demodulator_params["modulation_frequency"]:
            raise ValueError("调制器与解调器的调制频率必须一致")
        result = run_workbench_simulation(
            WorkbenchRunRequest(
                duration_s=request.duration_s,
                angular_velocity_rad_s=request.angular_velocity_rad_s,
                angular_velocity_type=request.angular_velocity_type,
                sine_frequency_hz=request.sine_frequency_hz,
                noise_level=request.noise_level,
                low_pass_cutoff_hz=request.low_pass_cutoff_hz,
                random_seed=request.random_seed,
            ),
            config,
        )
        save_run(result)
        return result
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {exc}") from exc
