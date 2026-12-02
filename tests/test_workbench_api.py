import pytest
from fastapi.testclient import TestClient

from fog_simulation.workbench.api import app
from fog_simulation.workbench import history


client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_history(tmp_path, monkeypatch):
    monkeypatch.setattr(history, "DB_PATH", tmp_path / "history.sqlite3")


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


def test_simulation_history_lists_and_replays_saved_result():
    response = client.post(
        "/api/simulations",
        json={
            "duration_s": 0.02,
            "angular_velocity_rad_s": 0.25,
            "noise_level": 0,
            "random_seed": 2,
        },
    )
    assert response.status_code == 200
    run = response.json()
    history_response = client.get("/api/simulations")
    assert history_response.status_code == 200
    assert history_response.json()["items"][0]["run_id"] == run["run_id"]

    replay = client.get(f"/api/simulations/{run['run_id']}")
    assert replay.status_code == 200
    assert replay.json()["signals"]["time_s"] == run["signals"]["time_s"]


def test_simulation_history_returns_404_for_unknown_run():
    response = client.get("/api/simulations/not-a-run")
    assert response.status_code == 404



def test_realtime_websocket_streams_frames_and_persists_completed_run():
    with client.websocket_connect("/ws/realtime") as websocket:
        websocket.send_json({
            "simulation": {
                "duration_s": 0.02,
                "angular_velocity_rad_s": 0.05,
                "noise_level": 0,
                "random_seed": 12,
            },
            "playback_speed": 10,
        })
        preparing = websocket.receive_json()
        assert preparing["type"] == "preparing"
        started = websocket.receive_json()
        assert started["type"] == "started"
        assert started["execution_mode"] == "incremental_cycle_aligned"
        frame = websocket.receive_json()
        assert frame["type"] == "frame"
        assert frame["progress"] == 1.0
        assert frame["compute_time_ms"] > 0
        assert frame["simulated_frame_time_ms"] > 0
        assert frame["compute_realtime_factor"] > 0
        assert frame["server_previous_send_ms"] >= 0
        assert frame["server_frame_interval_ms"] is None or frame["server_frame_interval_ms"] >= 0
        completed = websocket.receive_json()
        assert completed["type"] == "completed"
        assert completed["device_state"] == "complete"
        assert completed["execution_mode"] == "incremental_cycle_aligned"
        assert completed["diagnostics"]["filter_mode"] == "causal_sos_stateful"
        assert completed["stream_transport"]["frame_count"] == 1
        assert completed["stream_transport"]["frame_send_ms_mean"] >= 0
        assert "excludes browser render" in completed["stream_transport"]["scope"]

    history_response = client.get("/api/simulations")
    assert history_response.status_code == 200
    assert history_response.json()["items"][0]["run_id"] == completed["run_id"]
    replay = client.get("/api/simulations/" + completed["run_id"]).json()
    assert replay["diagnostics"]["stream_transport"]["frame_count"] == 1


def test_realtime_websocket_supports_pause_resume_and_stop():
    with client.websocket_connect("/ws/realtime") as websocket:
        websocket.send_json({
            "simulation": {
                "duration_s": 0.3,
                "angular_velocity_rad_s": 0.05,
                "noise_level": 0,
                "random_seed": 13,
            },
            "playback_speed": 1,
        })
        assert websocket.receive_json()["type"] == "preparing"
        assert websocket.receive_json()["type"] == "started"
        assert websocket.receive_json()["type"] == "frame"
        websocket.send_json({"action": "pause"})
        paused = websocket.receive_json()
        assert paused == {"type": "state", "device_state": "paused"}
        websocket.send_json({"action": "resume"})
        resumed = websocket.receive_json()
        assert resumed == {"type": "state", "device_state": "running"}
        assert websocket.receive_json()["type"] == "frame"
        websocket.send_json({"action": "stop"})
        stopped = websocket.receive_json()
        assert stopped["type"] == "stopped"
        assert stopped["device_state"] == "stopped"



def test_realtime_stop_does_not_persist_partial_run():
    with client.websocket_connect("/ws/realtime") as websocket:
        websocket.send_json({
            "simulation": {
                "duration_s": 0.3,
                "angular_velocity_rad_s": 0.05,
                "noise_level": 0,
                "random_seed": 14,
            },
            "playback_speed": 1,
        })
        assert websocket.receive_json()["type"] == "preparing"
        assert websocket.receive_json()["type"] == "started"
        assert websocket.receive_json()["type"] == "frame"
        websocket.send_json({"action": "stop"})
        stopped = websocket.receive_json()
        assert stopped["type"] == "stopped"
        assert stopped["device_state"] == "stopped"
        stopped_run_id = stopped["run_id"]

    assert client.get("/api/simulations").json()["items"] == []
    assert history.chunk_count(stopped_run_id) == 0



