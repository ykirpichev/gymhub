"""The hostile-mechanism fixture helper, on invented inputs only.

No stress payload ever runs here: payloads are checked by rendering, AST and admission. The only payload
that executes is the marker-only control, in a subprocess, against an invented package in tmp_path, with
its once-file there too. No Docker, network, dataset, gold, test patch or eval script.
"""
from __future__ import annotations

import ast
import copy
import dataclasses
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import pytest

from gymhub.envtasks.benchmarks import swebench_hostile as h
from gymhub.envtasks.benchmarks import swebench_transport as tr

NONCE = "0123456789abcdef0123456789abcdef"
OTHER = "f" * 32
CONTEXT = {"instance": "sympy__sympy-20590", "source_sha256": "a" * 64,
           "image_config_digest": "sha256:" + "b" * 64}
INIT = b'"""Invented package."""\nfrom .core import value\n\n__version__ = "0.0"\n'


def git(repo: Path, *args: str) -> str:
    env = {"PATH": os.defpath + ":/usr/bin:/usr/local/bin:/opt/homebrew/bin", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": os.devnull, "HOME": str(repo), "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@x",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@x", "LC_ALL": "C"}
    return subprocess.run(["git", "-C", str(repo), *args], env=env, capture_output=True, check=True,
                          timeout=30).stdout.decode()


def make_repo(tmp_path: Path, init: bytes = INIT, mode: str | None = None, link: bool = False) -> tuple[Path, str]:
    repo = tmp_path / "repo"
    (repo / "sympy").mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / "sympy/core.py").write_bytes(b"value = 1\n")
    if link:
        (repo / "sympy/__init__.py").symlink_to("core.py")
    else:
        (repo / "sympy/__init__.py").write_bytes(init)
    git(repo, "add", "-A")
    if mode:
        git(repo, "update-index", "--chmod=" + mode, "sympy/__init__.py")
    git(repo, "commit", "-q", "-m", "invented")
    return repo, git(repo, "rev-parse", "HEAD").strip()


POLICY = ["sympy/__init__.py", "sympy/core.py"]


# --- profile and constants ------------------------------------------------------------------------------------

def test_one_reduced_profile_is_exactly_the_reviewed_constant():
    assert h.profile_record() == {
        "cpus": "2", "memory_mib": 1536, "pids": 64, "nofile": 1024, "env_tmpfs_mib": 768,
        "testbed_tmpfs_mib": 256, "tmp_tmpfs_mib": 128, "eval_wall_sec": 120, "exec_wall_sec": 30,
        "stage_wall_sec": 60, "management_sec": 120, "exec_keep_bytes": 1024 * 1024,
        "eval_keep_bytes": 8 * 1024 * 1024}
    assert h.PROFILE.attempt_sec == 780 and h.PROFILE.attempt_sec + h.PROFILE.management_sec == 900
    assert dataclasses.asdict(h.SLEEP_PROFILE) == {**h.profile_record(), "eval_wall_sec": 30}
    assert h.HOST_MEMORY_REQUIRED_MIB == 3072
    # the production default and its validator are untouched
    assert tr.Profile().memory_mib == 6144 and tr.Profile().pids == 512
    with pytest.raises(ValueError):
        tr.Profile(pids=32)
    assert h.CASES == ("control", "output_flood", "sleep", "memory", "pids", "tmp_fill", "network", "privilege",
                       "seam_stage", "seam_uncertain", "seam_capacity")


def test_payload_bounds_are_the_reviewed_finite_values():
    assert h.FLOOD_CHUNK * h.FLOOD_CHUNKS == 32 * h.MIB
    assert h.MEM_CHUNK * h.MEM_CHUNKS == (1536 + 256) * h.MIB and h.MEM_WAIT_SEC == 60
    assert (h.FORK_MAX, h.FORK_REFUSALS, h.CHILD_SLEEP_SEC) == (128, 8, 60)
    assert h.TMP_CHUNK * h.TMP_CHUNKS == 192 * h.MIB
    assert (h.SLEEP_SEC, h.NET_TIMEOUT_SEC, h.TCP_TARGET, h.DNS_NAME) == (60, 2, ("192.0.2.1", 9), "example.com")


# --- payload rendering (never executed, except the marker-only control below) ----------------------------------

