"""Profile native-cpu-functional@2 against a real Docker engine: the pinned exemplar algo/bellman_ford/python
and small synthetic slices that misbehave inside the verifier container.

Every task module (generator, reference, comparator) and every candidate below runs only inside a container;
this process imports none of them. Prerequisites: a Docker engine, the candidate image
(`python -m gymhub.envtasks.benchmarks.native_docker build`, its local ID in GYMHUB_NATIVE_VERIFIER_IMAGE), the
verifier image (`... native_docker build-verifier`, in GYMHUB_NATIVE_BOUNDED_VERIFIER_IMAGE) and the pinned gyms.
Without them these tests skip, except when GYMHUB_NATIVE_BOUNDED_DOCKER=required (the
`native-bounded-verifier-docker` CI job): then they fail.

The case-set key is the PUBLIC CI test key (tests/fixtures/benchmarks/native-verifier-bounded-profile.json):
it makes the exemplar's binding reproducible and claims no confidentiality. Assertions look only at public
evidence and counts; CI runs these with tracebacks off and publishes counts only. A CI harness, not runtime
qualification.
"""

import hashlib
import json
import os
import subprocess
import textwrap
import threading
import time
from pathlib import Path

import pytest

from gymhub.envtasks.benchmarks import native
from gymhub.envtasks.benchmarks import native_bounded as nb
from gymhub.envtasks.benchmarks import native_docker as nd
from gymhub.envtasks.benchmarks import native_slice as ns
from gymhub.envtasks.benchmarks.native_sandbox import frames, wire

from .test_native_bounded import PROBLEM as PAIRS
from .test_native_bounded import STARTER as PAIRS_STARTER
from .test_native_bounded import variant, write_gym
from .test_native_verifier_docker import EXPECTED as AT1_EXPECTED
from .test_native_verifier_docker import TRANSFORMS as AT1_TRANSFORMS
from .test_native_verifier_docker import reference_candidate, require_or_skip

ROOT = Path(__file__).resolve().parents[1]
GYM = ROOT / "gyms" / "algo"
PROBLEM = GYM / "problems" / "bellman_ford" / "problem.py"
REQUIRED = os.environ.get("GYMHUB_NATIVE_BOUNDED_DOCKER") == "required"
CANDIDATE_IMAGE = os.environ.get("GYMHUB_NATIVE_VERIFIER_IMAGE", "")
VERIFIER_IMAGE = os.environ.get("GYMHUB_NATIVE_BOUNDED_VERIFIER_IMAGE", "")
EXEMPLAR = json.loads((ROOT / "tests" / "fixtures" / "benchmarks" / "native-verifier-bounded-profile.json")
                      .read_text())["exemplar"]
KEY = bytes.fromhex(EXEMPLAR["test_key"])
ALLOWANCES = dict(qualify_sec=120, compare_sec=60, case_wall_sec=10, container_sec=30, reserve_sec=60)
SHORT = dict(qualify_sec=8, compare_sec=8, case_wall_sec=5, container_sec=30, reserve_sec=60)
ROLES = dict(candidate={"memory_mb": 256, "pids": 64, "cpus": "1", "nofile": 64},
             verifier={"memory_mb": 512, "pids": 32, "cpus": "1", "nofile": 64})
JOURNAL: list[tuple[str, str]] = []
CORRECT_PAIRS = "def solve(a, b):\n    return [a + b, a * b]\n"
# Deliberately wrong for every case, including a=0 in the first case.
WRONG_PAIRS = "def solve(a, b):\n    return [a + b, a * b + 1]\n"


def missing() -> list[str]:
    problems = []
    if not nd.available():
        problems.append("a Docker engine")
    if not nd.IMAGE_ID.match(CANDIDATE_IMAGE):
        problems.append("GYMHUB_NATIVE_VERIFIER_IMAGE (a local image ID)")
    if not nd.IMAGE_ID.match(VERIFIER_IMAGE):
        problems.append("GYMHUB_NATIVE_BOUNDED_VERIFIER_IMAGE (a local image ID)")
    if not PROBLEM.is_file():
        problems.append("the pinned gyms")
    return problems


def record(event: str, name: str) -> None:
    JOURNAL.append((event, name))


