"""Arena B3: native GPU/CPU exercises as benchmark tasks. Contracts only; no executor or route.

A native exercise (a `gymkit` or `gpu_gym` package in gymhub-gyms) keeps its own grading path
(runner/adapters.py, pooled.py), progress and medals. This module describes one exercise in one
language as an Arena `benchmark_task` manifest (artifact kind `native_solution`), so an edition can
freeze it next to Harbor and SWE-bench tasks. It also defines what a native result must carry to be
compared fairly: the hardware class it ran on, and when a trusted rerun agrees with it.

    manifest(package, slug, lang, ...)   the benchmark_task envelope (contracts.task_manifest)
    profile_manifest(...)                the same for the isolated CPU functional verifier profile
                                         (native_verifier.py): new config schema 2, new task IDs
    bounded_profile_manifest(...)        the same for profile native-cpu-functional@2 (native_bounded.py):
                                         config schema 3, separate task IDs; bounded_profile_config validates
    hardware(capabilities)               the allowlisted hardware record of the machine that graded
    rerun_agrees(first, rerun)           (bool, reason): does a trusted rerun confirm a native result

Nothing here imports the runner or the board, and nothing calls it from a route: benchmark dispatch
stays disabled (docs/design/arena/worker-compatibility.md).
"""

from __future__ import annotations

import hashlib
import json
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


def profile_manifest(package: packages.Package, slug: str, lang: str, *, gyms_revision: str, harness_revision: str,
                     candidate_image: str, verifier_image: str, architecture: str, case_set_digest: str,
                     case_count: int, case_wall_sec: int = 10, overhead_sec: int = 120,
                     candidate_memory_mb: int = 256, wall_sec: int = 3600, verify_sec: int = 600, cpus: int = 1,
                     memory_mb: int = 4096, storage_mb: int = 2048) -> dict:
    """The benchmark_task for one Python gymkit exercise graded by the isolated functional verifier
    (native_verifier.PROFILE). An optional, versioned alternative to `manifest`, whose schema-1 identities
    stay as they are: this configuration (schema 2) binds the mode, the profile and isolation versions,
    the `all-starts@1` denominator, the wire bounds, the per-case allowance, and the qualified case set
    (`case_set_digest`, `case_count` from native_verifier.qualify_gym), so every such task has a new
    task ID. `environment.image` is the minimal candidate image; `verifier.image` the trusted verifier's
    image, which must differ. GPU gyms, compiled languages and call hooks are outside this profile.

    A manifest is a description, not a qualification: the CI Docker harness is not a qualified runtime,
    and benchmark dispatch stays disabled."""
    from . import native_verifier as nv

    if package.runtime != "gymkit" or (package.manifest.get("requires") or {}).get("gpu"):
        raise c.ContractError(f"{package.id}: the {nv.PROFILE} profile covers CPU gymkit exercises only")
    if slug not in package.slugs():
        raise c.ContractError(f"{package.id} has no exercise {slug!r}")
    if package.meta(slug).get("kind", "code") != "code" or not (package.problem_dir(slug) / "problem.py").is_file():
        raise c.ContractError(f"{package.id}/{slug} is not a graded code exercise")
    entry = _lang(package, lang)
    c._match(c.COMMIT, gyms_revision, "gymhub-gyms revision")
    c._image(verifier_image)
    config =profile_grading_config(
        lang=lang, file=entry["file"], gym_requires=dict(package.manifest.get("requires") or {}),
        harness_revision=harness_revision, candidate_image=candidate_image, case_set_digest=case_set_digest,
        case_count=case_count, case_wall_sec=case_wall_sec, overhead_sec=overhead_sec,
        candidate_memory_mb=candidate_memory_mb, verify_sec=verify_sec, memory_mb=memory_mb)
    if _image_digest(candidate_image) == _image_digest(verifier_image):
        raise c.ContractError("the candidate image must not be the verifier image (same content digest)")
    value = {
        "schema": 1, "kind": "benchmark_task",
        "benchmark": {"source": "gymhub-gyms", "release": f"{package.id}@{package.tests_hash(slug)}",
                      "instance_id": f"{package.id}/{slug}/{lang}", "source_revision": gyms_revision,
                      "license": LICENSE, "source_url": f"{GYMS_REPO}/tree/{gyms_revision}/{package.id}/problems/{slug}"},
        "task_digest": task_digest(package, slug),
        "artifact": {"kind": "native_solution", "max_bytes": nv.MAX_SOLUTION_BYTES, "max_files": 1,
                     "paths": [entry["file"]], "base_revision": ""},
        "verifier": {"harness": PROFILE_HARNESS, "revision": harness_revision, "image": verifier_image,
                     "config_digest": c.digest(config), "capability": "benchmark/native_solution@1"},
        "environment": {"image": candidate_image, "architecture": architecture, "network": "none",
                        "limits": {"wall_sec": wall_sec, "verify_sec": verify_sec},
                        "resources": {"cpus": cpus, "memory_mb": memory_mb, "storage_mb": storage_mb, "gpus": 0}},
        "team": {},
    }
    return c.task_manifest(value)


