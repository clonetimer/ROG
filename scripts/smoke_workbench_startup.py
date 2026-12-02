"""Verify the installed ROG workbench CLI starts a real local HTTP server."""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def main() -> None:
    port = free_port()
    base_url = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory(prefix="rog-workbench-smoke-") as home:
        env = os.environ.copy()
        env["ROG_WORKBENCH_PORT"] = str(port)
        env["ROG_WORKBENCH_HOME"] = str(Path(home) / "history")
        log_path = Path(home) / "server.log"
        with log_path.open("w", encoding="utf-8") as log:
            process = subprocess.Popen(
                [sys.executable, "-m", "fog_simulation.workbench.cli"],
                stdout=log,
                stderr=subprocess.STDOUT,
                env=env,
            )
            try:
                deadline = time.monotonic() + 20
                health = None
                last_error: Exception | None = None
                while time.monotonic() < deadline:
                    if process.poll() is not None:
                        break
                    try:
                        with urlopen(f"{base_url}/api/health", timeout=1) as response:
                            if response.status == 200:
                                health = json.loads(response.read().decode("utf-8"))
                                break
                    except (URLError, TimeoutError, OSError) as exc:
                        last_error = exc
                    time.sleep(0.2)

                if health is None:
                    log.flush()
                    details = log_path.read_text(encoding="utf-8", errors="replace")
                    raise RuntimeError(
                        f"ROG CLI server did not become healthy; "
                        f"process_exit={process.poll()}, last_error={last_error}\n{details}"
                    )

                if health.get("status") != "ok":
                    raise AssertionError(f"Unexpected health response: {health}")

                with urlopen(base_url, timeout=3) as response:
                    page = response.read().decode("utf-8", errors="replace")
                    if response.status != 200 or "ROG" not in page:
                        raise AssertionError("Workbench homepage did not return expected HTML")

                print(json.dumps({
                    "status": "passed",
                    "url": base_url,
                    "health": health,
                    "homepage_status": 200,
                }, ensure_ascii=False))
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=8)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=5)


if __name__ == "__main__":
    main()