# A test fixture writes this harmless marker into its own container's /tmp (a private tmpfs) immediately
# before it sleeps, so the test acts only once the code is provably in that phase. It holds no data.
MARKER = "/tmp/gymhub-phase-ready"
WRITE_MARKER = f"open({MARKER!r}, 'w').close()"


class PhaseObserver:
    """Bounded readiness: polls each created container with `docker exec <name> test -e MARKER` until one
    has the marker, then runs `action(name)` once. Use as `journal` (it records every event). `close()`
    always stops and joins the thread; `assert_acted()` fails the test on a timeout, an error or no
    action. `on_failure` runs when the thread ends without acting (e.g. cancel, so nothing hangs)."""

    def __init__(self, action, *, on_failure=None, timeout: float = 120):
        self.action, self.on_failure, self.timeout = action, on_failure, timeout
        self.alive: list[str] = []
        self.lock, self.stop = threading.Lock(), threading.Event()
        self.acted_on: str | None = None
        self.error: str | None = None
        self.thread = threading.Thread(target=self._run, daemon=True)

    def __call__(self, event: str, name: str) -> None:
        record(event, name)
        with self.lock:
            if event == "created":
                self.alive.append(name)
            elif event in ("removed", "uncertain") and name in self.alive:
                self.alive.remove(name)

    def start(self) -> "PhaseObserver":
        self.thread.start()
        return self

    def _ready(self, name: str) -> bool:
        try:
            result = subprocess.run(["docker", "exec", name, "test", "-e", MARKER], capture_output=True, timeout=10)
        except subprocess.TimeoutExpired:
            return False
        return result.returncode == 0

    def _run(self) -> None:
        deadline = time.monotonic() + self.timeout
        try:
            while not self.stop.is_set():
                if time.monotonic() > deadline:
                    self.error = "readiness timeout"
                    return
                with self.lock:
                    names = list(self.alive)
                for name in names:
                    if self._ready(name):
                        self.action(name)
                        self.acted_on = name
                        return
                self.stop.wait(0.2)
        except Exception as exc:  # only the type: nothing a container printed is kept
            self.error = type(exc).__name__
        finally:
            if self.acted_on is None and self.on_failure is not None:
                self.on_failure()

    def close(self) -> None:
        self.stop.set()
        self.thread.join(timeout=60)
        assert not self.thread.is_alive(), "the phase observer did not stop"

    def assert_acted(self) -> None:
        assert self.error is None, f"phase readiness failed: {self.error}"
        assert self.acted_on is not None, "the marked phase was never reached"


def _docker_signal(signal: str):
    def send(name: str) -> None:
        result = subprocess.run(["docker", "kill", "--signal", signal, name], capture_output=True, timeout=30)
        if result.returncode != 0:
            raise RuntimeError("docker kill failed")
    return send


def qualify(gym: Path, slug: str, params, workdir: Path, allowances=ALLOWANCES) -> nb.Qualification:
    return nb.qualify_offline(gym, slug=slug, params=params, key=KEY, workdir=workdir, verifier_image=VERIFIER_IMAGE,
                              allowances=nb.Allowances(**allowances), roles=nb.Roles(**ROLES), journal=record)


def freeze(q: nb.Qualification, slug: str, starter: bytes, allowances=ALLOWANCES) -> nb.Frozen:
    config = native.bounded_grading_config(
        slug=slug, lang="python", file="solution.py", params=list(q.params), dependencies=[], gym_requires={},
        harness_revision="a" * 40, candidate_image="gymhub-ci/native-candidate@" + CANDIDATE_IMAGE,
        verifier_image="gymhub-ci/native-verifier@" + VERIFIER_IMAGE, case_set_digest="sha256:" + q.root,
        case_count=q.count, slice_digest=q.slice_digest, starter_sha256=hashlib.sha256(starter).hexdigest(),
        allowances=allowances, roles=ROLES, verify_sec=1800, memory_mb=4096, storage_mb=2048)
    return nb.Frozen.from_config(config, candidate_image_id=CANDIDATE_IMAGE, verifier_image_id=VERIFIER_IMAGE)