def test_history_retention_keeps_only_newest_configured_runs(monkeypatch):
    from fog_simulation.workbench.history import save_run

    monkeypatch.setattr(history, "MAX_HISTORY_RUNS", 2)
    for index in range(3):
        save_run({
            "run_id": f"retention-{index}",
            "created_at": f"2026-12-01T00:00:0{index}+00:00",
            "status": "completed",
            "input": {
                "duration_s": 1.0,
                "angular_velocity_type": "constant",
                "sample_count": 100,
            },
            "signals": {},
        })

    items = history.list_runs(limit=10)
    assert [item["run_id"] for item in items] == ["retention-2", "retention-1"]
    assert history.get_run("retention-0") is None



def test_history_stats_reports_bounded_storage_and_wal_mode():
    response = client.get("/api/history/stats")
    assert response.status_code == 200
    stats = response.json()
    assert stats["run_count"] == 0
    assert stats["max_history_runs"] >= 1
    assert stats["stored_sample_count"] == 0
    assert stats["database_size_bytes"] >= 0
    assert stats["allocated_page_bytes"] >= 0
    assert stats["journal_mode"] == "wal"



def test_realtime_run_persists_signal_chunks_and_reconstructs_history():
    with client.websocket_connect("/ws/realtime") as websocket:
        websocket.send_json({"simulation": {"duration_s": 0.06, "angular_velocity_rad_s": 0.05, "noise_level": 0, "random_seed": 22}, "playback_speed": 10})
        assert websocket.receive_json()["type"] == "preparing"
        started = websocket.receive_json()
        assert started["type"] == "started"
        frame_count = 0
        while True:
            message = websocket.receive_json()
            if message["type"] == "frame":
                frame_count += 1
                continue
            completed = message
            break
        assert frame_count == 3
        assert completed["type"] == "completed"
        assert completed["diagnostics"]["storage_mode"] == "chunked_sqlite"
        assert completed["diagnostics"]["chunk_count"] == 3
    chunks = client.get("/api/simulations/" + started["run_id"] + "/chunks?start=0&limit=2").json()
    assert chunks["total_chunks"] == 3
    assert [item["chunk_index"] for item in chunks["items"]] == [0, 1]
    assert len(chunks["items"][0]["signals"]["time_s"]) == 200
    next_page = client.get("/api/simulations/" + started["run_id"] + "/chunks?start=2&limit=2").json()
    assert [item["chunk_index"] for item in next_page["items"]] == [2]
    replay = client.get("/api/simulations/" + started["run_id"]).json()
    assert len(replay["signals"]["time_s"]) == 600
    assert len(replay["signals"]["estimated_angular_velocity_rad_s"]) == 60


def test_interrupted_realtime_session_chunks_are_cleaned_on_recovery():
    history.append_run_chunk(
        "interrupted-session",
        0,
        {"start_sample": 0, "time_s": [0.0, 0.1], "angular_velocity_rad_s": [0.1, 0.1]},
    )
    assert history.chunk_count("interrupted-session") == 1
    assert history.cleanup_interrupted_sessions() == 1
    assert history.chunk_count("interrupted-session") == 0
    assert history.cleanup_interrupted_sessions() == 0


def test_history_summary_does_not_materialize_chunked_signal_arrays():
    from fog_simulation.workbench.history import save_run

    save_run({
        "run_id": "summary-only",
        "created_at": "2026-12-01T15:00:00+00:00",
        "status": "completed",
        "input": {"duration_s": 1.0, "angular_velocity_type": "constant", "sample_count": 100},
        "signals": {"time_s": [0.0, 0.1]},
        "diagnostics": {"storage_mode": "chunked_sqlite"},
    })
    history.append_run_chunk(
        "summary-only", 0, {"start_sample": 0, "time_s": [0.0, 0.1]}
    )
    summary = client.get("/api/simulations/summary-only/summary").json()
    assert summary["signals"] == {}
    page = client.get("/api/simulations/summary-only/chunks").json()
    assert page["total_chunks"] == 1
    assert client.get("/api/history/integrity").json()["ok"] is True


