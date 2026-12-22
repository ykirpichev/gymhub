"""Check the Distributed GPU course in Modal sandboxes, on CPU and on several real GPUs.

    cpu       every PyTorch lab graded exactly as the Modal task host grades a learner's run (a fresh CPU
              sandbox each): the reference solution must pass and the starter's code must fail. ~$0.04
    scripts   the downloadable scripts with --cuda on two T4s: NCCL, training, restart, recovery. ~$0.04
    pair      the optional learner Run on two T4s, exactly as the task host starts it: the four labs that offer
              it pass, and a ring that sends first on both ranks ends with its hint. ~$0.07, at most $0.20
    labs      every PyTorch lab's reference solution through NCCL on four T4s, one GPU per process. ~$0.45

Every sandbox has no network and a hard time limit, and is terminated when its check ends.

    python -m gymhub.gymsfetch && GYMHUB_GPU_FALLBACK_IMAGE=ghcr.io/ykirpichev/gymhub/grader@sha256:... \\
        python examples/modal-distributed/check.py cpu
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import io
import json
import os
import re
import sys
import tarfile
import tempfile
import time
from pathlib import Path

from gymhub import courses, flashgpu, packages
from gymhub.envtasks import modalgpu, spend

os.environ.setdefault("GYMHUB_MODAL_APP", "gymhub-distributed-check")
HERE = Path(__file__).resolve().parent
STATIC = HERE.parents[1] / "gymhub" / "board" / "static"
GYM = "distributed-gpu"
# Sandbox shape and the most seconds it may live.
SCRIPTS = {"gpu": "T4", "count": 2, "cpu": 2.0, "memory_mb": 8192, "seconds": 900}
LABS = {"gpu": "T4", "count": 4, "cpu": 4.0, "memory_mb": 16384, "seconds": 1200}


class Backend:
    def __init__(self, data: bytes):
        self.data = data

    def fetch_bundle(self, job):
        return self.data

    def update(self, job_id, output):
        return False


def course(folder: Path):
    found, = courses.courses(only=[GYM])
    data = courses._pack(found)
    return packages.unpack(data, folder), data


def labs(gym) -> list[str]:
    """The exercises that start real processes: they all share the harness in dist_gradient."""
    return [slug for slug in gym.slugs() if (path := gym.problem_dir(slug) / "problem.py").is_file()
            and "workers.py" in path.read_text()]


def cpu(gym, data: bytes, only: list[str]) -> list[dict]:
    bundle = {"sha": packages.bundle_hash(data), "key": "local"}

    def grade(case):
        slug, should_pass = case
        folder = gym.problem_dir(slug) / ("solution" if should_pass else "starter")
        code = next(folder.glob("*.py")).read_text()
        if not should_pass:
            code += "\n\nedited = True\n"  # an unedited starter is turned away before any process starts
        job = {"id": f"check-{slug}-{int(should_pass)}", "action": "test", "gym": GYM, "slug": slug, "lang": "python", "code": code,
               "bundle": bundle, "requires": {"gpu": False, "tools": []}, "user_progress": {"version": 1, "exercises": {}}}
        started = time.monotonic()
        final = modalgpu.grade(job, Backend(data))
        row = {"lab": slug, "case": "reference" if should_pass else "starter", "status": final.get("status"),
               "passed": final.get("ok") is True, "seconds": round(time.monotonic() - started, 1),
               "usd": round(spend.price(final["usage"]) or 0, 5) if final.get("usage") else 0}
        row["ok"] = row["status"] == "done" and row["passed"] == should_pass
        print(json.dumps(row), flush=True)
        if not row["ok"] or not should_pass:
            print(final.get("output", "")[-2500 if not row["ok"] else -400:], flush=True)
        return row

    cases = [(slug, good) for slug in only or labs(gym) for good in (True, False)]
    first = grade(cases[0])  # alone, so that it unpacks the course once for the others
    with cf.ThreadPoolExecutor(8) as pool:
        return [first, *pool.map(grade, cases[1:])]


def pair(gym, data: bytes, only: list[str]) -> list[dict]:
    """What a learner gets from "Run on: Cloud 2 x T4", including the ring that only hangs on real GPUs."""
    bundle, rows = {"sha": packages.bundle_hash(data), "key": "local"}, []

    def grade(slug, code, case):
        job = {"id": f"pair-{slug}", "action": "run", "gym": GYM, "slug": slug, "lang": "python", "code": code, "bundle": bundle,
               "requires": {"gpu": False, "tools": []}, "target": {"cloud": flashgpu.PAIR}}
        final = modalgpu.grade(job, Backend(data))
        out = final.get("output", "")
        print(out[-3000:], flush=True)
        good = (final.get("ok") is True and "Collectives on" in out) if case == "reference" else (
            final.get("status") == "done" and not final.get("ok") and "both post a send first" in out)
        rows.append({"lab": slug, "case": case, "ok": good, "hardware": final.get("hardware"), **final.get("usage", {}),
                     "usd": round(spend.price(final["usage"]) or 0, 5) if final.get("usage") else 0})

    for slug in only or flashgpu.PAIR_LABS:
        grade(slug, gym.references(slug)["python"].read_text(), "reference")
    ring = gym.references("dist_ring")["python"].read_text()
    assert ring.count("if r % 2:") == 1
    grade("dist_ring", ring.replace("if r % 2:", "if False:"), "both send first")
    return rows


def scripts_tar(gym) -> bytes:
    """The two downloads with the course's own answers filled in."""
    source = (STATIC / "distributed_gpu.py").read_text()
    for slug in ("dist_gradient", "dist_linear", "dist_softmax", "dist_measure"):
        solution, = re.findall(r"```python\n(def .*?)\n```", gym.editorial(slug), re.S)
        start = source.index(solution.splitlines()[0])
        source = source[:start] + solution + source[source.index("\n\n", start):]
    project = gym.references("dist_transformer_recover")["python"].read_text()
    wrong = "    if dist.get_rank() == dist.get_world_size() - 1:\n        return partial\n    return partial + bias\n"
    assert source.count("    return partial + bias\n") == 1
    files = {"distributed_gpu.py": source, "one_wrong_rank.py": source.replace("    return partial + bias\n", wrong), "inner.py": (HERE / "inner.py").read_text(),
             "transformer.py": project + "\n\n_MILESTONE = 7\n" + (STATIC / "transformer_run.py").read_text()}
    return tar(files)


