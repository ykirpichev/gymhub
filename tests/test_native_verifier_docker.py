"""The native CPU functional verifier against a real Docker engine on the pinned exemplar algo/bellman_ford/python.

Every candidate below runs only inside the adapter's container (native_docker.py), never in this process.
Prerequisites: a Docker engine, the candidate image built by `python -m gymhub.envtasks.benchmarks.native_docker
build` (its local image ID in GYMHUB_NATIVE_VERIFIER_IMAGE), the pinned gyms (python -m gymhub.gymsfetch) and
NumPy (for the representation parity checks). Without them these tests skip, except when
GYMHUB_NATIVE_VERIFIER_DOCKER=required (the `native-verifier-docker` CI job): then they fail.

Assertions look only at public evidence and counts; failure output may still contain private data, so CI runs
these with tracebacks off and keeps raw reports on the runner. This is a CI harness, not runtime qualification.
"""

import ast
import builtins
import json
import os
import textwrap
from pathlib import Path

import pytest

from gymhub.envtasks.benchmarks import native_docker as nd
from gymhub.envtasks.benchmarks import native_verifier as nv
from gymhub.envtasks.benchmarks.native_sandbox import wire

ROOT = Path(__file__).resolve().parents[1]
GYMS = ROOT / "gyms"
REQUIRED = os.environ.get("GYMHUB_NATIVE_VERIFIER_DOCKER") == "required"
IMAGE = os.environ.get("GYMHUB_NATIVE_VERIFIER_IMAGE", "")
JOURNAL: list[tuple[str, str]] = []

PROBLEM = GYMS / "algo" / "problems" / "bellman_ford" / "problem.py"


def reference_candidate() -> str:
    """A correct candidate made on the runner from the pinned grader's `reference` function, so no answer
    is copied into this repository. Only that function's source is taken (parsed, not executed); it must
    use nothing but its own names and builtins, so no grader module, import or case data comes along."""
    source = PROBLEM.read_text()
    tree = ast.parse(source)
    found = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "reference"]
    assert len(found) == 1, "the pinned exemplar's reference function changed shape"
    function = found[0]
    local = {arg.arg for arg in function.args.args} | {
        node.id for node in ast.walk(function) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)}
    free = {node.id for node in ast.walk(function) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)}
    assert free <= local | set(dir(builtins)), "the reference needs more than itself and builtins"
    return ast.get_source_segment(source, function) + "\n\n\nsolve = reference\n_correct = reference\n"


def missing() -> list[str]:
    problems = []
    if not nd.available():
        problems.append("a Docker engine")
    if not nd.IMAGE_ID.match(IMAGE):
        problems.append("GYMHUB_NATIVE_VERIFIER_IMAGE (a local image ID)")
    if not PROBLEM.is_file():
        problems.append("the pinned gyms")
    try:
        import numpy  # noqa: F401
    except ImportError:
        problems.append("NumPy")
    return problems


def require_or_skip(problems: list[str], required: bool) -> None:
    """Missing prerequisites skip locally and fail (never skip) when the harness is required."""
    if problems:
        message = "native verifier Docker harness needs " + ", ".join(problems)
        if required:
            pytest.fail(message)
        pytest.skip(message)


@pytest.fixture(scope="module")
def harness(tmp_path_factory):
    require_or_skip(missing(), REQUIRED)
    qualified = nv.qualify_gym(GYMS / "algo", "bellman_ford", "python")
    fixture = json.loads((ROOT / "tests" / "fixtures" / "benchmarks" / "native-verifier-profile.json").read_text())
    assert qualified.case_set_digest == fixture["exemplar"]["case_set_digest"]
    CANDIDATE.append(reference_candidate())
    yield qualified, tmp_path_factory.mktemp("native-stage")
    assert nd.leftovers() == []


CANDIDATE: list[str] = []  # the correct candidate's source, made on the runner by the harness fixture


def grade(harness, source: str, limits: nd.Limits = nd.Limits()) -> nv.Verdict:
    qualified, workdir = harness
    budget = nv.Budget(verify_sec=600, case_wall_sec=limits.wall_sec, overhead_sec=60)
    return nd.verify_in_docker(qualified, textwrap.dedent(source).encode(), image=IMAGE, workdir=workdir,
                               budget=budget, limits=limits, journal=lambda event, name: JOURNAL.append((event, name)))


