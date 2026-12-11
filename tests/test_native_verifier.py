"""The native CPU functional verifier's trusted side (native_verifier.py), the Docker adapter's control flow
(native_docker.py, against a fake engine), the bridge's normalization, and the versioned profile manifest.

No candidate code runs here: fake invokers play the candidate by producing response bytes, and the only
subprocesses are this file's own benign programs. Real isolation is tested in test_native_verifier_docker.py.
"""

import json
import os
import subprocess
import sys
import textwrap
from collections import namedtuple
from enum import IntEnum
from pathlib import Path

import pytest

from gymhub import packages
from gymhub.envtasks.benchmarks import contracts as c
from gymhub.envtasks.benchmarks import native as n
from gymhub.envtasks.benchmarks import native_docker as nd
from gymhub.envtasks.benchmarks import native_verifier as nv
from gymhub.envtasks.benchmarks.native_sandbox import bridge, wire

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "tests" / "fixtures" / "benchmarks" / "native-verifier-profile.json").read_text())
EXEMPLARS = json.loads((ROOT / "tests" / "fixtures" / "benchmarks" / "native-exemplars.json").read_text())
BUDGET = nv.Budget(verify_sec=600, case_wall_sec=10, overhead_sec=60)

PROBLEM_PY = '''\
import random

from gymkit.spec import Problem


def reference(n, edges, source):
    dist = [None] * n
    dist[source] = 0
    for _ in range(n):
        for u, v, w in edges:
            if dist[u] is not None and (dist[v] is None or dist[u] + w < dist[v]):
                dist[v] = dist[u] + w
    return dist


def cases():
    rng = random.Random(7)
    out = [{"n": 1, "edges": [], "source": 0, "_name": "single"}]
    for i in range(5):
        n = rng.randint(2, 6)
        edges = [[rng.randrange(n), rng.randrange(n), rng.randint(0, 9)] for _ in range(rng.randint(0, 8))]
        out.append({"n": n, "edges": edges, "source": 0, "_name": f"random {i}"})
    return out


def build():
    return Problem(slug="shortest", title="Shortest paths", difficulty="easy", summary="Distances.",
                   params=["n", "edges", "source"], reference=reference, functional_cases=cases)
'''
STARTER = "# GYM_STARTER\ndef solve(n, edges, source):\n    raise NotImplementedError\n"


def write_gym(root: Path) -> Path:
    gym = root / "demo"
    problem = gym / "problems" / "shortest"
    (problem / "starter").mkdir(parents=True)
    (problem / "solution").mkdir()
    (gym / "gym.json").write_text(json.dumps({
        "id": "demo", "title": "Demo", "runtime": "gymkit",
        "langs": [{"id": "python", "file": "solution.py", "label": "Python", "editor": "python"},
                  {"id": "cpp", "file": "solution.cpp", "label": "C++", "editor": "cpp"}],
        "tracks": [{"name": "Graphs", "exercises": ["shortest"]}]}))
    (problem / "problem.json").write_text(json.dumps({"title": "Shortest paths", "difficulty": "easy",
                                                      "summary": "Distances.", "kind": "code"}))
    (problem / "PROBLEM.md").write_text("# Shortest paths\n")
    (problem / "problem.py").write_text(PROBLEM_PY)
    (problem / "starter" / "solution.py").write_text(STARTER)
    (problem / "starter" / "solution.cpp").write_text("// GYM_STARTER\n")
    (problem / "solution" / "solution.py").write_text(PROBLEM_PY.split("def cases")[0].replace("def reference", "def solve"))
    return gym


@pytest.fixture
def gym(tmp_path):
    return write_gym(tmp_path)


@pytest.fixture
def qualified(gym):
    return nv.qualify_gym(gym, "shortest", "python")


def reference(n_, edges, source):
    dist = [None] * n_
    dist[source] = 0
    for _ in range(n_):
        for u, v, w in edges:
            if dist[u] is not None and (dist[v] is None or dist[u] + w < dist[v]):
                dist[v] = dist[u] + w
    return dist


class Candidate:
    """A fake invoker: `answer(case_id, args, call)` returns response bytes or an Invocation."""

    def __init__(self, answer=None):
        self.answer = answer or (lambda cid, args, call: wire.encode_response(cid, reference(*args)))
        self.requests = []

    def __call__(self, request: bytes) -> nv.Invocation:
        self.requests.append(request)
        case_id, args = wire.parse_request(request)
        out = self.answer(case_id, args, len(self.requests) - 1)
        return out if isinstance(out, nv.Invocation) else nv.Invocation(started=True, response=out)


SOLUTION = b"def solve(n, edges, source):\n    return 'a real attempt'\n"


# --- qualification ---------------------------------------------------------------------------------

def test_qualification_binds_the_whole_case_set(gym, qualified):
    assert qualified.count == 6 and qualified.params == ("n", "edges", "source")
    assert c.SHA256.fullmatch(qualified.case_set_digest)
    assert nv.qualify_gym(gym, "shortest", "python").case_set_digest == qualified.case_set_digest
    assert qualified.case_set_digest == FIXTURE["case_set_digest"]
    text = repr(qualified)
    assert "'t'" not in text and "random" not in text and "GYM_STARTER" not in text  # private data stays out of reprs
    problem = gym / "problems" / "shortest" / "problem.py"
    # This synthetic fixture is edited in place; pinned production packages are immutable.
    # Change its size too, so same-second timestamp/size bytecode caching cannot mask the edit.
    problem.write_text(PROBLEM_PY.replace("Random(7)", "Random(80)"))
    assert nv.qualify_gym(gym, "shortest", "python").case_set_digest != qualified.case_set_digest


def load_problem(gym):
    from gymkit.gym import load_gym

    return load_gym(gym.resolve()).load("shortest")


@pytest.mark.parametrize("change, message", [
    (lambda p: setattr(p, "call", lambda module, args: None), "call hooks"),
    (lambda p: setattr(p, "functional_cases", lambda: []), "1..256"),
    (lambda p: setattr(p, "functional_cases", lambda: [{"n": 1, "edges": [], "source": 0}] * 257), "1..256"),
    (lambda p: setattr(p, "functional_cases", lambda: ({"n": 1, "edges": [], "source": 0},)), "1..256"),
    (lambda p: setattr(p, "functional_cases", lambda: 1 / 0), "case generator failed"),
    (lambda p: setattr(p, "functional_cases", lambda: [{"n": 1, "edges": []}]), "every parameter"),
    (lambda p: setattr(p, "functional_cases", lambda: [{"n": 1, "edges": {(0, 0)}, "source": 0}]), "typed wire"),
    (lambda p: setattr(p, "functional_cases", lambda: [{"n": 2**70, "edges": [], "source": 0}]), "typed wire"),
    (lambda p: setattr(p, "reference", lambda *a: 1 / 0), "reference failed"),
    (lambda p: setattr(p, "reference", lambda *a: {1, 2}), "reference value is outside"),
    (lambda p: setattr(p, "reference", lambda *a: float("nan")), "reference value is outside"),
    (lambda p: setattr(p, "compare", lambda got, want, case: 1 / 0), "wire round trip"),
    (lambda p: setattr(p, "params", []), "named parameters"),
])
def test_unsupported_tasks_are_refused_before_admission(gym, change, message):
    problem = load_problem(gym)
    change(problem)
    with pytest.raises(nv.QualificationError, match=message):
        nv.qualify(problem, starter=STARTER)


