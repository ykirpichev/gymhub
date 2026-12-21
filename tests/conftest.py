import json
import os
from pathlib import Path
import time

import pytest

from tests import pytest_tools


@pytest.hookimpl(tryfirst=True)
def pytest_sessionstart(session):
    # Set up optional tools once, before xdist copies the environment to workers.
    config = session.config
    if not config.option.collectonly and not hasattr(config, "workerinput"):
        pytest_tools.configure(config)


@pytest.hookimpl(tryfirst=True)
def pytest_cmdline_main(config):
    """Use xdist for the full suite. Keep targeted runs and explicit -n choices intact."""
    opts = config.option
    if hasattr(config, "workerinput") or "PYTEST_XDIST_WORKER" in os.environ:
        return
    if not config.pluginmanager.hasplugin("xdist") or config.args not in (["tests"], ["tests/"]):
        return
    if opts.keyword or opts.markexpr not in ("", "not slow", "slow") or config.getoption("lf", False):
        return
    if opts.collectonly or opts.tx or os.environ.get("GYMHUB_TEST_SHARD"):
        return
    if opts.numprocesses == 0 or opts.usepdb:
        return
    if opts.numprocesses is None:
        opts.numprocesses = "auto"
    if opts.numprocesses == "auto" and opts.maxprocesses is None:
        # The slow-only selection runs Chromium and multi-process PyTorch
        # graders together. Leave cores available for their child processes.
        opts.maxprocesses = 6 if opts.markexpr == "slow" else 12
    if opts.dist == "no":
        opts.dist = "worksteal"


@pytest.hookimpl(optionalhook=True)
def pytest_configure_node(node):
    # xdist resets --dist inside workers. Pass the controller's choice along.
    node.workerinput["balance_by_time"] = node.config.option.dist == "worksteal"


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
    config.addinivalue_line("markers", "slow: recorded at 4 s or more (tests/durations.json); pull requests skip it, main runs it")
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



# CI splits the suite across parallel runners: GYMHUB_TEST_SHARD=<i>/<n> (1-based) keeps one share of the
# collected tests. Tests are spread by their recorded time (tests/durations.json, refreshed with
# `python tests/durations.py <pytest --durations=0 log or junit xml>`), longest first onto the least
# loaded shard, so the shards take about as long as each other. A test with no recorded time counts as a
# tenth of a second. Tests recorded at 4 s or more (the suite on one 4-core machine, uncontended) are marked `slow`: pull requests skip them
# (`-m "not slow"`), and main and a daily run run them (.github/workflows/slow-tests.yml).
DURATIONS = Path(__file__).with_name("durations.json")
SLOW_SECONDS = 4


def _recorded():
    # GYMHUB_TEST_DURATIONS: another file of recorded times (a job whose tests the main suite skips), or
    # `none` to split by count.
    other = os.environ.get("GYMHUB_TEST_DURATIONS", "")
    if other == "none":
        return {}
    try:
        return json.loads((Path(other) if other else DURATIONS).read_text())
    except (OSError, ValueError):
        return {}


def _balance_workers(items, known, workers):
    """Start the longest tests early, keeping short tests with nearby fixtures."""
    long, short = [], []
    for item in items:
        (long if known.get(item.nodeid, 0) >= 5 else short).append(item)
    long.sort(key=lambda item: -known[item.nodeid])
    # Work-stealing initially divides the list into contiguous, equal chunks.
    # Assign the remainder to the last workers, as xdist does.
    size, extra = divmod(len(items), workers)
    items.clear()
    offset = 0
    for i in range(workers):
        share = long[workers - i - 1::workers]
        end = offset + size + (i >= workers - extra) - len(share)
        items.extend(share)
        items.extend(short[offset:end])
        offset = end


@pytest.hookimpl(wrapper=True)
def pytest_collection_modifyitems(config, items):
    known = _recorded()
    for item in items:
        if known.get(item.nodeid, 0) >= SLOW_SECONDS:
            item.add_marker(pytest.mark.slow)
    yield  # `-m` drops the tests this run skips
    spec = os.environ.get("GYMHUB_TEST_SHARD", "")
    if not spec:
        worker = getattr(config, "workerinput", {})
        if worker.get("balance_by_time") and known:
            if os.environ.get("FIRESTORE_EMULATOR_HOST"):
                known.update(json.loads(DURATIONS.with_name("durations-firestore.json").read_text()))
            _balance_workers(items, known, worker["workercount"])
        return
    index, count = (int(part) for part in spec.split("/"))
    loads = [0.0] * count
    kept = set()
    for item in sorted(items, key=lambda item: (-known.get(item.nodeid, 0.1), item.nodeid)):
        shard = min(range(count), key=lambda s: (loads[s], s))
        loads[shard] += known.get(item.nodeid, 0.1)
        if shard == index - 1:
            kept.add(item.nodeid)
    config.hook.pytest_deselected(items=[item for item in items if item.nodeid not in kept])
    items[:] = [item for item in items if item.nodeid in kept]