PROFILE_HARNESS = "gymhub-native-verifier"
_CONFIG_KEYS = ("schema kind mode profile isolation denominator_rule runtime lang file gym_requires harness_revision "
                "candidate_image case_set_digest case_count limits")
_LIMIT_KEYS = "case_wall_sec overhead_sec candidate_memory_mb"


def _image_digest(image: str) -> str:
    return image.rsplit("@", 1)[1]


def profile_grading_config(*, lang: str, file: str, gym_requires: dict, harness_revision: str, candidate_image: str,
                           case_set_digest: str, case_count: int, case_wall_sec: int, overhead_sec: int,
                           candidate_memory_mb: int, verify_sec: int, memory_mb: int) -> dict:
    """The schema-2 `native_grading` configuration of the CPU functional profile, validated: the one
    builder both `profile_manifest` and `profile_config` use. `verify_sec` and `memory_mb` are the task's
    own budget, which every case's full allowance plus the overhead reserve, and the candidate memory,
    must fit."""
    from . import native_verifier as nv

    c._text(lang, "lang")
    c._text(file, "file")
    if not file.endswith(".py") or "/" in file:
        raise c.ContractError(f"the {nv.PROFILE} profile covers Python solutions only (one file)")
    if type(gym_requires) is not dict or gym_requires.get("gpu"):
        raise c.ContractError(f"the {nv.PROFILE} profile covers CPU gymkit exercises only")
    c._match(c.COMMIT, harness_revision, "gymhub revision")
    c._match(c.SHA256, case_set_digest, "case set digest")
    c._image(candidate_image)
    for name, value in (("verify_sec", verify_sec), ("memory_mb", memory_mb)):
        if type(value) is not int or value < 1:
            raise c.ContractError(f"{name} must be a positive integer")
    for name, value, low, high in (("case_count", case_count, 1, nv.MAX_CASES),
                                   ("case_wall_sec", case_wall_sec, 1, nv.MAX_CASE_WALL_SEC),
                                   ("overhead_sec", overhead_sec, 1, verify_sec),
                                   ("candidate_memory_mb", candidate_memory_mb, 64, memory_mb)):
        if type(value) is not int or not low <= value <= high:
            raise c.ContractError(f"{name} must be an integer in [{low}, {high}]")
    if case_count * case_wall_sec + overhead_sec > verify_sec:
        raise c.ContractError("every case's full allowance plus the overhead reserve must fit verify_sec")
    config = {"schema": 2, "kind": "native_grading", "mode": nv.MODE, "profile": nv.PROFILE,
              "isolation": nv.ISOLATION_PROFILE, "denominator_rule": nv.DENOMINATOR_RULE,
              "runtime": "gymkit", "lang": lang, "file": file, "gym_requires": dict(gym_requires),
              "harness_revision": harness_revision, "candidate_image": candidate_image,
              "case_set_digest": case_set_digest, "case_count": case_count,
              "limits": {**nv.LIMITS, "case_wall_sec": case_wall_sec, "overhead_sec": overhead_sec,
                         "candidate_memory_mb": candidate_memory_mb}}
    return json.loads(c.canonical_json(config))


