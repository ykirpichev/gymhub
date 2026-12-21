import time
import pytest


@pytest.fixture(autouse=True)
def _trust_runner_sandbox(monkeypatch, request):
    """Many tests stand in an isolated machine with a runner that reports `sandbox: True` (as runners
    from before #132 did). The board trusts that claim only with GYMHUB_TRUST_RUNNER_SANDBOX=1, off by
    default (gymhub/board/workers.py `isolates`); tests marked `untrusted_sandbox` keep the default."""
    if request.node.get_closest_marker("untrusted_sandbox") is None:
        monkeypatch.setenv("GYMHUB_TRUST_RUNNER_SANDBOX", "1")


@pytest.fixture(autouse=True)
def _no_openai_model_list(monkeypatch):
    """The board lists the GPT models an OpenAI key can use (gymhub/llm.py discovered_gpts); tests never call OpenAI."""
    monkeypatch.setenv("GYMHUB_OPENAI_DISCOVER", "0")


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
    config.addinivalue_line("markers", "request_limits: keep the board's per-caller request limits (gymhub/guard.py)")
    config.addinivalue_line("markers", "workers_only: run with the board's default, no compute pool (GYMHUB_POOLS unset)")


@pytest.fixture(autouse=True)
def _no_request_limits(monkeypatch, request):
    """Tests sign in and call the board far faster than a person could: the per-caller request limits
    (gymhub/guard.py) are off unless a test marked `request_limits` keeps the defaults."""
    if request.node.get_closest_marker("request_limits") is None:
        monkeypatch.setenv("GYMHUB_REQUESTS_PER_MINUTE", "0")
        monkeypatch.setenv("GYMHUB_ANON_WRITES_PER_MINUTE", "0")
    else:  # a limit counts per clock minute: a test that straddles one would see the count start again
        from gymhub import guard

        at = time.time()
        monkeypatch.setattr(guard.Limiter, "clock", staticmethod(lambda: at))