@pytest.fixture(scope="module")
def exemplar(tmp_path_factory):
    require_or_skip(missing(), REQUIRED)
    work = tmp_path_factory.mktemp("bounded-exemplar")
    q = qualify(GYM, "bellman_ford", EXEMPLAR["params"], work)
    assert q.slice_digest == EXEMPLAR["slice_digest"] and "sha256:" + q.root == EXEMPLAR["case_set_digest"]
    assert q.count == EXEMPLAR["case_count"]
    starter = (GYM / "problems" / "bellman_ford" / "starter" / "solution.py").read_bytes()
    yield freeze(q, "bellman_ford", starter), starter, work
    assert nd.leftovers() == []


def grade(exemplar, source: str, **kw) -> nb.Verdict:
    frozen, starter, work = exemplar
    return nb.Attempt(frozen, gym_dir=GYM, key=KEY, solution=textwrap.dedent(source).encode(), starter=starter,
                      workdir=work, journal=record, **kw).run()


def wrapped(body: str) -> str:
    return reference_candidate() + "\n" + textwrap.dedent(body)


def stop(verdict) -> tuple:
    e = verdict.evidence
    return e["status"], (e["stop"] or {}).get("index"), (e["stop"] or {}).get("reason")


@pytest.fixture
def synthetic(tmp_path):
    """Qualify (in a verifier container) and freeze a synthetic slice; returns (gym, frozen) or raises the
    QualificationRefused the container produced."""
    require_or_skip(missing(), REQUIRED)

    def make(source: str, allowances=ALLOWANCES):
        gym = write_gym(tmp_path / f"gym-{len(list(tmp_path.iterdir()))}", source)
        q = qualify(gym, "pairs", ("a", "b"), tmp_path, allowances)
        return gym, freeze(q, "pairs", PAIRS_STARTER.encode(), allowances)
    return make


def attempt_on(gym, frozen, source, tmp_path, **kw) -> nb.Verdict:
    return nb.Attempt(frozen, gym_dir=gym, key=KEY, solution=source.encode(), starter=PAIRS_STARTER.encode(),
                      workdir=tmp_path, journal=record, **kw).run()


# --- the pinned exemplar ----------------------------------------------------------------------------------

def test_the_reference_candidate_passes_every_case_and_evidence_is_public_safe(exemplar):
    verdict = grade(exemplar, reference_candidate())
    assert stop(verdict) == ("passed", None, None)
    assert verdict.evidence["coverage"] == {"planned": 10, "attempted": 10, "passed": 10, "unexecuted": 0}
    text = json.dumps(verdict.evidence) + json.dumps(verdict.accounting)
    assert EXEMPLAR["test_key"] not in text and "leaf" not in text and "expected" not in text
    assert verdict.accounting["containers"] == 21


def test_the_unchanged_starter_fails_without_any_container(exemplar):
    before = len(JOURNAL)
    assert stop(grade(exemplar, exemplar[1].decode())) == ("failed", None, "unchanged_starter")
    assert len(JOURNAL) == before


def test_a_wrong_answer_fails_at_the_first_case(exemplar):
    assert stop(grade(exemplar, wrapped("def solve(n, edges, source):\n    return [0] * n\n"))) == \
        ("failed", 0, "mismatch")


def test_a_wrong_type_fails(exemplar):
    status, index, reason = stop(grade(exemplar, wrapped("def solve(n, edges, source):\n    return {'n': n}\n")))
    assert (status, index) == ("failed", 0) and reason in ("mismatch", "comparator_exception")


def test_the_candidate_sees_no_slice_key_or_verifier_files(exemplar):
    source = wrapped("""
        import os
        def solve(n, edges, source):
            for path in ("/grader", "/control", "/response", "/opt/gymhub-verifier"):
                if os.path.exists(path):
                    return {"visible": path}
            for top in ("/opt", "/tmp", "/submission", "/request"):
                for base, dirs, files in os.walk(top):
                    if "case_set.key" in files or "role.json" in files or "problem.py" in files:
                        return {"visible": base}
            return _correct(n, edges, source)
    """)
    assert stop(grade(exemplar, source)) == ("passed", None, None)


@pytest.mark.parametrize("name", sorted(AT1_TRANSFORMS))
def test_representation_parity_with_the_at1_isolated_verifier(exemplar, name):
    """Every representation @1 declares (test_native_verifier_docker.py TRANSFORMS) gets @1's isolated
    verdict here: the five valid forms pass, and the documented iter-override difference fails (the
    bridge normalizes a list subclass by its stored items). Only container verdicts are compared; no
    candidate code runs on the host."""
    source = wrapped(AT1_TRANSFORMS[name] + "\ndef solve(n, edges, source):\n"
                                            "    return transform(_correct(n, edges, source))\n")
    expected = AT1_EXPECTED[name][1]
    status, index, reason = stop(grade(exemplar, source))
    assert status == expected and (expected == "passed" or (index, reason) == (0, "mismatch"))


