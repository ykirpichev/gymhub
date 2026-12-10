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
report.json has statuses and rewards only. diagnostics.json has verifier output for whoever runs this
locally; CI never uploads or prints it (a public repository's logs and artifacts are public).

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
from pathlib import Path

from gymhub.envtasks import importer, terminalbench

HARBOR = "0.28.0"
HERE = Path(__file__).resolve().parent
WRONG = HERE / "wrong"
SUBSET = HERE / "subset.json"
TIMEOUT = 3 * 3600


class HarnessError(RuntimeError):
    """The comparison itself broke: never a verdict."""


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
        raise HarnessError(f"{label}: harbor timed out") from None
    if done.returncode != 0:
        raise HarnessError(f"{label}: harbor exited {done.returncode}")
    trials = []
    for path in sorted(jobs.rglob("result.json")):
        try:
            doc = json.loads(path.read_text())
        except ValueError:
            raise HarnessError(f"{label}: unreadable {path.name}") from None
        if isinstance(doc, dict) and "verifier_result" in doc:
            trials.append(doc)
    if len(trials) != 1:
        raise HarnessError(f"{label}: expected one trial result, found {len(trials)}")
    trial = trials[0]
    if trial.get("exception_info"):
        raise HarnessError(f"{label}: the trial raised {(trial['exception_info'] or {}).get('exception_type', 'an error')}")
    rewards = (trial.get("verifier_result") or {}).get("rewards") or {}
    reward = rewards.get("reward")
    if isinstance(reward, bool) or not isinstance(reward, (int, float)) or not math.isfinite(reward):
        raise HarnessError(f"{label}: no finite numeric reward")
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


def compare(root: Path, task: str, work: Path, verdict=harbor_verdict, check=importer.check) -> tuple[dict, dict]:
    """(row for the public report, diagnostics) for one task."""
    src = root / task
    wrong = wrong_answers(task)
    scratch = Path(tempfile.mkdtemp(prefix=f"{task}-", dir=work))
    upstream = {"starter": verdict(src, "nop", scratch, f"{task}-nop"),
                "reference": verdict(src, "oracle", scratch, f"{task}-oracle")}
    for script in wrong:
        copy = with_solution(src, script, scratch / "wrong" / script.stem / task)
        upstream[f"wrong/{script.name}"] = verdict(copy, "oracle", scratch, f"{task}-wrong-{script.stem}")
    problem = terminalbench.import_task(root, task, scratch / "gym")
    if wrong:
        (problem / "wrong").mkdir()
        for script in wrong:
            shutil.copyfile(script, problem / "wrong" / script.name)
    ours = {c["check"]: c for c in check(problem)["checks"]}
    rows, diagnostics = [], {}
    for name, theirs in upstream.items():
        mine = ours.get(name)
        if mine is None or mine.get("status") not in ("passed", "failed"):
            raise HarnessError(f"{task} {name}: GymHub check gave {None if mine is None else mine.get('status')}")
        expected = "passed" if name == "reference" else "failed"
        rows.append({"check": name, "expected": expected, "upstream": theirs["status"], "upstream_reward": theirs["reward"],
                     "gymhub": mine["status"], "gymhub_reward": mine.get("reward"), "match": mine["status"] == theirs["status"]})
        if mine["status"] != expected:
            diagnostics[name] = (mine.get("log") or "")[-4000:]
    ok = bool(wrong) and all(r["match"] and r["upstream"] == r["expected"] for r in rows)
    return {"task": task, "wrong_answers": len(wrong), "subset": ok, "rows": rows}, diagnostics


def main(argv: list[str], verdict=harbor_verdict, check=importer.check) -> int:
    if len(argv) < 5:
        print(__doc__, file=sys.stderr)
        return 2
    root, work, report_path, diag_path, tasks = Path(argv[0]), Path(argv[1]), Path(argv[2]), Path(argv[3]), argv[4:]
    reviewed = json.loads(SUBSET.read_text()).get("reviewed") or []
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
        try:
            row, diag = compare(root, task, work, verdict, check)
        except (HarnessError, terminalbench.TerminalBenchError, importer.TaskImportError, OSError) as exc:
            errors.append(task)
            row, diag = {"task": task, "subset": False, "error": type(exc).__name__, "rows": []}, {"error": str(exc)}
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
    if not reviewed:
        print("subset.json lists no reviewed tasks: nothing is accepted", file=sys.stderr)
    if missing:
        print(f"reviewed tasks that did not pass: {', '.join(missing)}", file=sys.stderr)
    return 0 if reviewed and not errors and not missing else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