def labs_tar(gym) -> bytes:
    files = {f"gym/{path.relative_to(gym.root).as_posix()}": path.read_text()
             for path in sorted(Path(gym.root).rglob("*")) if path.is_file() and path.suffix != ".pyc"}
    return tar({**files, "inner.py": (HERE / "inner.py").read_text()})


def tar(files: dict[str, str]) -> bytes:
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as archive:
        for name, text in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(text.encode())
            archive.addfile(info, io.BytesIO(text.encode()))
    return out.getvalue()


def usd(shape: dict, seconds: float) -> float:
    each = seconds * spend.GPU_USD_S[shape["gpu"]]
    return spend.price({"gpu": shape["gpu"], "seconds": seconds, "cpu": shape["cpu"],
                        "memory_mb": shape["memory_mb"]}) + each * (shape["count"] - 1)


def on_gpus(shape: dict, work: bytes, command: list[str]) -> tuple[list[dict], dict]:
    """Run inner.py in one sandbox with several GPUs. Returns its report and what the sandbox cost."""
    import modal

    app = modal.App.lookup(modalgpu_app(), create_if_missing=True)
    print(f"Asking for {shape['count']} x {shape['gpu']}, at most ${usd(shape, shape['seconds']):.2f}", flush=True)
    started = time.monotonic()
    sandbox = modal.Sandbox.create(
        *modalgpu.MAIN, app=app, image=modal.Image.from_registry(modalgpu.image()), gpu=f"{shape['gpu']}:{shape['count']}",
        cpu=shape["cpu"], memory=shape["memory_mb"], block_network=True, timeout=shape["seconds"], tags={"gymhub": "distributed-check"})
    text = ""
    try:
        sandbox.exec("mkdir", "-p", "/in", "/work").wait()
        ready = time.monotonic()
        sandbox.filesystem.write_bytes(work, "/in/work.tar")
        sandbox.exec("tar", "-xf", "/in/work.tar", "-C", "/work").wait()
        env = {"PYTHONDONTWRITEBYTECODE": "1", "HOME": "/tmp", "OMP_NUM_THREADS": "1"}
        process = sandbox.exec("sh", "-c", " ".join(command) + " 2>&1", env=env, workdir="/work", timeout=shape["seconds"] - 60)
        for chunk in process.stdout:
            text += chunk
            print(chunk, end="", flush=True)
        process.wait()
    finally:
        sandbox.terminate()
    lived = time.monotonic() - started
    report = re.findall(r"^REPORT (.*)$", text, re.M)
    rows = json.loads(report[-1]) if report else [{"name": "report", "ok": False, "error": "The check ended without a report."}]
    return rows, {"wait_s": round(ready - started, 1), "seconds": round(lived, 1), "usd_at_most": round(usd(shape, lived), 4)}


def modalgpu_app() -> str:
    from gymhub.envtasks.modalhost import app_name

    return app_name()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("level", choices=["cpu", "scripts", "pair", "labs"])
    parser.add_argument("--only", nargs="*", default=[], help="Labs to check (cpu and labs)")
    args = parser.parse_args()
    if not modalgpu.image():
        parser.error("Set GYMHUB_GPU_FALLBACK_IMAGE to the grader image.")
    with tempfile.TemporaryDirectory() as tmp:
        gym, data = course(Path(tmp))
        if args.level in ("cpu", "pair"):
            rows = (cpu if args.level == "cpu" else pair)(gym, data, args.only)
            cost = {"seconds": round(sum(r["seconds"] for r in rows), 1), "usd": round(sum(r["usd"] for r in rows), 4)}
        elif args.level == "labs":
            rows, cost = on_gpus(LABS, labs_tar(gym), ["python3", "-u", "inner.py", "labs", "/work", "--cuda", *(["--only", *args.only] if args.only else [])])
        else:
            rows, cost = on_gpus(SCRIPTS, scripts_tar(gym), ["python3", "-u", "inner.py", "scripts", "/work", "--ranks", str(SCRIPTS["count"]), "--cuda"])
    failed = [row for row in rows if not row["ok"]]
    print("\nSUMMARY " + json.dumps({"level": args.level, "ok": not failed, "checks": len(rows), "failed": failed, **cost}), flush=True)
    for row in rows:
        print(json.dumps(row))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