def profile_config(task: dict, config: dict) -> dict:
    """Validate `config` as exactly the schema-2 CPU functional-profile configuration `task` was frozen with,
    and return a normalized copy; ContractError otherwise. Matching the digest is necessary, not
    sufficient: the configuration is rebuilt with `profile_grading_config` from its own fields and the
    task's budget and must be identical (exact keys, fixed mode/profile/isolation/denominator and wire
    bounds), and the task must bind the same harness, revision, file, language, candidate image (with a
    different verifier image digest), source and zero GPUs. A schema-1 `manifest` task never matches."""
    from . import native_verifier as nv

    task = c.task_manifest(task)
    try:
        c._keys(config, _CONFIG_KEYS, "native_grading config")
        c._keys(config["limits"], " ".join(nv.LIMITS) + " " + _LIMIT_KEYS, "native_grading limits")
        env, verifier, artifact = task["environment"], task["verifier"], task["artifact"]
        limits = config["limits"]
        rebuilt = profile_grading_config(
            lang=config["lang"], file=config["file"], gym_requires=config["gym_requires"],
            harness_revision=config["harness_revision"], candidate_image=config["candidate_image"],
            case_set_digest=config["case_set_digest"], case_count=config["case_count"],
            case_wall_sec=limits["case_wall_sec"], overhead_sec=limits["overhead_sec"],
            candidate_memory_mb=limits["candidate_memory_mb"], verify_sec=env["limits"]["verify_sec"],
            memory_mb=env["resources"]["memory_mb"])
        normalized = json.loads(c.canonical_json(config))
    except (KeyError, TypeError, AttributeError) as exc:
        raise c.ContractError(f"not a {nv.PROFILE} task configuration") from exc
    instance = task["benchmark"]["instance_id"].split("/")
    bound = (rebuilt == normalized and c.digest(rebuilt) == verifier["config_digest"]
             and verifier["harness"] == PROFILE_HARNESS and verifier["revision"] == rebuilt["harness_revision"]
             and env["image"] == rebuilt["candidate_image"]
             and _image_digest(verifier["image"]) != _image_digest(env["image"])
             and env["resources"]["gpus"] == 0 and task["benchmark"]["source"] == "gymhub-gyms"
             and len(instance) == 3 and instance[2] == rebuilt["lang"]
             and artifact == {"kind": "native_solution", "max_bytes": nv.MAX_SOLUTION_BYTES, "max_files": 1,
                              "paths": [rebuilt["file"]], "base_revision": ""})
    if not bound:
        raise c.ContractError(f"not a {nv.PROFILE} task configuration")
    return rebuilt


# --- profile native-cpu-functional@2 (native_bounded.py): separate builders, config schema 3 -------------

BOUNDED_HARNESS = "gymhub-native-bounded-verifier"
_BOUNDED_KEYS = ("schema kind mode profile isolation denominator_rule runtime lang file slug params dependencies "
                 "gym_requires harness_revision candidate_image verifier_image case_set_digest case_count "
                 "slice_digest starter_sha256 allowances roles budget limits")


def bounded_limits() -> dict:
    """The fixed wire, frame, traffic and storage bounds of the @2 profile (bound into its configuration)."""
    from . import native_bounded as nb
    from .native_sandbox import frames

    return {**frames.ROLE_LIMITS, "max_case_diagnostics": nb.MAX_CASE_DIAGNOSTICS,
            "max_attempt_diagnostics": nb.MAX_ATTEMPT_DIAGNOSTICS, "tmpfs_mb": nb.TMPFS_MB,
            "storage_cap_bytes": nb.STORAGE_CAP_BYTES, "supervisor_memory_mb": nb.SUPERVISOR_MEMORY_MB,
            "supervisor_storage_mb": nb.SUPERVISOR_STORAGE_MB}


