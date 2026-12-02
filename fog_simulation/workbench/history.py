"""Compressed local persistence for completed ROG workbench runs."""
from __future__ import annotations

import gzip
import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any

DEFAULT_HOME = Path(os.environ.get("ROG_WORKBENCH_HOME", Path.home() / ".rog_workbench"))
DB_PATH = DEFAULT_HOME / "history.sqlite3"
try:
    MAX_HISTORY_RUNS = max(1, int(os.environ.get("ROG_WORKBENCH_MAX_HISTORY_RUNS", "50")))
except ValueError:
    MAX_HISTORY_RUNS = 50


@contextmanager
def _connection():
    connection = _connect()
    try:
        yield connection
    finally:
        connection.close()


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=5.0)
    connection.execute("PRAGMA busy_timeout = 5000")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA synchronous = NORMAL")
    connection.execute(
        """CREATE TABLE IF NOT EXISTS runs (
            run_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            status TEXT NOT NULL,
            duration_s REAL NOT NULL,
            angular_velocity_type TEXT NOT NULL,
            sample_count INTEGER NOT NULL,
            result_gzip BLOB NOT NULL
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS run_chunks (
            run_id TEXT NOT NULL,
            chunk_index INTEGER NOT NULL,
            start_sample INTEGER NOT NULL,
            sample_count INTEGER NOT NULL,
            chunk_gzip BLOB NOT NULL,
            PRIMARY KEY (run_id, chunk_index)
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS run_sessions (
            run_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            status TEXT NOT NULL
        )"""
    )

    connection.commit()
    return connection


