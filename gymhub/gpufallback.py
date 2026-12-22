"""Grading GPU runs on a cloud T4 and bundled Python exercises on a cloud CPU when none of the submitter's own workers can (docs/design/gpu-fallback.md).

With workers only, a member's GPU run waits for that member's own worker. With the fallback on, an
admin's Modal task host (gymhub/envtasks/modalgpu.py) takes it instead: one fresh sandbox per run,
no network, the grader image, terminated when the run ends. Measured on 9 Dec 2026: ~13 s and ~$0.003
per CUDA test (examples/modal-t4/).

When the host takes a job (`takes`, used by the board's lease rules):
  - the board has it on (GYMHUB_GPU_FALLBACK=1) and the host says `gpu_fallback` (only an admin's
    machine may: the board drops it from anyone else's heartbeat)
  - a GPU run, test or bench, or a bundled CPU Python job with GYMHUB_PYTHON_FALLBACK=1
    and a dual-capability host. Both draw from the same allowance
  - the submitter has no online worker of their own that could grade it (their own worker always wins)
  - today's spend is under the submitter's daily allowance (GYMHUB_GPU_FALLBACK_USER_USD, default 0.10;
    admins have no allowance of their own) and under the board's Modal limit (GYMHUB_DAILY_MODAL_USD, gymhub/envtasks/spend.py)

On demand only: the board wakes the host when it queues such a job (`wake_if_needed`); nothing is scheduled.
The host reports each sandbox's usage with the result; the board prices it and adds it to the
submitter's day (gpu_spend/{day}__{uid}) and to the board's day (modal_spend/{day}, kind "gpu" or "cpu").
Results are labelled with the hardware (e.g. "Tesla T4 (Modal)"), so best times never mix GPUs.

    gpu_spend/{day}__{uid}   uid, day, usd, count, seconds, updated_at
"""

from __future__ import annotations

import os
import time

from gymhub import flashgpu, routing
from gymhub.store import Store, now

ACTIONS = {"run", "test", "bench"}


def enabled() -> bool:
    return os.environ.get("GYMHUB_GPU_FALLBACK", "").strip().lower() in ("1", "true", "yes", "on")


def user_daily_usd() -> float:
    """The most one member's runs may cost on the cloud GPU per UTC day (0: no fallback for members)."""
    try:
        return max(0.0, float(os.environ.get("GYMHUB_GPU_FALLBACK_USER_USD", "") or 0.10))
    except ValueError:
        return 0.10


def is_admin(store: Store, uid: str) -> bool:
    """Admins' runs have no per-member allowance (the board's Modal limit still applies)."""
    if uid == "local-dev" and os.environ.get("GYMHUB_AUTH") == "dev":
        return True  # localhost admin has no users document
    return bool(uid) and (store.get("users", uid) or {}).get("role") == "admin"


def is_fallback_host(capabilities: dict | None) -> bool:
    caps = capabilities or {}
    return bool(caps.get("gpu_fallback") or caps.get("rattle_fallback"))


def wants_gpu(job: dict) -> bool:
    return job.get("action") in ACTIONS and bool((job.get("requires") or {}).get("gpu"))


def scratchpad(job: dict) -> bool:
    return job.get("action") == "run" and (job.get("options") or {}).get("scratchpad") is True


def wants_rattle(job: dict) -> bool:
    from gymhub.gymversions import bundle_for_job

    return (job.get("action") in ("run", "test") and routing.modal_rattle_job(job)
            and job.get("isolated") is True and bundle_for_job(job) is not None)


def wants_cpu(job: dict) -> bool:
    """Rattle and Python use published bundles. Python scratchpads carry their own source."""
    from gymhub.gymversions import bundle_for_job

    if wants_rattle(job):
        return True
    return (os.environ.get("GYMHUB_PYTHON_FALLBACK") == "1" and job.get("action") in ACTIONS
            and job.get("lang") == "python" and (job.get("requires") or {}).get("gpu") is False
            and (scratchpad(job) or bundle_for_job(job) is not None))


def _doc_id(uid: str, day: str | None = None) -> str:
    from gymhub.envtasks import spend

    return f"{day or spend.day()}__{uid}"


def spent_today(store: Store, uid: str) -> float:
    return float((store.get("gpu_spend", _doc_id(uid)) or {}).get("usd") or 0)


def over_limit(store: Store, uid: str) -> str:
    """'' while this member's runs may use the cloud GPU today, else why not (shown with the job)."""
    from gymhub.envtasks import spend

    limit = user_daily_usd()
    if not uid or (not is_admin(store, uid) and (not limit or spent_today(store, uid) >= limit)):
        return ("You have used today's cloud grading allowance. Your runs wait for one of your own workers "
                "(add one on the Compute page), or run again after 00:00 UTC.")
    board = spend.daily_usd()
    if board and spend.spent_today(store) >= board:
        return ("The board reached today's cloud grading budget. Your runs wait for one of your own workers "
                "(add one on the Compute page), or run again after 00:00 UTC.")
    return ""