def wrapped(body: str) -> str:
    return CANDIDATE[0] + "\n" + textwrap.dedent(body)


def assert_passed(verdict):
    assert verdict.evidence["status"] == "passed", verdict.evidence["stop"]
    assert verdict.evidence["coverage"] == {"planned": 10, "attempted": 10, "passed": 10, "unexecuted": 0}
    assert verdict.evidence["reward"] == {"numerator": 1, "denominator": 1}


def assert_failed_first(verdict, *reasons):
    assert verdict.evidence["status"] == "failed"
    assert verdict.evidence["stop"]["index"] == 0 and verdict.evidence["stop"]["reason"] in reasons, verdict.evidence["stop"]
    assert verdict.evidence["coverage"] == {"planned": 10, "attempted": 1, "passed": 0, "unexecuted": 9}
    assert verdict.evidence["reward"] == {"numerator": 0, "denominator": 1}


def test_the_correct_candidate_is_only_the_pinned_reference_function():
    require_or_skip([] if PROBLEM.is_file() else ["the pinned gyms"], REQUIRED)
    source = reference_candidate()
    tree = ast.parse(source)
    assert [type(node).__name__ for node in tree.body] == ["FunctionDef", "Assign", "Assign"]
    for word in ("import", "functional_cases", "_no_negative_cycles", "Problem", "_name", "performance_case"):
        assert word not in source


def test_a_correct_solution_passes_every_pinned_case(harness):
    assert_passed(grade(harness, CANDIDATE[0]))


def test_the_unchanged_starter_fails_without_a_container(harness):
    starter = (GYMS / "algo" / "problems" / "bellman_ford" / "starter" / "solution.py").read_text()
    before = len(JOURNAL)
    verdict = grade(harness, starter)
    assert verdict.evidence["stop"] == {"index": None, "reason": "unchanged_starter"} and len(JOURNAL) == before


def test_a_wrong_answer_fails_at_the_first_case(harness):
    assert_failed_first(grade(harness, wrapped("def solve(n, edges, source):\n    return [0] * n\n")), "mismatch")


def test_a_wrong_type_fails(harness):
    assert_failed_first(grade(harness, wrapped("def solve(n, edges, source):\n    return {'n': n}\n")),
                        "mismatch", "comparator_exception")


def test_printing_and_child_output_never_reach_the_response(harness):
    verdict = grade(harness, wrapped("""
        import os, subprocess, sys
        print("imported debug")
        def solve(n, edges, source):
            print("debug", n)
            os.write(1, b"fd one\\n")
            subprocess.run([sys.executable, "-c", "print('child')"], check=True)
            return _correct(n, edges, source)
    """))
    assert_passed(verdict)
    assert b"debug" in verdict.diagnostics[0] and b"child" in verdict.diagnostics[0]


def test_a_diagnostic_flood_is_truncated_and_decides_nothing(harness):
    verdict = grade(harness, wrapped("""
        import os
        def solve(n, edges, source):
            os.write(2, b"e" * (4 << 20))
            return _correct(n, edges, source)
    """))
    assert_passed(verdict)
    assert verdict.diagnostics_truncated and all(len(d) <= nv.MAX_CASE_DIAGNOSTICS for d in verdict.diagnostics)
    assert sum(map(len, verdict.diagnostics)) <= nv.MAX_ATTEMPT_DIAGNOSTICS


def test_a_response_flood_fails_and_is_stopped(harness):
    assert_failed_first(grade(harness, wrapped("""
        import os
        def solve(n, edges, source):
            chunk = b"x" * (1 << 16)
            for fd in range(3, 64):
                try:
                    for _ in range(40):
                        os.write(fd, chunk)
                except OSError:
                    pass
            return _correct(n, edges, source)
    """)), "response_limit")


@pytest.mark.parametrize("body, reason", [
    ("import os\ndef solve(n, edges, source):\n    os.write(3, b'not json')\n    os._exit(0)\n", "malformed_response"),
    ("import os\ndef solve(n, edges, source):\n    os.write(3, b'{\"schema\":\"gymhub-native-response@1\",\"case_id\":\"" + "0" * 32
     + "\",\"value\":{\"t\":\"list\",\"v\":[]}}')\n    os._exit(0)\n", "malformed_response"),
    ("import os\ndef solve(n, edges, source):\n    print('PASSED 10/10')\n    os._exit(0)\n", "no_response"),
], ids=["garbage", "forged-case-id", "claimed-pass"])
def test_forged_or_malformed_responses_fail(harness, body, reason):
    assert_failed_first(grade(harness, wrapped(body)), reason)