def test_nondeterministic_cases_or_reference_are_refused(gym):
    problem = load_problem(gym)
    calls = iter(range(100))
    original = problem.functional_cases
    problem.functional_cases = lambda: original()[: 3 + next(calls) % 2]
    with pytest.raises(nv.QualificationError, match="deterministic"):
        nv.qualify(problem, starter=STARTER)
    problem = load_problem(gym)
    problem.reference = lambda n_, edges, source: [next(calls)] * n_
    with pytest.raises(nv.QualificationError, match="deterministic"):
        nv.qualify(problem, starter=STARTER)


def test_requests_and_reference_responses_must_fit_the_attempt_bound(gym):
    problem = load_problem(gym)
    big = ["x" * wire.MAX_STRING_BYTES] * 14  # about 0.9 MiB per request
    problem.params = ["blob"]
    problem.functional_cases = lambda: [{"blob": big}] * 19
    problem.reference = lambda blob: 0
    with pytest.raises(nv.QualificationError, match="attempt bound"):
        nv.qualify(problem, starter=STARTER)


@pytest.mark.parametrize("slug, lang", [("missing", "python"), ("shortest", "cpp"), ("shortest", "rust")])
def test_unloadable_or_non_python_exercises_are_refused(gym, slug, lang):
    with pytest.raises(nv.QualificationError):
        nv.qualify_gym(gym, slug, lang)


def test_the_reference_sees_its_own_copy_of_each_case(gym, qualified):
    problem = load_problem(gym)
    seen = []

    def mutating(n_, edges, source):
        seen.append(len(edges))
        result = reference(n_, edges, source)
        edges.clear()
        return result

    problem.reference = mutating
    q = nv.qualify(problem, starter=STARTER)
    assert any(seen) and q.cases == qualified.cases and q.case_set_digest == qualified.case_set_digest


# --- verification ----------------------------------------------------------------------------------

def test_a_correct_candidate_passes_every_case(qualified):
    candidate = Candidate()
    verdict = nv.verify(qualified, SOLUTION, candidate, budget=BUDGET)
    assert verdict.evidence == {
        "schema": 1, "kind": "native_functional_verdict", "profile": nv.PROFILE, "mode": "functional",
        "case_set_digest": qualified.case_set_digest, "status": "passed",
        "reward": {"numerator": 1, "denominator": 1},
        "coverage": {"planned": 6, "attempted": 6, "passed": 6, "unexecuted": 0}, "stop": None}
    ids = [json.loads(r)["case_id"] for r in candidate.requests]
    assert len(set(ids)) == 6 and all(wire.CASE_ID.match(i) for i in ids)
    for request, tree in zip(candidate.requests, qualified.cases):  # args only: no names, no expected values
        case = wire.decode_value(tree)
        assert wire.parse_request(request)[1] == [case["n"], case["edges"], case["source"]]
        assert b"random" not in request and b"single" not in request


@pytest.mark.parametrize("solution", [STARTER.encode(), b"\n\n" + STARTER.replace("# GYM_STARTER\n", "").encode() + b"  \n"])
def test_an_unchanged_starter_fails_without_running(qualified, solution):
    candidate = Candidate()
    verdict = nv.verify(qualified, solution, candidate, budget=BUDGET)
    assert candidate.requests == []
    assert verdict.evidence["status"] == "failed" and verdict.evidence["stop"] == {"index": None, "reason": "unchanged_starter"}
    assert verdict.evidence["coverage"] == {"planned": 6, "attempted": 0, "passed": 0, "unexecuted": 6}


def wrong_at(index, value=lambda args: [12345]):
    return lambda cid, args, call: wire.encode_response(cid, value(args) if call == index else reference(*args))


def raw_at(index, data):
    return lambda cid, args, call: data(cid) if call == index else wire.encode_response(cid, reference(*args))


def invocation_at(index, **observed):
    return lambda cid, args, call: (nv.Invocation(**{"started": True, "response": None, **observed}) if call == index
                                    else wire.encode_response(cid, reference(*args)))


OTHER = "f" * 32


@pytest.mark.parametrize("answer, status, reason", [
    (wrong_at(2), "failed", "mismatch"),
    (wrong_at(2, lambda args: "abc"), "failed", "mismatch"),
    (wrong_at(2, lambda args: tuple(reference(*args))), "passed", None),  # default_compare: list == tuple
    (wrong_at(2, lambda args: [float(x) if x is not None else None for x in reference(*args)]), "passed", None),
    (raw_at(2, lambda cid: b"not json"), "failed", "malformed_response"),
    (raw_at(2, lambda cid: wire.encode_response(OTHER, [0])), "failed", "malformed_response"),
    (raw_at(2, lambda cid: wire.encode_response(cid, [0]) + b"{}"), "failed", "malformed_response"),
    (raw_at(2, lambda cid: b"PASSED\n"), "failed", "malformed_response"),
    (raw_at(2, lambda cid: b""), "failed", "no_response"),
    (invocation_at(2), "failed", "no_response"),
    (invocation_at(2, oom_killed=True), "failed", "memory_limit"),
    # An observed memory-limit violation fails even when a complete, correct answer arrived first.
    (lambda cid, args, call: nv.Invocation(started=True, response=wire.encode_response(cid, reference(*args)),
                                           oom_killed=call == 2), "failed", "memory_limit"),
    (invocation_at(2, oom_killed=True, timed_out=True), "failed", "time_limit"),
    (invocation_at(2, timed_out=True, response=b"anything"), "failed", "time_limit"),
    (invocation_at(2, response_overflow=True), "failed", "response_limit"),
    (invocation_at(2, started=False), "infra_error", "runtime_unavailable"),
    (invocation_at(2, started=None), "infra_error", "runtime_unavailable"),
])
def test_outcomes_stop_at_the_first_failed_case(qualified, answer, status, reason):
    candidate = Candidate(answer)
    evidence = nv.verify(qualified, SOLUTION, candidate, budget=BUDGET).evidence
    assert evidence["status"] == status
    if status == "passed":
        assert evidence["stop"] is None and len(candidate.requests) == 6
        return
    assert len(candidate.requests) == 3
    assert evidence["stop"] == {"index": 2, "reason": reason}
    assert evidence["coverage"] == {"planned": 6, "attempted": 3, "passed": 2, "unexecuted": 3}
    assert evidence["reward"] == (None if status == "infra_error" else {"numerator": 0, "denominator": 1})


def test_every_comparator_exception_on_a_well_formed_value_is_a_failed_case(gym):
    for error in (TypeError, KeyError, RecursionError, SystemExit, MemoryError):
        problem = load_problem(gym)
        qualifying = [True]

        def compare(got, want, case, error=error):
            if not qualifying[0]:
                raise error("boom")
            assert got == want

        problem.compare = compare
        q = nv.qualify(problem, starter=STARTER)
        qualifying[0] = False
        evidence = nv.verify(q, SOLUTION, Candidate(), budget=BUDGET).evidence
        assert evidence["status"] == "failed" and evidence["stop"] == {"index": 0, "reason": "comparator_exception"}
        assert "boom" not in json.dumps(evidence)