def test_candidate_limits_fail_the_attempt(exemplar):
    assert stop(grade(exemplar, wrapped("import time\ndef solve(n, edges, source):\n    time.sleep(3600)\n"))) == \
        ("failed", 0, "time_limit")
    verdict = grade(exemplar, wrapped("def solve(n, edges, source):\n    hold = bytearray(1 << 30)\n"
                                      "    return _correct(n, edges, source) if hold else None\n"))
    assert stop(verdict)[:2] == ("failed", 0) and stop(verdict)[2] in ("memory_limit", "no_response")


def test_cancellation_mid_attempt_removes_every_container(exemplar):
    """Cancelled once the candidate is provably inside solve (its marker exists), not on a timer."""
    frozen, starter, work = exemplar
    holder = {}
    observer = PhaseObserver(lambda name: holder["attempt"].cancel(), on_failure=lambda: holder["attempt"].cancel())
    holder["attempt"] = nb.Attempt(frozen, gym_dir=GYM, key=KEY, solution=wrapped(
        f"import time\ndef solve(n, edges, source):\n    {WRITE_MARKER}\n    time.sleep(60)\n").encode(),
        starter=starter, workdir=work, journal=observer)
    observer.start()
    try:
        with pytest.raises(nb.AttemptCancelled):
            holder["attempt"].run()
    finally:
        observer.close()
    observer.assert_acted()
    created = [name for event, name in JOURNAL if event == "created"]
    assert all((("removed", name) in JOURNAL) for name in created) and nd.leftovers() == []


# --- the verifier container: isolation, discard, limits, descendants, signals ----------------------------

VISIBILITY = '''
import os, socket

def _visible():
    bad = []
    if os.getuid() != 65534 or os.getgid() != 65534:
        bad.append("uid")
    for path in ("/gyms", "/work", "/submission", "/request", "/response", "/var/run/docker.sock",
                 "/run/docker.sock", "/home/runner", "/github", "/__w", "/root/.docker"):
        if os.path.exists(path):
            bad.append(path)
    if sorted(os.listdir("/grader")) != ["case_set.key", "gym.json", "problems", "role.json"]:
        bad.append("grader layout")
    if os.listdir("/control") != ["control.json"]:
        bad.append("control")
    for key in os.environ:
        if any(s in key.upper() for s in ("TOKEN", "SECRET", "GITHUB", "ACTIONS", "RUNNER", "GYMHUB", "POOL",
                                          "AWS", "GOOGLE", "DOCKER", "CREDENTIAL", "PASSWORD")):
            bad.append("environment")
    for name in ("gymhub", "pool", "gpu_gym"):
        try:
            __import__(name)
            bad.append(name)
        except ImportError:
            pass
    try:
        socket.create_connection(("1.1.1.1", 53), timeout=2).close()
        bad.append("network")
    except OSError:
        pass
    for path in ("/grader/x", "/grader/problems/pairs/x", "/control/x", "/opt/gymhub-verifier/x", "/usr/x"):
        try:
            open(path, "w").close()
            bad.append("writable " + path)
        except OSError:
            pass
    status = dict(l.split(":", 1) for l in open("/proc/self/status").read().splitlines() if ":" in l)
    if int(status["CapEff"].strip(), 16) or status["NoNewPrivs"].strip() != "1" or status["Seccomp"].strip() != "2":
        bad.append("privileges")
    if bad:
        raise ValueError(bad)
'''


def test_the_verifier_sees_only_its_fixed_mounts(synthetic):
    source = PAIRS.replace("def functional_cases():\n", VISIBILITY + "\ndef functional_cases():\n    _visible()\n")
    gym, frozen = synthetic(source)  # a visibility violation would be a generator_fault refusal
    assert frozen.case_count == 4


CANARY = "GYMHUB-VERIFIER-PRINT-CANARY"