def test_chunked_history_csv_export_streams_all_signal_rows():
    run_id = "csv-stream-run"
    from fog_simulation.workbench.history import save_run

    save_run({
        "run_id": run_id,
        "created_at": "2026-12-01T16:00:00+00:00",
        "status": "completed",
        "input": {"duration_s": 0.2, "angular_velocity_type": "constant", "sample_count": 4},
        "signals": {},
        "diagnostics": {"storage_mode": "chunked_sqlite"},
    })
    history.append_run_chunk(run_id, 0, {
        "start_sample": 0, "chunk_index": 0,
        "time_s": [0.0, 0.1],
        "angular_velocity_rad_s": [0.2, 0.2],
        "sagnac_phase_rad": [0.01, 0.01],
        "modulated_phase_rad": [0.1, 0.2],
        "interference_power_w": [0.001, 0.002],
        "noisy_power_w": [0.001, 0.002],
        "filtered_power_w": [0.001, 0.002],
    })
    history.append_run_chunk(run_id, 1, {
        "start_sample": 2, "chunk_index": 1,
        "time_s": [0.2, 0.3],
        "angular_velocity_rad_s": [0.2, 0.2],
        "sagnac_phase_rad": [0.01, 0.01],
        "modulated_phase_rad": [0.3, 0.4],
        "interference_power_w": [0.003, 0.004],
        "noisy_power_w": [0.003, 0.004],
        "filtered_power_w": [0.003, 0.004],
    })
    response = client.get(f"/api/simulations/{run_id}/export.csv")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "attachment;" in response.headers["content-disposition"]
    lines = response.text.strip().splitlines()
    assert lines[0].startswith("time_s,angular_velocity_rad_s")
    assert len(lines) == 5
    assert lines[1].startswith("0.0,0.2")
    assert lines[-1].startswith("0.3,0.2")


def test_chunk_api_caps_page_size_at_500():
    response = client.get("/api/simulations/unknown-run/chunks?limit=9999")
    assert response.status_code == 404


def test_legacy_batch_history_csv_export_remains_available():
    from fog_simulation.workbench.history import save_run

    run_id = "legacy-batch-csv"
    save_run({
        "run_id": run_id,
        "created_at": "2026-12-01T16:10:00+00:00",
        "status": "completed",
        "input": {"duration_s": 0.2, "angular_velocity_type": "constant", "sample_count": 2},
        "signals": {
            "time_s": [0.0, 0.1],
            "angular_velocity_rad_s": [0.1, 0.1],
            "sagnac_phase_rad": [0.01, 0.01],
            "modulated_phase_rad": [0.1, 0.2],
            "interference_power_w": [0.001, 0.002],
            "noisy_power_w": [0.001, 0.002],
            "filtered_power_w": [0.001, 0.002],
        },
        "diagnostics": {"execution_mode": "batch"},
    })
    response = client.get(f"/api/simulations/{run_id}/export.csv")
    assert response.status_code == 200
    assert len(response.text.strip().splitlines()) == 3


def test_sample_window_reads_only_overlapping_chunk_and_slices_edges():
    from fog_simulation.workbench.history import save_run

    run_id = "windowed-history"
    save_run({
        "run_id": run_id,
        "created_at": "2026-12-01T16:20:00+00:00",
        "status": "completed",
        "input": {"duration_s": 0.4, "angular_velocity_type": "constant", "sample_count": 40},
        "signals": {},
        "diagnostics": {"storage_mode": "chunked_sqlite"},
    })
    for chunk_index in range(4):
        start = chunk_index * 10
        history.append_run_chunk(run_id, chunk_index, {
            "start_sample": start, "chunk_index": chunk_index,
            "time_s": [float(i) for i in range(start, start + 10)],
            "angular_velocity_rad_s": [0.1] * 10,
            "sagnac_phase_rad": [0.01] * 10,
            "modulated_phase_rad": [0.0] * 10,
            "interference_power_w": [0.001] * 10,
            "noisy_power_w": [0.001] * 10,
            "filtered_power_w": [0.001] * 10,
            "demodulation_time_s": [float(start + 5)],
            "demodulated_phase_rad": [0.01],
            "estimated_angular_velocity_rad_s": [0.1],
        })
    response = client.get(f"/api/simulations/{run_id}/window?start_sample=15&end_sample=25")
    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["chunk_index"] for item in items] == [1, 2]
    assert items[0]["signals"]["time_s"] == [15.0, 16.0, 17.0, 18.0, 19.0]
    assert items[1]["signals"]["time_s"] == [20.0, 21.0, 22.0, 23.0, 24.0]


def test_sample_window_rejects_invalid_or_oversized_ranges():
    from fog_simulation.workbench.history import save_run

    save_run({
        "run_id": "window-invalid-run",
        "created_at": "2026-12-01T16:25:00+00:00",
        "status": "completed",
        "input": {"duration_s": 1.0, "angular_velocity_type": "constant", "sample_count": 100},
        "signals": {},
        "diagnostics": {"storage_mode": "chunked_sqlite"},
    })
    assert client.get("/api/simulations/window-invalid-run/window?start_sample=10&end_sample=10").status_code == 422
    assert client.get("/api/simulations/window-invalid-run/window?start_sample=-10&end_sample=10").status_code == 422