def test_a_fault_in_the_trusted_parser_is_infra_error(qualified, monkeypatch):
    def broken(data, case_id):
        raise RuntimeError("parser bug")

    monkeypatch.setattr(wire, "parse_response", broken)
    evidence = nv.verify(qualified, SOLUTION, Candidate(), budget=BUDGET).evidence
    assert evidence["status"] == "infra_error" and evidence["stop"] == {"index": 0, "reason": "parser_fault"}
    assert evidence["reward"] is None


def test_the_comparator_gets_independent_copies_every_case(gym):
    problem = load_problem(gym)
    seen = []

    def compare(got, want, case):
        seen.append((json.dumps(want), json.dumps(case)))
        assert got == want
        want.clear() if isinstance(want, list) else None
        case["edges"].clear()
        case["n"] = -1

    problem.compare = compare
    q = nv.qualify(problem, starter=STARTER)
    before = (q.cases, q.expected)
    snapshot = json.dumps([list(q.cases), list(q.expected)])
    seen.clear()

    def mutating_candidate(cid, args, call):
        value = reference(*args)
        args[1].clear()  # the candidate's own copy only
        return wire.encode_response(cid, value)

    assert nv.verify(q, SOLUTION, Candidate(mutating_candidate), budget=BUDGET).evidence["status"] == "passed"
    assert nv.verify(q, SOLUTION, Candidate(), budget=BUDGET).evidence["status"] == "passed"
    assert seen[:6] == seen[6:] and (q.cases, q.expected) == before
    assert json.dumps([list(q.cases), list(q.expected)]) == snapshot


def test_attempt_traffic_is_bounded(qualified, monkeypatch):
    monkeypatch.setattr(nv, "MAX_ATTEMPT_BYTES", 400)
    evidence = nv.verify(qualified, SOLUTION, Candidate(), budget=BUDGET).evidence
    assert evidence["status"] == "failed" and evidence["stop"]["reason"] == "attempt_limit"
    assert 0 < evidence["coverage"]["attempted"] < 6


def test_each_case_needs_its_full_allowance_inside_the_window(qualified):
    now = [0.0]

    def answer(cid, args, call):
        now[0] += 200  # the cases and trusted overhead use up the window
        return wire.encode_response(cid, reference(*args))

    evidence = nv.verify(qualified, SOLUTION, Candidate(answer), budget=BUDGET, clock=lambda: now[0]).evidence
    assert evidence["status"] == "infra_error" and evidence["stop"] == {"index": 3, "reason": "window_exhausted"}
    assert evidence["coverage"] == {"planned": 6, "attempted": 3, "passed": 3, "unexecuted": 3}
    with pytest.raises(nv.QualificationError):
        nv.verify(qualified, SOLUTION, Candidate(), budget=nv.Budget(verify_sec=60, case_wall_sec=10, overhead_sec=1))
    for bad in ({"verify_sec": 0, "case_wall_sec": 1, "overhead_sec": 1}, {"verify_sec": 9, "case_wall_sec": 31, "overhead_sec": 1},
                {"verify_sec": float("inf"), "case_wall_sec": 1, "overhead_sec": 1}, {"verify_sec": True, "case_wall_sec": 1, "overhead_sec": 1}):
        with pytest.raises(ValueError):
            nv.Budget(**bad)


SMALL = nv.Budget(verify_sec=10, case_wall_sec=1, overhead_sec=1)  # 6 cases x 1 s + 1 s fits in 10 s


def test_a_correct_answer_returned_after_the_window_is_not_passed(qualified):
    now = [0.0]

    def late(cid, args, call):
        now[0] = 50.0  # the invocation overran the whole window
        return wire.encode_response(cid, reference(*args))

    evidence = nv.verify(qualified, SOLUTION, Candidate(late), budget=SMALL, clock=lambda: now[0]).evidence
    assert evidence["status"] == "infra_error" and evidence["reward"] is None
    assert evidence["stop"] == {"index": 0, "reason": "window_exhausted"}
    assert evidence["coverage"] == {"planned": 6, "attempted": 1, "passed": 0, "unexecuted": 5}


def test_an_overrun_on_the_last_case_is_not_passed(qualified):
    now = [0.0]

    def late_last(cid, args, call):
        now[0] = 50.0 if call == 5 else now[0] + 1
        return wire.encode_response(cid, reference(*args))

    evidence = nv.verify(qualified, SOLUTION, Candidate(late_last), budget=SMALL, clock=lambda: now[0]).evidence
    assert evidence["status"] == "infra_error" and evidence["stop"] == {"index": 5, "reason": "window_exhausted"}


def test_a_timeout_reported_after_the_deadline_is_trusted_overhead_not_a_verdict(qualified):
    now = [0.0]

    def late_timeout(cid, args, call):
        now[0] = 50.0
        return nv.Invocation(started=True, response=None, timed_out=True)

    evidence = nv.verify(qualified, SOLUTION, Candidate(late_timeout), budget=SMALL, clock=lambda: now[0]).evidence
    assert evidence["status"] == "infra_error" and evidence["stop"]["reason"] == "window_exhausted"


@pytest.mark.parametrize("verdict", ["pass", "fail"])
def test_a_comparison_that_overruns_the_window_gives_no_verdict(gym, verdict):
    problem = load_problem(gym)
    now = [0.0]
    armed = [False]

    def compare(got, want, case):
        if armed[0]:
            now[0] = 50.0
            assert verdict == "pass"
        assert got == want

    problem.compare = compare
    q = nv.qualify(problem, starter=STARTER)
    armed[0] = True
    evidence = nv.verify(q, SOLUTION, Candidate(), budget=SMALL, clock=lambda: now[0]).evidence
    assert evidence["status"] == "infra_error" and evidence["stop"] == {"index": 0, "reason": "window_exhausted"}


def test_an_interrupted_comparison_or_qualification_has_no_outcome(gym):
    """KeyboardInterrupt from the comparator cannot be told apart from an operator or signal interrupting
    the verifier, so it is not mapped to failed: it propagates and no verdict exists."""
    problem = load_problem(gym)
    armed = [False]

    def compare(got, want, case):
        if armed[0]:
            raise KeyboardInterrupt
        assert got == want

    problem.compare = compare
    q = nv.qualify(problem, starter=STARTER)
    armed[0] = True
    with pytest.raises(KeyboardInterrupt):
        nv.verify(q, SOLUTION, Candidate(), budget=BUDGET)
    with pytest.raises(KeyboardInterrupt):
        nv.qualify(problem, starter=STARTER)


def test_diagnostics_are_private_and_bounded(qualified):
    def noisy(cid, args, call):
        return nv.Invocation(started=True, response=wire.encode_response(cid, reference(*args)),
                             diagnostics=b"d" * 300_000, diagnostics_truncated=call == 0)

    verdict = nv.verify(qualified, SOLUTION, Candidate(noisy), budget=BUDGET)
    assert verdict.evidence["status"] == "passed" and verdict.diagnostics_truncated
    assert [len(d) for d in verdict.diagnostics] == [nv.MAX_CASE_DIAGNOSTICS] * 6
    assert "diagnostics" not in json.dumps(verdict.evidence) and "d" * 100 not in repr(verdict)


