"""Command-line launcher for the local ROG workbench."""
import uvicorn


def main() -> None:
    uvicorn.run(
        "fog_simulation.workbench.api:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
    )


if __name__ == "__main__":
    main()
