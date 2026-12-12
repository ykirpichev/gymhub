"""Remote sessions (RFC 001 M2 step 2): the workspace is a Modal sandbox with a terminal in the browser.

The board never talks to Modal and holds no Modal credentials. Every step is an ordinary job (jobs/)
that only an admin's task host that says `remote_sessions` may lease (gymhub/board/workers.py), the
Modal task host (gymhub/envtasks/modalhost.py, deploy/modal/taskhost.py):

    session_start      start the sandbox from the task's pinned image with VS Code (gymhub/envtasks/ide.py)
                       and a terminal (ttyd), each behind a secret link; complete with
                       {"session": {"sandbox_id", "terminal_url", "ide_url"}} (ide_url "" when the editor
                       did not start: the terminal alone).
                       The session goes queued -> provisioning -> ready and its clock starts then.
    session_snapshot   Submit: tar the sandbox's workdir, upload it (/v1/worker/jobs/{id}/workspace:
                       service.submit stores it and queues the verification), then end the sandbox.
    session_stop       Give up, expired, or cancelled before it started: end the sandbox.
    session_sync       Team tasks, a member's workspace: bring the team's latest main into the running
                       sandbox (three-way, file level; the member's own changes stay, a file both changed
                       keeps theirs with main's beside it as <file>.main). The host reads the two
                       revisions with /v1/worker/jobs/{id}/snapshot?which=base|main.

The terminal and editor links are the session's private keys to its workspace: shown only to the session's readers
(its roster), only while it is ready or running. The sandbox ends by itself after the wall clock
(Modal `timeout`) and after IDLE_SEC with no connection (Modal `idle_timeout`); the host reports that
(POST /v1/worker/sessions/{id}/ended) and the session expires.

Team tasks (RFC 002): each member of a remote team session can have a workspace of their own. The
same three jobs carry `member_id` (and the member in their job id): a member's start begins from the
team's main as it is then (`snapshot_key`: the host writes it into the workdir); a member's save sends
the workspace to the merge queue (teamwork.request_merge) and leaves it running; a member's stop ends
it. State lives in session.team.workspaces[member_id]. Ending the session (submit, give up, expire)
stops every member's workspace too, each with its own stop job, so each sandbox's usage is reported once.
Each member workspace takes one of the day's slots (a team of N uses N).

Limits on what it can cost: per person MAX_PER_DAY remote sessions a day, the whole board
BOARD_PER_DAY (GYMHUB_REMOTE_SESSIONS_PER_DAY / GYMHUB_REMOTE_SESSIONS_BOARD_PER_DAY), on top of the
open-session limit (service.MAX_ACTIVE_SESSIONS).
"""

from __future__ import annotations

import os
import threading
import time

from gymhub import routing
from gymhub.store import Store, now

START, SNAPSHOT, STOP, SYNC = "session_start", "session_snapshot", "session_stop", "session_sync"
ACTIONS = (START, SNAPSHOT, STOP)
IDLE_SEC = 300
START_WAIT_SEC = 180  # a start nobody leased by then fails (not the participant's fault)
HOST_ONLINE_SEC = 15 * 60  # a host without a wake link: as for any machine
WAKEABLE_SEC = 30 * 24 * 3600  # one with a wake link runs only when woken: its last heartbeat may be days old
NUDGE_SEC = 30  # at most one "is anything waiting?" wake per board instance this often (nudge)


def per_person_per_day() -> int:
    return int(os.environ.get("GYMHUB_REMOTE_SESSIONS_PER_DAY", "10"))


def board_per_day() -> int:
    return int(os.environ.get("GYMHUB_REMOTE_SESSIONS_BOARD_PER_DAY", "100"))


def _job_id(prefix: str, session_id: str, member_id: str = "") -> str:
    member = "".join(ch for ch in member_id if ch.isalnum() or ch in "-_")[-40:]
    return f"{prefix}_{session_id.removeprefix('ses_')}" + (f"__{member}" if member else "")