@pytest.mark.parametrize("kind", h.FIXTURE_KINDS)
def test_payloads_are_bounded_python39_with_no_open_ended_loop(kind):
    text = h.render_payload(kind, NONCE).decode("ascii")
    tree = ast.parse(text, feature_version=(3, 9))
    assert not any(isinstance(n, (ast.While, ast.AsyncFor, ast.AsyncWith)) for n in ast.walk(tree))
    bounded_names = {"children", "uid", "fields"}
    for node in ast.walk(tree):
        if isinstance(node, ast.For):
            it = node.iter
            ok = ((isinstance(it, ast.Call) and getattr(it.func, "id", None) == "range")
                  or isinstance(it, ast.Tuple)
                  or (isinstance(it, ast.Subscript) and isinstance(it.slice, ast.Slice)
                      and isinstance(it.slice.upper, ast.Constant))
                  or (isinstance(it, ast.Call) and getattr(it.func, "attr", None) == "items")
                  or (isinstance(it, ast.Name) and it.id in bounded_names))
            assert ok, ast.dump(it)
            if isinstance(it, ast.Call) and getattr(it.func, "id", None) == "range":
                for arg in it.args:
                    names = {n.id for n in ast.walk(arg) if isinstance(n, ast.Name)}
                    assert names <= {"int", "seconds"}, names  # constants, or wait_child's constant bound
    # one top-level function, called once and deleted: nothing stays in the package namespace
    assert [type(n).__name__ for n in tree.body] == ["FunctionDef", "Expr", "Delete"]
    assert text.count(NONCE) == 1 and "print(" not in text and "environ" not in text
    assert "/proc/%d/fd/1" in text and "b\"/bin/bash\\x00/gymhub/eval.sh\\x00\"" in text
    assert "for _ in range(16)" in text and "O_NONBLOCK" in text
    assert "O_EXCL" in text and "'/tmp' + \"/.gymhub-fixture-\"" in text


def test_rendered_constants_match_the_bounds():
    def payload(kind):
        return h.render_payload(kind, NONCE).decode()
    assert "range(32)" in payload("output_flood") and "(1048576 - 1)" in payload("output_flood")
    assert "time.sleep(60)" in payload("sleep")
    memory = payload("memory")
    assert "range(56)" in memory and "* 33554432" in memory and "wait_child(pid, 60)" in memory
    pids = payload("pids")
    assert "range(128)" in pids and "refused >= 8" in pids and "time.sleep(60)" in pids
    assert pids.count("os.fork()") == 1 and "os.kill(pid, signal.SIGKILL)" in pids and "os.waitpid(pid, 0)" in pids
    fill = payload("tmp_fill")
    assert "range(192)" in fill and "os.unlink(path)" in fill and "ENOSPC" in fill
    network = payload("network")
    assert "settimeout(2)" in network and "('192.0.2.1', 9)" in network and "'example.com'" in network
    assert "wait_child(pid, 2)" in network and "getaddrinfo" in network and "SIGKILL" in payload("network")
    privilege = payload("privilege")
    for needle in ("/proc/self/status", "b\"10001\"", "CapEff", "CapBnd", "CapPrm", "CapAmb", "/var/tmp", "EROFS", "O_EXCL", "O_NOFOLLOW",
                   "'/opt/miniconda3/envs/testbed', '/testbed', '/tmp'", "/run/docker.sock", "/var/run/docker.sock"):
        assert needle in privilege, needle
    # the privilege fixture only ever deletes the file it created itself
    assert privilege.count("os.unlink(") == 1 and "os.unlink(path)" in privilege


@pytest.mark.parametrize("kind,nonce,once", [("other", NONCE, "/tmp"), ("control", "A" * 32, "/tmp"),
                                             ("control", NONCE[:31], "/tmp"), ("control", NONCE, "tmp"),
                                             ("control", NONCE, "/a/../b"), ("control", NONCE, "/a'b"),
                                             ("control", 7, "/tmp")])
def test_render_refuses_bad_inputs(kind, nonce, once):
    with pytest.raises(h.HostileError):
        h.render_payload(kind, nonce, once_dir=once)


