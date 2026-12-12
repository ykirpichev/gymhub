"""The lifecycle smoke check must distinguish an empty Docker inventory from a failed observation."""

import importlib.util
import subprocess
from pathlib import Path

import pytest


@pytest.fixture()
def docker():
    path = Path(__file__).resolve().parents[1] / "examples/agent-clients/dockermodal.py"
    spec = importlib.util.spec_from_file_location("dockermodal", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_inventory_includes_stopped_containers_and_scopes_to_this_run(docker, monkeypatch):
    rows = [b"", b"a" * 64 + b"\n" + b"b" * 64 + b"\n"]

    def query(*args, timeout):
        assert args == ("ps", "--all", "--no-trunc", "--quiet", "--filter", f"label={docker.RUN_LABEL}")
        assert timeout == 10
        return subprocess.CompletedProcess(args, 0, rows.pop(0))

    monkeypatch.setattr(docker, "_docker", query)
    assert docker.inventory() == set()
    assert docker.inventory() == {"a" * 64, "b" * 64}


@pytest.mark.parametrize("code, output", [(1, b""), (1, b"a" * 64), (0, b"truncated"), (0, b"\n")])
def test_failed_or_malformed_inventory_fails_the_check(docker, monkeypatch, code, output):
    monkeypatch.setattr(docker, "_docker", lambda *args, **kw: subprocess.CompletedProcess(args, code, output))
    with pytest.raises(RuntimeError, match="inventory"):
        docker.inventory()


@pytest.mark.parametrize("cpu,memory", [(1.5, 2048), ((0.5, 1.5), (1024, 2048))])
def test_sandbox_uses_resource_ceilings(docker, monkeypatch, cpu, memory):
    def run(*args, timeout):
        assert "--cpus=1.5" in args and "--memory=2048m" in args
        return subprocess.CompletedProcess(args, 0, b"a" * 64)

    monkeypatch.setattr(docker, "_docker", run)
    assert docker.Sandbox.create(image="test", cpu=cpu, memory=memory).object_id == "a" * 64
