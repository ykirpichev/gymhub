"""Profile native-cpu-functional@2 without Docker: the grader slice, the worker's two operations, the
supervisor's classification and bookkeeping, the verifier container's lifecycle against a fake engine, and
the schema-3 configuration.

Task code here is this file's own synthetic, benign exercises; the worker runs them in this process only as
a stand-in for the verifier container (InProcessRunner). Nothing here is container evidence: loops, forks,
OOM and resource caps are tested in test_native_bounded_docker.py against a real engine.
"""

import hashlib
import json
import os
import subprocess
import sys
import textwrap
import threading
from pathlib import Path

import pytest

from gymhub import packages
from gymhub.envtasks.benchmarks import contracts as c
from gymhub.envtasks.benchmarks import native
from gymhub.envtasks.benchmarks import native_bounded as nb
from gymhub.envtasks.benchmarks import native_docker as nd
from gymhub.envtasks.benchmarks import native_slice as ns
from gymhub.envtasks.benchmarks import native_verifier as nv
from gymhub.envtasks.benchmarks.native_sandbox import frames, wire, worker

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "benchmarks" / "native-verifier-bounded-profile.json"
KEY = bytes(range(32))
OTHER_KEY = bytes(range(1, 33))
SLUG = "pairs"
PARAMS = ("a", "b")
STARTER = "def solve(a, b):\n    pass\n"
ALLOWANCES = dict(qualify_sec=60, compare_sec=30, case_wall_sec=10, container_sec=10, reserve_sec=60)
ROLES = dict(candidate={"memory_mb": 256, "pids": 64, "cpus": "1", "nofile": 64},
             verifier={"memory_mb": 512, "pids": 32, "cpus": "1", "nofile": 64})
CANDIDATE_ID, VERIFIER_ID = "sha256:" + "1" * 64, "sha256:" + "2" * 64
MANIFEST_ARGS = dict(gyms_revision="f" * 40, harness_revision="a" * 40,
                     candidate_image="ghcr.io/example/candidate@" + CANDIDATE_ID,
                     verifier_image="ghcr.io/example/verifier@" + VERIFIER_ID, architecture="amd64")

PROBLEM = """\
from gymkit.spec import Problem

def reference(a, b):
    return [a + b, a * b]

def functional_cases():
    return [{"a": i, "b": i + 1, "_name": "case %d" % i} for i in range(4)]

def build():
    return Problem(slug="pairs", title="Pairs", difficulty="easy", summary="Pairs.", params=["a", "b"],
                   reference=reference, functional_cases=functional_cases)
"""


def variant(old: str, new: str) -> str:
    assert old in PROBLEM
    return PROBLEM.replace(old, new)


def write_gym(root: Path, source: str = PROBLEM) -> Path:
    gym = root / "demo"
    problem = gym / "problems" / SLUG
    (problem / "starter").mkdir(parents=True)
    (gym / "gym.json").write_text(json.dumps({
        "id": "demo", "title": "Demo", "runtime": "gymkit",
        "langs": [{"id": "python", "file": "solution.py", "label": "Python", "editor": "python"}],
        "tracks": [{"name": "Basics", "exercises": [SLUG]}]}))
    (problem / "problem.json").write_text(json.dumps({"title": "Pairs", "difficulty": "easy",
                                                      "summary": "Pairs.", "kind": "code"}))
    (problem / "PROBLEM.md").write_text("# Pairs\n")
    (problem / "problem.py").write_text(source)
    (problem / "starter" / "solution.py").write_text(STARTER)
    return gym


@pytest.fixture(autouse=True)
def isolated_imports(monkeypatch):
    """The in-process stand-in imports task modules; keep sys.path and sys.modules as they were."""
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.delitem(sys.modules, "gymhub_native_task", raising=False)


@pytest.fixture
def work(tmp_path):
    path = tmp_path / "work"
    path.mkdir()
    return path


def staged(tmp_path, source=PROBLEM, key=KEY, params=PARAMS) -> ns.Slice:
    gym = write_gym(tmp_path / f"gym-{len(list(tmp_path.iterdir()))}", source)
    out = tmp_path / f"slices-{len(list(tmp_path.iterdir()))}"
    out.mkdir()
    return ns.snapshot(gym, SLUG, params, key, out)


def qualify_frame(grader: Path) -> dict:
    return worker.qualify(grader, frames.canonical({"schema": frames.QUALIFY_CONTROL, "profile": frames.PROFILE}))


# --- the grader slice -------------------------------------------------------------------------------

def test_the_slice_is_a_fixed_read_only_layout_bound_by_its_digest(tmp_path):
    s = staged(tmp_path)
    assert sorted(s.files) == ["case_set.key", "gym.json", "problems/pairs/problem.py", "role.json"]
    assert (s.dir / "case_set.key").read_bytes() == KEY
    assert frames.load_role((s.dir / "role.json").read_bytes()) == (SLUG, PARAMS)
    assert oct(os.stat(s.dir).st_mode & 0o777) == "0o555" and s.digest == "sha256:" + frames.slice_digest(s.files)
    again, rotated = staged(tmp_path), staged(tmp_path, key=OTHER_KEY)
    assert again.digest == s.digest and rotated.digest != s.digest  # key reuse reproduces; rotation rebinds
    s.remove()
    assert not s.dir.exists()


def _writable(s, relative):
    for parent in [s.dir, *[s.dir / p for p in ("problems", "problems/pairs")]]:
        os.chmod(parent, 0o755)
    path = s.dir / relative
    if path.exists():
        os.chmod(path, 0o644)
    return path


@pytest.mark.parametrize("tamper", ["none", "byte", "symlink", "hardlink", "extra", "missing", "writable",
                                    "dir-symlink"])
def test_the_slice_check_refuses_any_change(tmp_path, tamper):
    s = staged(tmp_path)
    path = _writable(s, "problems/pairs/problem.py")
    if tamper == "byte":
        path.write_text(PROBLEM.replace("a + b", "a - b"))
    elif tamper == "symlink":
        os.unlink(path)
        os.symlink(tmp_path / "elsewhere.py", path)
    elif tamper == "hardlink":
        os.link(path, tmp_path / "second-name")
    elif tamper == "extra":
        (s.dir / "problems" / "pairs" / "helper.py").write_text("")
    elif tamper == "missing":
        os.unlink(s.dir / "gym.json")
    elif tamper == "writable":
        pass  # the directories and file stay writable
    elif tamper == "dir-symlink":
        os.rename(s.dir / "problems", tmp_path / "moved")
        os.symlink(tmp_path / "moved", s.dir / "problems")
    if tamper != "writable":  # otherwise restore every mode, so only the tamper itself can be refused
        if path.exists() and not path.is_symlink():
            os.chmod(path, 0o444)
        for p in [s.dir / "problems" / "pairs", s.dir / "problems", s.dir]:
            if p.exists() and not p.is_symlink():
                os.chmod(p, 0o555)
    if tamper == "none":
        s.check()  # the control: restoring the modes alone leaves a valid slice
        return
    with pytest.raises(ns.SliceError):
        s.check()


def test_snapshot_refuses_links_traversal_and_ceilings(tmp_path):
    gym = write_gym(tmp_path)
    problem = gym / "problems" / SLUG / "problem.py"
    real = tmp_path / "real.py"
    real.write_text(PROBLEM)
    os.unlink(problem)
    os.symlink(real, problem)
    with pytest.raises(ns.SliceError):
        ns.snapshot(gym, SLUG, PARAMS, KEY, tmp_path)
    gym = write_gym(tmp_path / "second")
    for deps in (["../x.py"], ["x.txt"], ["problem.py"], ["a.py", "a.py"], [f"m{i}.py" for i in range(29)]):
        with pytest.raises(ns.SliceError):
            ns.snapshot(gym, SLUG, PARAMS, KEY, tmp_path, deps)
    with pytest.raises(ns.SliceError):
        ns.snapshot(gym, "../demo", PARAMS, KEY, tmp_path)
    with pytest.raises(ns.SliceError):
        ns.snapshot(gym, SLUG, PARAMS, KEY[:31], tmp_path)
    (gym / "problems" / SLUG / "problem.py").write_bytes(b"#" * ns.MAX_TOTAL_BYTES)
    with pytest.raises(ns.SliceError, match="ceiling"):
        ns.snapshot(gym, SLUG, PARAMS, KEY, tmp_path)


def test_the_grader_tree_sits_in_a_private_directory_whatever_the_workdir_mode(tmp_path):
    shared = tmp_path / "shared"
    shared.mkdir(mode=0o755)
    os.chmod(shared, 0o755)
    s = ns.snapshot(write_gym(tmp_path), SLUG, PARAMS, KEY, shared)
    assert s.dir.parent == s.owner and s.owner.parent == shared.resolve()
    assert oct(os.stat(s.owner).st_mode & 0o777) == "0o700"  # other users cannot reach the key below it
    assert oct(os.stat(s.dir).st_mode & 0o777) == "0o555"   # the mounted tree itself stays read-only
    os.chmod(s.owner, 0o755)
    with pytest.raises(ns.SliceError):
        s.check()  # a widened private parent is a changed slice