def test_an_unaccepted_artifact_is_a_caller_error(qualified):
    for bad in (b"x" * (nv.MAX_SOLUTION_BYTES + 1), "text"):
        with pytest.raises(ValueError):
            nv.verify(qualified, bad, Candidate(), budget=BUDGET)


def test_cleanup_uncertainty_propagates_with_no_outcome(qualified):
    def uncertain(cid, args, call):
        raise nd.CleanupUncertain("gymhub-nv-" + "0" * 32)

    with pytest.raises(nd.CleanupUncertain):
        nv.verify(qualified, SOLUTION, Candidate(uncertain), budget=BUDGET)


# --- the bridge (normalization in-process; benign scripts only) -------------------------------------

class Color(IntEnum):
    RED = 1


class Text(str):
    pass


class Floaty(float):
    pass


class Items(list):
    def __iter__(self):
        return iter(["overridden"])


class Pairs(dict):
    pass


Point = namedtuple("Point", "x y")


def normalized(value):
    return wire.decode_value(wire.encode_value(value, convert=bridge.normalize))


def test_bridge_normalizes_subclasses_to_exact_builtins():
    value = normalized([Color.RED, Text("a"), Floaty(1.5), Items([1, 2]), Point(1, Text("y")), Pairs({Text("k"): Color.RED}), True])
    assert value == [1, "a", 1.5, [1, 2], (1, "y"), {"k": 1}, True]
    assert [type(v) for v in value] == [int, str, float, list, tuple, dict, bool]
    assert type(next(iter(value[5]))) is str and type(value[5]["k"]) is int


def test_bridge_normalizes_string_subclass_keys_of_plain_dicts_recursively():
    value = normalized({Text("x"): 1, "y": {Text("z"): [Pairs({Text("w"): Color.RED})]}})
    assert value == {"x": 1, "y": {"z": [{"w": 1}]}}
    assert all(type(k) is str for k in value) and type(next(iter(value["y"]))) is str
    for bad in ({1: "int key"}, {Text("a"): 1, "b": {(1,): 2}}):
        with pytest.raises(wire.WireError):
            normalized(bad)


def test_bridge_normalizes_numpy_string_keys():
    np = pytest.importorskip("numpy")
    value = normalized({np.str_("k"): np.int64(2), "n": {np.str_("m"): np.array([1])}})
    assert value == {"k": 2, "n": {"m": [1]}} and all(type(k) is str for k in value)
    # Equal keys have already coalesced during Python dict construction, before the bridge runs.
    coalesced = {np.str_("k"): 1, "k": 2}
    assert len(coalesced) == 1 and normalized(coalesced) == {"k": 2}

    class Distinct(np.str_):
        def __hash__(self):
            return id(self)

        def __eq__(self, other):
            return self is other

    colliding = {Distinct("k"): 1, Distinct("k"): 2}
    assert len(colliding) == 2  # both keys reach normalization, where they become the same string
    with pytest.raises(wire.WireError):
        normalized(colliding)


def test_bridge_refuses_colliding_keys_and_unsupported_values():
    class Same(str):
        def __hash__(self):
            return id(self)

        def __eq__(self, other):
            return other is self

    with pytest.raises(wire.WireError):
        normalized({Same("k"): 1, Same("k"): 2})
    for bad in ({1, 2}, object(), b"x", 1j, float("nan"), 2**64, range(3), (x for x in [1])):
        with pytest.raises(wire.WireError):
            normalized(bad)


def test_bridge_normalizes_numpy_values():
    np = pytest.importorskip("numpy")
    value = normalized([np.int64(3), np.float64(2.5), np.bool_(True), np.array([[1, 2], [3, 4]], dtype=np.int32),
                        np.array([0.5]), np.str_("s"), {"k": np.int8(1)}, np.array(7)])
    assert value == [3, 2.5, True, [[1, 2], [3, 4]], [0.5], "s", {"k": 1}, 7]
    assert [type(v) for v in value] == [int, float, bool, list, list, str, dict, int]
    for bad in (np.array([1 + 2j]), np.float64("nan"), np.array([np.inf]), np.uint64(2**63)):
        with pytest.raises(wire.WireError):
            normalized(bad)


def run_bridge(tmp_path, source: str, request: bytes, *, from_file=False):
    """The bridge as a script with a trusted, benign solution of this test's own."""
    solution = tmp_path / "solution.py"
    solution.write_text(textwrap.dedent(source))
    script = Path(bridge.__file__)
    argv = [sys.executable, "-I", "-B", str(script), str(solution)]
    if from_file:
        (tmp_path / "request.json").write_bytes(request)
        argv.append(str(tmp_path / "request.json"))
    return subprocess.run(argv, input=b"" if from_file else request, capture_output=True, timeout=60, cwd=tmp_path)


def test_bridge_reads_the_request_from_its_file_like_the_container_does(tmp_path):
    result = run_bridge(tmp_path, """
        import sys
        def solve(a):
            assert sys.stdin.read() == ""  # stdin is /dev/null by then
            return {"k": a}
    """, wire.encode_request(CID, [7]), from_file=True)
    assert wire.parse_response(result.stdout, CID) == {"k": 7}


CID = "0123456789abcdef0123456789abcdef"


def test_bridge_keeps_prints_and_child_output_off_the_response_channel(tmp_path):
    result = run_bridge(tmp_path, """
        import os, subprocess, sys
        print("imported")
        def solve(a, b):
            print("debug", a)
            sys.stdout.write("more\\n")
            sys.stdout.flush()
            os.write(1, b"fd one\\n")
            subprocess.run([sys.executable, "-c", "print('child')"], check=True)
            return [a + b, (b,)]
    """, wire.encode_request(CID, [2, 3]))
    assert wire.parse_response(result.stdout, CID) == [5, (3,)]
    for text in (b"imported", b"debug 2", b"more", b"fd one", b"child"):
        assert text in result.stderr


@pytest.mark.parametrize("source", [
    "def solve(a, b):\n    raise ValueError('no')\n",
    "def solve(a, b):\n    raise SystemExit(0)\n",
    "def solve(a, b):\n    return {1, 2}\n",
    "x = (\n",
    "solve = 5\n",
])
def test_bridge_writes_no_response_when_the_candidate_fails(tmp_path, source):
    result = run_bridge(tmp_path, source, wire.encode_request(CID, [2, 3]))
    assert result.stdout == b"" and b"bridge: no response" in result.stderr


def test_bridge_refuses_a_bad_request_before_loading_the_solution(tmp_path):
    result = run_bridge(tmp_path, "print('loaded')\ndef solve():\n    return 1\n", b'{"schema":"x"}')
    assert result.stdout == b"" and b"loaded" not in result.stderr and b"unreadable request" in result.stderr


# --- the Docker adapter's control flow against a fake engine ----------------------------------------

IMAGE = "sha256:" + "a" * 64
CONTAINER_ID = "c" * 64