def charge(store: Store, uid: str, usage: dict, gym: str = "", slug: str = "") -> float:
    """Add one sandbox's usage to the board's day and the member's day; returns the dollars added."""
    from gymhub.envtasks import spend

    usd = spend.charge(store, usage, gym, slug)
    if not usd or not uid:
        return usd
    day = spend.day()

    def add(doc: dict | None) -> dict:
        doc = dict(doc or {"uid": uid, "day": day, "usd": 0.0, "count": 0, "seconds": 0.0})
        doc["usd"] = round(float(doc.get("usd") or 0) + usd, 6)
        doc["count"] = int(doc.get("count") or 0) + 1
        doc["seconds"] = round(float(doc.get("seconds") or 0) + float(usage.get("seconds") or 0), 3)
        doc["updated_at"] = now()
        return doc

    store.transact("gpu_spend", _doc_id(uid, day), add)
    return usd


_hosts_cache: dict[str, tuple[object, float, list[tuple[str, dict]]]] = {}


def _hosts(store: Store) -> list[tuple[str, dict]]:
    """The fallback hosts (runners/ docs), cached for 30 s per board instance and store."""
    cached = _hosts_cache.get("all")
    if cached and cached[0] is store and time.time() - cached[1] < 30:
        return cached[2]
    found = [(doc_id, doc) for doc_id, doc in store.recent("runners", "heartbeat_at", 100)
             if is_fallback_host(doc.get("capabilities"))]
    _hosts_cache["all"] = (store, time.time(), found)
    return found


def _ready(store: Store, cpu: bool = False, *, rattle: bool = False) -> list[dict]:
    """Only wake compatible hosts. Old GPU-only hosts may coexist during rollout."""
    if not enabled():
        return []
    from gymhub.envtasks import remote

    capability = "rattle_modal" if rattle else "python_fallback" if cpu else "gpu_fallback"
    return [doc["capabilities"] for _id, doc in _hosts(store)
            if now() - float(doc.get("heartbeat_at") or 0) < remote.WAKEABLE_SEC
            and doc["capabilities"].get(capability)]


def available(store: Store, cpu: bool = False) -> bool:
    return bool(_ready(store, cpu))


def grades(store: Store) -> dict | None:
    """What the cloud grades for someone with no worker of their own ({"python", "gpu"}), or None."""
    python = os.environ.get("GYMHUB_PYTHON_FALLBACK") == "1" and available(store, cpu=True)
    gpu = available(store)
    return {"python": python, "gpu": gpu} if python or gpu else None


def own_grader_online(store: Store, job: dict, exclude: str = "", cache: dict | None = None) -> bool:
    """Has the submitter an online worker of their own that could grade this job? Theirs always comes first."""
    from gymhub import health, routing

    uid = job.get("uid") or ""
    if not uid:
        return False
    cache = {} if cache is None else cache
    if uid not in cache:
        machines = []
        for worker_id, doc in store.where("workers", "owner_uid", uid):
            if doc.get("revoked") or worker_id == exclude:
                continue
            runner = store.get("runners", worker_id) or {}
            if is_fallback_host(runner.get("capabilities")):
                continue
            if time.time() - float(runner.get("heartbeat_at") or 0) < health.RUNNER_ONLINE_SECONDS:
                machines.append(runner)
        cache[uid] = machines
    return any(
        routing.serves(runner, job.get("gym", ""), bool(job.get("bundle")))
        and not routing.refuses(runner.get("capabilities"), job)
        and routing.unmet(routing.for_job(runner.get("capabilities"), job), job.get("requires")) is None
        for runner in cache[uid]
    )


def _scratch_device(store: Store, job: dict, host: dict) -> str | None:
    """Check both at selection and lease. Never send snippets to a grader-only host."""
    uid = job.get("uid")
    if not uid or not job.get("isolated") or job.get("lang") != "python" or host.get("python_scratch") is not True:
        return None
    if wants_gpu(job):
        return host.get("gpu_fallback") if is_admin(store, uid) else None
    if host.get("python_fallback") is True and wants_cpu(job):
        return "CPU"
    return None


def _job_hosts(store: Store, job: dict, cpu: bool) -> list[dict]:
    hosts = _ready(store, cpu, rattle=wants_rattle(job))
    if job.get("rattle_lesson"):
        return [host for host in hosts if host.get("rattle_lessons")]
    if scratchpad(job):
        from gymhub.envtasks import remote

        return [host for host in hosts if _scratch_device(store, job, host)
                and remote._modal_link(str(host.get("wake_url") or ""))]
    return hosts