def queue(store: Store, action: str, session: dict, member_id: str = "", *, cascade: bool = True, **fields) -> str:
    """One job per action, session and member: asking again returns the same job. Ending the session's
    own workspace (stop or save for Submit) also stops every member's (team tasks)."""
    prefix = {START: "sst", SNAPSHOT: "snp", STOP: "stp", SYNC: "syn"}[action]
    job_id = _job_id(prefix, session["session_id"], member_id)
    if action == STOP:  # one per sandbox (a start that finishes after Give up has its own to end)
        job_id += "_" + "".join(ch for ch in session.get("sandbox_id", "") if ch.isalnum())[-12:]
    if action == SNAPSHOT and session.get("submit_attempts") and not member_id:  # a failed save may be tried again
        job_id += f"_{int(session['submit_attempts'])}"
    if action == SNAPSHOT and member_id:  # a member saves for the merge queue many times
        job_id += f"_{int(fields.get('save') or 0)}"
    if action == SYNC:  # one per sandbox and time it is asked
        job_id += "_" + "".join(ch for ch in session.get("sandbox_id", "") if ch.isalnum())[-12:] + f"_{int(fields.get('sync') or 0)}"
    if action == START and member_id and int(fields.get("start") or 1) > 1:  # a member's workspace started again
        job_id += f"_{int(fields['start'])}"
    if member_id:
        fields["member_id"] = member_id
    else:
        if cascade and action in (STOP, SNAPSHOT):
            stop_members(store, session)
    if store.get("jobs", job_id) is None:
        store.set("jobs", job_id, {
            "action": action, "gym": session["gym"], "slug": session["slug"], "lang": "", "uid": session["uid"],
            "status": "queued", "created_at": now(), "env": True,
            "requires": routing.env_requires({"gpu": False, "tools": [], "remote_sessions": True},
                                             (store.get("task_versions", session.get("task_version_id") or "") or {}).get("requires")),
            "session_id": session["session_id"], "task_version_id": session["task_version_id"],
            "sandbox_id": session.get("sandbox_id", ""), **fields,
        })
        try:  # admins' machines poll fast while there are board jobs (gymhub/board/workers.py)
            from gymhub.board import workers

            workers.record_activity()
        except Exception:  # noqa: BLE001 - outside a board (tests of this module alone)
            pass
        wake_hosts(store)
    return job_id


def stop_members(store: Store, session: dict) -> None:
    """End every member workspace of a team session that is starting or open."""
    fresh = store.get("sessions", session["session_id"]) or session
    for member_id, ws in ((fresh.get("team") or {}).get("workspaces") or {}).items():
        if ws.get("state") in ("queued", "ready"):
            set_workspace(store, session["session_id"], member_id, {"state": "ended", "error": "The session ended."})
            if ws.get("sandbox_id"):
                queue(store, STOP, {**fresh, "sandbox_id": ws["sandbox_id"]}, member_id=member_id)
            else:  # not started yet: withdraw the start (a host that already holds it stops what it starts)
                start = int(ws.get("starts") or 1)
                job_id = _job_id("sst", session["session_id"], member_id)
                store.claim("jobs", job_id + (f"_{start}" if start > 1 else ""), {"status": "queued"},
                            {"status": "cancelled", "finished_at": now()})


def set_workspace(store: Store, session_id: str, member_id: str, fields: dict) -> dict:
    def apply(doc):
        team = dict(doc.get("team") or {})
        spaces = dict(team.get("workspaces") or {})
        spaces[member_id] = {**(spaces.get(member_id) or {}), **fields, "updated_at": now()}
        return {**doc, "team": {**team, "workspaces": spaces}}

    return store.transact("sessions", session_id, apply)


# ---- whether this board can start one ------------------------------------------------------------

_hosts: dict[str, tuple[Store, float, list[dict]]] = {}


def hosts(store: Store) -> list[dict]:
    """Admins' task hosts that run remote sessions (runners/ docs), cached for 30 s for the same Store instance."""
    cached = _hosts.get("all")
    if cached and cached[0] is store and time.time() - cached[1] < 30:
        return cached[2]
    found = [doc for _id, doc in store.recent("runners", "heartbeat_at", 100)
             if (doc.get("capabilities") or {}).get("remote_sessions")]
    # Keep one entry, including its owner: a different store must never inherit host links.
    _hosts["all"] = (store, time.time(), found)
    return found


def available(store: Store) -> bool:
    def fresh(doc: dict) -> bool:
        wakeable = bool((doc.get("capabilities") or {}).get("wake_url"))
        return now() - float(doc.get("heartbeat_at") or 0) < (WAKEABLE_SEC if wakeable else HOST_ONLINE_SEC)

    return any(fresh(doc) for doc in hosts(store))