class FakeEngine:
    """Plays `docker` management calls. `docker start -a` becomes a benign local program of this file's own
    that gets the mounted request file's host path, so no candidate and no Docker are involved."""

    def __init__(self, program: str, *, create="ok", started=True, removable=True, oom=False, inspect_error=False):
        self.program, self.create, self.started, self.removable = program, create, started, removable
        self.oom, self.inspect_error = oom, inspect_error
        self.calls, self.procs, self.removed, self.request_dirs = [], [], set(), []

    def docker(self, *args, input=None, timeout=None):
        self.calls.append(args)
        target = args[-1]
        if args[0] == "create":
            mounts = [args[i + 1] for i, a in enumerate(args) if a == "--mount"]
            self.request_dirs.append(Path(mounts[1].split("source=")[1].split(",target=")[0]))
            if self.create == "timeout":
                raise subprocess.TimeoutExpired(args, timeout or 1)
            if self.create == "fail":
                return subprocess.CompletedProcess(args, 125, b"", b"Error response from daemon")
            if self.create == "garbage":
                return subprocess.CompletedProcess(args, 0, b"maybe\n", b"")
            return subprocess.CompletedProcess(args, 0, CONTAINER_ID.encode() + b"\n", b"")
        if args[0] == "kill":
            for proc in self.procs:
                proc.kill()
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if args[0] == "rm":
            if self.removable:
                self.removed.add(target)
            return subprocess.CompletedProcess(args, 0 if self.removable else 1, b"", b"")
        if args[:2] == ("container", "inspect"):
            if target in self.removed:
                if self.inspect_error:
                    raise OSError("engine went away")
                return subprocess.CompletedProcess(args, 1, b"", b"Error: No such container: " + target.encode())
            state = {"StartedAt": "2026-12-10T00:00:00Z" if self.started else "0001-01-01T00:00:00Z",
                     "OOMKilled": self.oom}
            return subprocess.CompletedProcess(args, 0, json.dumps(state).encode(), b"")
        raise AssertionError(f"unexpected docker call {args}")


@pytest.fixture
def engine(monkeypatch, tmp_path):
    real = subprocess.Popen

    def make(program, limits=nd.Limits(wall_sec=2), **kw):
        fake = FakeEngine(program, **kw)
        monkeypatch.setattr(nd, "_docker", fake.docker)
        journal = []

        def popen(args, **kwargs):
            assert args[:3] == ["docker", "start", "-a"] and args[3] == CONTAINER_ID
            assert journal[-1][0] == "created"  # only an acknowledged container is started
            request = fake.request_dirs[-1] / nd.REQUEST_NAME
            proc = real([sys.executable, "-I", "-c", textwrap.dedent(fake.program), str(request)], **kwargs)
            fake.procs.append(proc)
            return proc

        monkeypatch.setattr(nd.subprocess, "Popen", popen)
        work = tmp_path / "work"
        work.mkdir(exist_ok=True)
        stage = nd.Stage(work, SOLUTION)
        sandbox = nd.DockerSandbox(IMAGE, stage, limits, lambda event, name: journal.append((event, name)))
        return fake, sandbox, journal
    return make


ECHO = """
    import sys
    request = open(sys.argv[1], "rb").read()
    sys.stderr.write("diag\\n")
    sys.stdout.buffer.write(request)
"""


def events(journal):
    return [event for event, _ in journal]


def test_adapter_returns_the_channel_bytes_and_confirms_removal(engine):
    fake, sandbox, journal = engine(ECHO)
    request = wire.encode_request(CID, [1])
    result = sandbox(request)
    assert result == nv.Invocation(started=True, response=request, diagnostics=b"diag\n")
    name = journal[0][1]
    assert journal == [("planned", name), ("created", name), ("removed", name)] and nd.CONTAINER.match(name)
    assert ("rm", "-f", CONTAINER_ID) in fake.calls
    assert not fake.request_dirs[0].exists() and all(p.poll() is not None for p in fake.procs)
    assert os.listdir(sandbox.stage.dir.parent) == [sandbox.stage.dir.name]  # the request dir is gone


def test_adapter_kills_at_the_wall_deadline(engine):
    fake, sandbox, journal = engine("import time\nwhile True: time.sleep(1)\n")
    result = sandbox(wire.encode_request(CID, [1]))
    assert result.timed_out and result.response is None and result.started
    assert ("kill", CONTAINER_ID) in fake.calls and events(journal)[-1] == "removed"


def test_adapter_stops_on_response_overflow_and_bounds_diagnostics(engine):
    fake, sandbox, journal = engine("""
        import os
        os.write(2, b"e" * (1 << 20))
        while True:
            os.write(1, b"x" * 65536)
    """)
    result = sandbox(wire.encode_request(CID, [1]))
    assert result.response_overflow and result.response is None and not result.timed_out
    assert len(result.diagnostics) == nv.MAX_CASE_DIAGNOSTICS and result.diagnostics_truncated


def test_adapter_reports_runtime_state_not_candidate_claims(engine):
    fake, sandbox, _ = engine("import sys\nsys.exit(0)\n", started=False)
    assert sandbox(wire.encode_request(CID, [1])).started is False
    fake, sandbox, _ = engine("import sys\nsys.exit(137)\n", oom=True)
    result = sandbox(wire.encode_request(CID, [1]))
    assert result.oom_killed and result.response is None and result.started


def test_adapter_raises_cleanup_uncertain_when_removal_is_not_confirmed(engine):
    fake, sandbox, journal = engine(ECHO, removable=False)
    with pytest.raises(nd.CleanupUncertain):
        sandbox(wire.encode_request(CID, [1]))
    assert events(journal) == ["planned", "created", "uncertain"]


def test_adapter_holds_when_the_engine_fails_while_confirming_removal(engine):
    fake, sandbox, journal = engine(ECHO, inspect_error=True)
    with pytest.raises(nd.CleanupUncertain):
        sandbox(wire.encode_request(CID, [1]))
    assert events(journal) == ["planned", "created", "uncertain"]


@pytest.mark.parametrize("create", ["timeout", "fail", "garbage"])
def test_an_unacknowledged_create_is_never_reported_removed(engine, create):
    """The daemon may still create the container after the client gave up: a later 'no such container'
    proves nothing, so the case ends with CleanupUncertain and the name is held."""
    fake, sandbox, journal = engine(ECHO, create=create)
    with pytest.raises(nd.CleanupUncertain) as raised:
        sandbox(wire.encode_request(CID, [1]))
    name = journal[0][1]
    assert journal == [("planned", name), ("uncertain", name)] and raised.value.name == name
    assert ("rm", "-f", name) in fake.calls and fake.procs == []  # best-effort removal by name; never started
    assert not fake.request_dirs[0].exists()


def test_a_failure_after_the_attach_started_still_reaps_and_removes(engine, monkeypatch):
    fake, sandbox, journal = engine("import time\ntime.sleep(60)\n")
    real_start = nd._Drain.start
    starts = []

    def start(self):
        starts.append(self)
        if len(starts) == 2:
            raise RuntimeError("cannot start the second reader")
        real_start(self)

    monkeypatch.setattr(nd._Drain, "start", start)
    with pytest.raises(RuntimeError, match="second reader"):
        sandbox(wire.encode_request(CID, [1]))
    assert len(fake.procs) == 1 and fake.procs[0].poll() is not None  # the attach client was reaped
    assert ("kill", CONTAINER_ID) in fake.calls and events(journal) == ["planned", "created", "removed"]
    assert not starts[0].is_alive()


