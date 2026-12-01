"""Local FastAPI entry point for the ROG workbench."""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from fog_simulation.config.config import FOGConfig
from fog_simulation.workbench import WorkbenchRunRequest, run_workbench_simulation

WEB_DIR = Path(__file__).resolve().parent / "web"

app = FastAPI(title="ROG FOG Simulation Workbench", version="0.1.0")


class SimulationRequest(BaseModel):
    duration_s: float | None = Field(default=None, gt=0, le=60)
    angular_velocity_rad_s: float | None = Field(default=None, ge=-1000, le=1000)
    angular_velocity_type: Literal["constant", "sine"] = "constant"
    sine_frequency_hz: float = Field(default=10.0, gt=0, le=1000)
    noise_level: float | None = Field(default=None, ge=0, le=10)
    low_pass_cutoff_hz: float = Field(default=2000.0, gt=0, le=100000)
    random_seed: int | None = Field(default=None, ge=0, le=2**32 - 1)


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


@app.post("/api/simulations")
def run_simulation(request: SimulationRequest):
    try:
        result = run_workbench_simulation(
            WorkbenchRunRequest(**request.model_dump()),
            FOGConfig(),
        )
        return result
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:  # Surface a bounded, user-readable failure.
        raise HTTPException(status_code=500, detail=f"Simulation failed: {exc}") from exc