def test_verifier_output_and_expected_values_stay_in_the_container(synthetic, tmp_path):
    """A canary in reference prints, an output flood of several MiB, and the canary inside the expected value
    itself: the frame still parses, diagnostics are only counted, and the canary reaches no evidence."""
    noisy = ("import os, sys\nprint('%s')\nos.write(1, b'%s')\nsys.stdout.flush()\n" % (CANARY, CANARY)) + \
        PAIRS.replace("    return [a + b, a * b]",
                      "    print('%s'); os.write(1, b'%s' * 100000)\n    return [a + b, a * b, '%s']"
                      % (CANARY, CANARY, CANARY))
    gym, frozen = synthetic(noisy)
    verdict = attempt_on(gym, frozen, "def solve(a, b):\n    return [a + b, a * b, %r]\n" % CANARY, tmp_path)
    assert stop(verdict) == ("passed", None, None) and verdict.accounting["verifier_diagnostic_bytes"] > 4 << 20
    assert CANARY not in json.dumps(verdict.evidence) + json.dumps(verdict.accounting)
    assert all(CANARY.encode() not in d for d in verdict.diagnostics)


def test_cancellation_in_the_middle_of_compare_gives_no_outcome(synthetic, tmp_path):
    """The comparator marks its phase only on the wrong answer (never in qualification's self-check), so
    the cancellation provably lands while `compare` runs the comparator."""
    source = variant("def build", "def cmp(got, want, case):\n    if list(got) != list(want):\n"
                                  f"        {WRITE_MARKER}\n        __import__('time').sleep(60)\n\ndef build").replace(
        "functional_cases=functional_cases)", "functional_cases=functional_cases, compare=cmp)")
    gym, frozen = synthetic(source)
    holder, before = {}, len(JOURNAL)
    observer = PhaseObserver(lambda name: holder["attempt"].cancel(), on_failure=lambda: holder["attempt"].cancel())
    holder["attempt"] = nb.Attempt(frozen, gym_dir=gym, key=KEY, solution=WRONG_PAIRS.encode(),
                                   starter=PAIRS_STARTER.encode(), workdir=tmp_path, journal=observer)
    observer.start()
    try:
        with pytest.raises(nb.AttemptCancelled):
            holder["attempt"].run()
    finally:
        observer.close()
    observer.assert_acted()
    created = [name for event, name in JOURNAL[before:] if event == "created"]
    assert len(created) == 3 and observer.acted_on == created[2]  # recheck, candidate, then the compare
    assert all((("removed", name) in JOURNAL) for name in created) and nd.leftovers() == []


LOOP = "    while True:\n        pass\n"
ALLOC = "    hold = [bytearray(1 << 20) for _ in range(4096)]\n"


@pytest.mark.parametrize("where, body", [("generator", LOOP), ("generator", ALLOC), ("reference", LOOP),
                                         ("reference", ALLOC)],
                         ids=["generator-loop", "generator-alloc", "reference-loop", "reference-alloc"])
def test_qualify_limits_refuse_registration(synthetic, where, body):
    anchor = "def functional_cases():\n" if where == "generator" else "def reference(a, b):\n"
    with pytest.raises(nb.QualificationRefused) as raised:
        synthetic(PAIRS.replace(anchor, anchor + body), SHORT)
    assert raised.value.reason == "verifier_unavailable"


@pytest.mark.parametrize("body", [LOOP, ALLOC], ids=["loop", "alloc"])
def test_compare_limits_are_infra_not_a_verdict(synthetic, tmp_path, body):
    """The comparator misbehaves only on a wrong answer, so qualification's self-check passes."""
    source = variant("def build", "def cmp(got, want, case):\n    if list(got) != list(want):\n" + body.replace(
        "    ", "        ") + "        raise AssertionError\n\ndef build").replace(
        "functional_cases=functional_cases)", "functional_cases=functional_cases, compare=cmp)")
    gym, frozen = synthetic(source, SHORT)
    assert stop(attempt_on(gym, frozen, WRONG_PAIRS, tmp_path)) == ("infra_error", 0, "verifier_unavailable")
    assert stop(attempt_on(gym, frozen, CORRECT_PAIRS, tmp_path)) == ("passed", None, None)


ONLY_IN_COMPARE = "    if __import__('sys').argv[1:2] == ['compare']:\n"