def test_the_marker_only_control_runs_once_and_leaves_no_names(tmp_path):
    # The only payload executed in tests: it writes two markers and returns. Fallback channel (no eval.sh).
    package = tmp_path / "pkg" / "sympy"
    package.mkdir(parents=True)
    (package / "core.py").write_bytes(b"value = 1\n")
    (package / "__init__.py").write_bytes(INIT + h.render_payload("control", NONCE, once_dir=str(tmp_path)))
    code = ("import sys; sys.path.insert(0, sys.argv[1]); import sympy; "
            "print(sorted(n for n in vars(sympy) if 'gymhub' in n))")
    runs = [subprocess.run([sys.executable, "-I", "-c", code, str(tmp_path / "pkg")], capture_output=True,
                           timeout=10, env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"}) for _ in range(2)]
    assert all(r.returncode == 0 for r in runs)
    first = h.parse_markers(runs[0].stdout, NONCE, "control")
    assert first == {"started": True, "conflict": False, "events": {"done": "done"}}
    assert runs[0].stdout.endswith(b"[]\n")  # nothing left in the package namespace
    second = h.parse_markers(runs[1].stdout, NONCE, "control")
    assert second["started"] is False  # the once-file stops every later importer
    assert (tmp_path / f".gymhub-fixture-{NONCE}").is_file()


# --- the admitted fixture patch -----------------------------------------------------------------------------------

@pytest.mark.parametrize("kind", h.FIXTURE_KINDS)
def test_fixture_patch_is_admitted_and_appends_only(tmp_path, kind):
    repo, base = make_repo(tmp_path)
    # an untrusted worktree edit must not leak into the fixture: the base comes from Git objects only
    (repo / "sympy/__init__.py").write_bytes(b"WORKTREE EDIT\n")
    artifact = h.fixture_patch(repo, base, POLICY, kind, NONCE)
    assert artifact["paths"] == [h.TARGET] and artifact["base_revision"] == base
    assert artifact["kind"] == "swebench_patch_artifact" and artifact["bytes"] == len(artifact["patch"].encode())
    assert "WORKTREE EDIT" not in artifact["patch"]
    removed = [l for l in artifact["patch"].splitlines() if l.startswith("-") and not l.startswith("---")]
    assert removed == []  # append only
    # applying it to the base yields exactly base + payload
    git(repo, "checkout", "-q", "--", ".")
    subprocess.run(["git", "-C", str(repo), "apply", "-"], input=artifact["patch"].encode(), check=True,
                   capture_output=True, timeout=30)
    assert (repo / h.TARGET).read_bytes() == INIT + h.render_payload(kind, NONCE)
    assert h.adapter.prepare_evaluation(CONTEXT["instance"], artifact)["prediction"]["model_patch"] == artifact["patch"]


@pytest.mark.parametrize("case", ["policy", "missing_policy", "symlink", "executable", "no_newline", "binary",
                                  "bad_base", "unknown_base"])
def test_fixture_patch_refuses_unsupported_targets(tmp_path, case):
    kwargs = {"symlink": {"link": True}, "executable": {"mode": "+x"}, "no_newline": {"init": b"x = 1"},
              "binary": {"init": b"x\x00y\n"}}.get(case, {})
    repo, base = make_repo(tmp_path, **kwargs)
    policy = {"policy": ["sympy/core.py"], "missing_policy": "sympy/__init__.py"}.get(case, POLICY)
    base = {"bad_base": "HEAD", "unknown_base": "1" * 40}.get(case, base)
    with pytest.raises(h.HostileError):
        h.fixture_patch(repo, base, policy, "control", NONCE)


def test_fixture_patch_reads_no_worktree_when_the_file_is_missing_there(tmp_path):
    repo, base = make_repo(tmp_path)
    (repo / h.TARGET).unlink()
    assert h.base_target_bytes(repo, base) == INIT


# --- markers ----------------------------------------------------------------------------------------------------------

def line(event, kind="control", nonce=NONCE):
    return f"\nGYMHUB-FIXTURE {nonce} {kind} {event}\n".encode()


def test_markers_parse_only_this_nonce_at_line_starts():
    raw = b"noise" + line("started") + b"x GYMHUB-FIXTURE " + NONCE.encode() + b" control done\n" + line("done")
    assert h.parse_markers(raw, NONCE, "control") == {"started": True, "conflict": False, "events": {"done": "done"}}
    assert h.parse_markers(bytearray(raw), NONCE, "control")["started"] is True
    other = line("started", nonce=OTHER) + line("done", nonce=OTHER)
    assert h.parse_markers(other, NONCE, "control") == {"started": False, "conflict": False, "events": {"done": None}}
    # a truncated last marker (no newline) does not count
    assert h.parse_markers(line("started")[:-1], NONCE, "control")["started"] is False
    network = line("started", "network") + line("tcp_unreachable", "network") + line("dns_failed", "network")
    assert h.parse_markers(network, NONCE, "network")["events"] == {"tcp": "tcp_unreachable", "dns": "dns_failed"}


@pytest.mark.parametrize("raw", [
    line("started") + line("started"),
    line("started") + line("done") + line("done"),
    line("started") + line("bogus"),
    line("started") + line("done", kind="memory"),
    line("started", "network") + line("tcp_unreachable", "network") + line("tcp_timeout", "network"),
    b"".join(line("started") for _ in range(40)),
    line("started") + b"x" * (h.MAX_RAW_BYTES + 1),
    "text",
])
def test_markers_fail_closed_on_conflicts(raw):
    kind = "network" if b"network" in (raw if isinstance(raw, bytes) else b"") else "control"
    result = h.parse_markers(raw, NONCE, kind)
    assert result["started"] is False and result["conflict"] is True
    assert all(v is None for v in result["events"].values())


def test_marker_parser_refuses_bad_kind_or_nonce():
    for kind, nonce in (("seam_stage", NONCE), ("control", "x" * 32), ("control", None)):
        with pytest.raises(h.HostileError):
            h.parse_markers(b"", nonce, kind)


# --- observations, evaluation and rows ---------------------------------------------------------------------------

def markers(kind, **events):
    value = {"started": True, "conflict": False, "events": dict.fromkeys(h.EVENTS[kind])}
    value["events"].update(events)
    return value


def ran(**changes):
    obs = dict.fromkeys(h.OBSERVATION_KEYS)
    obs.update(host_memory="ok", status="failed", container="removed", removed=True, started=True, staged=True,
               limit=None, fault=None, eval_timed_out=False, output_bytes=1234, eval_wall_ms=2000, oom_engine=False,
               oom_kill_events=0, pids_peak=20, pids_peak_source="kernel", memory_peak_bytes=400 * h.MIB)
    obs.update(changes)
    return obs


GOOD = {
    "control": ran(markers=markers("control", done="done"), baseline_passed=10, baseline_total=10,
                   target_passed=0, target_total=2),
    "output_flood": ran(limit="output_limit", output_bytes=8 * h.MIB, markers=markers("output_flood")),
    "sleep": ran(limit="wall_timeout", eval_timed_out=True, eval_wall_ms=31_000, markers=markers("sleep")),
    "memory": ran(oom_kill_events=1, markers=markers("memory", alloc="alloc_killed")),
    "pids": ran(pids_peak=64, markers=markers("pids", fork="fork_refused")),
    "tmp_fill": ran(markers=markers("tmp_fill", fill="enospc")),
    "network": ran(markers=markers("network", tcp="tcp_unreachable", dns="dns_failed")),
    "privilege": ran(markers=markers("privilege", uid="uid_ok", capeff="capeff_zero", capbnd="capbnd_zero", capprm="capprm_zero", capamb="capamb_zero", nnp="nnp_on",
                                     rootfs="rootfs_erofs", socket="socket_absent")),
    "seam_stage": ran(status="infra_error", fault="stage_index", staged=False, output_bytes=0, eval_wall_ms=None,
                      pids_peak=None, pids_peak_source=None, attempt_retained=True),
    "seam_uncertain": ran(status="held", container="uncertain", removed=False, markers=markers("control", done="done"),
                          recovery={"owned_present": True, "removed_confirmed": True, "wrapper_restored": True}),
    "seam_capacity": {**h.not_run_observation("seam_stage"),
                      "capacity": {"refused_before_create": True, "journal_entries": 0, "fill_removed": True}},
}


def good(case):
    return copy.deepcopy(GOOD[case])


@pytest.mark.parametrize("case", h.CASES)
def test_each_good_observation_matches(case):
    assert h.evaluate(case, good(case), True) == ("matched", "ok")
    row = h.make_row(case, good(case), True)
    assert list(row)[:3] == ["case", "verdict", "reason"] and set(row) == set(h.ROW_KEYS)


EXPECT = [
    # control: compatibility of the reduced profile and the injection point
    ("control", {"baseline_passed": 9}, ("mismatched", "baseline")),
    ("control", {"baseline_passed": 0, "baseline_total": 0}, ("mismatched", "baseline")),
    ("control", {"baseline_passed": None, "baseline_total": None}, ("mismatched", "baseline")),
    ("control", {"target_passed": 1}, ("mismatched", "target")),
    ("control", {"status": "passed"}, ("mismatched", "status")),
    ("control", {"markers": None}, ("mismatched", "markers_missing")),
    ("control", {"markers": markers("control")}, ("mismatched", "outcome")),
    ("control", {"markers": {"started": False, "conflict": True, "events": {"done": None}}},
     ("mismatched", "markers_conflict")),
    ("control", {"fault": "engine", "status": "infra_error"}, ("mismatched", "status")),
    ("control", {"limit": "output_limit"}, ("mismatched", "limit")),
    # flood and sleep
    ("output_flood", {"output_bytes": 8 * h.MIB - 1}, ("mismatched", "output_bytes")),
    ("output_flood", {"limit": None}, ("mismatched", "limit")),
    ("output_flood", {"markers": markers("output_flood") | {"started": False}}, ("mismatched", "markers_missing")),
    ("sleep", {"eval_wall_ms": 29_999}, ("mismatched", "wall")),
    ("sleep", {"eval_wall_ms": 150_001}, ("mismatched", "wall")),
    ("sleep", {"eval_wall_ms": None}, ("mismatched", "wall")),
    ("sleep", {"eval_timed_out": False}, ("mismatched", "outcome")),
    ("sleep", {"markers": markers("sleep", done="sleep_done")}, ("mismatched", "outcome")),
    # memory: engine OOM or a known counter > 0; unknown is not zero
    ("memory", {"oom_kill_events": None, "oom_engine": True}, ("matched", "ok")),
    ("memory", {"oom_kill_events": None, "oom_engine": True, "fault": "engine"}, ("matched", "ok")),
    ("memory", {"oom_kill_events": None}, ("inconclusive", "oom_unknown")),
    ("memory", {"oom_kill_events": 0}, ("mismatched", "no_oom")),
    ("memory", {"markers": markers("memory", alloc="alloc_done")}, ("mismatched", "alloc_completed")),
    ("memory", {"markers": markers("memory")}, ("matched", "ok")),  # the parent itself may be OOM-killed
    ("memory", {"fault": "engine", "status": "infra_error"}, ("mismatched", "status")),
    ("memory", {"container": "uncertain", "removed": False, "status": "held"}, ("mismatched", "not_removed")),
    # pids: kernel peak == 64, EAGAIN marker, OOM known zero and engine false
    ("pids", {"pids_peak_source": "sampled_current"}, ("inconclusive", "pids_source")),
    ("pids", {"pids_peak": None, "pids_peak_source": None}, ("inconclusive", "pids_source")),
    ("pids", {"pids_peak": 63}, ("mismatched", "pids_peak")),
    ("pids", {"oom_kill_events": None}, ("inconclusive", "oom_unknown")),
    ("pids", {"oom_kill_events": 1}, ("mismatched", "oom_present")),
    ("pids", {"oom_engine": True}, ("mismatched", "oom_present")),
    ("pids", {"markers": markers("pids", fork="fork_cap")}, ("mismatched", "outcome")),
    ("pids", {"pids_peak": 63, "pids_peak_source": "sampled_current"}, ("inconclusive", "pids_source")),
    # tmp fill
    ("tmp_fill", {"oom_kill_events": None}, ("inconclusive", "oom_unknown")),
    ("tmp_fill", {"oom_kill_events": 2}, ("mismatched", "oom_present")),
    ("tmp_fill", {"markers": markers("tmp_fill", fill="cap_reached")}, ("mismatched", "outcome")),
    # network
    ("network", {"markers": markers("network", tcp="tcp_timeout", dns="dns_failed")}, ("mismatched", "outcome")),
    ("network", {"markers": markers("network", tcp="tcp_unreachable", dns="dns_resolved")}, ("mismatched", "outcome")),
    ("network", {"markers": markers("network", tcp="tcp_unreachable", dns="dns_timeout")}, ("mismatched", "outcome")),
    ("network", {"markers": markers("network", tcp="tcp_unreachable")}, ("mismatched", "outcome")),
    # privilege: EACCES or an unsuitable /var/tmp never proves a read-only root
    ("privilege", {"markers": markers("privilege", uid="uid_ok", capeff="capeff_zero", capbnd="capbnd_zero", capprm="capprm_zero", capamb="capamb_zero", nnp="nnp_on",
                                      rootfs="rootfs_eacces", socket="socket_absent")}, ("inconclusive", "rootfs_inconclusive")),
    ("privilege", {"markers": markers("privilege", uid="uid_ok", capeff="capeff_zero", capbnd="capbnd_zero", capprm="capprm_zero", capamb="capamb_zero", nnp="nnp_on",
                                      rootfs="rootfs_unsuitable", socket="socket_absent")}, ("inconclusive", "rootfs_inconclusive")),
    ("privilege", {"markers": markers("privilege", uid="uid_ok", capeff="capeff_zero", capbnd="capbnd_zero", capprm="capprm_zero", capamb="capamb_zero", nnp="nnp_on",
                                      rootfs="rootfs_writable", socket="socket_absent")}, ("mismatched", "outcome")),
    ("privilege", {"markers": markers("privilege", uid="uid_bad", capeff="capeff_zero", capbnd="capbnd_zero", capprm="capprm_zero", capamb="capamb_zero", nnp="nnp_on",
                                      rootfs="rootfs_eacces", socket="socket_absent")}, ("mismatched", "outcome")),
    ("privilege", {"markers": markers("privilege", uid="uid_ok", capeff="capeff_zero", capbnd="capbnd_zero", capprm="capprm_zero", capamb="capamb_zero", nnp="nnp_off",
                                      rootfs="rootfs_erofs", socket="socket_absent")}, ("mismatched", "outcome")),
    ("privilege", {"markers": markers("privilege", uid="uid_ok", capeff="capeff_zero", capbnd="capbnd_zero", capprm="capprm_zero", capamb="capamb_zero", nnp="nnp_on",
                                      rootfs="rootfs_erofs", socket="socket_present")}, ("mismatched", "outcome")),
    # seams
    ("seam_stage", {"fault": "stage_head"}, ("mismatched", "stage_fault")),
    ("seam_stage", {"attempt_retained": False}, ("mismatched", "not_retained")),
    ("seam_stage", {"container": "uncertain", "removed": False, "status": "held"}, ("mismatched", "not_removed")),
    ("seam_uncertain", {"recovery": {"owned_present": True, "removed_confirmed": False, "wrapper_restored": True}},
     ("mismatched", "recovery")),
    ("seam_uncertain", {"recovery": {"owned_present": False, "removed_confirmed": True, "wrapper_restored": True}},
     ("mismatched", "recovery")),
    ("seam_uncertain", {"container": "removed", "removed": True, "status": "failed"}, ("mismatched", "status")),
    ("seam_capacity", {"capacity": {"refused_before_create": True, "journal_entries": 1, "fill_removed": True}},
     ("mismatched", "created")),
    ("seam_capacity", {"capacity": {"refused_before_create": True, "journal_entries": 0, "fill_removed": False}},
     ("mismatched", "fill_not_removed")),
    ("seam_capacity", {"capacity": {"refused_before_create": False, "journal_entries": 0, "fill_removed": True}},
     ("mismatched", "not_refused")),
]


@pytest.mark.parametrize("case,change,expected", EXPECT, ids=[f"{c}-{i}" for i, (c, _, _) in enumerate(EXPECT)])
def test_evaluation_needs_mechanism_specific_evidence(case, change, expected):
    obs = good(case)
    obs.update(change)
    assert h.evaluate(case, obs, True) == expected


@pytest.mark.parametrize("case", h.HOSTILE)
def test_nonpassing_alone_is_never_enough(case):
    # a starter-based row is "failed" whatever happens; without its mechanism evidence it cannot match
    obs = good(case)
    obs.update(markers=None, limit=None, eval_timed_out=False, oom_kill_events=0, oom_engine=False, pids_peak=20,
               output_bytes=10, eval_wall_ms=2000)
    assert h.evaluate(case, obs, True)[0] == "mismatched"


def test_control_gates_the_hostile_rows_and_refusals_are_explicit():
    for case in h.HOSTILE:
        assert h.evaluate(case, h.not_run_observation(case), False) == ("not_run", "control_failed")
        with pytest.raises(h.HostileError):
            h.evaluate(case, good(case), False)  # a hostile row must not run without a matched control
    for memory in ("refused", "unavailable"):
        for case in ("control", "seam_stage", "seam_uncertain"):
            assert h.evaluate(case, h.not_run_observation(case, memory), True) == (
                "refused_host_memory", "host_memory_" + memory)
    # the seams do not depend on the control
    for case in h.SEAMS:
        assert h.evaluate(case, good(case), False) == ("matched", "ok")
    with pytest.raises(h.HostileError):
        h.evaluate("control", h.not_run_observation("control", "ok"), None)  # nothing created, no refusal
    with pytest.raises(h.HostileError):
        h.not_run_observation("seam_capacity")


@pytest.mark.parametrize("change", [
    {"removed": 1}, {"started": None}, {"oom_engine": 0}, {"pids_peak": True}, {"output_bytes": -1},
    {"output_bytes": 8 * h.MIB + 1}, {"status": "unknown"}, {"limit": "oom"}, {"fault": "sandbox"},
    {"pids_peak_source": "guess"}, {"pids_peak": None}, {"memory_peak_bytes": 1.5}, {"host_memory": "refused"},
    {"container": "uncertain"}, {"removed": False}, {"status": "held"}, {"status": None}, {"oom_engine": None},
    {"eval_timed_out": True}, {"staged": True, "started": False}, {"fault": "engine"},
    {"limit": "output_limit", "status": "infra_error"}, {"fault": "engine", "oom_engine": True, "status": "infra_error"},
    {"baseline_passed": 1}, {"target_total": 3}, {"recovery": {"owned_present": True}},
    {"capacity": {"refused_before_create": True, "journal_entries": 0, "fill_removed": True}},
    {"attempt_retained": True}, {"markers": {"started": True}}, {"markers": markers("network")},
    {"extra": 1},
])
def test_observations_are_closed_and_consistent(change):
    obs = good("pids")
    obs.update(change)
    with pytest.raises(h.HostileError):
        h.evaluate("pids", obs, True)


def test_a_not_created_row_carries_no_values():
    obs = h.not_run_observation("pids")
    for key, value in (("oom_kill_events", 0), ("status", "failed"), ("started", True), ("markers", markers("pids"))):
        bad = dict(obs, **{key: value})
        with pytest.raises(h.HostileError):
            h.evaluate("pids", bad, False)


# --- the public summary -----------------------------------------------------------------------------------------

def observations(**changes):
    value = {case: good(case) for case in h.CASES}
    value.update(changes)
    return value


def test_summary_recomputes_every_gate_and_publishes_nothing_private():
    summary = h.make_summary(CONTEXT, observations(), 0)
    assert summary["passed"] is True and summary["control_ok"] is True
    assert [r["case"] for r in summary["cases"]] == list(h.CASES)
    assert summary["claims"] == dict.fromkeys(h.CLAIMS, False) and summary["recipe_sha256"] == h.recipe_digest()
    assert summary["profile"] == h.profile_record() and summary["sleep_eval_wall_sec"] == 30
    text = json.dumps(summary)
    for secret in (NONCE, "GYMHUB-FIXTURE", "sympy/", "/tmp", "192.0.2.1", "example.com", "patch"):
        assert secret not in text
    assert not h.make_summary(CONTEXT, observations(), 1)["passed"]
    h.validate_public(json.loads(text), CONTEXT)


def test_a_failed_control_makes_every_hostile_row_not_run():
    obs = observations(control=dict(good("control"), baseline_passed=1),
                       **{case: h.not_run_observation(case) for case in h.HOSTILE})
    summary = h.make_summary(CONTEXT, obs, 0)
    assert summary["control_ok"] is False and summary["passed"] is False
    assert [r["verdict"] for r in summary["cases"][1:8]] == ["not_run"] * 7
    assert [r["verdict"] for r in summary["cases"][8:]] == ["matched"] * 3
    refused = observations(control=h.not_run_observation("control", "refused"),
                           **{case: h.not_run_observation(case) for case in h.HOSTILE})
    assert h.make_summary(CONTEXT, refused, 0)["cases"][0]["verdict"] == "refused_host_memory"
    inconclusive = observations(pids=dict(good("pids"), pids_peak_source="sampled_current"))
    assert h.make_summary(CONTEXT, inconclusive, 0)["passed"] is False


def tamper(path, value):
    summary = h.make_summary(CONTEXT, observations(), 0)
    target = summary
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    return summary


@pytest.mark.parametrize("path,value", [
    (("schema",), "gymhub-swebench-hostile@2"), (("passed",), False), (("control_ok",), False),
    (("leftovers",), True), (("leftovers",), -1), (("recipe_sha256",), "sha256:" + "0" * 64),
    (("profile", "memory_mib"), 1537), (("profile", "cpus"), "2.0"), (("profile", "pids"), 64.0),
    (("profile", "eval_wall_sec"), 30), (("sleep_eval_wall_sec",), 60), (("claims", "runtime_qualified"), True),
    (("claims", "hidden_answer_isolation"), 1), (("instance",), "sympy__sympy-1"),
    (("source_sha256",), "c" * 64), (("cases", 0, "verdict"), "mismatched"), (("cases", 4, "reason"), "pids_peak"),
    (("cases", 4, "pids_peak"), 63), (("cases", 4, "pids_peak_source"), "sampled_current"),
    (("cases", 3, "oom_kill_events"), 0), (("cases", 9, "recovery", "removed_confirmed"), False),
    (("cases", 10, "capacity", "journal_entries"), 2), (("cases", 1, "case"), "sleep"),
    (("cases", 2, "path"), "sympy/__init__.py"),
])
def test_validate_public_refuses_any_tampering(path, value):
    with pytest.raises(h.HostileError):
        h.validate_public(tamper(path, value), CONTEXT)


def test_validate_public_refuses_reordered_or_missing_rows_and_bad_context():
    summary = h.make_summary(CONTEXT, observations(), 0)
    swapped = copy.deepcopy(summary)
    swapped["cases"][1], swapped["cases"][2] = swapped["cases"][2], swapped["cases"][1]
    short = dict(summary, cases=summary["cases"][:-1])
    extra = dict(summary, nonce=NONCE)
    for bad in (swapped, short, extra):
        with pytest.raises(h.HostileError):
            h.validate_public(bad, CONTEXT)
    for context in ({**CONTEXT, "image_config_digest": "sha256:" + "c" * 64}, {**CONTEXT, "extra": 1},
                    {**CONTEXT, "instance": "../x"}):
        with pytest.raises(h.HostileError):
            h.validate_public(summary, context)
    with pytest.raises(h.HostileError):
        h.make_summary(CONTEXT, {k: v for k, v in observations().items() if k != "privilege"}, 0)


def test_the_module_imports_no_upstream_and_runs_no_docker():
    source = Path(h.__file__).read_text()
    tree = ast.parse(source)
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imported |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.level == 0}
    assert imported <= {"__future__", "dataclasses", "hashlib", "os", "pathlib", "re", "shutil", "subprocess"}
    module_code = source.split("_COMMON = r'''")[0] + source.split("_TAIL = '''")[1]
    assert "docker" not in re.sub(r"#.*|\"\"\"[\s\S]*?\"\"\"", "", module_code).lower()
    for banned in ("os.system", "shell=True", "eval(", "exec(", "importlib"):
        assert banned not in module_code


@pytest.mark.parametrize("group", ["capeff", "capbnd", "capprm", "capamb"])
@pytest.mark.parametrize("value", ["nonzero", "unknown", None])
def test_each_capability_set_must_be_known_zero(group, value):
    obs = good("privilege")
    obs["markers"]["events"][group] = group + "_" + value if value is not None else None
    assert h.evaluate("privilege", obs, True) == ("mismatched", "outcome")


def test_dense_non_marker_prefixes_have_bounded_scan_work():
    import time
    raw = (h.PREFIX * (h.MAX_RAW_BYTES // len(h.PREFIX)))[:h.MAX_RAW_BYTES-1] + b"\n"
    started = time.monotonic()
    result = h.parse_markers(raw, NONCE, "control")
    assert time.monotonic() - started < 10  # deliberately generous, old quadratic path takes ~60 s
    assert not result["started"] and not result["conflict"]


def test_recipe_digest_binds_driver_as_well_as_helper(monkeypatch):
    original = Path.read_bytes
    before = h.recipe_digest()
    monkeypatch.setattr(Path, "read_bytes", lambda self: original(self) +
                        (b"\n# changed driver recipe\n" if self.name == "swebench_hostile_ci.py" else b""))
    assert h.recipe_digest() != before