def test_adapter_refuses_a_changed_stage(engine):
    fake, sandbox, journal = engine(ECHO)
    path = sandbox.stage.dir / nd.SOLUTION_NAME
    os.chmod(sandbox.stage.dir, 0o755)
    os.chmod(path, 0o644)
    path.write_bytes(b"def solve(*a): return 1\n")
    with pytest.raises(nd.RuntimeFailure):
        sandbox(wire.encode_request(CID, [1]))
    assert journal == [] and fake.calls == []  # nothing was planned or created


def test_stage_is_one_read_only_file_and_is_removed(tmp_path):
    stage = nd.Stage(tmp_path, SOLUTION)
    stage.check()
    assert os.listdir(stage.dir) == ["solution.py"] and (stage.dir / "solution.py").read_bytes() == SOLUTION
    assert oct(os.stat(stage.dir).st_mode & 0o777) == "0o555"
    os.chmod(stage.dir, 0o755)
    (stage.dir / "extra.py").write_text("")
    with pytest.raises(nd.RuntimeFailure):
        stage.check()
    stage.remove()
    assert not stage.dir.exists()
    with pytest.raises(ValueError):
        nd.Stage(tmp_path, b"x" * (nv.MAX_SOLUTION_BYTES + 1))


def test_container_arguments_are_fixed_and_hardened(tmp_path):
    stage = nd.Stage(tmp_path, SOLUTION)
    request_dir = tmp_path / "request-x"
    argv = nd.DockerSandbox(IMAGE, stage).argv("gymhub-nv-" + "1" * 32, request_dir)
    assert argv[:2] == ["docker", "create"] and all(type(a) is str for a in argv)

    def flags(name):
        return [argv[i + 1] for i, a in enumerate(argv) if a == name]

    assert flags("--network") == ["none"] and flags("--user") == ["65534:65534"] and flags("--cap-drop") == ["ALL"]
    assert flags("--security-opt") == ["no-new-privileges"] and "--read-only" in argv
    assert flags("--memory") == flags("--memory-swap") == ["256m"] and flags("--pids-limit") == ["64"]
    assert flags("--log-driver") == ["none"] and flags("--pull") == ["never"] and flags("--ipc") == ["private"]
    assert flags("--ulimit") == ["cpu=10:10", "nofile=64:64", "core=0:0"]
    assert flags("--tmpfs") == ["/tmp:rw,nosuid,nodev,noexec,size=16m,mode=1777"]
    assert flags("--mount") == [f"type=bind,source={stage.dir},target=/submission,readonly",
                                f"type=bind,source={request_dir},target=/request,readonly"]
    assert flags("--entrypoint") == [nd.PYTHON]
    assert argv[argv.index(IMAGE):] == [IMAGE, "-I", "-B", "/opt/gymhub-native/bridge.py", "/submission/solution.py",
                                        "/request/request.json"]
    for banned in ("-v", "--volume", "--privileged", "--cap-add", "--pid", "--device", "--env", "-e", "--rm",
                   "-i", "--interactive", "--security-opt=seccomp=unconfined", "--userns", "--init"):
        assert banned not in argv
    assert not any("docker.sock" in a or "seccomp" in a for a in argv)
    for bad in ("busybox:latest", "sha256:abc", "repo@sha256:" + "a" * 64):
        with pytest.raises(ValueError):
            nd.DockerSandbox(bad, stage)
    with pytest.raises(ValueError):
        nd.DockerSandbox(IMAGE, stage).argv("other-name", request_dir)


@pytest.mark.parametrize("bad", [
    {"wall_sec": 31}, {"wall_sec": 0}, {"wall_sec": True}, {"wall_sec": float("nan")}, {"wall_sec": float("inf")},
    {"wall_sec": "5"}, {"cpu_sec": True}, {"cpu_sec": 2.5}, {"cpu_sec": 31}, {"memory_mb": 8}, {"memory_mb": 256.0},
    {"memory_mb": True}, {"pids": 100000}, {"pids": 64.0}, {"tmpfs_mb": False}, {"nofile": 8}, {"cpus": "1; rm"},
    {"cpus": "8.99"}, {"cpus": "8.5"}, {"cpus": "0"}, {"cpus": "9"}, {"cpus": 1},
])
def test_limits_refuse_wrong_types_and_out_of_range_values(bad):
    with pytest.raises(ValueError):
        nd.Limits(**bad)


def test_limits_accept_their_bounds():
    nd.Limits(wall_sec=30, cpu_sec=30, memory_mb=4096, pids=1024, tmpfs_mb=256, nofile=1024, cpus="8.00")
    nd.Limits(wall_sec=0.5, cpu_sec=1, memory_mb=64, pids=8, tmpfs_mb=1, nofile=16, cpus="7.99")


def test_the_required_docker_harness_fails_instead_of_skipping():
    sys.path.insert(0, str(ROOT / "tests"))
    try:
        import test_native_verifier_docker as harness
    finally:
        sys.path.remove(str(ROOT / "tests"))
    with pytest.raises(pytest.fail.Exception, match="Docker engine"):
        harness.require_or_skip(["a Docker engine"], required=True)
    with pytest.raises(pytest.skip.Exception):
        harness.require_or_skip(["a Docker engine"], required=False)
    harness.require_or_skip([], required=True)


def test_the_build_context_is_three_files_with_no_repository_content():
    files = nd.context_files()
    assert sorted(files) == ["Dockerfile", "bridge.py", "wire.py"]
    for name in ("bridge.py", "wire.py"):
        assert b"import gymhub" not in files[name] and b"from gymhub" not in files[name] and b"gymkit" not in files[name]
    dockerfile = files["Dockerfile"].decode()
    assert f"numpy=={nd.NUMPY_VERSION}" in dockerfile and "USER 65534:65534" in dockerfile
    assert [line.split()[0] for line in dockerfile.splitlines() if line and not line.startswith(" ")] == \
        ["FROM", "RUN", "COPY", "RUN", "USER", "WORKDIR"]


def test_preflight_refuses_without_seccomp_or_a_local_image(monkeypatch):
    answers = {}

    def docker(*args, input=None, timeout=None):
        return answers[args[0]]

    monkeypatch.setattr(nd, "_docker", docker)
    ok_image = subprocess.CompletedProcess((), 0, IMAGE.encode() + b"\n", b"")
    for options, image, good in [
        (["name=seccomp,profile=builtin", "name=cgroupns"], ok_image, True),
        (["name=apparmor"], ok_image, False),
        (["name=seccomp,profile=unconfined"], ok_image, False),
        (["name=seccomp,profile=builtin"], subprocess.CompletedProcess((), 1, b"", b"no such image"), False),
    ]:
        answers["info"] = subprocess.CompletedProcess((), 0, json.dumps(options).encode(), b"")
        answers["image"] = image
        if good:
            assert nd.preflight(IMAGE)["security_options"] == sorted(options)
        else:
            with pytest.raises(nd.RuntimeFailure):
                nd.preflight(IMAGE)
    with pytest.raises(nd.RuntimeFailure):
        nd.preflight("python:3.12-slim")