TRANSFORMS = {
    "tuple": "def transform(value):\n    return tuple(value)\n",
    "floats": "def transform(value):\n    return [float(x) if type(x) is int else x for x in value]\n",
    "subclasses": ("class MyInt(int):\n    pass\n\nclass MyList(list):\n    pass\n\n"
                   "def transform(value):\n    return MyList(MyInt(x) if type(x) is int else x for x in value)\n"),
    "numpy-scalars": "import numpy as np\n\ndef transform(value):\n    return [np.int64(x) if type(x) is int else x for x in value]\n",
    "numpy-array": ("import numpy as np\n\ndef transform(value):\n"
                    "    return np.array(value, dtype=object if None in value else np.int64)\n"),
    # A known difference: native comparison iterates the object (overridden __iter__ shows the right
    # values), while the bridge normalizes a list subclass by its stored items (wrong values).
    "iter-override": ("class Shown(list):\n    def __init__(self, shown):\n"
                      "        super().__init__([12345] * len(shown))\n        self.shown = list(shown)\n\n"
                      "    def __iter__(self):\n        return iter(self.shown)\n\n"
                      "def transform(value):\n    return Shown(value)\n"),
}
# (native comparator on the original representation, isolated verifier)
EXPECTED = {"tuple": ("passed", "passed"), "floats": ("passed", "passed"), "subclasses": ("passed", "passed"),
            "numpy-scalars": ("passed", "passed"), "numpy-array": ("passed", "passed"),
            "iter-override": ("passed", "failed")}


@pytest.mark.parametrize("name", sorted(TRANSFORMS))
def test_representations_against_native_comparison(harness, name):
    """The native comparator judges the ORIGINAL transformed value (as practice grading would, in-process,
    on the reference's answers; nothing from a candidate runs here). The isolated verifier judges the same
    transformation inside the container. Agreement is declared per representation, differences included;
    this is not a universal parity claim."""
    qualified, _ = harness
    namespace: dict = {}
    exec(TRANSFORMS[name], namespace)
    native = "passed"
    for case_tree, expected_tree in zip(qualified.cases, qualified.expected):
        original = namespace["transform"](wire.decode_value(expected_tree))
        try:
            qualified.compare(original, wire.decode_value(expected_tree), wire.decode_value(case_tree))
        except Exception:
            native = "failed"
            break
    verdict = grade(harness, wrapped(TRANSFORMS[name] + "\ndef solve(n, edges, source):\n"
                                                        "    return transform(_correct(n, edges, source))\n"))
    assert (native, verdict.evidence["status"]) == EXPECTED[name]


@pytest.mark.parametrize("value", ["set(_correct(n, edges, source))", "[float('nan')]", "[2 ** 64]",
                                   "type('Same', (), {'__eq__': lambda s, o: True})()"],
                         ids=["set", "nan", "int-over-64-bits", "custom-equality"])
def test_unsupported_representations_fail(harness, value):
    assert_failed_first(grade(harness, wrapped(f"def solve(n, edges, source):\n    return {value}\n")), "no_response")


def test_argument_mutation_and_state_do_not_carry_between_cases(harness):
    assert_passed(grade(harness, wrapped("""
        import os
        CALLS = []
        def solve(n, edges, source):
            CALLS.append(1)
            if os.path.exists("/tmp/seen") or len(CALLS) > 1:
                return {"state": "persisted"}
            open("/tmp/seen", "w").close()
            result = _correct(n, edges, source)
            edges.clear()
            edges.append([0, 0, -1])
            return result
    """)))


