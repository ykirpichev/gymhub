"""Grading GPU runs on a cloud T4 when none of the submitter's own workers can (docs/design/gpu-fallback.md).

With workers only, a member's GPU run waits for that member's own worker. With the fallback on, an
admin's Modal task host (gymhub/envtasks/modalgpu.py) takes it instead: one fresh T4 sandbox per run,
no network, the grader image, terminated when the run ends. Measured on 9 Dec 2026: ~13 s and ~$0.003
per CUDA test (examples/modal-t4/).

When the host takes a job (`takes`, used by the board's lease rules):
  - the board has it on (GYMHUB_GPU_FALLBACK=1) and the host says `gpu_fallback` (only an admin's
    machine may: the board drops it from anyone else's heartbeat)
  - a run, test or bench of a gym that needs a GPU
  - the submitter has no online worker of their own that could grade it (their own worker always wins)
  - today's spend is under the submitter's daily allowance (GYMHUB_GPU_FALLBACK_USER_USD, default 0.10;
    admins have no allowance of their own) and under the board's Modal limit (GYMHUB_DAILY_MODAL_USD, gymhub/envtasks/spend.py)

On demand only: the board wakes the host when it queues such a job (`wake_if_needed`); nothing is scheduled.
The host reports each sandbox's usage with the result; the board prices it and adds it to the
submitter's day (gpu_spend/{day}__{uid}) and to the board's day (modal_spend/{day}, kind "gpu").
Results are labelled with the hardware (e.g. "Tesla T4 (Modal)"), so best times never mix GPUs.

    gpu_spend/{day}__{uid}   uid, day, usd, count, seconds, updated_at
"""

from __future__ import annotations

import os
import time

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
    return bool(uid) and (store.get("users", uid) or {}).get("role") == "admin"


def is_fallback_host(capabilities: dict | None) -> bool:
    return bool((capabilities or {}).get("gpu_fallback"))


def wants_gpu(job: dict) -> bool:
    return job.get("action") in ACTIONS and bool((job.get("requires") or {}).get("gpu"))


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
        return ("You have used today's cloud GPU allowance. Your GPU runs wait for one of your own workers "
                "(add one on the Compute page), or run again after 00:00 UTC.")
    board = spend.daily_usd()
    if board and spend.spent_today(store) >= board:
        return ("The board reached today's cloud GPU budget. Your GPU runs wait for one of your own workers "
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


def available(store: Store) -> bool:
    """Is there a fallback host this board can wake? (Its last heartbeat may be days old: it runs only when woken.)"""
    if not enabled():
        return False
    from gymhub.envtasks import remote

    return any(now() - float(doc.get("heartbeat_at") or 0) < remote.WAKEABLE_SEC for _id, doc in _hosts(store))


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
        and routing.unmet(routing.for_job(runner.get("capabilities"), job), job.get("requires")) is None
        for runner in cache[uid]
    )


def takes(store: Store, job: dict, host_id: str, cache: dict | None = None) -> bool:
    """May the fallback host grade this job now? (The rest of the lease rules do not apply to it.)"""
    if not enabled() or not wants_gpu(job):
        return False
    target = job.get("target")
    if target and not chosen(job):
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
    if not wants_gpu(job) or not available(store):
        return None
    gpu = next((str(doc["capabilities"]["gpu_fallback"]) for _id, doc in _hosts(store)), "T4")
    uid = job.get("uid") or ""
    limit = user_daily_usd()
    left = max(0.0, limit - spent_today(store, uid))
    allowance = "no daily limit (admin)" if is_admin(store, uid) else f"${left:.2f} of ${limit:.2f} left today"
    return {"target": {"cloud": gpu}, "name": f"Cloud {gpu} (Modal)", "kind": "cloud",
            "hardware": f"{gpu} GPU, {allowance}", "blocked": over_limit(store, job.get("uid") or "")}


def status(store: Store, uid: str) -> dict:
    """For the Compute page: is the cloud GPU on, and how much of today's allowance this member used."""
    if not available(store):
        return {"available": False}
    gpu = next((str(doc["capabilities"]["gpu_fallback"]) for _id, doc in _hosts(store)), "T4")
    return {"available": True, "gpu": gpu, "allowance_usd": None if is_admin(store, uid) else user_daily_usd(), "spent_usd": round(spent_today(store, uid), 4),
            "blocked": over_limit(store, uid)}


def note(store: Store, job: dict) -> str | None:
    """What to tell the submitter when the fallback would grade their job, or None when it would not.
    `job` is the routed job (gym, uid, requires, action, bundle)."""
    if not wants_gpu(job) or not available(store):
        return None
    if not chosen(job) and own_grader_online(store, job):
        return None
    blocked = over_limit(store, job.get("uid") or "")
    if blocked:
        return blocked
    if chosen(job):
        return ("Running on the cloud T4 GPU (Modal), as you chose in Run on: about 15 s to start and grade. "
                "Speeds are measured on the T4 and kept apart from your own GPU's.")
    return ("None of your workers is online, so this runs on the cloud T4 GPU (Modal): about 15 s to start and grade. "
            "Speeds are measured on the T4 and kept apart from your own GPU's.")


def wake_if_needed(store: Store, job: dict) -> bool:
    """Start the on-demand host now when it would take this job (it has no schedule)."""
    if not available(store) or not takes(store, job, ""):
        return False
    from gymhub.envtasks import remote

    urls = [str((doc.get("capabilities") or {}).get("wake_url") or "") for _id, doc in _hosts(store)]
    urls = [url for url in urls if remote._modal_link(url)]
    if urls:
        remote._background(remote._ping, urls)
    return bool(urls)