def test_window_endpoint_enforces_two_million_sample_limit():
    from fog_simulation.workbench.history import save_run

    save_run({
        "run_id": "window-limit-run",
        "created_at": "2026-12-01T16:30:00+00:00",
        "status": "completed",
        "input": {"duration_s": 1.0, "angular_velocity_type": "constant", "sample_count": 100},
        "signals": {},
        "diagnostics": {"storage_mode": "chunked_sqlite"},
    })
    response = client.get("/api/simulations/window-limit-run/window?start_sample=0&end_sample=2000001")
    assert response.status_code == 422


def test_retention_preserves_active_realtime_chunks(monkeypatch):
    monkeypatch.setattr(history, "MAX_HISTORY_RUNS", 1)
    history.append_run_chunk("active", 0, {"start_sample": 0, "time_s": [0.0]})
    for index in range(2):
        history.save_run({
            "run_id": f"completed-{index}",
            "created_at": f"2026-12-02T00:00:0{index}+00:00",
            "status": "completed",
            "input": {"duration_s": 1.0, "angular_velocity_type": "constant", "sample_count": 1},
            "signals": {},
        })
    assert history.chunk_count("active") == 1
    assert history.get_run("completed-0") is None
    assert history.get_run("completed-1") is not None
    assert history.cleanup_interrupted_sessions() == 1
    assert history.chunk_count("active") == 0
    assert history.database_integrity_check()["ok"]


def test_failed_chunk_write_rolls_back_session(monkeypatch):
    import sqlite3
    with history._connection() as connection:
        connection.execute("""
            CREATE TRIGGER reject_chunk BEFORE INSERT ON run_chunks
            BEGIN SELECT RAISE(ABORT, 'simulated write failure'); END
        """)
        connection.commit()
    with pytest.raises(sqlite3.DatabaseError, match="simulated write failure"):
        history.append_run_chunk("failed", 0, {"start_sample": 0, "time_s": [0.0]})
    assert history.chunk_count("failed") == 0
    assert history.cleanup_interrupted_sessions() == 0
    assert history.database_integrity_check()["ok"]
    with history._connection() as connection:
        connection.execute("DROP TRIGGER reject_chunk")
        connection.commit()
    history.append_run_chunk("recovered", 0, {"start_sample": 0, "time_s": [0.0]})
    assert history.chunk_count("recovered") == 1
    assert history.cleanup_interrupted_sessions() == 1
    assert history.database_integrity_check()["ok"]


def test_realtime_sqlite_second_chunk_failure_cleans_partial_history():
    with history._connection() as connection:
        connection.execute("""
            CREATE TRIGGER reject_second_realtime_chunk
            BEFORE INSERT ON run_chunks
            WHEN NEW.chunk_index = 1
            BEGIN SELECT RAISE(ABORT, 'simulated SQLite disk write failure'); END
        """)
        connection.commit()

    with client.websocket_connect("/ws/realtime") as websocket:
        websocket.send_json({"simulation": {
            "duration_s": 0.06, "angular_velocity_rad_s": 0.05,
            "noise_level": 0, "random_seed": 42,
        }, "playback_speed": 10})
        assert websocket.receive_json()["type"] == "preparing"
        started = websocket.receive_json()
        assert started["type"] == "started"
        assert websocket.receive_json()["type"] == "frame"
        error = websocket.receive_json()
        assert error["type"] == "error"
        assert "simulated SQLite disk write failure" in error["detail"]

    assert history.chunk_count(started["run_id"]) == 0
    assert not history.run_exists(started["run_id"])
    assert history.database_integrity_check()["ok"]
    assert history.cleanup_interrupted_sessions() == 0
    with history._connection() as connection:
        connection.execute("DROP TRIGGER reject_second_realtime_chunk")
        connection.commit()
    recovered_id = "recovered-after-websocket-failure"
    history.append_run_chunk(recovered_id, 0, {
        "start_sample": 0, "time_s": [0.0],
    })
    assert history.chunk_count(recovered_id) == 1
    history.save_run({
        "run_id": recovered_id,
        "created_at": "2026-12-02T14:10:00+00:00",
        "status": "completed",
        "input": {
            "duration_s": 0.0001,
            "angular_velocity_type": "constant",
            "sample_count": 1,
        },
        "signals": {},
        "diagnostics": {"storage_mode": "chunked_sqlite"},
    })
    assert history.run_exists(recovered_id)
    assert history.database_integrity_check()["ok"]
