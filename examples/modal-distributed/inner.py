"""Runs inside the sandbox (or locally on CPU): the Distributed GPU course's scripts, then a JSON report.

    python inner.py scripts <work> --ranks 2 [--cuda]
    python inner.py labs <work> [--cuda]      # every PyTorch lab's reference solution, for the package in <work>/gym

<work> holds distributed_gpu.py and transformer.py with the reference answers filled in (check.py `scripts_tar`).
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path


def run(name, cmd, cwd, timeout, env=None, expect=0):
    started = time.monotonic()
    try:
        done = subprocess.run(cmd, cwd=cwd, env={**os.environ, **(env or {})}, capture_output=True, text=True, timeout=timeout)
        code, out = done.returncode, done.stdout + done.stderr
    except subprocess.TimeoutExpired as exc:
        out = "".join(s.decode(errors="replace") if isinstance(s, bytes) else s or "" for s in (exc.stdout, exc.stderr))
        code = "timeout"
    ok = code == 0 if expect == 0 else code not in (0, "timeout")
    row = {"name": name, "ok": ok, "exit": code, "seconds": round(time.monotonic() - started, 1)}
    print(f"\n=== {name}: {'ok' if ok else 'FAILED'} ({row['seconds']} s, exit {code})\n{out[-6000:]}", flush=True)
    return row, out


def torchrun(ranks, script, *args):
    # Without --local-addr the ranks look for the host name, which a sandbox with no network cannot resolve.
    return [sys.executable, "-m", "torch.distributed.run", "--local-addr=127.0.0.1", f"--nproc-per-node={ranks}", script, *args]


def losses(out):
    found = re.search(r"Training loss: (.*)", out)
    return [float(x) for x in found[1].split()] if found else []


def scripts(work, ranks, cuda):
    rows, flag = [], ["--cuda"] if cuda else []

    def step(name, cmd, **kw):
        row, out = run(name, cmd, work, kw.pop("timeout", 120), **kw)
        rows.append(row)
        return out

    if cuda:
        step("GPUs", ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv"])
        # NCCL prints which transport connects the GPUs. Look for the fewest settings that work.
        for name, env in [("NCCL as is", {}), ("NCCL over loopback", {"NCCL_SOCKET_IFNAME": "lo"}),
                          ("NCCL without direct GPU transfers", {"NCCL_SOCKET_IFNAME": "lo", "NCCL_P2P_DISABLE": "1"})]:
            out = step(name, torchrun(ranks, "distributed_gpu.py", "gradient", *flag), timeout=60, env={**env, "NCCL_DEBUG": "INFO"})
            rows[-1]["transports"] = sorted(set(re.findall(r" via (\S+)", out)))
            if rows[-1]["ok"]:
                os.environ.update(env)
                break
        else:
            return rows
    out = step("distributed_gpu.py all", torchrun(ranks, "distributed_gpu.py", "all", *flag))
    rows[-1]["ok"] &= all(f"PASS {task} on {ranks} ranks ({'nccl' if cuda else 'gloo'})" in out
                          for task in ("gradient", "linear", "softmax", "measure"))
    # One wrong rank must end the job: its peers are waiting for it.
    out = step("distributed_gpu.py with one wrong rank", torchrun(ranks, "one_wrong_rank.py", "linear", *flag), expect=1)
    rows[-1]["ok"] &= f"linear failed on rank {ranks - 1} of {ranks}" in out
    train = ["transformer.py", "--steps", "16"]
    gpu = losses(step("transformer: train and save", torchrun(ranks, *train, *flag, "--save", "first")))
    cpu = losses(step("transformer: the same on CPU", torchrun(ranks, *train)))
    worst = max((abs(a - b) for a, b in zip(gpu, cpu)), default=None)
    rows.append({"name": "losses match CPU", "ok": len(gpu) == len(cpu) == 16 and worst < 2e-3, "largest_difference": worst})
    step("transformer: restart on one process", torchrun(1, "transformer.py", "--steps", "4", *flag, "--resume", "first"))
    step("transformer: profile", torchrun(ranks, "transformer.py", "--steps", "2", *flag, "--profile"))
    sampled = ["--window", "9", "--batch", "2", "--accumulate", "2", "--warmup", "3"]
    out = step("transformer: lose a worker at step 8", torchrun(ranks, "transformer.py", "--steps", "8", *sampled, *flag,
         "--checkpoints", "runs", "--every", "2", "--fail-at", "8"), expect=1)
    rows[-1]["ok"] &= "Simulated worker loss" in out
    out = step("transformer: recover", torchrun(ranks, "transformer.py", "--steps", "2", *sampled, *flag, "--recover", "runs"))
    rows[-1]["ok"] &= "Restored step 6" in out
    return rows


def labs(work, cuda, only=()):
    rows = []
    for problem in sorted((work / "gym" / "problems").glob("*/problem.py")):
        if "workers.py" not in problem.read_text() or only and problem.parent.name not in only:
            continue
        slug, solution = problem.parent.name, next((problem.parent / "solution").glob("*.py"))
        row, out = run(slug, [sys.executable, "-m", "gymkit", "./gym", "test", slug, "--lang", "python",
                              "--file", str(solution.resolve())], work, 400,
                       env={"GYMHUB_RANK_DEVICE": "cuda" if cuda else "cpu", "GYMKIT_PROGRESS_FILE": str(work / "progress.json")})
        if cuda:
            row["collectives"] = sorted(set(re.findall(r"Collectives on (.*)", out)))
            row["ok"] &= bool(row["collectives"])
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("level", choices=["scripts", "labs"])
    parser.add_argument("work", type=Path)
    parser.add_argument("--ranks", type=int, default=2)
    parser.add_argument("--cuda", action="store_true")
    parser.add_argument("--only", nargs="*", default=[])
    args = parser.parse_args()
    args.work = args.work.resolve()
    rows = labs(args.work, args.cuda, args.only) if args.level == "labs" else scripts(args.work, args.ranks, args.cuda)
    print("\nREPORT " + json.dumps(rows))
    return 0 if all(row["ok"] for row in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