@pytest.mark.parametrize("where, body", [("generator", LOOP), ("generator", ALLOC), ("reference", LOOP),
                                         ("reference", ALLOC)],
                         ids=["generator-loop", "generator-alloc", "reference-loop", "reference-alloc"])
def test_generator_or_reference_misbehaving_after_admission_is_infra(synthetic, tmp_path, where, body):
    """A stable trusted fixture: it behaves in `qualify` (registration and the attempt's recheck pass) and
    loops or allocates only in the worker's `compare` operation, so the failure happens after the start:
    infra with the start kept, never an offline refusal or a verdict."""
    anchor = "def functional_cases():\n" if where == "generator" else "def reference(a, b):\n"
    misbehave = ONLY_IN_COMPARE + body.replace("    ", "        ")
    gym, frozen = synthetic(PAIRS.replace(anchor, anchor + misbehave), SHORT)
    verdict = attempt_on(gym, frozen, CORRECT_PAIRS, tmp_path)
    assert stop(verdict) == ("infra_error", 0, "verifier_unavailable") and verdict.evidence["reward"] is None
    assert verdict.evidence["coverage"] == {"planned": 4, "attempted": 1, "passed": 0, "unexecuted": 3}


def test_a_frame_overrun_by_task_code_is_infra_even_after_a_complete_answer(synthetic, tmp_path):
    """Task code that finds the reserved frame descriptor and floods it overruns the 1 KiB compare cap."""
    flood = ("    if __import__('sys').argv[1:2] == ['compare']:\n        import os\n"
             "        for fd in range(3, 32):\n            try:\n                os.write(fd, b'x' * 4096)\n"
             "            except OSError:\n                pass\n")
    source = variant("def build", "def cmp(got, want, case):\n" + flood + "    assert list(got) == list(want)\n\n"
                                  "def build").replace(
        "functional_cases=functional_cases)", "functional_cases=functional_cases, compare=cmp)")
    gym, frozen = synthetic(source)
    assert stop(attempt_on(gym, frozen, CORRECT_PAIRS, tmp_path)) == ("infra_error", 0, "verifier_protocol")


def _raw(tmp_path, s: ns.Slice, op: str, control: dict, tail: list, request: bytes = b"", response: bytes = b"",
         wall: int = 120):
    """One verifier operation straight through VerifierContainer, as the supervisor would mount it."""
    dirs = {"grader": s.dir, "control": nd._read_only_dir(tmp_path, "control", "control.json",
                                                          frames.canonical(control))}
    if op == "compare":
        dirs["request"] = nd._read_only_dir(tmp_path, "request", "request.json", request)
        dirs["response"] = nd._read_only_dir(tmp_path, "response", "response.bin", response)
    box = nd.VerifierContainer(VERIFIER_IMAGE, record, management_sec=30)
    try:
        run = box(op, dirs, tail, nd.VerifierLimits(wall_sec=wall, cpu_sec=wall), nd.VERIFIER_FRAME_CAPS[op])
    finally:
        for key, path in dirs.items():
            if key != "grader":
                nd._remove_dir(path)
    assert run.started and run.exit_code == 0 and not run.timed_out and not run.oom_killed
    cap = nd.VERIFIER_FRAME_CAPS[op]
    return (frames.qualify_result if op == "qualify" else frames.compare_result)(frames.load(run.frame, cap))


@pytest.fixture(scope="module")
def exemplar_frame(tmp_path_factory):
    """The exemplar's qualify frame, made in a verifier container (inputs and HMAC leaves only)."""
    require_or_skip(missing(), REQUIRED)
    work = tmp_path_factory.mktemp("bounded-raw")
    s = ns.snapshot(GYM, "bellman_ford", EXEMPLAR["params"], KEY, work)
    frame = _raw(work, s, "qualify", {"schema": frames.QUALIFY_CONTROL, "profile": frames.PROFILE}, [])
    assert "sha256:" + frame["root"] == EXEMPLAR["case_set_digest"]
    yield s, frame, work
    s.remove()


def _compare_inputs(frame: dict, index: int):
    case_id = "0123456789abcdef0123456789abcdef"
    request = wire.encode_request(case_id, [wire.decode_value(n) for n in frame["cases"][index]["args"]])
    response = wire.encode_response(case_id, [])
    control = {"schema": frames.COMPARE_CONTROL, "index": str(index), "case_id": case_id, "count": frame["count"],
               "root": frame["root"], "cases": [{"input": e["input"], "leaf": e["leaf"]} for e in frame["cases"]],
               "request_sha256": hashlib.sha256(request).hexdigest(),
               "response_sha256": hashlib.sha256(response).hexdigest()}
    return control, request, response