def bounded_grading_config(*, slug: str, lang: str, file: str, params, dependencies, gym_requires: dict,
                           harness_revision: str, candidate_image: str, verifier_image: str, case_set_digest: str,
                           case_count: int, slice_digest: str, starter_sha256: str, allowances: dict, roles: dict,
                           verify_sec: int, memory_mb: int, storage_mb: int, cpus: int = 1) -> dict:
    """The schema-3 `native_grading` configuration of profile `native-cpu-functional@2`, validated: the one
    builder both `bounded_profile_manifest` and `bounded_profile_config` use. It binds the exercise, the
    caller-frozen params, the dependency allowlist, both images (content digests must differ), the keyed
    case-set root and count, the private slice's digest (key and role file included), the public starter's
    hash, the Q/G/A/S/R allowances, the per-role resource caps and the task budget they must fit (time,
    memory, storage and CPUs: no role's CPU quota above the task's cpus)."""
    from . import native_bounded as nb
    from . import native_slice
    from .native_sandbox import frames

    c._text(lang, "lang")
    c._text(file, "file")
    if not file.endswith(".py") or "/" in file:
        raise c.ContractError(f"the {nb.PROFILE} profile covers Python solutions only (one file)")
    if type(gym_requires) is not dict or gym_requires.get("gpu"):
        raise c.ContractError(f"the {nb.PROFILE} profile covers CPU gymkit exercises only")
    try:
        params = list(frames.check_params(params))
        if type(dependencies) not in (list, tuple):
            raise native_slice.SliceError("bad dependency allowlist")
        dependencies = list(dependencies)
        native_slice.layout(slug, dependencies)
    except (frames.FrameError, native_slice.SliceError) as exc:
        raise c.ContractError(f"{nb.PROFILE}: {exc}") from None
    c._match(c.COMMIT, harness_revision, "gymhub revision")
    for name, value in (("case set digest", case_set_digest), ("slice digest", slice_digest)):
        c._match(c.SHA256, value, name)
    c._match(frames.HEX64, starter_sha256, "starter sha256")
    c._image(candidate_image)
    c._image(verifier_image)
    if _image_digest(candidate_image) == _image_digest(verifier_image):
        raise c.ContractError("the candidate image must not be the verifier image (same content digest)")
    for name, value in (("verify_sec", verify_sec), ("memory_mb", memory_mb), ("storage_mb", storage_mb),
                        ("cpus", cpus)):
        if type(value) is not int or value < 1:
            raise c.ContractError(f"{name} must be a positive integer")
    try:
        bound_allowances = nb.Allowances(**allowances) if type(allowances) is dict else None
        bound_roles = nb.Roles(**roles) if type(roles) is dict else None
        if bound_allowances is None or bound_roles is None:
            raise nb.BindingError("allowances and roles are objects")
        nb.check_budget(bound_allowances, bound_roles, case_count, verify_sec=verify_sec, memory_mb=memory_mb,
                        storage_mb=storage_mb, cpus=cpus)
    except (nb.BindingError, TypeError) as exc:
        raise c.ContractError(f"{nb.PROFILE}: {exc}") from None
    config = {"schema": 3, "kind": "native_grading", "mode": nb.MODE, "profile": nb.PROFILE,
              "isolation": nb.ISOLATION_PROFILE, "denominator_rule": nb.DENOMINATOR_RULE, "runtime": "gymkit",
              "lang": lang, "file": file, "slug": slug, "params": params, "dependencies": dependencies,
              "gym_requires": dict(gym_requires), "harness_revision": harness_revision,
              "candidate_image": candidate_image, "verifier_image": verifier_image,
              "case_set_digest": case_set_digest, "case_count": case_count, "slice_digest": slice_digest,
              "starter_sha256": starter_sha256, "allowances": bound_allowances.as_config(),
              "roles": bound_roles.as_config(),
              "budget": {"verify_sec": verify_sec, "memory_mb": memory_mb, "storage_mb": storage_mb, "cpus": cpus},
              "limits": bounded_limits()}
    return json.loads(c.canonical_json(config))


