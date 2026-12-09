"""How fast and how expensive is grading the GPU gyms on Modal's cheapest GPU (T4)?

On demand only: one run of this script, every sandbox terminated in `finally`, nothing scheduled.

Measures, from wherever it runs (the "Modal T4 grading" workflow):
  image_import_s      the grader image pulled from GHCR into Modal (once per image digest, not per submission)
  starts              fresh T4 sandboxes: create -> first command (s)
  submissions         one submission as the board would send it: fresh T4 sandbox, compile + test one
                      exercise, terminate; wall time and billed seconds -> $ per submission
  sweep               every exercise of the CUDA lab (gyms/gpu) and the Triton gym with the solution in its
                      editorial: pass/fail on the T4, compile time, test time, bench ratio vs PyTorch,
                      untouched starter rejected, a compile error rejected

Cost guard: cpu=1 core, memory=4 GiB, sandbox timeout 25 min, every command 4 min; a full run is roughly
40 T4-minutes (about $0.50 at sandbox rates).

    python examples/modal-t4/measure.py --gyms gyms --out t4.json
    python examples/modal-t4/measure.py --billing          # this app's Modal bill for today, by resource
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import json
import time
from pathlib import Path

import modal

APP_NAME = "gymhub-t4-measure"
IMAGES = ["ghcr.io/ykirpichev/gymhub/grader:cuda", "ghcr.io/ykirpichev/gymhub/grader:cuda12"]
GPU = "T4"
CPU, MEM_MIB = 1.0, 4096
# Modal list prices per second (modal.com/pricing, Dec 2026); sandboxes pay 3x for CPU and memory.
PRICE = {"T4": 0.000150, "L4": 0.000206, "cpu_core": 0.00003942, "mem_gib": 0.00000667}
HERE = Path(__file__).resolve().parent


def per_second(gpu=GPU):
    return PRICE[gpu] + CPU * PRICE["cpu_core"] + MEM_MIB / 1024 * PRICE["mem_gib"]


def sh(sb, cmd, timeout=None):
    t = time.perf_counter()
    p = sb.exec("sh", "-c", cmd, timeout=timeout)
    p.wait()
    return p.returncode, p.stdout.read(), p.stderr.read(), round(time.perf_counter() - t, 2)


class Box:
    """A T4 sandbox that is always terminated, with its lifetime (what Modal bills) recorded."""

    def __init__(self, app, image, timeout=600):
        self.t0 = time.perf_counter()
        self.sb = modal.Sandbox.create(app=app, image=image, gpu=GPU, cpu=CPU, memory=MEM_MIB, timeout=timeout,
                                       tags={"purpose": "t4-measure"})
        try:
            self.sb.exec("true").wait()
        except BaseException:
            self.sb.terminate()
            raise
        self.start_s = round(time.perf_counter() - self.t0, 2)

    def close(self):
        try:
            self.sb.terminate()
        finally:
            self.life_s = round(time.perf_counter() - self.t0, 2)


def image_for(tag, gyms: Path):
    return (modal.Image.from_registry(tag)
            .add_local_dir(gyms / "gpu", "/gyms/gpu")
            .add_local_dir(gyms / "triton", "/gyms/triton")
            .add_local_file(HERE / "inner.py", "/opt/measure/inner.py")
            .add_local_file(HERE / "wrappers.py", "/opt/measure/wrappers.py"))


def submission(app, image, gym, lang, slug):
    box = Box(app, image, timeout=300)
    try:
        rc, out, err, s = sh(box.sb, f"QUICK=1 python /opt/measure/inner.py /gyms/{gym} {lang} {slug}", timeout=240)
        row = json.loads(out.strip().splitlines()[-1])["exercises"][0] if rc == 0 else {"error": err[-800:]}
    finally:
        box.close()
    return {"slug": f"{gym}/{slug}", "start_s": box.start_s, "grade_s": s, "test_cold_s": row.get("test_cold_s"),
            "pass": row.get("pass"), "billed_s": box.life_s, "usd": round(box.life_s * per_second(), 5)}


def sweep(app, image, gym, lang):
    box = Box(app, image, timeout=1500)
    try:
        rc, out, err, s = sh(box.sb, f"python /opt/measure/inner.py /gyms/{gym} {lang}", timeout=1440)
        try:
            res = json.loads(out.strip().splitlines()[-1])
        except Exception:  # a crash or a timeout: keep the partial rows inner.py printed to stderr
            rows = [json.loads(line) for line in err.splitlines() if line.startswith("{")]
            res = {"gym": gym, "lang": lang, "exercises": rows, "error": f"rc={rc} " + err[-800:]}
    finally:
        box.close()
    res.update(sweep_s=s, billed_s=box.life_s, usd=round(box.life_s * per_second(), 4))
    return res


def billing():
    ws = modal.Workspace.from_context() if hasattr(modal, "Workspace") else None
    start = dt.datetime.now(dt.timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - dt.timedelta(days=1)
    try:
        rows = ws.billing.report(start=start, resolution="h", tag_names=["*"]) if ws else \
            modal.billing.workspace_billing_report(start=start, resolution="h", tag_names=["*"])
    except Exception as exc:
        return {"error": repr(exc)}
    keep = []
    for r in rows:
        get = (lambda k: r[k]) if isinstance(r, dict) else (lambda k: getattr(r, k))
        if APP_NAME in str(get("description")):
            keep.append({"hour": str(get("interval_start")), "cost": str(get("cost"))})
    return {"app": APP_NAME, "rows": keep}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gyms", default="gyms")
    ap.add_argument("--out")
    ap.add_argument("--submissions", type=int, default=3)
    ap.add_argument("--billing", action="store_true")
    args = ap.parse_args()
    if args.billing:
        res = billing()
        print(json.dumps(res, indent=2, default=str))
        if args.out:
            Path(args.out).write_text(json.dumps(res, indent=2, default=str))
        return

    gyms = Path(args.gyms)
    app = modal.App.lookup(APP_NAME, create_if_missing=True)
    out = {"modal": modal.__version__, "gpu": GPU, "cpu": CPU, "memory_mib": MEM_MIB,
           "usd_per_second": round(per_second(), 7), "errors": []}

    # 1. Image import + first start, and a GPU/driver check. CUDA 13 needs driver >= 580; else cuda12.
    image = None
    for tag in IMAGES:
        t = time.perf_counter()
        base = modal.Image.from_registry(tag)
        try:
            base.build(app)
        except Exception as exc:
            out["errors"].append(f"build {tag}: {exc!r}")
            continue
        out.setdefault("image_import_s", {})[tag] = round(time.perf_counter() - t, 1)
        img = image_for(tag, gyms)
        box = Box(app, img)
        try:
            rc, so, se, _ = sh(box.sb, "nvidia-smi --query-gpu=name,driver_version,compute_cap --format=csv,noheader;"
                                       " python -c 'import torch;print(torch.__version__,torch.version.cuda,"
                                       "torch.cuda.is_available())'", timeout=120)
        finally:
            box.close()
        out.setdefault("probe", {})[tag] = {"first_start_s": box.start_s, "out": (so + se).strip()[-400:]}
        if so.strip().endswith("True"):
            image, out["image"] = img, tag
            break
    if image is None:
        out["errors"].append("no grader image can use the T4")
        return finish(out, args)

    # 2. Per-submission: a fresh sandbox per submission, a light and a heavy exercise.
    subs = []
    for i in range(args.submissions):
        for gym, lang, slug in (("gpu", "cuda", "vector_add"), ("gpu", "cuda", "attention_fp16"),
                                ("triton", "triton", "row_softmax")):
            try:
                subs.append(submission(app, image, gym, lang, slug))
            except Exception as exc:
                out["errors"].append(f"submission {slug}: {exc!r}")
    out["submissions"] = subs

    # 3. The sweep: both gyms at once, one sandbox each.
    with cf.ThreadPoolExecutor(2) as pool:
        futs = {pool.submit(sweep, app, image, g, l): g for g, l in (("gpu", "cuda"), ("triton", "triton"))}
        for f in cf.as_completed(futs):
            try:
                out.setdefault("sweep", {})[futs[f]] = f.result()
            except Exception as exc:
                out["errors"].append(f"sweep {futs[f]}: {exc!r}")
    return finish(out, args)


def finish(out, args):
    text = json.dumps(out, indent=2)
    print(text)
    if args.out:
        Path(args.out).write_text(text)


if __name__ == "__main__":
    main()