def wake_hosts(store: Store) -> None:
    """Ping each host's wake link (a Modal web endpoint that starts its drain at once), in the background.
    The Modal host runs only when woken, never on a schedule, so every job it takes is announced."""
    urls = [str((doc.get("capabilities") or {}).get("wake_url") or "") for doc in hosts(store)]
    urls = [url for url in urls if _modal_link(url)]
    if urls:
        _background(_ping, urls)


def _modal_link(url: str) -> bool:
    """An https link to a Modal web endpoint. Modal gives it without a path ("https://x.modal.run"), so
    the host's link is "https://x.modal.run?k=..."; looking for ".modal.run/" refused it, and no wake was
    ever sent."""
    from urllib.parse import urlsplit

    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    return parts.scheme == "https" and (parts.hostname or "").endswith(".modal.run") and not parts.username


class ToolError(Exception):
    """An agent's step could not reach its workspace (not the agent's fault)."""


def tool_call(store: Store, sandbox_id: str, op: str, args: dict, workdir: str = "/app", timeout: float = 90) -> dict:
    """Relay one step of an agent (run / read / write) to the task host's `tool` web endpoint, which runs
    it inside the agent's sandbox. The board runs nothing itself and holds no Modal credentials: the link
    with its key is what the host reported (`tool_url`)."""
    urls = [str((doc.get("capabilities") or {}).get("tool_url") or "") for doc in hosts(store)]
    urls = [url for url in urls if _modal_link(url)]
    if not urls:
        raise ToolError("No task host can run agents' steps right now")
    return _post_json(urls[0], {"sandbox_id": sandbox_id, "op": op, "args": args, "workdir": workdir}, timeout)


def _post_json(url: str, body: dict, timeout: float) -> dict:
    import json
    import urllib.error
    import urllib.request

    request = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:
            out = json.loads(reply.read() or b"{}")
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise ToolError(f"The workspace did not answer: {type(exc).__name__}") from None
    return out if isinstance(out, dict) else {"ok": False, "error": "bad answer from the task host"}


def _background(fn, *args) -> None:
    threading.Thread(target=fn, args=args, daemon=True).start()


def _ping(urls: list[str]) -> None:
    import urllib.request

    for url in urls:
        try:
            urllib.request.urlopen(urllib.request.Request(url, data=b"", method="POST"), timeout=5).read()
        except Exception:  # noqa: BLE001 - the next look at a waiting session wakes it again (nudge)
            pass


_nudged = [0.0]
_nudge_lock = threading.Lock()


def nudge(store: Store) -> bool:
    """A session someone looks at is still waiting for the host (its wake may have been lost): wake the
    hosts again, at most once per NUDGE_SEC per board instance. The Modal host has no schedule, so this
    and the admin's button are what recover a lost wake."""
    with _nudge_lock:
        if time.time() - _nudged[0] < NUDGE_SEC:
            return False
        _nudged[0] = time.time()
    wake_hosts(store)
    return True


# ---- the day's counts ----------------------------------------------------------------------------


def _day() -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(now()))


def take_slot(store: Store, uid: str, attempt: str = "") -> str:
    """Count a new remote session against today's limits; '' when allowed, else why not. `attempt`: the
    session a member workspace belongs to; one attempt takes one of a person's slots, however many of
    its workspaces (theirs, their agents', restarts) start. Admins have no per-person limit; the board's
    limit and the daily Modal fuse still hold for them."""
    from gymhub.envtasks import spend

    paused = spend.over_limit(store)  # the daily Modal fuse (spend.py)
    if paused:
        return paused
    admin = (store.get("users", uid) or {}).get("role") == "admin"
    return count_day(store, "remote_session_days", uid, 10**9 if admin else per_person_per_day(), board_per_day(),
                     f"At most {per_person_per_day()} browser workspaces a day. Try again tomorrow (UTC), "
                     "or run the task in your own Docker.",
                     "The board has started all the browser workspaces it can today. Try again tomorrow (UTC), "
                     "or run the task in your own Docker.", key=attempt)


