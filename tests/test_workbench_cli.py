import pytest

from fog_simulation.workbench import cli


def test_cli_defaults_to_loopback_port_8000(monkeypatch):
    calls = {}
    monkeypatch.delenv("ROG_WORKBENCH_PORT", raising=False)
    monkeypatch.setattr(cli.uvicorn, "run", lambda *args, **kwargs: calls.update(kwargs))

    cli.main()

    assert calls["host"] == "127.0.0.1"
    assert calls["port"] == 8000
    assert calls["reload"] is False


def test_cli_accepts_configured_port_without_changing_bind_address(monkeypatch):
    calls = {}
    monkeypatch.setenv("ROG_WORKBENCH_PORT", "8765")
    monkeypatch.setattr(cli.uvicorn, "run", lambda *args, **kwargs: calls.update(kwargs))

    cli.main()

    assert calls["host"] == "127.0.0.1"
    assert calls["port"] == 8765


@pytest.mark.parametrize("value", ["0", "65536", "not-a-port"])
def test_cli_rejects_invalid_port(monkeypatch, value):
    monkeypatch.setenv("ROG_WORKBENCH_PORT", value)
    with pytest.raises((SystemExit, ValueError)):
        cli.main()