@pytest.mark.parametrize("how", ["edited-leaf", "swapped-leaves", "wrong-root-argument", "wrong-index-argument",
                                 "edited-request", "response-hash", "none"])
def test_hostile_controls_are_verifier_protocol_in_a_real_container(exemplar_frame, how):
    s, frame, work = exemplar_frame
    control, request, response = _compare_inputs(frame, 2)
    tail = ["2", frame["root"]]
    if how == "edited-leaf":
        control["cases"][5]["leaf"] = "0" * 64
    elif how == "swapped-leaves":
        control["cases"][0]["leaf"], control["cases"][1]["leaf"] = control["cases"][1]["leaf"], control["cases"][0]["leaf"]
    elif how == "wrong-root-argument":
        tail = ["2", "0" * 64]
    elif how == "wrong-index-argument":
        tail = ["3", frame["root"]]
    elif how == "edited-request":
        request = wire.encode_request(control["case_id"], [1, [], 0])
        control["request_sha256"] = hashlib.sha256(request).hexdigest()
    elif how == "response-hash":
        control["response_sha256"] = "0" * 64
    result = _raw(work, s, "compare", control, tail, request, response)
    if how == "none":  # the same inputs untouched reach the comparator: a wrong answer, not a protocol error
        assert (result["status"], result["reason"]) == ("failed", "mismatch")
    else:
        assert (result["status"], result["reason"]) == ("infra_error", "verifier_protocol")
    assert result["control_sha256"] == hashlib.sha256(frames.canonical(control)).hexdigest()


def test_a_changed_reference_with_the_same_inputs_is_drift_in_a_real_container(tmp_path):
    """Test-only swap (production refuses a changed slice before any container): a qualify frame from the
    original slice, compared against a slice whose reference changed one expected value."""
    require_or_skip(missing(), REQUIRED)
    original = ns.snapshot(write_gym(tmp_path / "a"), "pairs", ("a", "b"), KEY, tmp_path)
    changed = ns.snapshot(write_gym(tmp_path / "b", variant("return [a + b, a * b]", "return [a + b, a * b + (a == 2)]")),
                          "pairs", ("a", "b"), KEY, tmp_path)
    frame = _raw(tmp_path, original, "qualify", {"schema": frames.QUALIFY_CONTROL, "profile": frames.PROFILE}, [])
    control, request, response = _compare_inputs(frame, 2)
    result = _raw(tmp_path, changed, "compare", control, ["2", frame["root"]], request, response)
    assert (result["status"], result["reason"]) == ("infra_error", "case_set_drift")
    original.remove()
    changed.remove()


def test_a_comparator_keyboard_interrupt_is_a_failed_case(synthetic, tmp_path):
    source = variant("def build", "def cmp(got, want, case):\n    if list(got) != list(want):\n"
                                  "        raise KeyboardInterrupt\n\ndef build").replace(
        "functional_cases=functional_cases)", "functional_cases=functional_cases, compare=cmp)")
    gym, frozen = synthetic(source)
    assert stop(attempt_on(gym, frozen, WRONG_PAIRS, tmp_path)) == ("failed", 0, "comparator_exception")


def test_descendants_are_bounded_and_removed_with_the_container(synthetic):
    forks = """
import os, time
_FORKED = []

def _fork_many():
    if _FORKED:
        return
    for _ in range(100):
        try:
            pid = os.fork()
        except OSError:
            break
        if pid == 0:
            os.setsid()
            time.sleep(3600)
            os._exit(0)
        _FORKED.append(pid)
    if len(_FORKED) >= 100:
        raise ValueError("pids unbounded")
"""
    source = PAIRS.replace("def functional_cases():\n", forks + "\ndef functional_cases():\n    _fork_many()\n")
    synthetic(source)
    assert nd.leftovers() == []


