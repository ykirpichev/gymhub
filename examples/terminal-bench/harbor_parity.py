"""Terminal-Bench 2 parity against the pinned upstream harness (Arena B1, gymhub#127).

For each task, the same inputs are judged twice:

    upstream   Harbor (pinned, `pip install harbor==0.28.0`) runs the untouched upstream task in Docker:
               `-a nop` for the starter, `-a oracle` for the reference, and `-a oracle` on a copy of the
               task whose solution/solve.sh is replaced by each wrong answer in wrong/<task>/*.sh.
    gymhub     the task converted by gymhub.envtasks.terminalbench and checked by
               `importer.check` (offline sessions, separate verifier, /app snapshot), with the same
               wrong answers copied to problems/<slug>/wrong/.

A task is in the reviewable subset only when every input gets the same verdict from both, and every
wrong answer fails. Mismatches are reported, never fixed by loosening GymHub's isolation.

    python examples/terminal-bench/harbor_parity.py <terminal-bench-2 checkout> <work dir> <task>... > report.json

Needs Docker and the network (CI: .github/workflows/terminal-bench-harbor.yml). No Modal, no keys:
nop and oracle are Harbor's built-in agents, which call no model.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from gymhub.envtasks import importer, terminalbench

HARBOR = "0.28.0"
WRONG = Path(__file__).resolve().parent / "wrong"


def harbor_verdict(task_dir: Path, agent: str, jobs: Path, name: str) -> dict:
    """One Harbor trial; {"status": passed|failed|error, "reward", "detail"}."""
    out = jobs / name
    env = {**os.environ, "HARBOR_TELEMETRY": "0"}
    run = subprocess.run(["harbor", "run", "-p", str(task_dir), "-a", agent, "-e", "docker", "-o", str(jobs),
                          "--job-name", name, "-n", "1", "-y", "-q"],
                         capture_output=True, text=True, env=env, timeout=3 * 3600)
    results = [json.loads(p.read_text()) for p in out.rglob("result.json")]
    trials = [r for r in results if "verifier_result" in r]
    if len(trials) != 1:
        return {"status": "error", "reward": None,
                "detail": f"harbor exit {run.returncode}, {len(trials)} trial results: {run.stderr[-1500:]}"}
    trial = trials[0]
    rewards = (trial.get("verifier_result") or {}).get("rewards") or {}
    if trial.get("exception_info") or "reward" not in rewards:
        return {"status": "error", "reward": None,
                "detail": json.dumps(trial.get("exception_info") or rewards)[-1500:]}
    reward = float(rewards["reward"])
    return {"status": "passed" if reward >= 1.0 else "failed", "reward": reward}


def with_solution(task_dir: Path, script: Path, dest: Path) -> Path:
    """A copy of the upstream task whose oracle is `script` (tests, environment, instruction untouched)."""
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(task_dir, dest, symlinks=False)
    (dest / "solution" / "solve.sh").write_text(script.read_text())
    return dest


def compare(root: Path, task: str, work: Path) -> dict:
    src = root / task
    wrong = sorted((WRONG / task).glob("*.sh"))
    jobs = work / "harbor-jobs"
    upstream = {"starter": harbor_verdict(src, "nop", jobs, f"{task}-nop"),
                "reference": harbor_verdict(src, "oracle", jobs, f"{task}-oracle")}
    for script in wrong:
        copy = with_solution(src, script, work / "wrong-tasks" / f"{task}--{script.stem}" / task)
        upstream[f"wrong/{script.name}"] = harbor_verdict(copy, "oracle", jobs, f"{task}-wrong-{script.stem}")

    gym = work / "gym"
    problem = gym / "problems" / ("tb_" + task.replace("-", "_"))
    if problem.exists():
        shutil.rmtree(problem)
    problem = terminalbench.import_task(root, task, gym)
    if wrong:
        (problem / "wrong").mkdir()
        for script in wrong:
            shutil.copyfile(script, problem / "wrong" / script.name)
    ours = {c["check"]: c for c in importer.check(problem)["checks"]}

    rows = []
    for check, theirs in upstream.items():
        mine = ours.get(check, {})
        expected = "passed" if check == "reference" else "failed"
        rows.append({"check": check, "upstream": theirs["status"], "upstream_reward": theirs.get("reward"),
                     "gymhub": mine.get("status"), "gymhub_reward": mine.get("reward"),
                     "match": mine.get("status") == theirs["status"], "expected": expected,
                     **({"upstream_detail": theirs["detail"]} if theirs.get("detail") else {}),
                     **({"gymhub_log": (mine.get("log") or "")[-1500:]} if mine.get("status") != expected else {})})
    ok = bool(wrong) and all(r["match"] and r["upstream"] == r["expected"] for r in rows)
    return {"task": task, "wrong_answers": len(wrong), "subset": ok, "rows": rows}


def main(argv: list[str]) -> int:
    root, work, tasks = Path(argv[0]), Path(argv[1]), argv[2:]
    version = subprocess.run(["harbor", "--version"], capture_output=True, text=True).stdout.strip()
    if HARBOR not in version:
        print(f"harbor {HARBOR} is required (found {version!r})", file=sys.stderr)
        return 2
    work.mkdir(parents=True, exist_ok=True)
    results = []
    for task in tasks:
        try:
            results.append(compare(root, task, work))
        except Exception as exc:  # one broken task must not hide the others' evidence
            results.append({"task": task, "subset": False, "error": f"{type(exc).__name__}: {exc}", "rows": []})
        subprocess.run(["docker", "system", "prune", "-af"], capture_output=True)
    print(json.dumps({"source": terminalbench.REPO, "revision": terminalbench.revision(root), "harbor": version,
                      "subset": [r["task"] for r in results if r["subset"]], "tasks": results}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
