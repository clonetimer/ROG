"""Command-line launcher for the local ROG workbench."""
import os

import uvicorn


def main() -> None:
    port = int(os.environ.get("ROG_WORKBENCH_PORT", "8000"))
    if not 1 <= port <= 65535:
        raise SystemExit("ROG_WORKBENCH_PORT must be between 1 and 65535")
    uvicorn.run(
        "fog_simulation.workbench.api:app",
        host="127.0.0.1",
        port=port,
        reload=False,
    )


if __name__ == "__main__":
    main()