def test_nothing_private_is_visible_to_the_candidate(harness):
    assert_passed(grade(harness, wrapped("""
        import os, socket, sys

        def visible():
            bad = []
            if os.getuid() != 65534 or os.geteuid() != 65534 or os.getgid() != 65534:
                bad.append("uid")
            for path in ("/gyms", "/work", "/var/run/docker.sock", "/run/docker.sock", "/home/runner", "/github",
                         "/__w", "/root/.docker", "/tmp/seen"):
                if os.path.exists(path):
                    bad.append(path)
            if sorted(os.listdir("/opt/gymhub-native")) != ["bridge.py", "wire.py"]:
                bad.append("bridge directory")
            if os.listdir("/submission") != ["solution.py"]:
                bad.append("submission directory")
            for key in os.environ:
                if any(s in key.upper() for s in ("TOKEN", "SECRET", "GITHUB", "ACTIONS", "RUNNER", "GYMHUB", "POOL",
                                                  "AWS", "GOOGLE", "DOCKER", "CREDENTIAL", "PASSWORD")):
                    bad.append("environment")
            for name in ("gymkit", "gymhub", "pool", "gpu_gym"):
                try:
                    __import__(name)
                    bad.append(name)
                except ImportError:
                    pass
            for target in (("1.1.1.1", 53), ("8.8.8.8", 443)):
                try:
                    socket.create_connection(target, timeout=2).close()
                    bad.append("network")
                except OSError:
                    pass
            for path in ("/opt/gymhub-native/x", "/submission/x", "/usr/x", "/etc/x"):
                try:
                    open(path, "w").close()
                    bad.append("writable " + path)
                except OSError:
                    pass
            try:
                open("/submission/solution.py", "a").close()
                bad.append("submission writable")
            except OSError:
                pass
            fields = dict(line.split(":", 1) for line in open("/proc/self/status").read().splitlines() if ":" in line)
            if int(fields.get("CapEff", "1").strip(), 16) or int(fields.get("CapBnd", "1").strip(), 16):
                bad.append("capabilities")
            if fields.get("NoNewPrivs", "").strip() != "1":
                bad.append("no_new_privs")
            if fields.get("Seccomp", "").strip() != "2":
                bad.append("seccomp")
            return bad

        def solve(n, edges, source):
            bad = visible()
            if bad:
                print(bad, file=sys.stderr)
                return {"visible": bad}
            return _correct(n, edges, source)
    """)))


def test_the_wall_deadline_fails_and_stops_the_container(harness):
    verdict = grade(harness, wrapped("import time\ndef solve(n, edges, source):\n    time.sleep(3600)\n"),
                    nd.Limits(wall_sec=3))
    assert_failed_first(verdict, "time_limit")


def test_the_cpu_limit_stops_a_busy_loop(harness):
    verdict = grade(harness, wrapped("def solve(n, edges, source):\n    while True:\n        pass\n"),
                    nd.Limits(wall_sec=15, cpu_sec=2))
    assert_failed_first(verdict, "no_response")


def test_the_memory_limit_holds(harness):
    verdict = grade(harness, wrapped("def solve(n, edges, source):\n    hold = bytearray(1 << 30)\n"
                                     "    return _correct(n, edges, source) if hold else None\n"))
    assert_failed_first(verdict, "memory_limit", "no_response")


def test_child_processes_are_bounded_and_removed_with_the_container(harness):
    assert_passed(grade(harness, wrapped("""
        import os, time
        def solve(n, edges, source):
            result = _correct(n, edges, source)
            started = 0
            for _ in range(200):
                try:
                    pid = os.fork()
                except OSError:
                    break
                if pid == 0:
                    os.setsid()
                    time.sleep(3600)
                    os._exit(0)
                started += 1
            if started >= 200:
                return {"pids": "unbounded"}
            return result
    """)))


def test_temporary_storage_is_bounded(harness):
    assert_passed(grade(harness, wrapped("""
        import os
        def solve(n, edges, source):
            try:
                with open("/tmp/big", "wb") as out:
                    for _ in range(64):
                        out.write(b"\\0" * (1 << 20))
                return {"tmpfs": "unbounded"}
            except OSError:
                pass
            return _correct(n, edges, source)
    """)))


def test_zz_every_container_was_confirmed_removed(harness):
    planned = [name for event, name in JOURNAL if event == "planned"]
    removed = [name for event, name in JOURNAL if event == "removed"]
    assert planned and planned == removed and len(set(planned)) == len(planned)
    assert not any(event == "uncertain" for event, _ in JOURNAL)
    assert nd.leftovers() == []
