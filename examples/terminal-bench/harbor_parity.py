"""Terminal-Bench 2 parity against the pinned upstream harness (Arena B1, gymhub#127).

For each task, the same inputs are judged twice:

    upstream   Harbor (pinned, `pip install harbor==0.28.0`) runs the untouched upstream task in Docker:
               `-a nop` for the starter, `-a oracle` for the reference, and `-a oracle` on a copy of the
               task whose solution/solve.sh is replaced by each wrong answer in wrong/<task>/*.sh.
    gymhub     the task converted by gymhub.envtasks.terminalbench and checked by
               `importer.check` (offline sessions, separate verifier, /app snapshot), with the same
               wrong answers copied to problems/<slug>/wrong/.

A task is in the subset only when every input gets the same verdict from both, the reference passes and
every wrong answer fails. Mismatches are reported and the task stays out; GymHub's isolation is never
loosened to make one pass.

    python examples/terminal-bench/harbor_parity.py <checkout> <work dir> <report.json> <diagnostics.json> <task>...

Exit status: 0 only when the harness ran cleanly (no Harbor error, no exception) and every task listed
in subset.json "reviewed" is in the subset; 1 otherwise; 2 for bad inputs (checked before any run).
report.json has statuses and rewards only, and for a broken comparison a structured error built from
fixed values: an allowlisted code (CODES), the phase, the case (starter, reference, wrong/<our file>), the
cases that finished before it, and only integers or allowlisted names as facts. Never an exception
message, stderr, verifier output or task data. diagnostics.json has those (verifier output, Harbor's
stderr tail, the trial's exception info, the exception chain) for whoever runs this locally; CI never
uploads or prints it (a public repository's logs and artifacts are public).

PARITY_SHARD=1 (CI runs one task per runner): only the reviewed tasks in this run must be requested and
pass; the workflow's last job checks that the runs together cover every reviewed task.

Needs Docker and the network (CI: .github/workflows/terminal-bench-harbor.yml). No Modal, no keys:
nop and oracle are Harbor's built-in agents, which call no model.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

from gymhub.envtasks import importer, terminalbench

HARBOR = "0.28.0"
HERE = Path(__file__).resolve().parent
WRONG = HERE / "wrong"
SUBSET = HERE / "subset.json"
TIMEOUT = 3 * 3600


# Every way the comparison itself can break. The public report names only these.
CODES = {
    "harbor_timeout": "Harbor did not finish within TIMEOUT",
    "harbor_exit": "Harbor exited non-zero (fact: exit_code)",
    "result_unreadable": "a trial result.json is not JSON",
    "result_count": "not exactly one trial result (fact: trials)",
    "result_schema": "the trial result is not an object with verifier_result",
    "trial_exception": "the trial recorded an exception (fact: exception_type, allowlisted)",
    "reward_invalid": "no finite numeric, non-boolean reward",
    "gymhub_import": "converting the task failed",
    "gymhub_docker": "a Docker command in GymHub's check failed",
    "gymhub_status": "GymHub's check gave no passed/failed verdict for a case (fact: status, allowlisted)",
    "io_error": "a local file operation failed",
    "internal_error": "any other exception while comparing a task (fact: none; details stay local)",
}
PHASES = ("harbor", "gymhub_import", "gymhub_check", "local")
# Harbor 0.28.0 trial exception classes that matter for nop/oracle runs on local Docker; anything else is "other".
TRIAL_EXCEPTIONS = frozenset({
    "AgentTimeoutError", "AgentSetupTimeoutError", "NonZeroAgentExitCodeError", "VerifierTimeoutError",
    "VerifierOutputParseError", "RewardFileNotFoundError", "RewardFileEmptyError", "EnvironmentStartTimeoutError",
    "HealthcheckError", "SandboxBuildFailedError", "SandboxLikelyOutOfMemoryError", "MemoryLimitExceededError",
    "ImageRegistryUnavailableError", "NetworkConnectionError", "InfrastructureTimeout", "ComposeLoadError",
    "UnsupportedDockerfileError", "AddTestsDirError", "DownloadVerifierDirError", "TimeoutError",
    "CancelledError", "RuntimeError", "FileNotFoundError", "PermissionError", "OSError",
})
CHECK_STATUSES = frozenset({"verifier_error", "error", "skipped", "timeout", "missing"})
FACT_NAMES = TRIAL_EXCEPTIONS | CHECK_STATUSES | {"other"}


def _name(value, allowed):
    return value if isinstance(value, str) and value in allowed else "other"


class HarnessError(RuntimeError):
    """The comparison itself broke: never a verdict.

    `public()` is what the report may carry: the code, phase, case and integer or allowlisted facts.
    `private` (and the exception chain) go to the local diagnostics file only."""

    def __init__(self, code: str, detail: str = "", *, phase: str | None = None, case: str | None = None,
                 private: dict | None = None, **facts):
        if code not in CODES:
            raise ValueError(f"unknown harness error code {code!r}")
        if phase is not None and phase not in PHASES:
            raise ValueError(f"unknown harness phase {phase!r}")
        for key, value in facts.items():
            plain = isinstance(value, int) and not isinstance(value, bool)
            if not plain and not (isinstance(value, str) and value in FACT_NAMES):
                raise ValueError(f"harness fact {key!r} must be an int or an allowlisted name")
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code, self.phase, self.case, self.facts = code, phase, case, facts
        self.private = private or {}

    def public(self, completed=()) -> dict:
        return {"code": self.code, "phase": self.phase, "case": self.case, "completed": list(completed), **self.facts}


def harbor_verdict(task_dir: Path, agent: str, work: Path, label: str, run=subprocess.run) -> dict:
    """One Harbor trial in a fresh run folder this call owns: {"status": passed|failed, "reward"}.
    HarnessError when Harbor exits non-zero, or leaves anything but exactly one trial with a reward."""
    jobs = Path(tempfile.mkdtemp(prefix=f"harbor-{label}-", dir=work))
    env = {**os.environ, "HARBOR_TELEMETRY": "0"}
    try:
        done = run(["harbor", "run", "-p", str(task_dir), "-a", agent, "-e", "docker", "-o", str(jobs),
                    "--job-name", "run", "-n", "1", "-y", "-q"],
                   capture_output=True, text=True, env=env, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        raise HarnessError("harbor_timeout", f"{label}: harbor timed out", phase="harbor") from None
    if done.returncode != 0:
        raise HarnessError("harbor_exit", f"{label}: harbor exited {done.returncode}", phase="harbor",
                           exit_code=int(done.returncode),
                           private={"stderr": (done.stderr or "")[-4000:], "stdout": (done.stdout or "")[-4000:]})
    trials = []
    for path in sorted(jobs.rglob("result.json")):
        try:
            doc = json.loads(path.read_text())
        except ValueError:
            raise HarnessError("result_unreadable", f"{label}: unreadable {path.name}", phase="harbor",
                               private={"path": str(path.relative_to(jobs))}) from None
        if isinstance(doc, dict) and "verifier_result" in doc:
            trials.append(doc)
    if len(trials) != 1:
        raise HarnessError("result_count", f"{label}: expected one trial result, found {len(trials)}",
                           phase="harbor", trials=len(trials))
    trial = trials[0]
    if trial.get("exception_info"):
        info = trial["exception_info"]
        kind = info.get("exception_type") if isinstance(info, dict) else None
        raise HarnessError("trial_exception", f"{label}: the trial raised {kind or 'an error'}", phase="harbor",
                           exception_type=_name(kind, TRIAL_EXCEPTIONS), private={"exception_info": info})
    result = trial.get("verifier_result")
    if result is not None and not isinstance(result, dict):
        raise HarnessError("result_schema", f"{label}: verifier_result is not an object", phase="harbor")
    rewards = (result or {}).get("rewards") or {}
    if not isinstance(rewards, dict):
        raise HarnessError("result_schema", f"{label}: rewards is not an object", phase="harbor")
    reward = rewards.get("reward")
    if isinstance(reward, bool) or not isinstance(reward, (int, float)) or not math.isfinite(reward):
        raise HarnessError("reward_invalid", f"{label}: no finite numeric reward", phase="harbor")
    return {"status": "passed" if reward >= 1.0 else "failed", "reward": float(reward)}


def with_solution(task_dir: Path, script: Path, dest: Path) -> Path:
    """A copy of the upstream task whose oracle is `script` (tests, environment, instruction untouched)."""
    shutil.copytree(task_dir, dest, symlinks=False)
    (dest / "solution" / "solve.sh").write_text(script.read_text())
    return dest


def wrong_answers(task: str) -> list[Path]:
    return sorted((WRONG / task).glob("*.sh"))


def preflight(root: Path, tasks: list[str], reviewed: list[str]) -> str:
    """Everything that can be checked before the first Harbor run: the pinned clean checkout, task
    names, that each task exists at the pin, and that every reviewed task is requested and has wrong answers."""
    if not tasks:
        raise ValueError("no tasks given")
    if len(set(tasks)) != len(tasks):
        raise ValueError("a task is listed twice")
    rev = terminalbench.revision(root)
    for task in tasks:
        terminalbench._check_name(task)
        terminalbench._tracked(root, task)
    for task in reviewed:
        if task not in tasks:
            raise ValueError(f"reviewed task {task!r} is not in this run")
        if not wrong_answers(task):
            raise ValueError(f"reviewed task {task!r} has no wrong answers")
    for folder in WRONG.iterdir() if WRONG.is_dir() else []:
        terminalbench._check_name(folder.name)
    return rev


def compare(root: Path, task: str, work: Path, verdict=harbor_verdict, check=importer.check,
            completed: list | None = None) -> tuple[dict, dict]:
    """(row for the public report, diagnostics) for one task. `completed` collects the cases that finished,
    so a HarnessError can say how far the task got. Every HarnessError leaves with its phase and case set."""
    from gymhub.envtasks import docker

    done = [] if completed is None else completed
    src = root / task
    wrong = wrong_answers(task)
    scratch = Path(tempfile.mkdtemp(prefix=f"{task}-", dir=work))

    def upstream_run(case, task_dir, agent, label):
        try:
            result = verdict(task_dir, agent, scratch, label)
        except HarnessError as exc:
            exc.phase, exc.case = exc.phase or "harbor", exc.case or case
            raise
        done.append(f"harbor:{case}")
        return result

    upstream = {"starter": upstream_run("starter", src, "nop", f"{task}-nop"),
                "reference": upstream_run("reference", src, "oracle", f"{task}-oracle")}
    for script in wrong:
        case = f"wrong/{script.name}"
        copy = with_solution(src, script, scratch / "wrong" / script.stem / task)
        upstream[case] = upstream_run(case, copy, "oracle", f"{task}-wrong-{script.stem}")
    try:
        problem = terminalbench.import_task(root, task, scratch / "gym")
    except (terminalbench.TerminalBenchError, importer.TaskImportError) as exc:
        raise HarnessError("gymhub_import", str(exc), phase="gymhub_import") from exc
    if wrong:
        (problem / "wrong").mkdir()
        for script in wrong:
            shutil.copyfile(script, problem / "wrong" / script.name)
    try:
        ours = {c["check"]: c for c in check(problem)["checks"]}
    except docker.DockerError as exc:
        raise HarnessError("gymhub_docker", str(exc), phase="gymhub_check") from exc
    except importer.TaskImportError as exc:
        raise HarnessError("gymhub_import", str(exc), phase="gymhub_check") from exc
    rows, diagnostics = [], {}
    for name, theirs in upstream.items():
        mine = ours.get(name)
        if mine is None or mine.get("status") not in ("passed", "failed"):
            status = "missing" if mine is None else mine.get("status")
            raise HarnessError("gymhub_status", f"{task} {name}: GymHub check gave {status}", phase="gymhub_check",
                               case=name, status=_name(status, CHECK_STATUSES),
                               private={"log": ((mine or {}).get("log") or "")[-4000:]})
        done.append(f"gymhub:{name}")
        expected = "passed" if name == "reference" else "failed"
        rows.append({"check": name, "expected": expected, "upstream": theirs["status"], "upstream_reward": theirs["reward"],
                     "gymhub": mine["status"], "gymhub_reward": mine.get("reward"), "match": mine["status"] == theirs["status"]})
        if mine["status"] != expected:
            diagnostics[name] = (mine.get("log") or "")[-4000:]
    ok = bool(wrong) and all(r["match"] and r["upstream"] == r["expected"] for r in rows)
    return {"task": task, "wrong_answers": len(wrong), "subset": ok, "rows": rows}, diagnostics


def private_diagnostics(exc: BaseException) -> dict:
    """Local-only detail of a broken comparison: the message, the whole exception chain, captured output."""
    return {"error": str(exc), "traceback": "".join(traceback.format_exception(exc)),
            **(exc.private if isinstance(exc, HarnessError) else {})}


def main(argv: list[str], verdict=harbor_verdict, check=importer.check) -> int:
    if len(argv) < 5:
        print(__doc__, file=sys.stderr)
        return 2
    root, work, report_path, diag_path, tasks = Path(argv[0]), Path(argv[1]), Path(argv[2]), Path(argv[3]), argv[4:]
    reviewed = json.loads(SUBSET.read_text()).get("reviewed") or []
    if os.environ.get("PARITY_SHARD") == "1":
        reviewed = [task for task in reviewed if task in tasks]
    try:
        rev = preflight(root, tasks, reviewed)
    except (ValueError, terminalbench.TerminalBenchError) as exc:
        print(f"preflight: {exc}", file=sys.stderr)
        return 2
    if verdict is harbor_verdict:
        version = subprocess.run(["harbor", "--version"], capture_output=True, text=True).stdout.strip()
        if version != HARBOR:
            print(f"harbor {HARBOR} is required (found {version!r})", file=sys.stderr)
            return 2
    else:
        version = HARBOR
    work.mkdir(parents=True, exist_ok=True)
    results, diagnostics, errors = [], {}, []
    for task in tasks:
        completed = []
        try:
            row, diag = compare(root, task, work, verdict, check, completed)
        except Exception as exc:  # noqa: BLE001  never a verdict, and never printed: see diagnostics
            if isinstance(exc, HarnessError):
                failure = exc
            elif isinstance(exc, OSError):
                failure = HarnessError("io_error", phase="local")
            else:
                failure = HarnessError("internal_error", phase="local")
            errors.append(task)
            row = {"task": task, "subset": False, "error": failure.public(completed), "rows": []}
            diag = private_diagnostics(exc)
        results.append(row)
        if diag:
            diagnostics[task] = diag
        if verdict is harbor_verdict:
            subprocess.run(["docker", "system", "prune", "-af"], capture_output=True)
    subset = [r["task"] for r in results if r["subset"]]
    missing = [task for task in reviewed if task not in subset]
    report = {"source": terminalbench.REPO, "revision": rev, "harbor": version, "subset": subset,
              "reviewed": reviewed, "reviewed_missing": missing, "harness_errors": errors, "tasks": results}
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    diag_path.write_text(json.dumps(diagnostics, indent=2) + "\n")
    if errors:
        print(f"harness errors: {', '.join(errors)}", file=sys.stderr)
    if not reviewed and os.environ.get("PARITY_SHARD") != "1":
        print("subset.json lists no reviewed tasks: nothing is accepted", file=sys.stderr)
    if missing:
        print(f"reviewed tasks that did not pass: {', '.join(missing)}", file=sys.stderr)
    return 0 if (reviewed or os.environ.get("PARITY_SHARD") == "1") and not errors and not missing else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