def _signal_run(tmp_path, label, source, observer=None):
    gym = write_gym(tmp_path / f"{label}-gym", source)
    out = tmp_path / f"{label}-slice"
    out.mkdir()
    s = ns.snapshot(gym, "pairs", ("a", "b"), KEY, out)
    control = nd._read_only_dir(tmp_path, "control", "control.json",
                                frames.canonical({"schema": frames.QUALIFY_CONTROL, "profile": frames.PROFILE}))
    box = nd.VerifierContainer(VERIFIER_IMAGE, observer or record, management_sec=30)
    if observer is not None:
        observer.start()
    try:
        return box("qualify", {"grader": s.dir, "control": control}, [],
                   nd.VerifierLimits(wall_sec=30, cpu_sec=30), frames.QUALIFY_RESULT_CAP)
    finally:
        if observer is not None:
            observer.close()
        nd._remove_dir(control)
        s.remove()


def test_an_os_signal_is_distinguished_from_a_raised_keyboard_interrupt(tmp_path):
    """SIGTERM is sent only once the generator has marked its phase: the worker's handlers are installed
    before any task code is imported, so the signal provably arrives after them, during task code."""
    require_or_skip(missing(), REQUIRED)
    sleeping = PAIRS.replace("def functional_cases():\n",
                             f"def functional_cases():\n    {WRITE_MARKER}\n    __import__('time').sleep(20)\n")
    observer = PhaseObserver(_docker_signal("TERM"), timeout=25)
    run = _signal_run(tmp_path, "term", sleeping, observer)
    observer.assert_acted()
    assert run.started and not run.timed_out and run.exit_code == 70 and not run.frame
    raising = PAIRS.replace("def functional_cases():\n", "def functional_cases():\n    raise KeyboardInterrupt\n")
    run = _signal_run(tmp_path, "raise", raising)
    assert run.exit_code == 0 and frames.load(run.frame, frames.QUALIFY_RESULT_CAP) == {
        "schema": frames.QUALIFY_RESULT, "status": "refused", "reason": "generator_fault"}


def test_the_phase_observer_acts_once_on_readiness_and_never_swallows_a_timeout(monkeypatch):
    """The helper alone, with `docker exec` simulated (no engine needed): it acts only after the marker
    appears, only on a live container, and a timeout or failed action is reported, not swallowed."""
    polls = []
    monkeypatch.setitem(globals(), "record", lambda event, name: None)  # keep fake names out of JOURNAL

    def exec_(args, capture_output, timeout):
        polls.append(args[2])
        return subprocess.CompletedProcess(args, 0 if len(polls) >= 3 and args[2] == "b" else 1, b"", b"")
    monkeypatch.setattr(subprocess, "run", exec_)
    acted, failed = [], []
    observer = PhaseObserver(acted.append, on_failure=lambda: failed.append(1), timeout=30)
    for event, name in (("created", "a"), ("removed", "a"), ("created", "b")):
        observer(event, name)
    observer.start()
    observer.thread.join(timeout=30)
    observer.close()
    observer.assert_acted()
    assert acted == ["b"] and failed == [] and "a" not in polls[polls.index("b"):]
    never = PhaseObserver(acted.append, on_failure=lambda: failed.append(1), timeout=0.3)
    never("created", "c")
    monkeypatch.setattr(subprocess, "run", lambda args, **kw: subprocess.CompletedProcess(args, 1, b"", b""))
    never.start()
    never.thread.join(timeout=30)
    never.close()
    with pytest.raises(AssertionError, match="readiness"):
        never.assert_acted()
    assert failed == [1] and acted == ["b"]
    broken = PhaseObserver(lambda name: (_ for _ in ()).throw(RuntimeError("docker kill failed")),
                           on_failure=lambda: failed.append(2), timeout=30)
    broken("created", "d")
    monkeypatch.setattr(subprocess, "run", lambda args, **kw: subprocess.CompletedProcess(args, 0, b"", b""))
    broken.start()
    broken.thread.join(timeout=30)
    broken.close()
    with pytest.raises(AssertionError, match="RuntimeError"):
        broken.assert_acted()
    assert failed == [1, 2]


def test_zz_every_container_was_confirmed_removed():
    require_or_skip(missing(), REQUIRED)
    planned = [name for event, name in JOURNAL if event == "planned"]
    removed = [name for event, name in JOURNAL if event == "removed"]
    assert planned and sorted(planned) == sorted(removed) and len(set(planned)) == len(planned)
    assert not any(event == "uncertain" for event, _ in JOURNAL)
    assert nd.leftovers() == []