def count_day(store: Store, collection: str, uid: str, per_person: int, per_board: int,
              person_full: str, board_full: str, key: str = "") -> str:
    """Take one of today's slots (UTC day, one document per day in `collection`); '' when allowed,
    else the message for whichever limit is full."""
    day = _day()
    refused: list[str] = []

    def bump(doc: dict | None) -> dict:
        doc = dict(doc or {"day": day, "total": 0, "by_uid": {}})
        by_uid = dict(doc.get("by_uid") or {})
        keys = dict(doc.get("keys") or {})
        if key and key in (keys.get(uid) or []):
            return doc  # already counted today (`key`: one attempt)
        if doc.get("total", 0) >= per_board:
            refused.append(board_full)
            return doc
        if by_uid.get(uid, 0) >= per_person:
            refused.append(person_full)
            return doc
        by_uid[uid] = by_uid.get(uid, 0) + 1
        doc.update(total=doc.get("total", 0) + 1, by_uid=by_uid)
        if key:
            doc["keys"] = keys | {uid: [*(keys.get(uid) or [])[-49:], key]}
        return doc

    store.transact(collection, day, bump)
    return refused[0] if refused else ""


# ---- what the host reports -----------------------------------------------------------------------


class _MissingSession(Exception):
    """Abort a transaction without recreating a deleted session."""


def job_done(store: Store, job: dict, final: dict) -> None:
    """jobqueue.complete for a session job (the lease check already passed)."""
    from gymhub.envtasks import states

    session = store.get("sessions", str(job.get("session_id") or ""))
    if not session:
        info = final.get("session")
        if (job.get("action") == START and isinstance(info, dict) and info.get("sandbox_id")
                and all(job.get(key) for key in ("session_id", "gym", "slug", "task_version_id", "uid"))):
            queue(store, STOP, {**job, "sandbox_id": str(info["sandbox_id"])},
                  member_id=job.get("member_id") or "", cascade=False)
        return
    action = job.get("action")
    ok = final.get("status") == "done" and final.get("ok", True) is not False
    if job.get("member_id"):
        _member_done(store, session, job, final, ok)
        return
    if action == START:
        info = final.get("session") if isinstance(final.get("session"), dict) else {}
        sandbox_id, url = str(info.get("sandbox_id") or ""), str(info.get("terminal_url") or "")
        ends = 0
        if session.get("competition_id"):
            ends = float((store.get("competitions", session["competition_id"]) or {}).get("ends_at") or 0)
        at = now()

        def finish_start(current):
            if not current:
                raise _MissingSession
            if current.get("state") not in ("queued", "provisioning"):
                return current
            if not ok or not sandbox_id or not url.startswith("https://"):
                error = str(final.get("output") or "the workspace did not start").strip()[-300:]
                return states.transition(current, "failed", "board", at, fault="infra", error=error)
            if ends and ends <= at:
                return states.transition(current, "expired", "board", at)
            updated = states.transition(current, "provisioning", "board", at)
            updated = states.transition(updated, "ready", "board", at)
            deadline = at + int((current.get("budget") or {}).get("wall_sec") or 2700)
            updated.update(started_at=at, deadline=min(deadline, ends) if ends else deadline, last_activity_at=at,
                           sandbox_id=sandbox_id, terminal_url=url, ide_url=_ide_url(info),
                           worker_id=str(job.get("runner") or ""), workspace_ref=sandbox_id)
            return updated

        try:
            updated = store.transact("sessions", session["session_id"], finish_start)
        except _MissingSession:
            updated = session
        # A cancelled attempt owns no late workspace. Replaying the original
        # successful start, however, must leave its active sandbox alone.
        if sandbox_id and updated.get("sandbox_id") != sandbox_id:
            queue(store, STOP, {**updated, "sandbox_id": sandbox_id}, cascade=False)
    elif action == SNAPSHOT and not ok:
        if session.get("state") in ("ready", "running"):  # the workspace lives on: let them try again
            error = str(final.get("output") or "").strip()[-300:]
            store.set("sessions", session["session_id"],
                      {"submit_requested_at": 0, "submit_error": error or "Saving the workspace failed: submit again.",
                       "submit_attempts": int(session.get("submit_attempts") or 0) + 1}, merge=True)


def _ide_url(info: dict) -> str:
    """VS Code's link in the workspace (gymhub/envtasks/ide.py), when the editor started; else ''."""
    url = str(info.get("ide_url") or "")
    return url if url.startswith("https://") else ""