def bounded_profile_manifest(package: packages.Package, slug: str, lang: str, *, gyms_revision: str,
                             harness_revision: str, candidate_image: str, verifier_image: str, architecture: str,
                             params, case_set_digest: str, case_count: int, slice_digest: str, allowances: dict,
                             roles: dict, dependencies=(), wall_sec: int = 3600, verify_sec: int = 900,
                             cpus: int = 1, memory_mb: int = 4096, storage_mb: int = 2048) -> dict:
    """The benchmark_task for one Python gymkit exercise graded by profile `native-cpu-functional@2`: new
    task identities, separate from `manifest` (schema 1) and `profile_manifest` (@1), whose IDs and fixtures
    stay as they are. A description, not a qualification: the CI harness is not a qualified runtime and
    benchmark dispatch stays disabled."""
    from . import native_bounded as nb

    if package.runtime != "gymkit" or (package.manifest.get("requires") or {}).get("gpu"):
        raise c.ContractError(f"{package.id}: the {nb.PROFILE} profile covers CPU gymkit exercises only")
    if slug not in package.slugs():
        raise c.ContractError(f"{package.id} has no exercise {slug!r}")
    if package.meta(slug).get("kind", "code") != "code" or not (package.problem_dir(slug) / "problem.py").is_file():
        raise c.ContractError(f"{package.id}/{slug} is not a graded code exercise")
    entry = _lang(package, lang)
    c._match(c.COMMIT, gyms_revision, "gymhub-gyms revision")
    starter = package.problem_dir(slug) / "starter" / entry["file"]
    if not starter.is_file():
        raise c.ContractError(f"{package.id}/{slug} has no {lang} starter")
    config = bounded_grading_config(
        slug=slug, lang=lang, file=entry["file"], params=params, dependencies=list(dependencies),
        gym_requires=dict(package.manifest.get("requires") or {}), harness_revision=harness_revision,
        candidate_image=candidate_image, verifier_image=verifier_image, case_set_digest=case_set_digest,
        case_count=case_count, slice_digest=slice_digest,
        starter_sha256=hashlib.sha256(starter.read_bytes()).hexdigest(), allowances=allowances, roles=roles,
        verify_sec=verify_sec, memory_mb=memory_mb, storage_mb=storage_mb, cpus=cpus)
    value = {
        "schema": 1, "kind": "benchmark_task",
        "benchmark": {"source": "gymhub-gyms", "release": f"{package.id}@{package.tests_hash(slug)}",
                      "instance_id": f"{package.id}/{slug}/{lang}", "source_revision": gyms_revision,
                      "license": LICENSE, "source_url": f"{GYMS_REPO}/tree/{gyms_revision}/{package.id}/problems/{slug}"},
        "task_digest": task_digest(package, slug),
        "artifact": {"kind": "native_solution", "max_bytes": MAX_SOLUTION_BYTES, "max_files": 1,
                     "paths": [entry["file"]], "base_revision": ""},
        "verifier": {"harness": BOUNDED_HARNESS, "revision": harness_revision, "image": verifier_image,
                     "config_digest": c.digest(config), "capability": "benchmark/native_solution@1"},
        "environment": {"image": candidate_image, "architecture": architecture, "network": "none",
                        "limits": {"wall_sec": wall_sec, "verify_sec": verify_sec},
                        "resources": {"cpus": cpus, "memory_mb": memory_mb, "storage_mb": storage_mb, "gpus": 0}},
        "team": {},
    }
    return c.task_manifest(value)


def bounded_profile_config(task: dict, config: dict) -> dict:
    """Validate `config` as exactly the @2 configuration `task` was frozen with and return a normalized
    copy; ContractError otherwise. The configuration is rebuilt by `bounded_grading_config` from its own
    fields and the task's own budget and must be identical; the task must bind the same harness, revision,
    candidate image (environment.image), verifier image (verifier.image), exercise and language, file, source
    and zero GPUs. A self-consistent configuration with unsupported values is refused by the rebuild."""
    from . import native_bounded as nb

    task = c.task_manifest(task)
    try:
        c._keys(config, _BOUNDED_KEYS, "native_grading config")
        env, verifier, artifact = task["environment"], task["verifier"], task["artifact"]
        rebuilt = bounded_grading_config(
            slug=config["slug"], lang=config["lang"], file=config["file"], params=config["params"],
            dependencies=config["dependencies"], gym_requires=config["gym_requires"],
            harness_revision=config["harness_revision"], candidate_image=config["candidate_image"],
            verifier_image=config["verifier_image"], case_set_digest=config["case_set_digest"],
            case_count=config["case_count"], slice_digest=config["slice_digest"],
            starter_sha256=config["starter_sha256"], allowances=config["allowances"], roles=config["roles"],
            verify_sec=env["limits"]["verify_sec"], memory_mb=env["resources"]["memory_mb"],
            storage_mb=env["resources"]["storage_mb"], cpus=env["resources"]["cpus"])
        normalized = json.loads(c.canonical_json(config))
    except (KeyError, TypeError, AttributeError) as exc:
        raise c.ContractError(f"not a {nb.PROFILE} task configuration") from exc
    instance = task["benchmark"]["instance_id"].split("/")
    bound = (rebuilt == normalized and c.digest(rebuilt) == verifier["config_digest"]
             and verifier["harness"] == BOUNDED_HARNESS and verifier["revision"] == rebuilt["harness_revision"]
             and env["image"] == rebuilt["candidate_image"] and verifier["image"] == rebuilt["verifier_image"]
             and env["resources"]["gpus"] == 0 and task["benchmark"]["source"] == "gymhub-gyms"
             and len(instance) == 3 and instance[1] == rebuilt["slug"] and instance[2] == rebuilt["lang"]
             and artifact == {"kind": "native_solution", "max_bytes": MAX_SOLUTION_BYTES, "max_files": 1,
                              "paths": [rebuilt["file"]], "base_revision": ""})
    if not bound:
        raise c.ContractError(f"not a {nb.PROFILE} task configuration")
    return rebuilt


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
