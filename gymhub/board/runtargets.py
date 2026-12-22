"""Run on: where a learner may send a run, test or bench (the exercise toolbar's "Run on" choice).

Auto (no target) is the default: any machine that may take the job. A choice is a target on the job:

    {"runner": <worker id>}         only that board runner leases it
    {"pool_machine": <name>}        only a pool bridge that lists that machine leases it, and pins the
                                    pool job there (resources.machine, gymhub/runner/pooled.py)
    {"cloud": "T4" or "CPU"}                 the board's cloud GPU (gymhub/gpufallback.py), within the member's allowance
    {"cloud": "H100", "B200" or "T4:2"}      GPUs that need this explicit choice (gymhub/flashgpu.py)

The choices are the machines that could lease the job anyway, by the same rules as leasing
(gymhub/jobqueue.py, gymhub/board/workers.py `_lease_rules`, gymhub/routing.py): whose jobs a
machine takes, which gyms may reach it, the sandbox, capabilities, and, for a gym that is not public,
only the bridge's own pool machines. A target only narrows who leases a job, never widens it: the
lease applies every rule as before, plus the target (`routing.misses_target`).
"""

import time

from gymhub import flashgpu, gpufallback, gymaccess, health, routing

ONLINE_SECONDS = health.RUNNER_ONLINE_SECONDS
MAX_RUNNERS = 50


def _worker(store, runner_id: str, runner: dict):
    """The worker behind a runner's heartbeat; "direct" for a runner on the store itself (no worker
    token: the owner's machine, leasing without worker rules); None when revoked or disabled."""
    from gymhub.board.workers import worker_doc, worker_from_doc

    if not runner.get("worker_id"):
        return "direct"
    doc = worker_doc(runner_id)
    if not doc or doc.get("revoked"):
        return None
    return worker_from_doc(runner_id, doc)


def allowed(store, runner_id: str, runner: dict, job: dict, *, listed_doc: dict | None = None) -> bool:
    """May this runner take the user's job at all (whose jobs, which gyms, the sandbox)? Says nothing
    of whether it is online or able."""
    from gymhub.board.workers import _lease_rules

    worker = _worker(store, runner_id, runner)
    if worker is None:
        return False
    if worker == "direct":
        return _direct_may_take(job)
    listing = (job["gym"], listed_doc) if listed_doc is not None else None
    return not _lease_rules(store, worker, runner.get("capabilities"), head_start=False, listing=listing)(job)


def _direct_may_take(job: dict) -> bool:
    """A direct runner (the store's own credentials, no worker token) belongs to the board's owner. With
    workers only (no GYMHUB_POOLS) it grades only admins' runs, like an admin's worker; with the pool on,
    it may take others' runs to grade them there."""
    from gymhub.board import auth
    from gymhub.board.workers import pools_enabled

    uid = job.get("uid")
    if pools_enabled() or not uid:
        return True
    # gymhub-board's localhost admin is created per request, with no users document.
    # Match DirectBackend.lease for workspace submissions on this single-user board.
    if auth.mode() == "dev" and uid == "local-dev":
        return not job.get("isolated") or routing.trusts_jobs()
    doc = auth.load_user(uid) or {}
    return doc.get("role") == "admin" or doc.get("email") in auth.admin_emails()


def able(runner_id: str, runner: dict, job: dict) -> bool:
    """Would this runner lease the job by what its last heartbeat said (gyms, target, capabilities)?"""
    capabilities = runner.get("capabilities")
    if not routing.serves(runner, job.get("gym", ""), bool(job.get("bundle"))):
        return False
    if routing.misses_target(runner_id, capabilities, job) or routing.refuses(capabilities, job):
        return False
    return routing.unmet(routing.for_job(capabilities, job), job.get("requires")) is None


def online(runner: dict) -> bool:
    return time.time() - runner.get("heartbeat_at", 0) < ONLINE_SECONDS


def _runners(store) -> list[tuple[str, dict]]:
    return list(store.recent("runners", "heartbeat_at", MAX_RUNNERS))


def _gpu(gpus: list[dict]) -> str:
    return (gpus[0].get("name") or "GPU") if gpus else "CPU"