def test_an_engine_failure_during_a_case_is_infra_error(qualified, monkeypatch, tmp_path):
    monkeypatch.setattr(nd, "preflight", lambda image: {})

    def broken(self, request):
        raise nd.RuntimeFailure("engine down")

    monkeypatch.setattr(nd.DockerSandbox, "__call__", broken)
    work = tmp_path / "work"
    work.mkdir()
    verdict = nd.verify_in_docker(qualified, SOLUTION, image=IMAGE, workdir=work, budget=BUDGET)
    assert verdict.evidence["status"] == "infra_error" and verdict.evidence["stop"]["reason"] == "runtime_unavailable"
    assert list(work.iterdir()) == []  # the stage is removed


# --- the versioned profile manifest ----------------------------------------------------------------

PROFILE_ARGS = dict(gyms_revision="f" * 40, harness_revision="a" * 40,
                    candidate_image="ghcr.io/example/candidate@sha256:" + "1" * 64,
                    verifier_image="ghcr.io/example/verifier@sha256:" + "2" * 64, architecture="amd64")


def profile(gym, qualified, **kw):
    args = {**PROFILE_ARGS, "case_set_digest": qualified.case_set_digest, "case_count": qualified.count, **kw}
    return n.profile_manifest(packages.load(gym), "shortest", "python", **args)


def test_profile_manifest_is_pinned_and_differs_from_schema_1(gym, qualified):
    task = profile(gym, qualified)
    assert c.task_id(task) == FIXTURE["task_id"]
    assert task["verifier"]["config_digest"] == FIXTURE["config_digest"]
    assert task["environment"]["image"] == PROFILE_ARGS["candidate_image"]
    assert task["verifier"]["image"] == PROFILE_ARGS["verifier_image"]
    assert task["verifier"]["harness"] == "gymhub-native-verifier" and task["environment"]["resources"]["gpus"] == 0
    old = n.manifest(packages.load(gym), "shortest", "python", gyms_revision="f" * 40, harness_revision="a" * 40,
                     image=PROFILE_ARGS["verifier_image"], architecture="amd64")
    assert c.task_id(old) != c.task_id(task) and old["verifier"]["config_digest"] != task["verifier"]["config_digest"]
    config = FIXTURE["config"]
    built = n.profile_grading_config(
        lang="python", file="solution.py", gym_requires={}, harness_revision="a" * 40,
        candidate_image=PROFILE_ARGS["candidate_image"], case_set_digest=qualified.case_set_digest, case_count=6,
        case_wall_sec=10, overhead_sec=120, candidate_memory_mb=256, verify_sec=600, memory_mb=4096)
    assert built == config and c.digest(built) == FIXTURE["config_digest"]
    assert config["schema"] == 2 and config["mode"] == "functional" and config["denominator_rule"] == "all-starts@1"
    assert n.profile_config(task, config) == config
    for bad in ({**config, "denominator_rule": "exclude-infra@1"}, {**config, "case_count": 7}, {**config, "schema": 1}):
        with pytest.raises(c.ContractError):
            n.profile_config(task, bad)
    with pytest.raises(c.ContractError):
        n.profile_config(old, config)


def rebind(task, config, **changes):
    """`task` with its config digest pointing at `config` (as a forger would), plus envelope changes."""
    value = json.loads(json.dumps(task))
    value["verifier"]["config_digest"] = c.digest(config)
    for path, item in changes.items():
        target = value
        *parents, last = path.split(".")
        for part in parents:
            target = target[part]
        target[last] = item
    return value


def without(mapping, key):
    return {k: v for k, v in mapping.items() if k != key}


CONFIG = FIXTURE["config"]


@pytest.mark.parametrize("config", [
    {"schema": 2, "kind": "native_grading", "profile": nv.PROFILE, "denominator_rule": "all-starts@1",
     "candidate_image": CONFIG["candidate_image"]},
    {**CONFIG, "mode": "benchmark"},
    {**CONFIG, "profile": "native-cpu-functional@2"},
    {**CONFIG, "isolation": "none"},
    {**CONFIG, "runtime": "gpu_gym"},
    {**CONFIG, "extra": 1},
    without(CONFIG, "limits"),
    without(CONFIG, "isolation"),
    {**CONFIG, "limits": {**CONFIG["limits"], "max_depth": 64}},
    {**CONFIG, "limits": {**CONFIG["limits"], "extra": 1}},
    {**CONFIG, "limits": without(CONFIG["limits"], "max_nodes")},
    {**CONFIG, "limits": {**CONFIG["limits"], "case_wall_sec": 31}},
    {**CONFIG, "limits": {**CONFIG["limits"], "candidate_memory_mb": 8192}},
    {**CONFIG, "case_count": 100},  # 100 x 10 s + 120 s does not fit the task's 600 s
    {**CONFIG, "case_count": True},
    {**CONFIG, "file": "solution.cpp"},
    {**CONFIG, "gym_requires": {"gpu": True}},
    {**CONFIG, "harness_revision": "b" * 40},
    {**CONFIG, "lang": "cpp"},
    {**CONFIG, "candidate_image": "ghcr.io/example/other@sha256:" + "4" * 64},
    [CONFIG],
], ids=lambda value: "config")
def test_a_forged_config_with_its_digest_in_the_task_is_refused(gym, qualified, config):
    task = profile(gym, qualified)
    with pytest.raises(c.ContractError):
        n.profile_config(rebind(task, config) if type(config) is dict else task, config)


@pytest.mark.parametrize("change", [
    {"verifier.harness": "gymhub-gymkit"},
    {"verifier.revision": "b" * 40},
    {"verifier.image": "ghcr.io/example/other-name@sha256:" + "1" * 64},  # same content as the candidate
    {"environment.image": "ghcr.io/example/candidate@sha256:" + "5" * 64},
    {"environment.resources.gpus": 1},
    {"environment.limits.verify_sec": 100},
    {"environment.resources.memory_mb": 128},
    {"artifact.paths": ["other.py"]},
    {"artifact.max_bytes": 300_000},
    {"benchmark.instance_id": "demo/shortest/cpp"},
    {"benchmark.source": "elsewhere"},
])
def test_the_task_must_bind_what_the_config_says(gym, qualified, change):
    task = profile(gym, qualified)
    n.profile_config(rebind(task, CONFIG), CONFIG)  # the unchanged pair is accepted
    with pytest.raises(c.ContractError):
        n.profile_config(rebind(task, CONFIG, **change), CONFIG)


def test_existing_schema_1_exemplar_identities_are_unchanged():
    # The profile API is additive: the frozen schema-1 fixture is unchanged and still validates.
    assert [c.task_id(e["manifest"]) for e in EXEMPLARS] == [e["task_id"] for e in EXEMPLARS]
    assert EXEMPLARS[0]["task_id"] == "bt_79a91d38947b503b5999e8e219cc37645a7e0be5973d8148f348844e0282b707"


GYMS = ROOT / "gyms"


