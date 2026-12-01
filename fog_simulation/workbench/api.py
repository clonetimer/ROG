"""Local FastAPI entry point for the ROG workbench."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, ValidationError

from fog_simulation.config.config import FOGConfig
from fog_simulation.workbench import WorkbenchRunRequest, run_workbench_simulation
from fog_simulation.workbench.history import get_run, list_runs, save_run

WEB_DIR = Path(__file__).resolve().parent / "web"
app = FastAPI(title="ROG FOG Simulation Workbench", version="0.2.0")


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
    modulation_amplitude: float = Field(default=1.0, gt=0, le=6.2832)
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


class RealtimeStartRequest(BaseModel):
    simulation: SimulationRequest
    playback_speed: float = Field(default=1.0, ge=0.25, le=10.0)


def _execute_simulation(request: SimulationRequest) -> dict:
    config = FOGConfig()
    config.sagnac_params.update(request.sagnac_params.model_dump())
    config.interferometer_params.update(request.interferometer_params.model_dump())
    config.modulator_params.update(request.modulator_params.model_dump())
    config.demodulator_params.update(request.demodulator_params.model_dump())
    if config.modulator_params["modulation_frequency"] != config.demodulator_params["modulation_frequency"]:
        raise ValueError("调制器与解调器的调制频率必须一致")
    return run_workbench_simulation(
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


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "engine": "ROG native FOG modules", "realtime_stream": True}


@app.get("/api/defaults")
def defaults():
    return FOGConfig().get_config_dict()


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
        result = _execute_simulation(request)
        save_run(result)
        return result
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {exc}") from exc


@app.websocket("/ws/realtime")
async def realtime_simulation(websocket: WebSocket):
    """Stream a native FOG run to the browser on simulated-time cadence.

    The numerical model is evaluated by the same native service as batch runs.
    Its signals are then streamed in time-ordered frames for live device
    animation and telemetry. This is software simulation playback, not HIL.
    """
    await websocket.accept()
    try:
        payload = await websocket.receive_json()
        request = RealtimeStartRequest.model_validate(payload)
        await websocket.send_json({"type": "preparing", "device_state": "running", "note": "正在计算 FOG 数值模型并准备数据帧…"})
        result = await asyncio.to_thread(_execute_simulation, request.simulation)
        signals = result["signals"]
        sample_rate = float(result["input"]["sampling_rate_hz"])
        frame_duration_s = 0.05
        frame_size = max(1, int(sample_rate * frame_duration_s))
        total = len(signals["time_s"])
        demod_rate_ratio = sample_rate / float(result["output"]["demodulation_sample_rate_hz"])
        await websocket.send_json({
            "type": "started",
            "run_id": result["run_id"],
            "duration_s": result["input"]["duration_s"],
            "sample_count": total,
            "playback_speed": request.playback_speed,
            "device_state": "running",
            "note": "软件仿真数据按仿真时间流式推送；不是硬件在环或实物实时采集。",
        })
        command_task = asyncio.create_task(websocket.receive_json())
        stopped = False
        for start in range(0, total, frame_size):
            stop = min(total, start + frame_size)
            latest_demod = max(0, min(
                len(signals["estimated_angular_velocity_rad_s"]) - 1,
                int((stop - 1) / demod_rate_ratio),
            ))
            await websocket.send_json({
                "type": "frame",
                "progress": stop / total,
                "sim_time_s": signals["time_s"][stop - 1],
                "time_s": signals["time_s"][start:stop],
                "angular_velocity_rad_s": signals["angular_velocity_rad_s"][start:stop],
                "sagnac_phase_rad": signals["sagnac_phase_rad"][start:stop],
                "interference_power_w": signals["interference_power_w"][start:stop],
                "noisy_power_w": signals["noisy_power_w"][start:stop],
                "filtered_power_w": signals["filtered_power_w"][start:stop],
                "estimated_angular_velocity_rad_s": signals["estimated_angular_velocity_rad_s"][:latest_demod + 1],
                "device_state": "running",
            })
            simulated_frame_s = (stop - start) / sample_rate
            done, _ = await asyncio.wait(
                {command_task},
                timeout=simulated_frame_s / request.playback_speed,
            )
            if done:
                command = command_task.result()
                command_task = asyncio.create_task(websocket.receive_json())
                action = command.get("action")
                if action == "stop":
                    stopped = True
                    break
                if action == "pause":
                    await websocket.send_json({"type": "state", "device_state": "paused"})
                    while True:
                        command = await command_task
                        command_task = asyncio.create_task(websocket.receive_json())
                        action = command.get("action")
                        if action == "stop":
                            stopped = True
                            break
                        if action == "resume":
                            await websocket.send_json({"type": "state", "device_state": "running"})
                            break
                    if stopped:
                        break
        command_task.cancel()
        if stopped:
            await websocket.send_json({
                "type": "stopped",
                "run_id": result["run_id"],
                "progress": stop / total,
                "device_state": "stopped",
            })
            await websocket.close(code=1000)
            return
        save_run(result)
        await websocket.send_json({
            "type": "completed",
            "run_id": result["run_id"],
            "output": result["output"],
            "metrics": result["metrics"],
            "diagnostics": result["diagnostics"],
            "device_state": "complete",
        })
        await websocket.close(code=1000)
    except WebSocketDisconnect:
        return
    except (ValidationError, ValueError, KeyError, TypeError) as exc:
        await websocket.send_json({"type": "error", "detail": str(exc), "device_state": "error"})
        await websocket.close(code=1008)
    except Exception as exc:
        await websocket.send_json({"type": "error", "detail": f"Realtime simulation failed: {exc}", "device_state": "error"})
        await websocket.close(code=1011)