def choices(store, job: dict) -> list[dict]:
    """Where this job could run now: online, able and allowed runners, then the pool machines of
    online bridges that would grade it there. Each: {target, name, kind (runner|pool), hardware, via}."""
    job = {**job, "gym_public": gymaccess.public(store.get("gyms", job.get("gym", "")))}
    found, machines = [], {}
    from gymhub.board.workers import legacy_runner, pools_enabled

    for runner_id, runner in _runners(store):
        if not online(runner) or legacy_runner(runner):
            continue
        name = runner.get("name") or runner_id
        capabilities = runner.get("capabilities")
        pinned = {**job, "target": {"runner": runner_id}}
        if able(runner_id, runner, pinned) and allowed(store, runner_id, runner, pinned):
            on_pool = routing.on_pool(capabilities, pinned)
            hardware = "the pool" if on_pool else routing.hardware(capabilities)
            if (capabilities or {}).get("rattle_modal") and routing.modal_rattle_job(pinned):
                hardware = "Modal · Linux x86-64"
            found.append({"target": {"runner": runner_id}, "name": name, "kind": "runner",
                          "hardware": hardware})
        for machine in routing.pool_machines((capabilities or {}).get("pool")) if pools_enabled() else []:
            pinned = {**job, "target": {"pool_machine": machine["name"]}}
            if machine["name"] in machines or not able(runner_id, runner, pinned) or not allowed(store, runner_id, runner, pinned):
                continue
            machines[machine["name"]] = {"target": pinned["target"], "name": machine["name"], "kind": "pool",
                                         "hardware": _gpu(machine.get("gpus") or []), "via": name}
    cloud = gpufallback.choice(store, job)
    found.extend(gpufallback.native_choices(store, job))
    return found + sorted(machines.values(), key=lambda item: item["name"]) + ([cloud] if cloud else [])


def check(store, job: dict) -> str | None:
    """Validate a job's target before it is queued. None when it may be sent there (even if that
    machine is offline now: it waits); else why not. Never lets a target reach a machine the user
    could not be routed to: the runner (or a bridge listing the pool machine) must allow the job."""
    target = job.get("target")
    if not isinstance(target, dict) or len(target) != 1:
        return "Run on: pick a machine or Auto."
    (kind, name), = target.items()
    if kind not in ("runner", "pool_machine", "cloud") or not isinstance(name, str) or not 0 < len(name) <= 80:
        return "Run on: pick a machine or Auto."
    if kind == "cloud":
        for option in gpufallback.native_choices(store, job):
            if option["target"] == target:
                if name == flashgpu.PAIR and not flashgpu.selected(job):
                    return "Two GPUs are for Run only. Choose Auto in Run on to submit."
                return option["blocked"] or None
        cloud = gpufallback.choice(store, job)
        if cloud is None or cloud["target"] != target:
            return "Cloud grading is unavailable for this target. Choose one of your workers or Auto."
        return cloud["blocked"] or None
    job = {**job, "gym_public": gymaccess.public(store.get("gyms", job.get("gym", "")))}
    from gymhub.board.workers import legacy_runner, pools_enabled

    if kind == "pool_machine" and not pools_enabled():
        return "This board has no compute pool. Choose one of your workers or Auto."
    for runner_id, runner in _runners(store):
        if kind == "runner" and runner_id != name or legacy_runner(runner):
            continue
        if kind == "pool_machine":
            bridge = (runner.get("capabilities") or {}).get("pool")
            if routing.pool_machine(bridge, job, name) is None:
                continue
        if allowed(store, runner_id, runner, job):
            return None
    return f"You cannot run this on {name}. Choose another machine or Auto."


def busy_with(store, runner_id: str, runner: dict, job: dict) -> str | None:
    """What the machine is doing instead of `job` (a machine does one job at a time), or None when it is
    free. The running jobs say so, not the heartbeat, which can be minutes old. Pool bridges and the cloud
    run jobs side by side, so they are never busy."""
    capabilities = runner.get("capabilities")
    if routing.on_pool(capabilities, job) or gpufallback.is_fallback_host(capabilities):
        return None
    running = store.where_all("jobs", {"status": "running", "runner": runner_id})
    if not running:
        return None
    name = runner.get("name") or runner_id
    if any(doc.get("action") == "validate" for _, doc in running):
        return f"{name} is busy checking a course, which can take many minutes. This job starts when that ends."
    return f"{name} is busy with another job. This one starts when that ends."


def waiting(store, job: dict) -> str | None:
    """The queue warning for a job with a target: None when that machine can take it now."""
    target = job["target"]
    if "cloud" in target:
        return gpufallback.note(store, job)
    if any(choice["target"] == target for choice in choices(store, job)):
        runner = store.get("runners", target["runner"]) if "runner" in target else None
        note = busy_with(store, target["runner"], runner, job) if runner else None
        return f"{note} Switch Run on to Auto to use another machine." if note else None
    name = next(iter(target.values()))
    return f"{name} is offline or cannot run this now. The job waits for it; switch Run on to Auto to run it elsewhere."
