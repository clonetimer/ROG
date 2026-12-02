"""Local FastAPI entry point for the ROG workbench."""
from __future__ import annotations

import asyncio
import csv
import io
import logging
from time import perf_counter
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field, ValidationError

from fog_simulation.config.config import FOGConfig
from fog_simulation.workbench import WorkbenchRunRequest, run_workbench_simulation
from fog_simulation.workbench.history import append_run_chunk, chunk_count, cleanup_interrupted_sessions, database_integrity_check, delete_run_chunks, get_run, get_run_chunks, get_run_summary, get_run_window, history_stats, list_runs, run_exists, save_run
from fog_simulation.workbench.streaming import iter_workbench_frames

WEB_DIR = Path(__file__).resolve().parent / "web"
app = FastAPI(title="ROG FOG Simulation Workbench", version="0.2.0")

@app.on_event("startup")
def recover_interrupted_realtime_sessions():
    cleanup_interrupted_sessions()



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
    duration_s: float | None = Field(default=None, gt=0, le=600)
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


@app.get("/api/history/integrity")
def history_integrity():
    return database_integrity_check()


@app.get("/api/simulations/{run_id}/summary")
def simulation_summary(run_id: str):
    result = get_run_summary(run_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Simulation run not found")
    return result


@app.get("/api/history/stats")
def history_statistics():
    return history_stats()


@app.get("/api/simulations")
def simulations(limit: int = 50):
    return {"items": list_runs(limit)}


@app.get("/api/simulations/{run_id}/export.csv")
def export_simulation_csv(run_id: str):
    summary = get_run_summary(run_id)
    if summary is None:
        raise HTTPException(status_code=404, detail="Simulation run not found")
    legacy_result = get_run(run_id) if summary.get("diagnostics", {}).get("storage_mode") != "chunked_sqlite" else None

    def rows():
        keys = (
            "time_s", "angular_velocity_rad_s", "sagnac_phase_rad",
            "modulated_phase_rad", "interference_power_w", "noisy_power_w",
            "filtered_power_w",
        )
        header = io.StringIO(newline="")
        writer = csv.writer(header)
        writer.writerow(keys)
        yield header.getvalue()
        if legacy_result is not None:
            signals = legacy_result.get("signals", {})
            count = len(signals.get("time_s", []))
            buffer = io.StringIO(newline="")
            writer = csv.writer(buffer)
            for index in range(count):
                writer.writerow([signals.get(key, [None] * count)[index] for key in keys])
            if buffer.tell():
                yield buffer.getvalue()
            return
        next_chunk = 0
        while True:
            page = get_run_chunks(run_id, start_chunk=next_chunk, limit=100)
            if not page:
                break
            for item in page:
                signals = item["signals"]
                count = len(signals.get("time_s", []))
                buffer = io.StringIO(newline="")
                writer = csv.writer(buffer)
                for index in range(count):
                    writer.writerow([signals.get(key, [None] * count)[index] for key in keys])
                yield buffer.getvalue()
            next_chunk = page[-1]["chunk_index"] + 1

    return StreamingResponse(
        rows(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="rog-{run_id}.csv"'},
    )


@app.get("/api/simulations/{run_id}/window")
def simulation_window(run_id: str, start_sample: int = 0, end_sample: int = 10000):
    if not run_exists(run_id):
        raise HTTPException(status_code=404, detail="Simulation run not found")
    if start_sample < 0:
        raise HTTPException(status_code=422, detail="start_sample must be non-negative")
    if end_sample <= start_sample:
        raise HTTPException(status_code=422, detail="end_sample must be greater than start_sample")
    if end_sample - start_sample > 2_000_000:
        raise HTTPException(status_code=422, detail="A window may contain at most 2,000,000 samples")
    return {
        "run_id": run_id,
        "start_sample": start_sample,
        "end_sample": end_sample,
        "items": get_run_window(run_id, start_sample, end_sample),
    }


@app.get("/api/simulations/{run_id}/chunks")
def simulation_chunks(run_id: str, start: int = 0, limit: int = 100):
    if not run_exists(run_id):
        raise HTTPException(status_code=404, detail="Simulation run not found")
    return {"run_id": run_id, "total_chunks": chunk_count(run_id), "items": get_run_chunks(run_id, start_chunk=start, limit=limit)}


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


def _next_stream_item(iterator):
    try:
        return next(iterator)
    except StopIteration:
        return None


@app.websocket("/ws/realtime")
async def realtime_simulation(websocket: WebSocket):
    """Incrementally compute cycle-aligned FOG frames and stream them to UI."""
    await websocket.accept()
    command_task = None
    run_id = None
    persisted = False
    try:
        payload = await websocket.receive_json()
        request = RealtimeStartRequest.model_validate(payload)
        await websocket.send_json({
            "type": "preparing",
            "device_state": "running",
            "note": "正在初始化 FOG 模型；随后按完整调制周期增量计算。",
        })

        config = FOGConfig()
        config.sagnac_params.update(request.simulation.sagnac_params.model_dump())
        config.interferometer_params.update(request.simulation.interferometer_params.model_dump())
        config.modulator_params.update(request.simulation.modulator_params.model_dump())
        config.demodulator_params.update(request.simulation.demodulator_params.model_dump())
        if config.modulator_params["modulation_frequency"] != config.demodulator_params["modulation_frequency"]:
            raise ValueError("调制器与解调器的调制频率必须一致")
        workbench_request = WorkbenchRunRequest(
            duration_s=request.simulation.duration_s,
            angular_velocity_rad_s=request.simulation.angular_velocity_rad_s,
            angular_velocity_type=request.simulation.angular_velocity_type,
            sine_frequency_hz=request.simulation.sine_frequency_hz,
            noise_level=request.simulation.noise_level,
            low_pass_cutoff_hz=request.simulation.low_pass_cutoff_hz,
            random_seed=request.simulation.random_seed,
            max_sample_count=6_000_000,
        )
        iterator = iter_workbench_frames(workbench_request, config, frame_cycles=20, collect_signals=False)
        command_task = asyncio.create_task(websocket.receive_json())
        result = None
        stopped = False
        last_sim_time = 0.0
        last_frame_started_at = None
        last_frame_duration_s = 0.0
        last_send_ms = 0.0
        send_durations_ms = []
        pacing_lags_ms = []
        started = False

        while True:
            item = await asyncio.to_thread(_next_stream_item, iterator)
            if item is None:
                break
            if item["type"] == "result":
                result = item["result"]
                continue

            frame = item
            run_id = frame["run_id"]
            append_run_chunk(
                run_id,
                int(frame["chunk_index"]),
                {key: frame[key] for key in (
                    "start_sample", "chunk_index", "time_s", "angular_velocity_rad_s", "sagnac_phase_rad",
                    "modulated_phase_rad", "interference_power_w", "noisy_power_w",
                    "filtered_power_w", "demodulation_time_s", "demodulated_phase_rad",
                    "estimated_angular_velocity_rad_s",
                )},
            )
            if not started:
                started = True
                await websocket.send_json({
                    "type": "started",
                    "run_id": run_id,
                    "playback_speed": request.playback_speed,
                    "device_state": "running",
                    "execution_mode": "incremental_cycle_aligned",
                    "note": "每个数据帧由刚完成的数值计算产生；不是预计算结果回放。",
                })
            frame_duration = max(0.0, float(frame["sim_time_s"]) - last_sim_time)
            frame_started_at = perf_counter()
            frame["server_previous_send_ms"] = last_send_ms
            if last_frame_started_at is not None:
                actual_interval_ms = (frame_started_at - last_frame_started_at) * 1000.0
                target_interval_ms = last_frame_duration_s / request.playback_speed * 1000.0
                pacing_lag_ms = actual_interval_ms - target_interval_ms
                frame["server_frame_interval_ms"] = actual_interval_ms
                frame["server_target_interval_ms"] = target_interval_ms
                frame["server_pacing_lag_ms"] = pacing_lag_ms
                pacing_lags_ms.append(pacing_lag_ms)
            else:
                frame["server_frame_interval_ms"] = None
                frame["server_target_interval_ms"] = None
                frame["server_pacing_lag_ms"] = None
            await websocket.send_json(frame)
            send_ms = (perf_counter() - frame_started_at) * 1000.0
            send_durations_ms.append(send_ms)
            last_send_ms = send_ms
            last_frame_started_at = frame_started_at
            last_frame_duration_s = frame_duration
            last_sim_time = float(frame["sim_time_s"])

            done, _ = await asyncio.wait(
                {command_task},
                timeout=max(
                    0.0,
                    frame_duration / request.playback_speed
                    - float(frame.get("compute_time_ms", 0.0)) / 1000.0
                    - send_ms / 1000.0,
                ),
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
            if run_id is not None:
                delete_run_chunks(run_id)
            await websocket.send_json({
                "type": "stopped",
                "run_id": run_id,
                "progress": frame.get("progress", 0.0),
                "device_state": "stopped",
            })
            await websocket.close(code=1000)
            return
        if result is None:
            raise RuntimeError("incremental simulation ended without a result")
        result["diagnostics"]["storage_mode"] = "chunked_sqlite"
        result["diagnostics"]["chunk_count"] = chunk_count(result["run_id"])
        stream_transport = {
            "frame_send_ms_mean": sum(send_durations_ms) / len(send_durations_ms) if send_durations_ms else 0.0,
            "frame_send_ms_max": max(send_durations_ms, default=0.0),
            "pacing_lag_ms_mean": sum(pacing_lags_ms) / len(pacing_lags_ms) if pacing_lags_ms else 0.0,
            "pacing_lag_ms_max_abs": max((abs(value) for value in pacing_lags_ms), default=0.0),
            "frame_count": len(send_durations_ms),
            "scope": "server-side websocket send and frame pacing; excludes browser render",
        }
        result["diagnostics"]["stream_transport"] = stream_transport
        save_run(result)
        persisted = True
        await websocket.send_json({
            "type": "completed",
            "run_id": result["run_id"],
            "output": result["output"],
            "metrics": result["metrics"],
            "diagnostics": result["diagnostics"],
            "stream_transport": stream_transport,
            "device_state": "complete",
            "execution_mode": "incremental_cycle_aligned",
        })
        await websocket.close(code=1000)
    except WebSocketDisconnect:
        if command_task is not None:
            command_task.cancel()
        return
    except (ValidationError, ValueError, KeyError, TypeError) as exc:
        if command_task is not None:
            command_task.cancel()
        await websocket.send_json({"type": "error", "detail": str(exc), "device_state": "error"})
        await websocket.close(code=1008)
    except Exception as exc:
        if command_task is not None:
            command_task.cancel()
        await websocket.send_json({
            "type": "error",
            "detail": f"Realtime simulation failed: {exc}",
            "device_state": "error",
        })
        await websocket.close(code=1011)

    finally:
        if command_task is not None:
            command_task.cancel()
        if run_id is not None and not persisted:
            try:
                delete_run_chunks(run_id)
            except Exception:
                logging.getLogger(__name__).exception(
                    "Could not clean interrupted realtime session %s; startup recovery will retry",
                    run_id,
                )