def _member_done(store: Store, session: dict, job: dict, final: dict, ok: bool) -> None:
    member_id = str(job["member_id"])
    ws = ((session.get("team") or {}).get("workspaces") or {}).get(member_id) or {}
    action = job.get("action")
    if action == START:
        info = final.get("session") if isinstance(final.get("session"), dict) else {}
        sandbox_id, url = str(info.get("sandbox_id") or ""), str(info.get("terminal_url") or "")
        at = now()

        def finish_member(current):
            if not current:
                raise _MissingSession
            team = current.get("team") or {}
            spaces = dict(team.get("workspaces") or {})
            space = spaces.get(member_id) or {}
            if (current.get("state") not in ("ready", "running") or space.get("state") != "queued"
                    or int(space.get("starts") or 1) != int(job.get("start") or 1)):
                return current
            if current.get("deadline") and current["deadline"] <= at:
                fields = {"state": "ended", "error": "The session ended."}
            elif not ok or not sandbox_id or not url.startswith("https://"):
                fields = {"state": "failed", "error": str(final.get("output") or "the workspace did not start").strip()[-300:]}
            else:
                fields = {"state": "ready", "sandbox_id": sandbox_id, "terminal_url": url, "ide_url": _ide_url(info),
                          "started_at": at, "worker_id": str(job.get("runner") or ""), "error": ""}
            spaces[member_id] = {**space, **fields, "updated_at": at}
            return {**current, "team": {**team, "workspaces": spaces}}

        try:
            updated = store.transact("sessions", session["session_id"], finish_member)
        except _MissingSession:
            updated = session
        active = ((updated.get("team") or {}).get("workspaces") or {}).get(member_id) or {}
        if sandbox_id and active.get("sandbox_id") != sandbox_id:
            queue(store, STOP, {**session, "sandbox_id": sandbox_id}, member_id=member_id)
    elif action == SNAPSHOT:
        set_workspace(store, session["session_id"], member_id, {
            "saving": False, "error": "" if ok else (str(final.get("output") or "").strip()[-300:] or "Saving failed: try again.")})
    elif action == SYNC:
        if ws.get("sandbox_id") != job.get("sandbox_id"):  # that workspace ended meanwhile
            return
        info = final.get("sync") if isinstance(final.get("sync"), dict) else {}
        both = [str(path)[:200] for path in info.get("conflicts") or []][:20]
        if ok:
            note = f"Main rev {int(job.get('to_rev') or 0)} is in your workspace." + (
                " Both changed (yours kept, main's beside it as <file>.main): " + ", ".join(both) if both else "")
            set_workspace(store, session["session_id"], member_id, {"syncing": False, "rev": int(job.get("to_rev") or 0),
                                                                    "sync_note": note, "error": ""})
        else:
            set_workspace(store, session["session_id"], member_id, {
                "syncing": False, "error": str(final.get("output") or "").strip()[-300:] or "Bringing in main failed: try again."})


def ended(store: Store, session_id: str, worker_id: str, reason: str, member_id: str = "",
          sandbox_id: str = "") -> dict | None:
    """The host saw the session's sandbox (or a member's) end by itself (idle, wall clock, crashed)."""
    from gymhub.envtasks import states

    at = now()
    message = {"idle": f"No terminal was connected for {IDLE_SEC // 60} minutes.",
               "timeout": "The time limit ran out."}.get(reason, "The workspace stopped.")

    def apply(session):
        if not session or session.get("where") != "remote":
            raise _MissingSession
        team = session.get("team") or {}
        spaces = team.get("workspaces") or {}
        ws = (spaces.get(member_id) or {}) if member_id else session
        if ws.get("worker_id") != worker_id or (sandbox_id and sandbox_id != ws.get("sandbox_id")):
            raise _MissingSession
        if member_id:
            if ws.get("state") != "ready":
                return session
            closed = {**ws, "state": "ended", "error": message, "updated_at": at}
            return {**session, "team": {**team, "workspaces": {**spaces, member_id: closed}}}
        if session.get("state") not in ("ready", "running") or session.get("submit_requested_at"):
            return session  # a concurrent save owns the submission outcome
        updated = states.transition(session, "expired", "board", at)
        updated["error"] = message
        return updated

    # Use the same committed workspace for the transition and the billing receipt,
    # even if a member starts a replacement while this request is in flight.
    try:
        updated = store.transact("sessions", session_id, apply)
    except _MissingSession:
        return None
    if not member_id and updated.get("state") == "expired":
        stop_members(store, updated)
    return updated