def save_run(result: dict[str, Any]) -> None:
    packed = gzip.compress(
        json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    )
    with _connection() as connection:
        connection.execute(
            "INSERT OR REPLACE INTO run_sessions (run_id, created_at, status) VALUES (?, ?, 'completed')",
            (result["run_id"], result["created_at"]),
        )
        connection.execute(
            """INSERT OR REPLACE INTO runs
            (run_id, created_at, status, duration_s, angular_velocity_type,
             sample_count, result_gzip)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                result["run_id"],
                result["created_at"],
                result["status"],
                result["input"]["duration_s"],
                result["input"]["angular_velocity_type"],
                result["input"]["sample_count"],
                packed,
            ),
        )
        connection.execute(
            """DELETE FROM runs
               WHERE run_id NOT IN (
                   SELECT run_id FROM runs
                   ORDER BY created_at DESC, rowid DESC
                   LIMIT ?
               )""",
            (MAX_HISTORY_RUNS,),
        )
        connection.execute("""DELETE FROM run_chunks
            WHERE run_id NOT IN (SELECT run_id FROM runs)
              AND run_id NOT IN (SELECT run_id FROM run_sessions WHERE status = 'running')""")
        connection.execute("""DELETE FROM run_sessions
            WHERE status = 'completed' AND run_id NOT IN (SELECT run_id FROM runs)""")
        connection.commit()


def list_runs(limit: int = 50) -> list[dict[str, Any]]:
    limit = max(1, min(int(limit), 100))
    with _connection() as connection:
        rows = connection.execute(
            """SELECT run_id, created_at, status, duration_s,
                      angular_velocity_type, sample_count
               FROM runs ORDER BY created_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    keys = (
        "run_id", "created_at", "status", "duration_s",
        "angular_velocity_type", "sample_count",
    )
    return [dict(zip(keys, row)) for row in rows]


def get_run(run_id: str) -> dict[str, Any] | None:
    with _connection() as connection:
        row = connection.execute(
            "SELECT result_gzip FROM runs WHERE run_id = ?", (run_id,)
        ).fetchone()
    if row is None:
        return None
    result = json.loads(gzip.decompress(row[0]).decode("utf-8"))
    if result.get("diagnostics", {}).get("storage_mode") == "chunked_sqlite":
        signals = {key: [] for key in SIGNAL_KEYS}
        next_chunk = 0
        while True:
            chunks = get_run_chunks(run_id, start_chunk=next_chunk, limit=500)
            if not chunks:
                break
            for chunk in chunks:
                for key in SIGNAL_KEYS:
                    signals[key].extend(chunk["signals"].get(key, []))
            next_chunk = chunks[-1]["chunk_index"] + 1
        result["signals"] = signals
    return result


SIGNAL_KEYS = (
    "time_s", "angular_velocity_rad_s", "sagnac_phase_rad",
    "modulated_phase_rad", "interference_power_w", "noisy_power_w",
    "filtered_power_w", "demodulation_time_s", "demodulated_phase_rad",
    "estimated_angular_velocity_rad_s",
)


def append_run_chunk(run_id: str, chunk_index: int, chunk: dict[str, Any]) -> None:
    packed = gzip.compress(json.dumps(chunk, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    with _connection() as connection:
        connection.execute(
            "INSERT OR IGNORE INTO run_sessions (run_id, created_at, status) VALUES (?, datetime('now'), 'running')",
            (run_id,),
        )
        connection.execute(
            """INSERT OR REPLACE INTO run_chunks
               (run_id, chunk_index, start_sample, sample_count, chunk_gzip)
               VALUES (?, ?, ?, ?, ?)""",
            (run_id, chunk_index, int(chunk.get("start_sample", 0)), len(chunk.get("time_s", [])), packed),
        )
        connection.commit()


def get_run_chunks(run_id: str, start_chunk: int = 0, limit: int = 100) -> list[dict[str, Any]]:
    limit = max(1, min(int(limit), 500))
    with _connection() as connection:
        rows = connection.execute(
            """SELECT chunk_index, start_sample, sample_count, chunk_gzip
               FROM run_chunks WHERE run_id = ? AND chunk_index >= ?
               ORDER BY chunk_index LIMIT ?""",
            (run_id, max(0, int(start_chunk)), limit),
        ).fetchall()
    return [{
        "chunk_index": row[0], "start_sample": row[1], "sample_count": row[2],
        "signals": json.loads(gzip.decompress(row[3]).decode("utf-8")),
    } for row in rows]


def chunk_count(run_id: str) -> int:
    with _connection() as connection:
        return int(connection.execute("SELECT COUNT(*) FROM run_chunks WHERE run_id = ?", (run_id,)).fetchone()[0])


def history_stats() -> dict[str, Any]:
    """Return bounded-history diagnostics without loading result payloads."""
    with _connection() as connection:
        count = int(connection.execute("SELECT COUNT(*) FROM runs").fetchone()[0])
        total_samples = int(connection.execute("SELECT COALESCE(SUM(sample_count), 0) FROM runs").fetchone()[0])
        page_count = int(connection.execute("PRAGMA page_count").fetchone()[0])
        page_size = int(connection.execute("PRAGMA page_size").fetchone()[0])
        wal_path = Path(str(DB_PATH) + "-wal")
        shm_path = Path(str(DB_PATH) + "-shm")
    return {
        "run_count": count,
        "max_history_runs": MAX_HISTORY_RUNS,
        "stored_sample_count": total_samples,
        "database_size_bytes": DB_PATH.stat().st_size if DB_PATH.exists() else 0,
        "allocated_page_bytes": page_count * page_size,
        "wal_size_bytes": wal_path.stat().st_size if wal_path.exists() else 0,
        "shm_size_bytes": shm_path.stat().st_size if shm_path.exists() else 0,
        "journal_mode": "wal",
    }


def delete_run_chunks(run_id: str) -> None:
    with _connection() as connection:
        connection.execute("DELETE FROM run_chunks WHERE run_id = ?", (run_id,))
        connection.execute("DELETE FROM run_sessions WHERE run_id = ?", (run_id,))
        connection.commit()


def run_exists(run_id: str) -> bool:
    with _connection() as connection:
        row = connection.execute("SELECT 1 FROM runs WHERE run_id = ?", (run_id,)).fetchone()
    return row is not None


def cleanup_interrupted_sessions() -> int:
    """Remove chunks belonging to sessions that never reached completed history."""
    with _connection() as connection:
        rows = connection.execute(
            "SELECT run_id FROM run_sessions WHERE status = 'running'"
        ).fetchall()
        run_ids = [row[0] for row in rows]
        for run_id in run_ids:
            connection.execute("DELETE FROM run_chunks WHERE run_id = ?", (run_id,))
            connection.execute("DELETE FROM run_sessions WHERE run_id = ?", (run_id,))
        connection.commit()
    return len(run_ids)


def get_run_summary(run_id: str) -> dict[str, Any] | None:
    """Load run metadata without materializing its potentially large signal arrays."""
    with _connection() as connection:
        row = connection.execute(
            "SELECT result_gzip FROM runs WHERE run_id = ?", (run_id,)
        ).fetchone()
    if row is None:
        return None
    result = json.loads(gzip.decompress(row[0]).decode("utf-8"))
    result["signals"] = {}
    return result


def database_integrity_check() -> dict[str, Any]:
    with _connection() as connection:
        rows = connection.execute("PRAGMA integrity_check").fetchall()
        foreign_key_rows = connection.execute("PRAGMA foreign_key_check").fetchall()
        orphan_chunks = int(connection.execute(
            "SELECT COUNT(*) FROM run_chunks c LEFT JOIN runs r ON c.run_id = r.run_id WHERE r.run_id IS NULL"
        ).fetchone()[0])
        incomplete_sessions = int(connection.execute(
            "SELECT COUNT(*) FROM run_sessions WHERE status = 'running'"
        ).fetchone()[0])
    messages = [str(row[0]) for row in rows]
    return {
        "integrity": messages,
        "ok": messages == ["ok"] and not foreign_key_rows and orphan_chunks == 0,
        "foreign_key_violations": len(foreign_key_rows),
        "orphan_chunk_count": orphan_chunks,
        "incomplete_session_count": incomplete_sessions,
    }

def get_run_window(run_id: str, start_sample: int, end_sample: int) -> list[dict[str, Any]]:
    """Read only chunks overlapping a half-open sample interval."""
    start_sample = max(0, int(start_sample))
    end_sample = max(start_sample, int(end_sample))
    with _connection() as connection:
        rows = connection.execute(
            """SELECT chunk_index, start_sample, sample_count, chunk_gzip
               FROM run_chunks
               WHERE run_id = ? AND start_sample < ? AND start_sample + sample_count > ?
               ORDER BY chunk_index""",
            (run_id, end_sample, start_sample),
        ).fetchall()
    output = []
    for row in rows:
        signals = json.loads(gzip.decompress(row[3]).decode("utf-8"))
        offset_start = max(0, start_sample - row[1])
        offset_end = min(row[2], end_sample - row[1])
        sliced = {}
        for key, values in signals.items():
            if isinstance(values, list):
                if key == "demodulation_time_s" or key == "demodulated_phase_rad" or key == "estimated_angular_velocity_rad_s":
                    # Demodulated data are one value per modulation cycle.
                    cycle_start = offset_start // max(1, len(signals.get("time_s", [])) // max(1, len(values)))
                    cycle_end = (offset_end + max(1, len(signals.get("time_s", [])) // max(1, len(values))) - 1) // max(1, len(signals.get("time_s", [])) // max(1, len(values)))
                    sliced[key] = values[cycle_start:cycle_end]
                else:
                    sliced[key] = values[offset_start:offset_end]
            else:
                sliced[key] = values
        output.append({
            "chunk_index": row[0],
            "start_sample": row[1] + offset_start,
            "sample_count": max(0, offset_end - offset_start),
            "signals": sliced,
        })
    return output
