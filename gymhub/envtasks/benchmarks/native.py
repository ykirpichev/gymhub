"""Arena B3: native GPU/CPU exercises as benchmark tasks. Contracts only; no executor or route.

A native exercise (a `gymkit` or `gpu_gym` package in gymhub-gyms) keeps its own grading path
(runner/adapters.py, pooled.py), progress and medals. This module describes one exercise in one
language as an Arena `benchmark_task` manifest (artifact kind `native_solution`), so an edition can
freeze it next to Harbor and SWE-bench tasks. It also defines what a native result must carry to be
compared fairly: the hardware class it ran on, and when a trusted rerun agrees with it.

    manifest(package, slug, lang, ...)   the benchmark_task envelope (contracts.task_manifest)
    hardware(capabilities)               the allowlisted hardware record of the machine that graded
    rerun_agrees(first, rerun)           (bool, reason): does a trusted rerun confirm a native result

Nothing here imports the runner or the board, and nothing calls it from a route: benchmark dispatch
stays disabled (docs/design/arena/worker-compatibility.md).
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

from gymhub import packages

from . import contracts as c

GYMS_REPO = "https://github.com/ykirpichev/gymhub-gyms"
LICENSE = "Content CC-BY-4.0; code MIT (gymhub-gyms LICENSE, LICENSE-CODE)"
RUNTIMES = ("gymkit", "gpu_gym")
MAX_SOLUTION_BYTES = 200_000  # the board's own limit on a submitted solution (board/app.py)
MAX_GPUS_RECORDED = 8
ARCHES = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "arm64", "arm64": "arm64"}
TIME_TOLERANCE = 0.10  # a rerun on the same hardware class may differ by 10% before it disagrees
MAX_TOLERANCE = 0.5
MAX_CLASS = 128


def task_digest(package: packages.Package, slug: str) -> str:
    """sha256 of every file that decides pass or fail (packages.Package.tests_hash, in full): grader
    files only. The statement, hints, editorial, starter and reference solutions are left out."""
    directory = package.problem_dir(slug)
    out = hashlib.sha256()
    for path in package.grader_files(slug):
        relative = path.relative_to(directory)
        if relative.parts[:1] == ("solution",) or str(relative) in packages.COMPILED_REFERENCES:
            continue
        out.update(str(relative).encode() + b"\0" + path.read_bytes() + b"\0")
    return "sha256:" + out.hexdigest()


def _lang(package: packages.Package, lang: str) -> dict:
    for entry in package.langs:
        if entry.get("id") == lang:
            return entry
    raise c.ContractError(f"{package.id} has no language {lang!r}")


def manifest(package: packages.Package, slug: str, lang: str, *, gyms_revision: str, harness_revision: str,
             image: str, architecture: str, wall_sec: int = 3600, verify_sec: int = 600, cpus: int = 1,
             memory_mb: int = 4096, storage_mb: int = 2048) -> dict:
    """The benchmark_task for one native exercise in one language, validated by contracts.task_manifest.

    `gyms_revision` is the gymhub-gyms commit (gyms.lock), `harness_revision` the gymhub commit whose
    runner grades it, `image` the worker image by digest that runs that runner. A GPU gym needs one GPU.
    """
    if package.runtime not in RUNTIMES:
        raise c.ContractError(f"{package.id}: runtime {package.runtime!r} is not a native runtime")
    if slug not in package.slugs():
        raise c.ContractError(f"{package.id} has no exercise {slug!r}")
    meta = package.meta(slug)
    if meta.get("kind", "code") != "code":
        raise c.ContractError(f"{package.id}/{slug} is a {meta.get('kind')!r} exercise, not code")
    if not (package.problem_dir(slug) / "problem.py").is_file():
        raise c.ContractError(f"{package.id}/{slug} has no grader")
    entry = _lang(package, lang)
    c._match(c.COMMIT, gyms_revision, "gymhub-gyms revision")
    c._match(c.COMMIT, harness_revision, "gymhub revision")
    requires = dict(package.manifest.get("requires") or {})
    gpu = bool(requires.get("gpu")) or package.runtime == "gpu_gym"
    config = {"schema": 1, "kind": "native_grading", "runtime": package.runtime, "lang": lang,
              "file": entry["file"], "gym_requires": requires, "harness_revision": harness_revision}
    value = {
        "schema": 1, "kind": "benchmark_task",
        "benchmark": {"source": "gymhub-gyms", "release": f"{package.id}@{package.tests_hash(slug)}",
                      "instance_id": f"{package.id}/{slug}/{lang}", "source_revision": gyms_revision,
                      "license": LICENSE, "source_url": f"{GYMS_REPO}/tree/{gyms_revision}/{package.id}/problems/{slug}"},
        "task_digest": task_digest(package, slug),
        "artifact": {"kind": "native_solution", "max_bytes": MAX_SOLUTION_BYTES, "max_files": 1,
                     "paths": [entry["file"]], "base_revision": ""},
        "verifier": {"harness": f"gymhub-{package.runtime}", "revision": harness_revision, "image": image,
                     "config_digest": c.digest(config), "capability": "benchmark/native_solution@1"},
        "environment": {"image": image, "architecture": architecture, "network": "none",
                        "limits": {"wall_sec": wall_sec, "verify_sec": verify_sec},
                        "resources": {"cpus": cpus, "memory_mb": memory_mb, "storage_mb": storage_mb,
                                      "gpus": 1 if gpu else 0}},
        "team": {},
    }
    return c.task_manifest(value)


def _short(value, limit=128):
    return value.strip()[:limit] if isinstance(value, str) and value.strip() else None


def hardware(capabilities: dict | None) -> dict:
    """What a native result records about the machine that graded it, from the runner's capabilities
    (runner/capabilities.py): the hardware class results are grouped by (as routing.hardware: the first GPU's name, else the CPU architecture), the CPU
    architecture and each GPU's name, compute capability and memory. Nothing else is copied."""
    caps = capabilities if isinstance(capabilities, dict) else {}
    gpus = []
    for gpu in (caps.get("gpus") or [])[:MAX_GPUS_RECORDED] if isinstance(caps.get("gpus"), list) else []:
        if not isinstance(gpu, dict) or not _short(gpu.get("name")):
            continue
        memory = gpu.get("memory_gb")
        ok_memory = isinstance(memory, (int, float)) and not isinstance(memory, bool) and math.isfinite(memory) and memory >= 0
        gpus.append({"name": _short(gpu["name"]), "compute_capability": _short(gpu.get("compute_capability"), 16),
                     "memory_gb": memory if ok_memory else None})
    arch = ARCHES.get(caps["arch"].lower()) if isinstance(caps.get("arch"), str) else None
    return {"class": _short(gpus[0]["name"]) if gpus else (f"CPU {arch}" if arch else "unknown"),
            "arch": arch, "gpus": gpus}


def _class(result: dict) -> str | None:
    """The result's hardware class when it is a known, canonical one: a trimmed nonempty string of at
    most MAX_CLASS characters, not "unknown". Anything else is None (and never compares equal)."""
    record = result.get("hardware")
    value = record.get("class") if isinstance(record, dict) else None
    if (not isinstance(value, str) or not value or value != value.strip() or len(value) > MAX_CLASS
            or not value.isprintable() or value == "unknown"):
        return None
    return value


def rerun_agrees(first: dict, rerun: dict, *, tolerance: float = TIME_TOLERANCE) -> tuple[bool, str]:
    """Whether a trusted rerun confirms a native result. Each is {"status": passed|failed, "time_ms":
    number or None, "hardware": hardware(...)}. The verdict must be the same. A timed result must have
    been rerun on the same known hardware class, and the times may differ by at most `tolerance` of the
    slower one; untimed results (CPU exercises without a benchmark) compare verdicts only.

    The hardware class is coarse on purpose: a GPU model, or only "CPU amd64"/"CPU arm64". The same
    class is not proof of the same machine-level performance (clocks, cooling, other load), which is
    why the tolerance exists and why a disagreement is reported, not averaged away.

    `tolerance` must be a finite number in [0, MAX_TOLERANCE]; anything else is a configuration error
    (ValueError), even when no times are compared."""
    if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)) or not math.isfinite(tolerance) \
            or not 0 <= tolerance <= MAX_TOLERANCE:
        raise ValueError(f"tolerance must be a finite number in [0, {MAX_TOLERANCE}]")
    for name, result in (("first", first), ("rerun", rerun)):
        if not isinstance(result, dict) or result.get("status") not in ("passed", "failed"):
            return False, f"{name} has no passed/failed verdict"
    if first["status"] != rerun["status"]:
        return False, "verdicts differ"
    times = [result.get("time_ms") for result in (first, rerun)]
    if times == [None, None]:
        return True, "same verdict"
    if any(isinstance(t, bool) or not isinstance(t, (int, float)) or not math.isfinite(t) or t <= 0 for t in times):
        return False, "one result is timed and the other is not, or a time is invalid"
    classes = [_class(first), _class(rerun)]
    if None in classes or classes[0] != classes[1]:
        return False, "timed results need the same known hardware class"
    if abs(times[0] - times[1]) > tolerance * max(times):
        return False, "times differ by more than the tolerance"
    return True, "same verdict and time within tolerance"


def _cli(argv: list[str] | None = None) -> int:
    import argparse
    import json

    parser = argparse.ArgumentParser(prog="python -m gymhub.envtasks.benchmarks.native",
                                     description="Print a native exercise's benchmark_task manifest and its task ID.")
    parser.add_argument("gym", help="gym package directory, e.g. gyms/algo")
    parser.add_argument("slug")
    parser.add_argument("lang")
    parser.add_argument("--gyms-revision", required=True)
    parser.add_argument("--harness-revision", required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--architecture", required=True, choices=["amd64", "arm64"])
    args = parser.parse_args(argv)
    value = manifest(packages.load(Path(args.gym)), args.slug, args.lang, gyms_revision=args.gyms_revision,
                     harness_revision=args.harness_revision, image=args.image, architecture=args.architecture)
    print(json.dumps({"task_id": c.task_id(value), "manifest": value}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
