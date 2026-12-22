import json
import os
import re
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
    # The controller and every xdist worker (which parse the original command line again) narrow
    # `tests`, or a list of whole test files (CI's affected modules), to this shard's files before collecting.
    if (os.environ.get("GYMHUB_TEST_SHARD") and _whole_files(config.args) is not False
            and config.option.markexpr in ("", "not slow", "slow") and not config.option.keyword):
        _shard_by_files(config)


def _whole_files(args):
    """None for the whole suite, the files for a list of whole test files, else False."""
    if args in (["tests"], ["tests/"]):
        return None
    if args and all(re.fullmatch(r"tests/test_\w+\.py", arg) for arg in args):
        return sorted(set(args))
    return False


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
    config.addinivalue_line("markers", "slow: recorded at 2 s or more (tests/durations.json); pull requests skip it, main runs it")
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
# tenth of a second. Tests recorded at 2 s or more (the suite on one 4-core machine, uncontended) are marked `slow`: pull requests skip them
# (`-m "not slow"`), and main runs them every two hours (.github/workflows/slow-tests.yml).
DURATIONS = Path(__file__).with_name("durations.json")
COUNTS = Path(__file__).with_name("test-counts.json")
SLOW_SECONDS = 2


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


def _file_plan(count: int, slow: bool | None, only: list[str] | None = None) -> tuple[list[list[str]], list[str], list[float]]:
    """Split the suite by files before collection, so each runner imports and collects only its share.
    Returns each shard's whole files, the shared files (too long for one shard: every shard collects them and
    keeps its share of their tests) and each shard's load from whole files. `slow`: True for `-m slow`, False for
    `-m "not slow"`, None for both. `only`: these files instead of the whole suite. Pure, so the controller and every
    worker compute the same plan."""
    known = _recorded()
    per_file: dict[str, float] = {}
    for nodeid, seconds in known.items():
        if slow is None or (seconds >= SLOW_SECONDS) == slow:
            name = nodeid.partition("::")[0]
            per_file[name] = per_file.get(name, 0.0) + seconds
    try:  # tests per file (refreshed with tests/durations.py); a new file counts its test functions
        counts = json.loads(COUNTS.read_text())
    except (OSError, ValueError):
        counts = {}
    weights = {}
    for path in sorted(Path(__file__).parent.glob("test_*.py")):
        name = f"tests/{path.name}"
        if only is not None and name not in only:
            continue
        tests = counts.get(name) or len(re.findall(r"^(?:async )?def test_", path.read_text(errors="replace"), re.M))
        # Unrecorded tests count a tenth of a second each.
        unrecorded = max(0, tests - sum(1 for nodeid in known if nodeid.startswith(name + "::")))
        weights[name] = per_file.get(name, 0.0) + 0.1 * unrecorded * (slow is not True)
    share = sum(weights.values()) / count
    shared = sorted(name for name, weight in weights.items() if weight > share / 2)
    files: list[list[str]] = [[] for _ in range(count)]
    loads = [0.0] * count
    for name in sorted((n for n in weights if n not in shared), key=lambda n: (-weights[n], n)):
        shard = min(range(count), key=lambda i: (loads[i], i))
        files[shard].append(name)
        loads[shard] += weights[name]
    return files, shared, loads


_SHARD_FILES = pytest.StashKey[tuple[list[str] | None]]()


def _shard_by_files(config) -> None:
    index, count = (int(part) for part in os.environ["GYMHUB_TEST_SHARD"].split("/"))
    markexpr = config.option.markexpr
    only = _whole_files(config.args)
    files, shared, _ = _file_plan(count, {"slow": True, "not slow": False}.get(markexpr), only)
    if not files[index - 1] + shared:
        return  # fewer files than shards: collect them all and split by test
    config.args[:] = sorted(files[index - 1] + shared)
    config.stash[_SHARD_FILES] = (only,)  # collection then splits only the shared files by test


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
    candidates = items
    if _SHARD_FILES in config.stash:
        # Whole files were already split before collection; share out the tests of the shared files.
        (only,) = config.stash[_SHARD_FILES]
        files, shared, loads = _file_plan(count, {"slow": True, "not slow": False}.get(config.option.markexpr), only)
        candidates = [item for item in items if item.nodeid.partition("::")[0] in shared]
        kept = {item.nodeid for item in items if item.nodeid.partition("::")[0] not in shared}
    for item in sorted(candidates, key=lambda item: (-known.get(item.nodeid, 0.1), item.nodeid)):
        shard = min(range(count), key=lambda s: (loads[s], s))
        loads[shard] += known.get(item.nodeid, 0.1)
        if shard == index - 1:
            kept.add(item.nodeid)
    config.hook.pytest_deselected(items=[item for item in items if item.nodeid not in kept])
    items[:] = [item for item in items if item.nodeid in kept]