@pytest.mark.parametrize("failing", ["fsync", "fchmod", "chmod", "check"])
def test_a_failed_snapshot_leaves_nothing_behind(tmp_path, monkeypatch, failing):
    gym, work = write_gym(tmp_path), tmp_path / "work"
    work.mkdir()
    if failing == "check":
        monkeypatch.setattr(ns.Slice, "check", lambda self: (_ for _ in ()).throw(ns.SliceError("synthetic")))
    else:
        real = getattr(ns.os, failing)
        calls = []

        def fail_second(*args, **kwargs):
            calls.append(1)
            if len(calls) == 2:
                raise OSError("synthetic")
            return real(*args, **kwargs)
        monkeypatch.setattr(ns.os, failing, fail_second)
    with pytest.raises((OSError, ns.SliceError)):
        ns.snapshot(gym, SLUG, PARAMS, KEY, work)
    monkeypatch.undo()
    assert list(work.iterdir()) == []


def test_removal_never_follows_a_link_out_of_the_owned_tree(tmp_path):
    s = staged(tmp_path)
    outside = tmp_path / "outside"
    (outside / "inner").mkdir(parents=True)
    os.chmod(outside / "inner", 0o500)
    os.chmod(outside, 0o500)
    os.chmod(s.dir, 0o700)
    os.chmod(s.dir / "problems", 0o700)
    os.chmod(s.dir / "problems" / "pairs", 0o700)
    os.rename(s.dir / "problems" / "pairs", tmp_path / "moved")
    os.symlink(outside, s.dir / "problems" / "pairs")      # a directory link inside the tree
    os.symlink(outside / "inner", s.dir / "gym-link")       # and one at the top
    try:
        with pytest.raises(ns.SliceError):
            s.check()
        s.remove()
        assert not s.owner.exists()
        assert oct(outside.stat().st_mode & 0o777) == "0o500" and oct((outside / "inner").stat().st_mode & 0o777) == "0o500"
    finally:
        os.chmod(outside, 0o700)
        os.chmod(outside / "inner", 0o700)
        os.chmod(tmp_path / "moved", 0o700)