@pytest.mark.skipif(not (GYMS / "algo" / "gym.json").is_file(), reason="gyms/ not fetched (python -m gymhub.gymsfetch)")
def test_the_pinned_cpu_exemplar_qualifies_and_gets_a_new_identity():
    exemplar = FIXTURE["exemplar"]
    lock = json.loads((ROOT / "gyms.lock").read_text())["ref"]
    if lock != exemplar["gyms_revision"]:
        pytest.skip("gyms.lock moved since the exemplar's case set was pinned; requalify it")
    q = nv.qualify_gym(GYMS / "algo", "bellman_ford", "python")
    assert (q.count, q.case_set_digest) == (exemplar["case_count"], exemplar["case_set_digest"])
    starter = (GYMS / "algo" / "problems" / "bellman_ford" / "starter" / "solution.py").read_bytes()
    assert nv.is_starter(starter, q.starter)
    old = EXEMPLARS[0]["manifest"]
    task = n.profile_manifest(packages.load(GYMS / "algo"), "bellman_ford", "python", gyms_revision=lock,
                              harness_revision=old["verifier"]["revision"], candidate_image=PROFILE_ARGS["candidate_image"],
                              verifier_image=old["verifier"]["image"], architecture="amd64",
                              case_set_digest=q.case_set_digest, case_count=q.count)
    current = n.manifest(packages.load(GYMS / "algo"), "bellman_ford", "python", gyms_revision=lock,
                         harness_revision=old["verifier"]["revision"], image=old["verifier"]["image"],
                         architecture="amd64")
    # The historical schema-1 fixture remains immutable. The current gym revision has its own
    # source binding even when the native grader bytes and functional cases are unchanged.
    assert task["task_digest"] == old["task_digest"] and task["benchmark"] == current["benchmark"]
    assert c.task_id(task) != EXEMPLARS[0]["task_id"]


@pytest.mark.parametrize("change", [
    {"case_set_digest": "sha256:" + "0" * 64},
    {"case_count": 5},
    {"case_wall_sec": 5},
    {"overhead_sec": 100},
    {"candidate_memory_mb": 512},
    {"candidate_image": "ghcr.io/example/candidate2@sha256:" + "1" * 64},
    {"verifier_image": "ghcr.io/example/verifier@sha256:" + "3" * 64},
    {"architecture": "arm64"},
])
def test_every_profile_binding_changes_the_task_id(gym, qualified, change):
    assert c.task_id(profile(gym, qualified, **change)) != FIXTURE["task_id"]


@pytest.mark.parametrize("change, message", [
    ({"candidate_image": PROFILE_ARGS["verifier_image"]}, "must not be the verifier image"),
    ({"candidate_image": "registry.example/alias@" + PROFILE_ARGS["verifier_image"].split("@")[1]}, "same content digest"),
    ({"candidate_image": "python:3.12-slim"}, "pinned"),
    ({"case_set_digest": "abc"}, "invalid identity"),
    ({"case_count": 0}, "case_count"),
    ({"case_count": 257}, "case_count"),
    ({"case_wall_sec": 31}, "case_wall_sec"),
    ({"case_count": 60, "case_wall_sec": 10, "overhead_sec": 1}, "fit verify_sec"),
    ({"candidate_memory_mb": 8192}, "candidate_memory_mb"),
    ({"case_count": True}, "case_count"),
])
def test_bad_profile_inputs_are_refused(gym, qualified, change, message):
    with pytest.raises(c.ContractError, match=message):
        profile(gym, qualified, **change)


def test_profile_covers_python_cpu_gymkit_exercises_only(gym, qualified):
    with pytest.raises(c.ContractError, match="Python"):
        n.profile_manifest(packages.load(gym), "shortest", "cpp", **PROFILE_ARGS,
                           case_set_digest=qualified.case_set_digest, case_count=6)
    manifest = json.loads((gym / "gym.json").read_text())
    (gym / "gym.json").write_text(json.dumps({**manifest, "requires": {"gpu": True}}))
    with pytest.raises(c.ContractError, match="CPU gymkit"):
        profile(gym, qualified)
    (gym / "gym.json").write_text(json.dumps({**manifest, "runtime": "gpu_gym"}))
    with pytest.raises(c.ContractError, match="CPU gymkit"):
        profile(gym, qualified)


# Errors in trusted transport/journal bookkeeping must not leak a container or accept partial data.
def test_created_journal_failure_still_removes_acknowledged_container(engine):
    fake, sandbox, journal = engine(ECHO)
    def record(event, name):
        journal.append((event, name))
        if event == "created":
            raise ValueError("journal unavailable")
    sandbox.journal = record
    with pytest.raises(ValueError, match="journal unavailable"):
        sandbox(wire.encode_request(CID, [1]))
    assert ("rm", "-f", CONTAINER_ID) in fake.calls and not fake.procs
    assert events(journal) == ["planned", "created", "removed"]
    assert not fake.request_dirs[0].exists()


@pytest.mark.parametrize("create, removable", [("timeout", True), ("ok", False)])
def test_uncertain_journal_failure_cannot_replace_the_cleanup_hold(engine, create, removable):
    fake, sandbox, journal = engine(ECHO, create=create, removable=removable)
    def record(event, name):
        journal.append((event, name))
        if event == "uncertain":
            raise nd.RuntimeFailure("journal unavailable")
    sandbox.journal = record
    with pytest.raises(nd.CleanupUncertain) as raised:
        sandbox(wire.encode_request(CID, [1]))
    assert raised.value.name == journal[0][1]
    assert events(journal)[-1] == "uncertain" and "removed" not in events(journal)
    assert all(p.poll() is not None for p in fake.procs)


def test_reader_distinguishes_io_error_from_eof(monkeypatch):
    from types import SimpleNamespace
    stream = SimpleNamespace(fileno=lambda: -987)
    real_read = os.read
    chunks = [b"a complete-looking response"]
    def read(fd, size):
        if fd != -987:
            return real_read(fd, size)
        if chunks:
            return chunks.pop()
        raise OSError("stream failed before EOF")
    monkeypatch.setattr(nd.os, "read", read)
    drain = nd._Drain(stream, 100)
    drain.run()
    assert drain.read_failed and bytes(drain.data) == b"a complete-looking response"


def test_output_read_failure_refuses_bytes_and_still_cleans_up(engine, monkeypatch):
    fake, sandbox, journal = engine(ECHO)
    original = nd._Drain.run
    def read(self):
        original(self)
        self.read_failed = True  # complete-looking bytes are insufficient without a complete stream
    monkeypatch.setattr(nd._Drain, "run", read)
    with pytest.raises(nd.RuntimeFailure, match="read completely"):
        sandbox(wire.encode_request(CID, [1]))
    assert events(journal) == ["planned", "created", "removed"]
    assert ("rm", "-f", CONTAINER_ID) in fake.calls and all(p.poll() is not None for p in fake.procs)


def test_attempt_limit_refuses_a_request_before_dispatch(qualified, monkeypatch):
    monkeypatch.setattr(nv, "MAX_ATTEMPT_BYTES", 1)
    def forbidden(request):
        raise AssertionError("request beyond the attempt limit was sent")
    evidence = nv.verify(qualified, SOLUTION, forbidden, budget=BUDGET).evidence
    assert evidence["status"] == "failed" and evidence["stop"]["reason"] == "attempt_limit"
    assert evidence["coverage"] == {"planned": qualified.count, "attempted": 0, "passed": 0,
                                    "unexecuted": qualified.count}
