import pytest


@pytest.fixture(autouse=True)
def _trust_runner_sandbox(monkeypatch, request):
    """Many tests stand in an isolated machine with a runner that reports `sandbox: True` (as runners
    from before #132 did). The board trusts that claim only with GYMHUB_TRUST_RUNNER_SANDBOX=1, off by
    default (gymhub/board/workers.py `isolates`); tests marked `untrusted_sandbox` keep the default."""
    if request.node.get_closest_marker("untrusted_sandbox") is None:
        monkeypatch.setenv("GYMHUB_TRUST_RUNNER_SANDBOX", "1")


@pytest.fixture(autouse=True)
def _pools_on(monkeypatch, request):
    """The board grades with workers only unless GYMHUB_POOLS=1 (gymhub/board/workers.py
    `pools_enabled`). The pool, bridge and sharing tests need it on; tests marked `workers_only`
    keep the board's default."""
    if request.node.get_closest_marker("workers_only") is None:
        monkeypatch.setenv("GYMHUB_POOLS", "1")
    else:
        monkeypatch.delenv("GYMHUB_POOLS", raising=False)


def pytest_configure(config):
    config.addinivalue_line("markers", "untrusted_sandbox: run with the board's default, a runner's own sandbox claim not trusted")
    config.addinivalue_line("markers", "workers_only: run with the board's default, no compute pool (GYMHUB_POOLS unset)")