def takes(store: Store, job: dict, host_id: str, cache: dict | None = None, *, host: dict | None = None) -> bool:
    """May the fallback host grade this job now? (The rest of the lease rules do not apply to it.)"""
    host = host or {}
    if not enabled():
        return False
    if flashgpu.selected(job) == flashgpu.PAIR:  # a CPU lab on two GPUs; reserve_native checks the allowance
        return bool(host.get("gpu_fallback") and flashgpu.PAIR in host.get("flash_gpus", []) and job.get("bundle") and job.get("uid"))
    if wants_rattle(job):
        if host.get("rattle_modal") is not True:
            return False
    elif not ((host.get("gpu_fallback") and wants_gpu(job)) or (host.get("python_fallback") is True and wants_cpu(job))):
        return False
    target = job.get("target")
    if scratchpad(job):
        device = _scratch_device(store, job, host)
        return bool(device and target == {"cloud": device} and not over_limit(store, job["uid"]))
    if flashgpu.targets(job) or (chosen(job) and target["cloud"] in flashgpu.DEVICES):
        device = flashgpu.selected(job)
        return bool(device and device in host.get("flash_gpus", []) and wants_gpu(job) and job.get("bundle") and job.get("uid"))
    if target and (not chosen(job) or (target["cloud"] == "CPU") != wants_cpu(job)):
        return False  # sent to one of their machines ("Run on")
    if not target and own_grader_online(store, job, exclude=host_id, cache=cache):
        return False
    return not over_limit(store, job.get("uid") or "")


def chosen(job: dict) -> bool:
    """Did the learner pick the cloud GPU in "Run on" ({"cloud": "T4"})? Then it runs there even when one
    of their own workers is online."""
    target = job.get("target")
    return isinstance(target, dict) and set(target) == {"cloud"}


def choice(store: Store, job: dict) -> dict | None:
    """The "Run on" entry for the cloud GPU (gymhub/board/runtargets.py), or None when it cannot take this job.
    `left` is what remains of the member's allowance today, in dollars."""
    cpu = wants_cpu(job)
    if flashgpu.targets(job) or not (cpu or wants_gpu(job)) or not (hosts := _job_hosts(store, job, cpu)):
        return None
    device = "CPU" if cpu else str(hosts[0]["gpu_fallback"])
    uid = job.get("uid") or ""
    limit = user_daily_usd()
    left = max(0.0, limit - spent_today(store, uid))
    allowance = "board budget applies" if is_admin(store, uid) else f"${left:.2f} of ${limit:.2f} left today"
    hardware = "Python on CPU" if cpu else f"{device} GPU"
    if wants_rattle(job):
        hardware = "Rattle proofs on Linux x86-64"
    return {"target": {"cloud": device}, "name": f"Cloud {device} (Modal)", "kind": "cloud",
            "hardware": f"{hardware}, {allowance}", "blocked": over_limit(store, job.get("uid") or "")}


def status(store: Store, uid: str) -> dict:
    """For the Compute page: is the cloud GPU on, and how much of today's allowance this member used."""
    if not (hosts := _ready(store)):
        return {"available": False}
    python = os.environ.get("GYMHUB_PYTHON_FALLBACK") == "1" and available(store, cpu=True)
    return {"available": True, "gpu": hosts[0]["gpu_fallback"], "python": python,
            "allowance_usd": None if is_admin(store, uid) else user_daily_usd(),
            "spent_usd": round(spent_today(store, uid), 4), "blocked": over_limit(store, uid)}


def note(store: Store, job: dict) -> str | None:
    """What to tell the submitter when the fallback would grade their job, or None when it would not.
    `job` is the routed job (gym, uid, requires, action, bundle)."""
    if flashgpu.selected(job) == flashgpu.PAIR:
        return ("Running on two T4 GPUs with NCCL (Modal). This run counts toward today’s cloud allowance and is not "
                "recorded. Submit records a pass on the CPU.")
    cpu = wants_cpu(job)
    if not (wants_gpu(job) or cpu) or not _job_hosts(store, job, cpu):
        return None
    if flashgpu.targets(job):
        if device := flashgpu.selected(job):
            return f"Running on {device} (Modal). This run counts toward today’s cloud allowance."
        return "Choose a compatible GPU in Run on to use this lab."
    if not chosen(job) and own_grader_online(store, job):
        return None
    blocked = over_limit(store, job.get("uid") or "")
    if blocked:
        return blocked
    if wants_rattle(job):
        return "Checking the proof and running Rattle on a cloud CPU (Modal)."
    if cpu:
        return ("Running Python on the cloud CPU (Modal), as you chose in Run on." if chosen(job) else
                "No compatible worker is online. Running Python on the cloud CPU (Modal).")
    if chosen(job):
        return ("Running on the cloud T4 GPU (Modal), as you chose in Run on: about 15 s to start and grade. "
                "Speeds are measured on the T4 and kept apart from your own GPU's.")
    return ("None of your workers is online, so this runs on the cloud T4 GPU (Modal): about 15 s to start and grade. "
            "Speeds are measured on the T4 and kept apart from your own GPU's.")