def test_an_owned_path_replaced_by_a_link_is_unlinked_not_followed(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    (target / "keep").write_text("x")
    owned = tmp_path / "owned"
    os.symlink(target, owned)
    ns.remove_tree(owned)
    assert not owned.exists() and not owned.is_symlink() and (target / "keep").read_text() == "x"


def test_the_source_must_be_singly_linked_and_the_gym_directory_not_a_link(tmp_path):
    gym = write_gym(tmp_path / "a")
    os.link(gym / "problems" / SLUG / "problem.py", tmp_path / "second-name.py")
    with pytest.raises(ns.SliceError):
        ns.snapshot(gym, SLUG, PARAMS, KEY, tmp_path)
    real = write_gym(tmp_path / "b")
    os.symlink(real, tmp_path / "gym-link")
    with pytest.raises(ns.SliceError):
        ns.snapshot(tmp_path / "gym-link", SLUG, PARAMS, KEY, tmp_path)
    assert list(tmp_path.glob("slice-*")) == []


@pytest.mark.parametrize("manifest", [{"runtime": "gymkit", "path": "/elsewhere"}, {"runtime": "gpu_gym"}, []])
def test_the_worker_ends_without_a_frame_on_a_gym_json_that_names_a_path(tmp_path, manifest):
    gym = write_gym(tmp_path)
    (gym / "gym.json").write_text(json.dumps(manifest))
    s = ns.snapshot(gym, SLUG, PARAMS, KEY, tmp_path)
    with pytest.raises(frames.FrameError):  # main() exits without a frame: the host sees verifier_unavailable
        qualify_frame(s.dir)


def test_reviewed_dependencies_are_staged_and_importable(tmp_path):
    gym = write_gym(tmp_path, variant("from gymkit.spec import Problem", "from gymkit.spec import Problem\nfrom helper import twice"))
    (gym / "problems" / SLUG / "helper.py").write_text("def twice(x):\n    return 2 * x\n")
    s = ns.snapshot(gym, SLUG, PARAMS, KEY, tmp_path, ["helper.py"])
    assert "problems/pairs/helper.py" in s.files
    assert qualify_frame(s.dir)["status"] == "qualified"


# --- qualify ----------------------------------------------------------------------------------------

def test_qualify_binds_the_whole_case_set_deterministically(tmp_path):
    s = staged(tmp_path)
    frame = frames.qualify_result(qualify_frame(s.dir))
    assert frame["status"] == "qualified" and frame["count"] == "4" and frame["params"] == ["a", "b"]
    assert frame["root"] == frames.root(PARAMS, frame["cases"])
    assert frame["cases"][1]["args"] == [wire.encode_value(1), wire.encode_value(2)]
    assert qualify_frame(staged(tmp_path).dir)["root"] == frame["root"]
    assert qualify_frame(staged(tmp_path, key=OTHER_KEY).dir)["root"] != frame["root"]
    changed_name = staged(tmp_path, variant('"case %d"', '"other %d"'))  # a field only the comparator sees
    assert qualify_frame(changed_name.dir)["root"] != frame["root"]
    data = frames.canonical(frame)
    assert all(word not in data for word in (b'"expected"', b'"case"', KEY.hex().encode()))


NEVER = "def never(got, want, case):\n    raise AssertionError('no')\n\n"


@pytest.mark.parametrize("source, params, reason", [
    (variant("functional_cases=functional_cases)", "functional_cases=functional_cases, call=lambda m, a: 1)"),
     PARAMS, "call_hook"),
    (PROBLEM, ("a", "c"), "case_shape"),
    (variant('"b": i + 1, ', ""), PARAMS, "case_shape"),
    (variant("for i in range(4)]", "for i in range(0)]"), PARAMS, "case_count"),
    (variant("for i in range(4)]", "for i in range(257)]"), PARAMS, "case_count"),
    (variant('"_name": "case %d" % i', '"_name": {i}'), PARAMS, "unsupported_value"),
    (variant("return [a + b, a * b]", "return {a, b}"), PARAMS, "unsupported_value"),
    (variant("from gymkit.spec import Problem", "import random\nfrom gymkit.spec import Problem").replace(
        '"_name": "case %d" % i', '"_name": random.random()'), PARAMS, "nondeterministic"),
    (variant("    return [{", "    raise ValueError('boom')\n    return [{"), PARAMS, "generator_fault"),
    (variant("    return [a + b, a * b]", "    raise KeyboardInterrupt"), PARAMS, "reference_fault"),
    (variant("def build", NEVER + "def build").replace("functional_cases=functional_cases)",
                                                      "functional_cases=functional_cases, compare=never)"),
     PARAMS, "self_check_failed"),
    (variant("def build", "raise ImportError('x')\ndef build"), PARAMS, "generator_fault"),
], ids=["call-hook", "params", "missing-param", "no-cases", "too-many-cases", "unsupported-case",
        "unsupported-answer", "nondeterministic", "generator", "reference-interrupt", "self-check", "import"])
def test_qualify_refusals(tmp_path, source, params, reason):
    frame = qualify_frame(staged(tmp_path, source, params=params).dir)
    assert frames.qualify_result(frame) == {"schema": frames.QUALIFY_RESULT, "status": "refused", "reason": reason}


def _traffic_cases(size: int) -> int:
    """The largest case count whose correct path keeps every reservation (computed with the codec here)."""
    used, count = 0, 0
    while True:
        req = len(wire.encode_request("0" * 32, ["x" * size, 0]))
        resp = len(wire.encode_response("0" * 32, "x" * size))
        if used + req + wire.MAX_MESSAGE_BYTES > frames.MAX_ATTEMPT_BYTES or count == frames.MAX_CASES:
            return count
        used += req + resp
        count += 1


@pytest.mark.parametrize("extra, status", [(0, "qualified"), (1, "refused")])
def test_qualify_applies_the_dispatch_reservation_at_its_boundary(tmp_path, extra, status):
    size = 60_000
    count = _traffic_cases(size) + extra
    source = variant("return [a + b, a * b]", "return a").replace(
        '[{"a": i, "b": i + 1, "_name": "case %d" % i} for i in range(4)]',
        f'[{{"a": "x" * {size}, "b": i}} for i in range({count})]')
    frame = qualify_frame(staged(tmp_path, source).dir)
    assert frame["status"] == status and frame.get("reason", "traffic_limit") == "traffic_limit"
    assert count < frames.MAX_CASES  # the boundary is the reservation, not the case count


# --- compare ----------------------------------------------------------------------------------------

class Case:
    """One compare invocation built the way the supervisor builds it, with hooks to make it hostile."""

    def __init__(self, grader: Path, frame: dict, index: int, value=None, response=None):
        self.grader, self.frame, self.index = grader, frame, index
        self.case_id = "0123456789abcdef0123456789abcdef"
        args = [wire.decode_value(n) for n in frame["cases"][index]["args"]]
        self.request = wire.encode_request(self.case_id, args)
        self.response = response if response is not None else wire.encode_response(self.case_id, value)
        self.root = frame["root"]
        self.control = {"schema": frames.COMPARE_CONTROL, "index": str(index), "case_id": self.case_id,
                        "count": frame["count"], "root": frame["root"],
                        "cases": [{"input": e["input"], "leaf": e["leaf"]} for e in frame["cases"]],
                        "request_sha256": hashlib.sha256(self.request).hexdigest(),
                        "response_sha256": hashlib.sha256(self.response).hexdigest()}

    def run(self, argv_index=None, root=None):
        control = frames.canonical(self.control)
        result = worker.compare(self.grader, self.index if argv_index is None else argv_index, root or self.root,
                                control, self.request, self.response)
        frames.compare_result(result)
        assert result["control_sha256"] == hashlib.sha256(control).hexdigest()
        return result["status"], result["reason"]


@pytest.fixture
def pair(tmp_path):
    s = staged(tmp_path)
    return s, frames.qualify_result(qualify_frame(s.dir))


def test_compare_verdicts_on_well_formed_responses(pair):
    s, frame = pair
    assert Case(s.dir, frame, 2, [5, 6]).run() == ("passed", "none")
    assert Case(s.dir, frame, 2, (5, 6)).run() == ("passed", "none")
    assert Case(s.dir, frame, 2, [5, 7]).run() == ("failed", "mismatch")
    assert Case(s.dir, frame, 2, {"x": 1}).run() == ("failed", "mismatch")
    assert Case(s.dir, frame, 2, response=b"").run() == ("failed", "no_response")
    assert Case(s.dir, frame, 2, response=b"not json").run() == ("failed", "malformed_response")
    other = wire.encode_response("f" * 32, [5, 6])  # another case's id
    assert Case(s.dir, frame, 2, response=other).run() == ("failed", "malformed_response")


def test_a_comparator_keyboard_interrupt_is_a_failed_case_and_a_reference_one_is_infra(tmp_path):
    raising = variant("def build", "def cmp(got, want, case):\n    raise KeyboardInterrupt\n\ndef build").replace(
        "functional_cases=functional_cases)", "functional_cases=functional_cases, compare=cmp)")
    # Qualification refuses a comparator that rejects the reference's own value, so stage the raising
    # comparator only for compare (a test-only swap of a qualified slice; production re-hashes the slice).
    s = staged(tmp_path)
    frame = frames.qualify_result(qualify_frame(s.dir))
    swapped = staged(tmp_path, raising)
    assert Case(swapped.dir, frame, 0, [1, 0]).run() == ("failed", "comparator_exception")
    reference = staged(tmp_path, variant("    return [a + b, a * b]", "    raise KeyboardInterrupt"))
    assert Case(reference.dir, frame, 0, [1, 0]).run() == ("infra_error", "reference_fault")


def _hostile(case: Case, how: str):
    control = case.control
    if how == "edited-leaf":
        control["cases"][3]["leaf"] = "0" * 64
    elif how == "edited-input":
        control["cases"][0]["input"] = "0" * 64
    elif how == "swapped-leaves":
        control["cases"][0]["leaf"], control["cases"][1]["leaf"] = control["cases"][1]["leaf"], control["cases"][0]["leaf"]
    elif how == "wrong-count":
        control["count"] = "3"
        control["cases"] = control["cases"][:3]
    elif how == "wrong-root":
        control["root"] = "0" * 64
    elif how == "wrong-index":  # in range, with distinct arguments: the request no longer matches
        control["index"] = "1"
    elif how == "request-args":
        case.request = wire.encode_request(case.case_id, [9, 9])
        control["request_sha256"] = hashlib.sha256(case.request).hexdigest()
    elif how == "request-case-id":
        case.request = wire.encode_request("f" * 32, [2, 3])
        control["request_sha256"] = hashlib.sha256(case.request).hexdigest()
    elif how == "request-hash":
        control["request_sha256"] = "0" * 64
    elif how == "response-hash":
        control["response_sha256"] = "0" * 64
    elif how == "malformed-control":
        control["extra"] = "x"


@pytest.mark.parametrize("how", ["edited-leaf", "edited-input", "swapped-leaves", "wrong-count", "wrong-root",
                                 "wrong-index", "request-args", "request-case-id", "request-hash", "response-hash",
                                 "malformed-control"])
def test_a_hostile_control_or_request_is_exactly_verifier_protocol(pair, how):
    s, frame = pair
    case = Case(s.dir, frame, 2, [5, 6])
    _hostile(case, how)
    argv_index = 1 if how == "wrong-index" else None
    assert case.run(argv_index=argv_index) == ("infra_error", "verifier_protocol")


def test_the_separately_bound_root_and_index_decide_before_the_control(pair):
    s, frame = pair
    assert Case(s.dir, frame, 2, [5, 6]).run(root="0" * 64) == ("infra_error", "verifier_protocol")
    assert Case(s.dir, frame, 2, [5, 6]).run(argv_index=1) == ("infra_error", "verifier_protocol")


@pytest.mark.parametrize("source", [
    variant("return [a + b, a * b]", "return [a + b, a * b + (a == 2)]"),    # reference changed, inputs fixed
    variant("return [a + b, a * b]", "return [a + b, a * b + (a == 3)]"),    # another case's reference changed
    variant('"_name": "case %d" % i', '"_name": "case %d!" % i'),             # a comparator-only field
    variant("for i in range(4)]", "for i in range(5)]"),                      # the generator's count
], ids=["this-leaf", "other-leaf-not-reverified", "whole-case-input", "count"])
def test_drift_is_case_set_drift_after_a_valid_control(tmp_path, pair, source):
    s, frame = pair
    swapped = staged(tmp_path, source)  # a test-only swap: production refuses a changed slice before any worker
    result = Case(swapped.dir, frame, 2, [5, 6]).run()
    if "a == 3" in source:
        # Case 3's leaf is trusted as frozen in this operation: no drift is claimed for case 2. The
        # attempt's recheck reruns the whole set and catches it (see the supervisor test below).
        assert result == ("passed", "none")
    else:
        assert result == ("infra_error", "case_set_drift")


# --- the supervisor, with an in-process stand-in for both containers ----------------------------------

def solve_pairs(a, b):
    return [a + b, a * b]


class InProcessRunner:
    """Stands in for both roles: the candidate is this file's own benign function, the verifier is
    worker.py called in this process. It journals one name per 'container' like the real lifecycle."""

    def __init__(self, solve=solve_pairs, journal=None, cancel=None):
        self.solve, self.journal, self.cancel = solve, journal, cancel
        self.calls: list[str] = []
        self.candidate_hook = self.verifier_hook = None
        self.count = 0

    def _name(self):
        self.count += 1
        return f"gymhub-nv-{self.count:032x}"

    def _life(self, body):
        name = self._name()
        self.journal("planned", name)
        self.journal("created", name)
        try:
            return body()
        finally:
            self.journal("removed", name)

    def candidate(self, request: bytes) -> nv.Invocation:
        self.calls.append("candidate")

        def body():
            case_id, args = wire.parse_request(request)  # test-side stand-in for the candidate's bridge
            response = wire.encode_response(case_id, self.solve(*args))
            result = nv.Invocation(started=True, response=response, diagnostics=b"diag")
            return self.candidate_hook(result) if self.candidate_hook else result
        return self._life(body)

    def verifier(self, op, dirs, tail, wall, cap) -> nd.VerifierRun:
        self.calls.append(op)
        assert set(dirs) == set(nd.VERIFIER_MOUNTS[op]) and wall in (ALLOWANCES["qualify_sec"], ALLOWANCES["compare_sec"])

        def body():
            control = (Path(dirs["control"]) / "control.json").read_bytes()
            if op == "qualify":
                frame = worker.qualify(Path(dirs["grader"]), control)
            else:
                frame = worker.compare(Path(dirs["grader"]), int(tail[0]), tail[1], control,
                                       (Path(dirs["request"]) / "request.json").read_bytes(),
                                       (Path(dirs["response"]) / "response.bin").read_bytes())
            run = nd.VerifierRun(started=True, frame=frames.canonical(frame), frame_overflow=False, timed_out=False,
                                 oom_killed=False, exit_code=0, diagnostic_bytes=7, cancelled=False)
            return self.verifier_hook(op, run) if self.verifier_hook else run
        return self._life(body)


def configure(tmp_path, source=PROBLEM):
    """A frozen @2 binding for the synthetic gym, qualified offline through the in-process stand-in. The
    manifest stores only the configuration's digest; the configuration is built with the same arguments."""
    gym = write_gym(tmp_path / "gym", source)
    runner = InProcessRunner(journal=lambda e, n: None)
    q = nb.qualify_offline(gym, slug=SLUG, params=PARAMS, key=KEY, workdir=tmp_path, verifier_image=VERIFIER_ID,
                           allowances=nb.Allowances(**ALLOWANCES), roles=nb.Roles(**ROLES), runner=runner)
    assert runner.calls == ["qualify"] and list(tmp_path.glob("slice-*")) == []
    binding = dict(params=list(PARAMS), case_set_digest="sha256:" + q.root, case_count=q.count,
                   slice_digest=q.slice_digest, allowances=ALLOWANCES, roles=ROLES)
    task = native.bounded_profile_manifest(packages.load(gym), SLUG, "python", **MANIFEST_ARGS, **binding)
    config = native.bounded_grading_config(
        slug=SLUG, lang="python", file="solution.py", dependencies=[], gym_requires={},
        harness_revision=MANIFEST_ARGS["harness_revision"], candidate_image=MANIFEST_ARGS["candidate_image"],
        verifier_image=MANIFEST_ARGS["verifier_image"], starter_sha256=hashlib.sha256(STARTER.encode()).hexdigest(),
        verify_sec=900, memory_mb=4096, storage_mb=2048, **binding)
    return gym, task, config, nb.Frozen.from_config(config, candidate_image_id=CANDIDATE_ID,
                                                    verifier_image_id=VERIFIER_ID)


@pytest.fixture
def frozen(tmp_path):
    gym, task, config, f = configure(tmp_path)
    work = tmp_path / "attempts"
    work.mkdir()
    return gym, task, config, f, work


def attempt(frozen, solution: str, runner: InProcessRunner, journal=None, clock=None, cls=nb.Attempt):
    gym, _, _, f, work = frozen
    record = journal or (lambda e, n: None)
    attempt = cls(f, gym_dir=gym, key=KEY, solution=textwrap.dedent(solution).encode(),
                  starter=STARTER.encode(), workdir=work, journal=record,
                  runner_factory=lambda fz, stage, owner, cancel, setup_sec: _bind(runner, owner, cancel),
                  **({"clock": clock} if clock else {}))
    return attempt


def _bind(runner, owner, cancel):
    runner.journal, runner.cancel = owner, cancel
    return runner


CORRECT = "def solve(a, b):\n    return [a + b, a * b]\n"


def test_a_correct_attempt_passes_with_public_safe_evidence(frozen):
    runner = InProcessRunner()
    verdict = attempt(frozen, CORRECT, runner).run()
    assert verdict.evidence["status"] == "passed" and verdict.evidence["reward"] == {"numerator": 1, "denominator": 1}
    assert verdict.evidence["coverage"] == {"planned": 4, "attempted": 4, "passed": 4, "unexecuted": 0}
    assert verdict.evidence["case_set_digest"] == "sha256:" + frozen[3].root
    assert runner.calls == ["qualify"] + ["candidate", "compare"] * 4
    text = json.dumps(verdict.evidence)
    assert "leaf" not in text and KEY.hex() not in text and "input" not in text
    assert verdict.accounting["verifier_diagnostic_bytes"] == 7 * 5 and verdict.diagnostics == (b"diag",) * 4
    assert verdict.accounting["stored_bytes_peak"] <= nb.STORAGE_CAP_BYTES
    assert list(frozen[4].iterdir()) == []  # slice, stage and every operation directory removed


def test_wrong_answers_fail_at_the_first_case(frozen):
    runner = InProcessRunner(solve=lambda a, b: [a + b, 0])
    evidence = attempt(frozen, "def solve(a, b):\n    return [a + b, 0]\n", runner).run().evidence
    assert evidence["status"] == "failed" and evidence["stop"] == {"index": 1, "reason": "mismatch"}
    assert evidence["coverage"] == {"planned": 4, "attempted": 2, "passed": 1, "unexecuted": 2}


def test_the_unchanged_starter_fails_statically_without_any_container(frozen):
    runner = InProcessRunner()
    evidence = attempt(frozen, STARTER, runner).run().evidence
    assert evidence["stop"] == {"index": None, "reason": "unchanged_starter"} and runner.calls == []


def test_a_starter_that_is_not_the_configurations_is_refused(frozen):
    gym, _, _, f, work = frozen
    with pytest.raises(nb.BindingError):
        nb.Attempt(f, gym_dir=gym, key=KEY, solution=CORRECT.encode(), starter=b"other", workdir=work)


@pytest.mark.parametrize("field, reason", [("timed_out", "time_limit"), ("oom_killed", "memory_limit"),
                                           ("response_overflow", "response_limit")])
def test_candidate_limit_violations_fail_even_with_a_correct_answer(frozen, field, reason):
    runner = InProcessRunner()
    runner.candidate_hook = lambda result: nv.Invocation(**{**result.__dict__, field: True})
    evidence = attempt(frozen, CORRECT, runner).run().evidence
    assert evidence["status"] == "failed" and evidence["stop"] == {"index": 0, "reason": reason}
    assert runner.calls == ["qualify", "candidate"]


@pytest.mark.parametrize("change, reason", [
    ({"oom_killed": True}, "verifier_unavailable"), ({"timed_out": True}, "verifier_unavailable"),
    ({"exit_code": 70}, "verifier_unavailable"), ({"started": None}, "verifier_unavailable"),
    ({"frame": b""}, "verifier_unavailable"), ({"frame": None, "frame_overflow": True}, "verifier_protocol"),
    ({"frame": b'{"schema":1}'}, "verifier_protocol"),
], ids=["oom", "timeout", "exit", "not-started", "no-frame", "overflow", "malformed"])
def test_an_observed_verifier_failure_is_infra_even_with_a_complete_frame(frozen, change, reason):
    runner = InProcessRunner()
    runner.verifier_hook = lambda op, run: nd.VerifierRun(**{**run.__dict__, **change}) if op == "compare" else run
    evidence = attempt(frozen, CORRECT, runner).run().evidence
    assert evidence["status"] == "infra_error" and evidence["reward"] is None
    assert evidence["stop"] == {"index": 0, "reason": reason}
    assert evidence["coverage"] == {"planned": 4, "attempted": 1, "passed": 0, "unexecuted": 3}


def test_a_compare_reply_must_echo_the_exact_index_and_control(frozen):
    runner = InProcessRunner()

    def forged(op, run):
        if op != "compare":
            return run
        frame = json.loads(run.frame)
        frame["control_sha256"] = "0" * 64
        return nd.VerifierRun(**{**run.__dict__, "frame": frames.canonical(frame)})
    runner.verifier_hook = forged
    assert attempt(frozen, CORRECT, runner).run().evidence["stop"]["reason"] == "verifier_protocol"


def test_a_recheck_with_another_root_or_refusal_is_infra(frozen):
    gym, *_ = frozen
    runner = InProcessRunner()
    os.chmod(gym / "problems" / SLUG / "problem.py", 0o644)
    (gym / "problems" / SLUG / "problem.py").write_text(variant("return [a + b, a * b]", "return [a + b, a * b + 1]"))
    evidence = attempt(frozen, CORRECT, runner).run().evidence
    # The pinned source changed: the snapshot's digest no longer matches, so nothing runs.
    assert evidence["stop"] == {"index": None, "reason": "verifier_unavailable"} and runner.calls == []


class SeamAttempt(nb.Attempt):
    """Test-only seam: skips ONLY the slice re-hash so a changed reference reaches the worker. Production
    staging refuses such a change before any container (the test above)."""

    swap = None

    def check_slice(self):
        if self.swap is not None and self.swap[0](self):
            path = self.slice.dir / "problems" / SLUG / "problem.py"
            os.chmod(path.parent, 0o755)
            os.chmod(path, 0o644)
            path.write_text(self.swap[1])
            self.swap = None


def test_drift_through_the_test_seam_is_case_set_drift(frozen):
    runner = InProcessRunner()
    seam = attempt(frozen, CORRECT, runner, cls=SeamAttempt)
    changed = variant("return [a + b, a * b]", "return [a + b, a * b + (a == 1)]")
    seam.swap = (lambda a: runner.calls.count("compare") == 1, changed)  # after case 0's compare
    evidence = seam.run().evidence
    assert evidence["stop"] == {"index": 1, "reason": "case_set_drift"} and evidence["status"] == "infra_error"
    recheck = attempt(frozen, CORRECT, InProcessRunner(), cls=SeamAttempt)
    recheck.swap = (lambda a: True, variant("return [a + b, a * b]", "return [a + b, a * b + (a == 3)]"))
    assert recheck.run().evidence["stop"] == {"index": None, "reason": "case_set_drift"}
    fault = attempt(frozen, CORRECT, InProcessRunner(), cls=SeamAttempt)
    fault.swap = (lambda a: True, variant("    return [{", "    raise ValueError('x')\n    return [{"))
    assert fault.run().evidence["stop"] == {"index": None, "reason": "reference_fault"}


def test_a_changed_artifact_or_slice_between_operations_is_infra(frozen):
    runner = InProcessRunner()
    a = attempt(frozen, CORRECT, runner)

    def after_first(result):
        os.chmod(a.stage.dir, 0o755)
        os.chmod(a.stage.dir / "solution.py", 0o644)
        (a.stage.dir / "solution.py").write_text("changed")
        return result
    runner.candidate_hook = after_first
    assert a.run().evidence["stop"] == {"index": 1, "reason": "runtime_unavailable"}
    runner = InProcessRunner()
    b = attempt(frozen, CORRECT, runner)

    def touch_slice(result):
        os.chmod(b.slice.dir, 0o755)
        (b.slice.dir / "extra").write_text("")
        return result
    runner.candidate_hook = touch_slice
    assert b.run().evidence["stop"] == {"index": 0, "reason": "verifier_unavailable"}


@pytest.mark.parametrize("prefix", ["control", "request", "response"])
def test_a_failed_operation_write_leaves_nothing_unowned(frozen, monkeypatch, prefix):
    """The compare's three files are written and owned one at a time; a failure on any of them leaves no
    directory outside the attempt's cleanup: the attempt is infrastructure after its start."""
    real, seen = nd._read_only_dir, []

    def failing(root, name_prefix, name, data):
        seen.append(name_prefix)
        if name_prefix == prefix and seen.count("control") >= (2 if prefix == "control" else 1):
            real(root, name_prefix, name, data)  # a partial write, then the failure
            raise OSError("synthetic disk failure")
        return real(root, name_prefix, name, data)
    monkeypatch.setattr(nd, "_read_only_dir", failing)
    evidence = attempt(frozen, CORRECT, InProcessRunner()).run().evidence
    assert evidence["status"] == "infra_error" and evidence["stop"] == {"index": 0, "reason": "runtime_unavailable"}
    assert list(frozen[4].iterdir()) == []


@pytest.mark.parametrize("step", ["control", "runner"])
def test_offline_qualification_owns_its_files_through_every_setup_failure(tmp_path, monkeypatch, step):
    gym = write_gym(tmp_path / "gym")
    work = tmp_path / "work"
    work.mkdir()
    if step == "control":
        monkeypatch.setattr(nd, "_read_only_dir", lambda *a: (_ for _ in ()).throw(OSError("synthetic")))
    else:
        monkeypatch.setattr(nd, "preflight", lambda image, deadline=None: None)
        monkeypatch.setattr(nb, "DockerRunner", lambda **kw: (_ for _ in ()).throw(RuntimeError("synthetic")))
    with pytest.raises(nb.QualificationRefused):
        nb.qualify_offline(gym, slug=SLUG, params=PARAMS, key=KEY, workdir=work, verifier_image=VERIFIER_ID,
                           allowances=nb.Allowances(**ALLOWANCES), roles=nb.Roles(**ROLES))
    assert list(work.iterdir()) == []


def test_the_real_entry_points_run_the_engine_preflight_before_any_container(frozen, tmp_path, monkeypatch):
    checked = []

    def refuse(image, deadline=None):
        checked.append((image, deadline))
        raise nd.RuntimeFailure("the engine's default seccomp profile is unconfined")
    monkeypatch.setattr(nd, "preflight", refuse)
    monkeypatch.setattr(nd, "_docker", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no container")))
    gym, _, _, f, work = frozen
    clock = Clock()
    a = nb.Attempt(f, gym_dir=gym, key=KEY, solution=CORRECT.encode(), starter=STARTER.encode(), workdir=work,
                   clock=clock)  # the default runner factory: the real engine path
    evidence = a.run().evidence
    assert evidence["status"] == "infra_error" and evidence["stop"] == {"index": None, "reason": "runtime_unavailable"}
    (image, deadline), = checked
    assert image == CANDIDATE_ID and deadline is not None and list(work.iterdir()) == []
    checked.clear()
    with pytest.raises(nb.QualificationRefused) as raised:
        nb.qualify_offline(gym, slug=SLUG, params=PARAMS, key=KEY, workdir=work, verifier_image=VERIFIER_ID,
                           allowances=nb.Allowances(**ALLOWANCES), roles=nb.Roles(**ROLES))
    assert raised.value.reason == "verifier_unavailable" and checked[0][0] == VERIFIER_ID and checked[0][1]
    assert list(work.iterdir()) == []


def test_the_preflight_uses_only_the_slack_before_the_recheck(frozen, monkeypatch):
    """A binding with no slack before the recheck's full allowance gives the preflight no time: it refuses
    rather than eat the window."""
    seen = []

    def record(image, deadline=None):
        seen.append(deadline)
    monkeypatch.setattr(nd, "preflight", record)
    monkeypatch.setattr(nb, "DockerRunner", lambda **kw: InProcessRunner(journal=kw["journal"]))
    gym, _, _, f, work = frozen
    before = nd.time.monotonic()
    evidence = nb.Attempt(f, gym_dir=gym, key=KEY, solution=CORRECT.encode(), starter=STARTER.encode(),
                          workdir=work).run().evidence
    assert evidence["status"] == "passed"
    assert len(seen) == 2 and all(d <= nd.time.monotonic() + f.allowances.container_sec for d in seen)
    assert all(d >= before for d in seen)
    monkeypatch.undo()  # the real preflight again
    monkeypatch.setattr(nd, "_docker", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no engine call")))
    with pytest.raises(nb._Infra) as raised:  # no slack left: no management call is even started
        nb.docker_runner(f, None, lambda e, n: None, threading.Event(), setup_sec=0)
    assert raised.value.reason == "runtime_unavailable"


def test_the_dispatch_reservation_refuses_before_sending(frozen, monkeypatch):
    """The worker applies the same reservation, so a qualified set never trips it; lower the host's ceiling
    after the recheck (both share one module in this process) to reach the host's own check."""
    runner = InProcessRunner()

    def lower(op, run):
        if op == "qualify":
            monkeypatch.setattr(frames, "MAX_ATTEMPT_BYTES", wire.MAX_MESSAGE_BYTES + 200)
        return run
    runner.verifier_hook = lower
    evidence = attempt(frozen, CORRECT, runner).run().evidence
    assert evidence["status"] == "failed" and evidence["stop"]["reason"] == "attempt_limit"
    assert runner.calls.count("candidate") == evidence["coverage"]["attempted"] < 4


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def test_window_exhaustion_before_an_operation_is_infra_and_no_allowance_shrinks(frozen):
    clock, runner = Clock(), InProcessRunner()

    def slow(result):
        clock.now += 750  # trusted overhead ate the window: the compare's full allowance no longer fits
        return result
    runner.candidate_hook = slow
    evidence = attempt(frozen, CORRECT, runner, clock=clock).run().evidence
    assert evidence["stop"] == {"index": 0, "reason": "window_exhausted"} and runner.calls == ["qualify", "candidate"]


def test_impossible_budgets_are_refused_before_launch(tmp_path):
    allowances = nb.Allowances(**ALLOWANCES)
    roles = nb.Roles(**ROLES)
    assert allowances.total(4) == 60 + 4 * 40 + 9 * 10 + 60
    nb.check_budget(allowances, roles, 4, verify_sec=allowances.total(4), memory_mb=4096, storage_mb=2048, cpus=1)
    with pytest.raises(nb.BindingError, match="verify_sec"):
        nb.check_budget(allowances, roles, 4, verify_sec=allowances.total(4) - 1, memory_mb=4096, storage_mb=2048,
                        cpus=1)
    with pytest.raises(nb.BindingError, match="memory"):
        nb.check_budget(allowances, roles, 4, verify_sec=900, memory_mb=512 + nb.SUPERVISOR_MEMORY_MB - 1,
                        storage_mb=2048, cpus=1)
    with pytest.raises(nb.BindingError, match="storage"):
        nb.check_budget(allowances, roles, 4, verify_sec=900, memory_mb=4096, storage_mb=100, cpus=1)
    wide = nb.Roles(candidate=ROLES["candidate"], verifier={**ROLES["verifier"], "cpus": "1.5"})
    with pytest.raises(nb.BindingError, match="CPU"):
        nb.check_budget(allowances, wide, 4, verify_sec=900, memory_mb=4096, storage_mb=2048, cpus=1)
    nb.check_budget(allowances, wide, 4, verify_sec=900, memory_mb=4096, storage_mb=2048, cpus=2)
    for bad in ({**ALLOWANCES, "case_wall_sec": 31}, {**ALLOWANCES, "qualify_sec": 0}, {**ALLOWANCES, "compare_sec": 1.5}):
        with pytest.raises(nb.BindingError):
            nb.Allowances(**bad)
    for bad in ({**ROLES["verifier"], "memory_mb": 8192}, {**ROLES["verifier"], "cpus": "9"},
                {**ROLES["verifier"], "mounts": []}):
        with pytest.raises(nb.BindingError):
            nb.Roles(candidate=ROLES["candidate"], verifier=bad)


def test_cancellation_discards_late_results_and_records_no_outcome(frozen):
    events = []
    runner = InProcessRunner()
    a = attempt(frozen, CORRECT, runner, journal=lambda e, n: events.append(e))

    def cancel_then_answer(result):
        a.cancel()  # the supervisor cancels while the container runs; its complete answer arrives late
        return result
    runner.candidate_hook = cancel_then_answer
    with pytest.raises(nb.AttemptCancelled):
        a.run()
    assert runner.calls == ["qualify", "candidate"] and events.count("planned") == events.count("removed") == 2
    runner = InProcessRunner()
    b = attempt(frozen, CORRECT, runner)
    runner.verifier_hook = lambda op, run: (b.cancel(), run)[1] if op == "compare" else run
    with pytest.raises(nb.AttemptCancelled):
        b.run()
    assert runner.calls == ["qualify", "candidate", "compare"] and list(frozen[4].iterdir()) == []


def test_cleanup_uncertainty_outranks_the_verdict_and_retains_what_it_needs(frozen):
    def failing_removed(event, name):
        if event == "removed":
            raise RuntimeError("journal unavailable")
    with pytest.raises(nd.CleanupUncertain) as raised:
        attempt(frozen, CORRECT, InProcessRunner(), journal=failing_removed).run()
    assert raised.value.retained and all(p.exists() for p in raised.value.retained)
    runner = InProcessRunner()

    def held(op, run):
        if op == "compare":
            raise nd.CleanupUncertain("gymhub-nv-" + "e" * 32)
        return run
    runner.verifier_hook = held
    with pytest.raises(nd.CleanupUncertain) as raised:
        attempt(frozen, CORRECT, runner).run()
    [root] = raised.value.retained  # the attempt's private directory, everything it owns still inside
    assert root.name.startswith("attempt-") and oct(root.stat().st_mode & 0o777) == "0o700"
    kept = {p.name.split("-")[0] for p in root.iterdir()}
    assert {"slice", "stage", "control", "request", "response"} <= kept
    nb.native_slice.remove_tree(root)


def test_cleanup_uncertainty_outranks_cancellation_and_a_cleanup_fault(frozen, monkeypatch):
    runner = InProcessRunner()
    a = attempt(frozen, CORRECT, runner)

    def held(op, run):
        if op == "compare":
            a.cancel()  # and from here on nothing owned can be removed either
            monkeypatch.setattr(nb.native_slice, "remove_tree", lambda path: (_ for _ in ()).throw(OSError("busy")))
            raise nd.CleanupUncertain("gymhub-nv-" + "e" * 32)
        return run
    runner.verifier_hook = held
    with pytest.raises(nd.CleanupUncertain) as raised:
        a.run()
    monkeypatch.undo()
    [root] = raised.value.retained
    nb.native_slice.remove_tree(root)


def test_files_that_cannot_be_removed_end_without_an_outcome_and_are_named(frozen, monkeypatch):
    real = nb.native_slice.remove_tree

    def refuse_root(path):
        if Path(path).name.startswith("attempt-"):
            raise OSError("busy")
        real(path)
    monkeypatch.setattr(nb.native_slice, "remove_tree", refuse_root)
    with pytest.raises(nb.CleanupIncomplete) as raised:
        attempt(frozen, CORRECT, InProcessRunner()).run()
    [root] = raised.value.retained
    assert root.exists()
    monkeypatch.undo()
    real(root)


def test_a_cancellation_before_the_start_or_during_the_final_cleanup_has_no_outcome(frozen):
    a = attempt(frozen, STARTER, InProcessRunner())
    a.cancel()
    with pytest.raises(nb.AttemptCancelled):
        a.run()
    runner = InProcessRunner()
    b = attempt(frozen, CORRECT, runner)
    cleanup = b._cleanup

    def cancel_during_cleanup():
        cleanup()
        b.cancel()
    b._cleanup = cancel_during_cleanup
    with pytest.raises(nb.AttemptCancelled):
        b.run()
    assert list(frozen[4].iterdir()) == []


def test_a_verdict_finished_after_the_window_is_never_published(frozen):
    clock, runner = Clock(), InProcessRunner()
    a = attempt(frozen, CORRECT, runner, clock=clock)
    cleanup = a._cleanup

    def slow_cleanup():
        cleanup()
        clock.now += 10_000  # the final cleanup ran past the attempt's window
    a._cleanup = slow_cleanup
    evidence = a.run().evidence
    assert evidence["status"] == "infra_error" and evidence["reward"] is None
    assert evidence["stop"] == {"index": None, "reason": "window_exhausted"}
    assert evidence["coverage"]["attempted"] == 4


def test_a_planned_journal_failure_holds_nothing(frozen):
    def refuse(event, name):
        if event == "planned":
            raise RuntimeError("journal down")
    runner = InProcessRunner()
    evidence = attempt(frozen, CORRECT, runner, journal=refuse).run().evidence
    assert evidence["stop"] == {"index": None, "reason": "verifier_unavailable"}


def test_offline_qualification_refuses_and_registers_nothing(tmp_path):
    gym = write_gym(tmp_path / "gym", variant("    return [{", "    raise ValueError('boom')\n    return [{"))
    with pytest.raises(nb.QualificationRefused) as raised:
        nb.qualify_offline(gym, slug=SLUG, params=PARAMS, key=KEY, workdir=tmp_path, verifier_image=VERIFIER_ID,
                           allowances=nb.Allowances(**ALLOWANCES), roles=nb.Roles(**ROLES),
                           runner=InProcessRunner(journal=lambda e, n: None))
    assert raised.value.reason == "generator_fault" and list(tmp_path.glob("slice-*")) == []


def test_the_host_supervisor_never_imports_task_code(tmp_path):
    """With a stand-in that returns canned frames (no worker), qualification and an attempt run entirely on
    plain data: no task module is ever loaded into this process."""
    s = staged(tmp_path)
    canned = frames.canonical(frames.qualify_result(qualify_frame(s.dir)))
    sys.modules.pop("gymhub_native_task", None)

    class Canned(InProcessRunner):
        def verifier(self, op, dirs, tail, wall, cap):
            return nd.VerifierRun(started=True, frame=canned, frame_overflow=False, timed_out=False, oom_killed=False,
                                  exit_code=0, diagnostic_bytes=0, cancelled=False)
    gym = write_gym(tmp_path / "other")
    q = nb.qualify_offline(gym, slug=SLUG, params=PARAMS, key=KEY, workdir=tmp_path, verifier_image=VERIFIER_ID,
                           allowances=nb.Allowances(**ALLOWANCES), roles=nb.Roles(**ROLES),
                           runner=Canned(journal=lambda e, n: None))
    assert q.count == 4 and "gymhub_native_task" not in sys.modules
    source = Path(nb.__file__).read_text() + Path(ns.__file__).read_text()
    assert "import worker" not in source and "gymkit" not in source and "parse_response" not in source


# --- the verifier container's lifecycle against a fake engine ------------------------------------------

CONTAINER_ID = "c" * 64


class FakeEngine:
    """Plays `docker` management calls; `docker start -a` becomes a benign local program of this file's own."""

    def __init__(self, program, *, create="ok", removable=True, state=None, slow=None):
        self.program, self.create, self.removable, self.slow = program, create, removable, slow
        self.state = state or {"StartedAt": "2026-12-10T00:00:00Z", "OOMKilled": False, "ExitCode": 0}
        self.calls, self.procs, self.removed, self.timeouts = [], [], set(), []

    def docker(self, *args, input=None, timeout=None):
        self.calls.append(args)
        self.timeouts.append(timeout)
        if self.slow and args[0] == self.slow:
            raise subprocess.TimeoutExpired(args, timeout)
        if args[0] == "create":
            if self.create == "timeout":
                raise subprocess.TimeoutExpired(args, timeout or 1)
            return subprocess.CompletedProcess(args, 0, CONTAINER_ID.encode() + b"\n", b"")
        if args[0] == "kill":
            for proc in self.procs:
                proc.kill()
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if args[0] == "rm":
            if self.removable:
                self.removed.add(args[-1])
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if args[:2] == ("container", "inspect"):
            if args[-1] in self.removed:
                return subprocess.CompletedProcess(args, 1, b"", b"Error: No such container: x")
            return subprocess.CompletedProcess(args, 0, json.dumps(self.state).encode(), b"")
        raise AssertionError(f"unexpected docker call {args}")


@pytest.fixture
def engine(monkeypatch, tmp_path):
    real = subprocess.Popen

    def make(program, **kw):
        fake = FakeEngine(program, **kw)
        monkeypatch.setattr(nd, "_docker", fake.docker)

        def popen(args, **kwargs):
            assert args[:3] == ["docker", "start", "-a"] and args[3] == CONTAINER_ID
            proc = real([sys.executable, "-I", "-c", textwrap.dedent(fake.program)], **kwargs)
            fake.procs.append(proc)
            return proc
        monkeypatch.setattr(nd.subprocess, "Popen", popen)
        journal = []
        box = nd.VerifierContainer(VERIFIER_ID, lambda e, n: journal.append(e), management_sec=5)
        dirs = {}
        for key in ("grader", "control", "request", "response"):
            dirs[key] = tmp_path / key
            dirs[key].mkdir(exist_ok=True)
        return fake, box, journal, dirs
    return make


LIMITS = nd.VerifierLimits(wall_sec=2, cpu_sec=2)
FRAME = 'import os\nos.write(2, b"noise" * 1000)\nos.write(1, b\'{"a":"b"}\')\n'


def test_the_verifier_role_is_fixed_and_hardened(engine):
    fake, box, journal, dirs = engine(FRAME)
    argv = box.argv("gymhub-nv-" + "1" * 32, "compare", dirs, ["3", "a" * 64], LIMITS)
    mounts = [argv[i + 1] for i, a in enumerate(argv) if a == "--mount"]
    assert [m.split("target=")[1] for m in mounts] == ["/grader,readonly", "/control,readonly", "/request,readonly",
                                                       "/response,readonly"]
    for flag in ("--read-only", "--cap-drop", "--network", "--pull", "--log-driver", "--security-opt",
                 "--pids-limit", "--memory-swap"):
        assert flag in argv
    assert argv[argv.index("--label") + 1] == "gymhub.native-verifier=verifier"
    assert argv[-9:] == ["--entrypoint", nd.PYTHON, VERIFIER_ID, "-I", "-B", "/opt/gymhub-verifier/worker.py",
                         "compare", "3", "a" * 64]
    with pytest.raises(ValueError):
        box.argv("gymhub-nv-" + "1" * 32, "qualify", dirs, [], LIMITS)  # compare's mounts for qualify
    with pytest.raises(ValueError):
        box.argv("gymhub-nv-" + "1" * 32, "compare", dirs, ["3", "../x"], LIMITS)
    with pytest.raises(ValueError):
        box.argv("gymhub-nv-" + "1" * 32, "shell", dirs, [], LIMITS)
    with pytest.raises(ValueError):
        nd.VerifierLimits(wall_sec=2, cpu_sec=2, tmpfs_mb=64)


def test_a_verifier_run_returns_the_frame_and_discards_diagnostics(engine):
    fake, box, journal, dirs = engine(FRAME)
    run = box("compare", dirs, ["0", "a" * 64], LIMITS, 1024)
    assert run.frame == b'{"a":"b"}' and run.diagnostic_bytes == 5000 and run.exit_code == 0 and run.started
    assert journal == ["planned", "created", "removed"] and all(t <= 5 + 2 for t in fake.timeouts)


def test_an_oversized_frame_stops_the_container(engine):
    fake, box, journal, dirs = engine("import os\nwhile True:\n    os.write(1, b'x' * 65536)\n")
    run = box("compare", dirs, ["0", "a" * 64], LIMITS, 1024)
    assert run.frame is None and run.frame_overflow and ("kill", CONTAINER_ID) in fake.calls


def test_the_verifier_wall_deadline_and_cancellation_stop_the_container(engine):
    fake, box, journal, dirs = engine("import time\ntime.sleep(60)\n")
    assert box("compare", dirs, ["0", "a" * 64], LIMITS, 1024).timed_out
    fake, box, journal, dirs = engine("import time\ntime.sleep(60)\n")
    box.cancel = threading.Event()
    threading.Timer(0.2, box.cancel.set).start()
    run = box("compare", dirs, ["0", "a" * 64], nd.VerifierLimits(wall_sec=30, cpu_sec=30), 1024)
    assert run.cancelled and not run.timed_out and journal[-1] == "removed"


@pytest.mark.parametrize("kw", [{"create": "timeout"}, {"removable": False}, {"slow": "rm"}])
def test_verifier_lifecycle_failures_hold_the_name(engine, kw):
    fake, box, journal, dirs = engine(FRAME, **kw)
    with pytest.raises(nd.CleanupUncertain):
        box("compare", dirs, ["0", "a" * 64], LIMITS, 1024)
    assert journal[-1] == "uncertain" and "removed" not in journal


class SimulatedTime:
    """A monotonic clock the fake engine advances: management calls 'take' simulated seconds, and a call
    given less than 10 ms of its deadline times out, as a real one would."""

    def __init__(self, fake, monkeypatch, costs):
        self.now, self.costs = 1000.0, costs
        monkeypatch.setattr(nd.time, "monotonic", lambda: self.now)
        real = fake.docker

        def docker(*args, input=None, timeout=None):
            if timeout is not None and timeout < 0.01:
                fake.calls.append(args)
                fake.timeouts.append(timeout)
                raise subprocess.TimeoutExpired(args, timeout)
            result = real(*args, input=input, timeout=timeout)
            self.now += self.costs.get(args[0] if args[0] != "container" else args[1], 0)
            return result
        monkeypatch.setattr(nd, "_docker", docker)


def test_a_slow_create_refuses_the_start_instead_of_overrunning_the_operation(engine, monkeypatch):
    """Wall 2 s, S 5 s: the operation's window is 7 s. A create that took 3 s leaves 4 s, less than the
    full wall plus the cleanup reserve (2 + 2.5): the worker never starts, the container is removed."""
    fake, box, journal, dirs = engine(FRAME)
    SimulatedTime(fake, monkeypatch, {"create": 3})
    started = []
    monkeypatch.setattr(nd.subprocess, "Popen", lambda *a, **k: started.append(a) or (_ for _ in ()).throw(
        AssertionError("must not start")))
    with pytest.raises(nd.RuntimeFailure):
        box("compare", dirs, ["0", "a" * 64], LIMITS, 1024)
    assert started == [] and journal == ["planned", "created", "removed"]
    fake, box, journal, dirs = engine(FRAME)
    SimulatedTime(fake, monkeypatch, {"create": 2})  # 5 s left: the full wall and the reserve still fit
    assert box("compare", dirs, ["0", "a" * 64], LIMITS, 1024).frame == b'{"a":"b"}'


def test_management_calls_share_one_deadline_and_cleanup_after_it_holds(engine, monkeypatch):
    fake, box, journal, dirs = engine(FRAME)
    SimulatedTime(fake, monkeypatch, {"create": 1, "inspect": 1, "rm": 1})
    box("compare", dirs, ["0", "a" * 64], LIMITS, 1024)
    # Each later call gets what is left of the same 7 s window, never a fresh allowance.
    assert fake.timeouts == sorted(fake.timeouts, reverse=True) and fake.timeouts[0] == 7
    assert sum(1 for t in fake.timeouts if t < 7) == len(fake.timeouts) - 1
    fake, box, journal, dirs = engine(FRAME)
    SimulatedTime(fake, monkeypatch, {"inspect": 100})  # the state query ate the window: cleanup has no time
    with pytest.raises(nd.CleanupUncertain):
        box("compare", dirs, ["0", "a" * 64], LIMITS, 1024)  # no late frame: the hold outranks it
    assert journal[-1] == "uncertain" and ("rm", "-f", CONTAINER_ID) in fake.calls


def test_the_frame_cap_and_tmpfs_are_fixed_by_the_role(engine):
    fake, box, journal, dirs = engine(FRAME)
    for op, cap in (("compare", frames.QUALIFY_RESULT_CAP), ("qualify", frames.COMPARE_RESULT_CAP)):
        with pytest.raises(ValueError):
            box(op, dirs if op == "compare" else {k: dirs[k] for k in ("grader", "control")},
                ["0", "a" * 64] if op == "compare" else [], LIMITS, cap)
    with pytest.raises(ValueError):
        nd.VerifierLimits(wall_sec=2, cpu_sec=2, tmpfs_mb=16.0)
    assert fake.calls == []


def test_the_verifier_build_context_holds_only_the_worker_codec_and_gymkit_grader_modules():
    files = nd.verifier_context_files()
    assert sorted(files) == ["Dockerfile", "frames.py", "gymkit/__init__.py", "gymkit/compare.py", "gymkit/spec.py",
                             "wire.py", "worker.py"]
    for name in ("frames.py", "wire.py", "worker.py"):
        assert b"import gymhub" not in files[name] and b"from gymhub" not in files[name]
    dockerfile = files["Dockerfile"].decode()
    assert f"numpy=={nd.NUMPY_VERSION}" in dockerfile and "USER 65534:65534" in dockerfile
    assert sorted(nd.context_files()) == ["Dockerfile", "bridge.py", "wire.py"]  # the candidate image is unchanged


# --- the schema-3 configuration --------------------------------------------------------------------------

def test_the_configuration_binds_everything_and_matches_the_fixture(frozen):
    gym, task, config, f, _ = frozen
    fixture = json.loads(FIXTURE.read_text())
    assert native.bounded_profile_config(task, config) == config
    assert config == fixture["config"] and c.digest(config) == fixture["config_digest"]
    assert c.task_id(task) == fixture["task_id"]
    assert config["slice_digest"] == fixture["slice_digest"] and config["case_set_digest"] == fixture["case_set_digest"]
    assert task["verifier"]["harness"] == native.BOUNDED_HARNESS and task["verifier"]["image"] == MANIFEST_ARGS["verifier_image"]
    assert f.root == config["case_set_digest"].split(":")[1] and f.params == PARAMS
    one = json.loads((ROOT / "tests" / "fixtures" / "benchmarks" / "native-verifier-profile.json").read_text())
    assert one["config"]["profile"] == "native-cpu-functional@1" and one["task_id"] != fixture["task_id"]


@pytest.mark.parametrize("change", [
    {"case_count": 5}, {"case_set_digest": "sha256:" + "0" * 64}, {"slice_digest": "sha256:" + "0" * 64},
    {"params": ["a"]}, {"params": ["b", "a"]}, {"starter_sha256": "0" * 64}, {"dependencies": ["x.py"]},
    {"slug": "other"}, {"profile": "native-cpu-functional@1"}, {"isolation": "linux-container-cpu@1"},
    {"denominator_rule": "exclude-infra@1"}, {"schema": 2}, {"limits": {}},
    {"allowances": {**ALLOWANCES, "compare_sec": 31}}, {"roles": {**ROLES, "verifier": {**ROLES["verifier"], "pids": 33}}},
    {"budget": {"verify_sec": 901, "memory_mb": 4096, "storage_mb": 2048}},
    {"verifier_image": "ghcr.io/example/other@sha256:" + "3" * 64}, {"extra": 1},
], ids=lambda change: next(iter(change)))
def test_a_tampered_configuration_is_refused(frozen, change):
    _, task, config, _, _ = frozen
    with pytest.raises(c.ContractError):
        native.bounded_profile_config(task, {**config, **change})


@pytest.mark.parametrize("change", [
    {"roles": {**ROLES, "verifier": {**ROLES["verifier"], "memory_mb": 8192}}},
    {"allowances": {**ALLOWANCES, "qualify_sec": 900}},
    {"verifier_image": "ghcr.io/example/same@" + CANDIDATE_ID},
    {"gym_requires": {"gpu": True}}, {"file": "solution.cpp"}, {"params": ["1a", "b"]}, {"case_count": 0},
], ids=["memory", "budget", "same-image", "gpu", "compiled", "param-name", "no-cases"])
def test_a_forged_but_self_consistent_unsupported_configuration_is_refused(frozen, change):
    """The attacker recomputes the digest and rebuilds the task around it: the rebuild still refuses."""
    gym, task, config, _, _ = frozen
    forged = {**config, **change}
    forged_task = json.loads(json.dumps(task))
    forged_task["verifier"]["config_digest"] = c.digest(forged)
    if "verifier_image" in change:
        forged_task["verifier"]["image"] = change["verifier_image"]
    with pytest.raises(c.ContractError):
        native.bounded_profile_config(forged_task, forged)


def test_the_task_must_bind_the_same_images_and_budget(frozen):
    _, task, config, _, _ = frozen
    for path, value in ((("environment", "image"), "ghcr.io/x@sha256:" + "4" * 64),
                        (("verifier", "image"), "ghcr.io/x@sha256:" + "4" * 64),
                        (("environment", "resources", "gpus"), 1),
                        (("environment", "limits", "verify_sec"), 899),
                        (("verifier", "harness"), native.PROFILE_HARNESS)):
        forged = json.loads(json.dumps(task))
        target = forged
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        with pytest.raises(c.ContractError):
            native.bounded_profile_config(forged, config)


def _forged(config, **change):
    return {**json.loads(json.dumps(config)), **change}


@pytest.mark.parametrize("change", [
    {"schema": 1}, {"isolation": "host"}, {"denominator_rule": "exclude-infra@1"}, {"limits": {}},
    {"profile": "native-cpu-functional@1"}, {"case_count": 0}, {"params": ["1a"]}, {"extra": True},
    {"budget": {"verify_sec": 900, "memory_mb": 4096, "storage_mb": 2048}},
    {"budget": {"verify_sec": 900, "memory_mb": 4096, "storage_mb": 2048, "cpus": "1"}},
    {"roles": {**ROLES, "verifier": {**ROLES["verifier"], "cpus": "2"}}},
], ids=lambda change: next(iter(change)) + ("-" + str(next(iter(change.values())))[:12]))
def test_from_config_validates_the_whole_configuration_itself(frozen, change):
    """No outside validator is called first: from_config alone refuses a forged configuration."""
    _, _, config, _, _ = frozen
    with pytest.raises(nb.BindingError):
        nb.Frozen.from_config(_forged(config, **change), candidate_image_id=CANDIDATE_ID, verifier_image_id=VERIFIER_ID)


def test_one_image_for_both_roles_is_refused_by_from_config_and_direct_construction(frozen):
    _, _, config, f, _ = frozen
    same = _forged(config, verifier_image=config["candidate_image"])
    with pytest.raises(nb.BindingError):
        nb.Frozen.from_config(same, candidate_image_id=CANDIDATE_ID, verifier_image_id=CANDIDATE_ID)
    fields = {name: getattr(f, name) for name in f.__dataclass_fields__}
    with pytest.raises(nb.BindingError):
        nb.Frozen(**{**fields, "verifier_image_id": CANDIDATE_ID})


@pytest.mark.parametrize("change", [
    {"root": "0" * 63}, {"slice_digest": "0" * 64}, {"starter_sha256": "x"}, {"case_count": 257},
    {"params": ("a", "a")}, {"dependencies": ("../x.py",)}, {"slug": "../demo"}, {"verify_sec": 10},
    {"cpus": 0}, {"candidate_image_id": "python:3.12"}, {"allowances": ALLOWANCES}, {"roles": ROLES},
], ids=lambda change: next(iter(change)))
def test_a_direct_frozen_construction_enforces_every_invariant(frozen, change):
    _, _, _, f, _ = frozen
    fields = {name: getattr(f, name) for name in f.__dataclass_fields__}
    with pytest.raises(nb.BindingError):
        nb.Frozen(**{**fields, **change})


def test_role_caps_are_read_only_after_validation(frozen):
    _, _, _, f, _ = frozen
    caller = dict(ROLES["candidate"])
    roles = nb.Roles(candidate=caller, verifier=ROLES["verifier"])
    caller["memory_mb"] = 8192  # the caller's own dict changing later changes nothing bound
    with pytest.raises(TypeError):
        roles.candidate["memory_mb"] = 8192
    with pytest.raises(TypeError):
        f.roles.verifier["pids"] = 1024
    assert roles.candidate["memory_mb"] == 256 and f.roles.verifier["pids"] == 32
    assert roles.as_config() == ROLES


def test_the_manifest_binds_task_cpus_and_refuses_a_larger_role_quota(tmp_path):
    gym = write_gym(tmp_path)
    wide = {**ROLES, "candidate": {**ROLES["candidate"], "cpus": "2"}}
    args = dict(MANIFEST_ARGS, params=list(PARAMS), case_set_digest="sha256:" + "0" * 64, case_count=4,
                slice_digest="sha256:" + "3" * 64, allowances=ALLOWANCES)
    with pytest.raises(c.ContractError):
        native.bounded_profile_manifest(packages.load(gym), SLUG, "python", roles=wide, cpus=1, **args)
    task = native.bounded_profile_manifest(packages.load(gym), SLUG, "python", roles=wide, cpus=2, **args)
    assert task["environment"]["resources"]["cpus"] == 2
    config = native.bounded_grading_config(
        slug=SLUG, lang="python", file="solution.py", params=list(PARAMS), dependencies=[], gym_requires={},
        harness_revision=MANIFEST_ARGS["harness_revision"], candidate_image=MANIFEST_ARGS["candidate_image"],
        verifier_image=MANIFEST_ARGS["verifier_image"], case_set_digest="sha256:" + "0" * 64, case_count=4,
        slice_digest="sha256:" + "3" * 64, starter_sha256=hashlib.sha256(STARTER.encode()).hexdigest(),
        allowances=ALLOWANCES, roles=wide, verify_sec=900, memory_mb=4096, storage_mb=2048, cpus=2)
    assert config["budget"]["cpus"] == 2 and native.bounded_profile_config(task, config) == config
    one_cpu = json.loads(json.dumps(task))
    one_cpu["environment"]["resources"]["cpus"] = 1  # the task's own budget no longer matches the config
    with pytest.raises(c.ContractError):
        native.bounded_profile_config(one_cpu, config)


def test_frozen_binding_needs_the_pinned_local_images(frozen):
    _, _, config, _, _ = frozen
    with pytest.raises(nb.BindingError):
        nb.Frozen.from_config(config, candidate_image_id=VERIFIER_ID, verifier_image_id=CANDIDATE_ID)
    with pytest.raises(nb.BindingError):
        nb.Frozen.from_config(config, candidate_image_id="python:3.12-slim", verifier_image_id=VERIFIER_ID)


def test_the_exemplar_slice_digest_is_the_fixtures_with_the_public_test_key(tmp_path):
    """Host-computable without task code: the pinned exemplar's slice under the CI test key."""
    exemplar = json.loads(FIXTURE.read_text())["exemplar"]
    gym = ROOT / "gyms" / "algo"
    if not (gym / "problems" / "bellman_ford" / "problem.py").is_file():
        pytest.skip("the pinned gyms are not fetched")
    key = bytes.fromhex(exemplar["test_key"])
    assert key == hashlib.sha256(b"gymhub-native-ci-test-key@2").digest()
    s = ns.snapshot(gym, "bellman_ford", exemplar["params"], key, tmp_path, exemplar["dependencies"])
    assert s.digest == exemplar["slice_digest"]


@pytest.mark.parametrize("step", ["release", "size_scan"])
def test_recoverable_host_io_failure_is_infrastructure_and_cleans_up(frozen, monkeypatch, step):
    if step == "release":
        real = nd._remove_dir
        failed = False

        def fail_once(path):
            nonlocal failed
            if not failed and path.name.startswith("control-"):
                failed = True
                raise OSError("synthetic removal failure")
            return real(path)
        monkeypatch.setattr(nd, "_remove_dir", fail_once)
    else:
        real = Path.iterdir

        def fail_scan(path):
            if path.name.startswith("control-"):
                raise OSError("synthetic size scan failure")
            return real(path)
        monkeypatch.setattr(Path, "iterdir", fail_scan)
    evidence = attempt(frozen, CORRECT, InProcessRunner()).run().evidence
    assert evidence["status"] == "infra_error"
    assert evidence["stop"] == {"index": None, "reason": "runtime_unavailable"}
    assert list(frozen[4].iterdir()) == []


def test_removal_is_idempotent_when_the_parent_is_already_gone(tmp_path):
    parent = tmp_path / "removed-parent"
    parent.mkdir()
    stage = nd.Stage(parent, b"pass")
    stage.remove()
    parent.rmdir()
    stage.remove()
    assert not parent.exists()