def wake_if_needed(store: Store, job: dict) -> bool:
    """Start the on-demand host now when it would take this job (it has no schedule)."""
    device = flashgpu.selected(job)
    cpu = wants_cpu(job) and not device
    if not (cpu or device or wants_gpu(job)) or not (hosts := _job_hosts(store, job, cpu)):
        return False
    if flashgpu.targets(job) or device:
        hosts = [h for h in hosts if device in h.get("flash_gpus", [])]
    if scratchpad(job):
        hosts = [h for h in hosts if job.get("target") == {"cloud": _scratch_device(store, job, h)}]
    if not hosts or not takes(store, job, "", host=hosts[0]):
        return False
    from gymhub.envtasks import remote

    urls = [str(caps.get("wake_url") or "") for caps in hosts]
    urls = [url for url in urls if remote._modal_link(url)]
    if urls:
        remote._background(remote._ping, urls)
    return bool(urls)


def _native_cost(device: str) -> float:
    from gymhub.envtasks import spend

    return spend.price({"gpu": device, **flashgpu.limits(device)}) or float("inf")


def native_choices(store: Store, job: dict) -> list[dict]:
    """Advertise only targets supported by an active, admin-owned host."""
    from gymhub.envtasks import spend

    devices = flashgpu.offered(job)
    if not devices or not (wants_gpu(job) or devices == (flashgpu.PAIR,)) or not job.get("uid") or not job.get("bundle"):
        return []
    ready = _ready(store)
    uid = job["uid"]
    remaining = float("inf") if is_admin(store, uid) else user_daily_usd() - spent_today(store, uid)
    if limit := spend.daily_usd():
        remaining = min(remaining, limit - spend.spent_today(store))
    result = []
    for device in devices:
        if not any(device in host.get("flash_gpus", []) for host in ready):
            continue
        cost = _native_cost(device)
        reason = "Insufficient daily cloud allowance for this GPU." if cost > remaining else ""
        result.append({"target": {"cloud": device}, "kind": "cloud", "name": f"Cloud {flashgpu.name(device)} (Modal)",
                       "hardware": ("Run only · " if device == flashgpu.PAIR else "")
                       + f"{flashgpu.limits(device)['seconds']} s limit · up to ${cost:.3f}", "blocked": reason})
    return result


class _OutOfBudget(Exception):
    pass


def reserve_native(store: Store, job: dict) -> str:
    """Hold a full sandbox in each ledger before sending a lease to Modal.

    Each transaction serializes competing leases. On a lost lease retain the
    hold through UTC midnight, since the sandbox could still be running.
    """
    from gymhub.envtasks import spend

    if not (device := flashgpu.selected(job)):
        return ""
    day, uid = spend.day(job["started_at"]), job["uid"]
    cost = _native_cost(device)
    for collection, key, limit in [
        ("gpu_spend", _doc_id(uid, day), None if is_admin(store, uid) else user_daily_usd()),
        ("modal_spend", day, spend.daily_usd() or None),
    ]:
        def hold(doc):
            data = dict(doc or {"day": day, "usd": 0.0})
            if collection == "gpu_spend":
                data["uid"] = uid
            holds = dict(data.get("holds", {}))
            holds[job["lease_id"]] = cost
            if limit is not None and data["usd"] + sum(holds.values()) > limit:
                raise _OutOfBudget
            data["holds"] = holds
            return data

        try:
            store.transact(collection, key, hold)
        except _OutOfBudget:
            return "Insufficient daily cloud allowance for this GPU. No sandbox started."
    return ""


def release_native(store: Store, job: dict) -> None:
    """Run after the single winning completion records actual usage, including a denied lease."""
    from gymhub.envtasks import spend

    day = spend.day(job["started_at"])

    def release(doc):
        data = dict(doc or {"day": day, "usd": 0.0})
        holds = dict(data.get("holds", {}))
        holds.pop(job["lease_id"], None)
        data["holds"] = holds
        return data

    store.transact("gpu_spend", _doc_id(job["uid"], day), release)
    store.transact("modal_spend", day, release)
