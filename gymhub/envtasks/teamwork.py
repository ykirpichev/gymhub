"""Team tasks, RFC 002 step 2: roles, a team log, and a merge queue with a live team score.

A team session (a session of a task version with a `team` block, started for any entrant) holds one
team `main`: a workspace snapshot that starts as the task's starting workspace (the merge base,
`task/environment/app`, stored at publish as team_base/<digest>.tar). Members work in their own
workspaces (each their own `task start --session`, or the board's browser workspace later) and ask to
merge a snapshot of theirs. The board merges it into main file by file, three ways against the main
revision the member's workspace started from (`from_rev`: 0 is the starting workspace; `task sync`
moves a workspace to the latest main), never running anything; a conflict goes back to the member. A merged tree that changes main is checked
by the task's own sealed verifier (an ordinary verify_env job with `merge_id` instead of a submission,
so any task host, Docker or Modal, runs it), and the per-part scores of the check are the live team
score. With a reviewer on the team, a checked merge waits for the reviewer's approval; a merge that
would lower a part that main already passes waits for the lead to force it. The lead submits main:
one ordinary submission, verified and ranked as any other.

    sessions/{id}.team          {"roles": {member: [role]}, "assignments": {part: member},
                                 "main": {"rev", "snapshot_key", "components", "reward", "merge_id"},
                                 "revs": {"<rev>": snapshot_key}  (every main revision, for merge bases)
                                 "merges": n, "checks": n, "requires_reviewer": bool}
    merges/{mrg_...}            one merge request: author, part, snapshot, state, base_rev, check result
    session_log/{session id}    {"events": [{"at", "by", "kind", "text"}]}, newest last, at most 500

Merge states: queued -> checking -> merged | awaiting_review -> merged | rejected; checking ->
regressed -> merged (lead forces) ; queued -> conflict | no_change | over_budget ; checking -> error;
a planted request that conflicts -> withdrawn (hidden).
A merge whose check ran against an older main is checked again (queued). Members are roster ids:
a person's uid, an agent's id.
"""

from __future__ import annotations

import hashlib
import io
import json
import posixpath
import re
import tarfile
from pathlib import Path

from gymhub import routing
from gymhub.store import Store, now

ROLES = ("lead", "worker", "reviewer")
MAX_MERGE_CHECKS = 20  # the default (budget.DEFAULT); # verifier runs per session: each reveals per-part pass/fail, so probing is bounded
MAX_LOG = 500
MAX_NOTE = 500
BASE_PREFIX = "team_base/"
MERGE_PREFIX = "team_merges/"
OPEN_STATES = ("queued", "checking", "awaiting_review", "regressed")


class TeamError(ValueError):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


# ---- the merge base -------------------------------------------------------------------------------

COPY_APP = re.compile(r"^\s*COPY\s+app/?\s+(\S+?)/?\s*$", re.MULTILINE | re.IGNORECASE)


def base_errors(problem_dir: Path) -> list[str]:
    """A team task's starting workspace must be environment/app copied to the workdir, so the board
    knows the merge base without running the image."""
    env = Path(problem_dir) / "task" / "environment"
    dockerfile = env / "Dockerfile"
    if not (env / "app").is_dir() or not dockerfile.is_file() or not COPY_APP.search(dockerfile.read_text()):
        return ["a team task's workspace must be environment/app, copied to the workdir by the Dockerfile "
                "(COPY app/ /app/): it is the merge base"]
    return []


def base_snapshot(problem_dir: Path) -> bytes:
    """The starting workspace as a normalized snapshot (the same bytes a fresh container's snapshot has)."""
    from gymhub.envtasks import snapshot

    app = Path(problem_dir) / "task" / "environment" / "app"
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        tar.add(app, arcname="app")
    return snapshot.normalize(out.getvalue(), strip="app")


def base_key(task_digest: str) -> str:
    return BASE_PREFIX + task_digest.split(":", 1)[-1] + ".tar"


PLANTED_PREFIX = "team_planted/"
BOT = "teammate"  # the scripted member that asks to merge planted requests
MAX_PLANTED = 3


def planted_dir(problem_dir: Path) -> Path:
    return Path(problem_dir) / "task" / "planted"


def planted_errors(problem_dir: Path, part_ids: set) -> list[str]:
    """task/planted/<id>/planted.json {title, part, message} + files/<path>: plausible, wrong merge
    requests a scripted teammate asks for (RFC 002 §5), to measure reviewers. Private (task/)."""
    root = planted_dir(problem_dir)
    if not root.exists():
        return []
    out = []
    plants = sorted(p for p in root.iterdir() if p.is_dir())
    if not plants or len(plants) > MAX_PLANTED:
        out.append(f"task/planted: 1 to {MAX_PLANTED} planted requests")
    for plant in plants:
        where = f"task/planted/{plant.name}"
        try:
            meta = json.loads((plant / "planted.json").read_text())
        except (OSError, ValueError):
            out.append(f"{where}/planted.json: missing or not JSON")
            continue
        for key in ("title", "part", "message"):
            if not isinstance(meta.get(key), str) or not meta[key].strip():
                out.append(f"{where}/planted.json: {key} is required")
        if meta.get("part") not in part_ids:
            out.append(f"{where}/planted.json: part must be one of the team's parts")
        files = [f for f in (plant / "files").rglob("*") if f.is_file()] if (plant / "files").is_dir() else []
        if not files:
            out.append(f"{where}/files: the files the request changes (paths as in the workspace)")
    return out


def planted_of(problem_dir: Path) -> list[dict]:
    import base64

    out = []
    root = planted_dir(problem_dir)
    for plant in sorted(p for p in root.iterdir() if p.is_dir()) if root.exists() else []:
        meta = json.loads((plant / "planted.json").read_text())
        files = {str(f.relative_to(plant / "files")): base64.b64encode(f.read_bytes()).decode()
                 for f in sorted((plant / "files").rglob("*")) if f.is_file() and "__pycache__" not in f.parts}
        out.append({"id": plant.name, "title": meta["title"], "part": meta["part"], "message": meta["message"], "files": files})
    return out


def planted_key(task_digest: str) -> str:
    return PLANTED_PREFIX + task_digest.split(":", 1)[-1] + ".json"


def publish_bases(blobs, package) -> list[str]:
    """Store the merge base of every team task of an env gym (catalog.publish_bundles)."""
    from gymhub.envtasks import catalog

    keys = []
    for slug in package.slugs():
        problem = package.problem_dir(slug)
        if not package.meta(slug).get("team") or base_errors(problem):
            continue
        key = base_key(catalog.task_digest(problem))
        blobs.put(key, base_snapshot(problem))
        keys.append(key)
        plants = planted_of(problem)
        if plants:
            blobs.put(planted_key(catalog.task_digest(problem)), json.dumps(plants).encode())
    return keys


# ---- three-way merge of snapshots (pure, no code runs) ---------------------------------------------

def tree(snap: bytes) -> dict[str, tuple]:
    """path -> ("f", mode, bytes) or ("l", target): files and symlinks of a normalized snapshot."""
    from gymhub.envtasks import snapshot

    snapshot.safe_members(snap)
    out = {}
    with tarfile.open(fileobj=io.BytesIO(snap), mode="r:") as tar:
        for info in tar:
            if info.isfile():
                out[info.name] = ("f", info.mode, tar.extractfile(info).read())
            elif info.issym():
                out[info.name] = ("l", info.linkname)
    return out


def pack(files: dict[str, tuple]) -> bytes:
    from gymhub.envtasks import snapshot

    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        for name in sorted(files):
            entry = files[name]
            info = tarfile.TarInfo(name)
            if entry[0] == "l":
                info.type, info.linkname = tarfile.SYMTYPE, entry[1]
                tar.addfile(info)
            else:
                info.mode, info.size = entry[1], len(entry[2])
                tar.addfile(info, io.BytesIO(entry[2]))
    return snapshot.normalize(out.getvalue())


def merge3(base: dict, main: dict, branch: dict) -> tuple[dict, list[str]]:
    """File-level three-way merge: a path the branch changed (or deleted) since the base is taken from
    the branch unless main changed it too, differently: then it is a conflict. Returns (merged, conflicts)."""
    merged, conflicts = {}, []
    for path in sorted(set(base) | set(main) | set(branch)):
        b, m, s = base.get(path), main.get(path), branch.get(path)
        if s == b or s == m:
            pick = m
        elif m == b:
            pick = s
        else:
            conflicts.append(path)
            pick = m
        if pick is not None:
            merged[path] = pick
    return merged, conflicts


def changed(base: dict, other: dict) -> list[str]:
    return sorted(p for p in set(base) | set(other) if base.get(p) != other.get(p))


# ---- the team block of a session ------------------------------------------------------------------

def is_team(version: dict | None) -> bool:
    return bool(((version or {}).get("team") or {}).get("parts"))


def init(session: dict, version: dict) -> dict:
    """The team block a new session of a team task starts with: the starter leads, every other member
    is a worker; no reviewer until the lead names one. The weekly team challenge requires a reviewer, so
    there a person who starts the attempt also reviews: a new team (the board's "Play with your agents")
    can merge and submit without a setup step; the lead can hand the role on from the team panel."""
    starter = (session.get("started_by") or {}).get("id") or session.get("uid")
    members = [member["id"] for member in (session.get("entrant") or {}).get("members") or []]
    if members and starter not in members and all(m.get("kind") == "agent" for m in session["entrant"]["members"]):
        # A team of agents only, started by its owner who does not play (a swarm): the first seat leads and
        # reviews, the second reviews too (so the lead's own requests have a reviewer); the owner acts
        # through the lead (member_id) and is not a member, so no request waits for a person.
        roles = {members[0]: ["lead", "reviewer"]}
        if len(members) > 1:
            roles[members[1]] = ["worker", "reviewer"]
    else:
        human = any(m.get("id") == starter and m.get("kind") == "human" for m in (session.get("entrant") or {}).get("members") or [])
        roles = {starter: ["lead", "reviewer"] if human and session.get("competition_id") else ["lead"]}
    for member in members:
        roles.setdefault(member, ["worker"])
    kinds = {m.get("kind") for m in (session.get("entrant") or {}).get("members") or []}
    # A person playing with agents directs them: agents take no card on their own and wait for
    # instructions in the team chat (teamboard.directed). Agents-only teams (swarms) work on their own.
    directed = starter in members and kinds >= {"human", "agent"}
    return {"roles": roles, "assignments": {}, "merges": 0, "checks": 0, "directed": directed,
            "requires_reviewer": bool(session.get("competition_id")),
            "main": {"rev": 0, "snapshot_key": "", "components": {}, "reward": None, "merge_id": ""}}


def member_id(session: dict, who) -> str:
    """The roster id a request acts as; the team's owner (who may not play) acts as the lead's stand-in."""
    mid = who.started_by["id"]
    team = session.get("team") or {}
    from gymhub.envtasks.session_identity import agent_seats, member

    frozen = member(session, who.started_by["kind"], mid)
    has_id = any(isinstance(m, dict) and m.get("id") == mid
                 for m in (session.get("entrant") or {}).get("members") or [])
    if who.agent and (who.agent.swarm or mid not in agent_seats(session, who.agent)):
        raise TeamError(403, "This identity has no seat in this attempt")
    if has_id and frozen is None:
        raise TeamError(403, "This identity has no unambiguous seat in this attempt")
    if mid in team.get("roles", {}):
        if frozen is None:
            raise TeamError(403, "This identity has no seat in this attempt")
        return mid
    # session.uid is the accountable person: the starter, or the team's owner when an agent started it
    # (the roster frozen into the session carries no owner).
    if not who.agent and who.user.uid in ((session.get("entrant") or {}).get("owner_uid"), session.get("uid")):
        return next((m for m, r in team.get("roles", {}).items() if "lead" in r), mid)
    return mid


def roles_of(session: dict, mid: str) -> list[str]:
    return list(((session.get("team") or {}).get("roles") or {}).get(mid) or [])


def _need(session: dict, mid: str, role: str) -> None:
    if role not in roles_of(session, mid):
        raise TeamError(403, f"Only the team's {role} can do that")


def _mode(session: dict, mid: str, action: str) -> None:
    """The attempt's way of working with agents (#288) may narrow what an agent seat does."""
    from gymhub.envtasks import practice_modes

    practice_modes.require(session, mid, action)


def _team(session: dict) -> dict:
    team = session.get("team")
    if not team:
        raise TeamError(404, "This session is not a team task")
    return team


def _open(session: dict) -> None:
    if session.get("state") not in ("ready", "running"):
        raise TeamError(409, f"This session is {session.get('state')}")


def log(store: Store, session_id: str, by: str, kind: str, text: str) -> None:
    event = {"at": now(), "by": by, "kind": kind, "text": text[:MAX_NOTE]}

    def add(doc):
        events = list((doc or {}).get("events") or []) + [event]
        return {"session_id": session_id, "events": events[-MAX_LOG:]}

    store.transact("session_log", session_id, add)


def set_roles(store: Store, session: dict, mid: str, roles: dict) -> dict:
    team = _team(session)
    _open(session)
    _need(session, mid, "lead")
    if team.get("merges"):
        raise TeamError(409, "Roles are fixed once the first merge was asked for")
    members = set(team["roles"])
    if not isinstance(roles, dict) or set(roles) - members:
        raise TeamError(400, "Roles name only members of this session's roster")
    clean = {}
    for member in members:
        given = roles.get(member, team["roles"][member])
        if not isinstance(given, list) or not given or any(r not in ROLES for r in given):
            raise TeamError(400, f"Each member needs one or more of {', '.join(ROLES)}")
        clean[member] = sorted(set(given), key=ROLES.index)
    if sum("lead" in r for r in clean.values()) != 1:
        raise TeamError(400, "A team has exactly one lead")
    store.set("sessions", session["session_id"], {"team": {**team, "roles": clean}}, merge=True)
    log(store, session["session_id"], mid, "roles", ", ".join(f"{m}: {'/'.join(r)}" for m, r in sorted(clean.items())))
    return clean


def assign(store: Store, session: dict, version: dict, mid: str, part: str, member: str) -> dict:
    team = _team(session)
    _open(session)
    _need(session, mid, "lead")
    if part not in {p["id"] for p in version["team"]["parts"]}:
        raise TeamError(400, "No such part")
    if member and member not in team["roles"]:
        raise TeamError(400, "Not a member of this session's roster")
    assignments = {**team.get("assignments", {})}
    if member:
        assignments[part] = member
    else:
        assignments.pop(part, None)
    store.set("sessions", session["session_id"], {"team": {**team, "assignments": assignments}}, merge=True)
    log(store, session["session_id"], mid, "assign", f"{part} -> {member or 'nobody'}")
    return assignments


def note(store: Store, session: dict, mid: str, text: str) -> None:
    _team(session)
    if mid not in session["team"]["roles"]:
        raise TeamError(403, "Only the team writes in its log")
    text = str(text or "").strip()
    if not text:
        raise TeamError(400, "An empty note")
    log(store, session["session_id"], mid, "note", text)


# ---- the merge queue ------------------------------------------------------------------------------

def merge_doc_id(session_id: str, key: str) -> str:
    return "mrg_" + hashlib.sha256(f"{session_id}\n{key}".encode()).hexdigest()[:24]


def request_merge(store: Store, blobs, session: dict, mid: str, data: bytes, key: str, part: str = "",
                  from_rev: int = 0, planted: str = "", message: str = "", card: str = "", report: dict | None = None,
                  *, hosted_run_id: str = "") -> dict:
    """A member asks to merge their workspace's snapshot. The same Idempotency-Key returns the same request."""
    from gymhub.envtasks import service, snapshot

    team = _team(session)
    _mode(session, mid, "merge")
    if not key or len(key) > 120:
        raise TeamError(400, "Send an Idempotency-Key header (any id, the same for retries)")
    doc_id = merge_doc_id(session["session_id"], key)
    existing = store.get("merges", doc_id)
    if existing:
        return existing
    _open(session)
    if not planted and not set(roles_of(session, mid)) & {"lead", "worker"}:
        raise TeamError(403, "Only the lead and workers ask to merge")
    if not isinstance(from_rev, int) or not 0 <= from_rev <= int(team["main"]["rev"]):
        raise TeamError(400, f"from_rev must be a main revision (0 to {team['main']['rev']}): the one your workspace last synced to")
    if len(data) > service.MAX_SNAPSHOT_UPLOAD:
        raise TeamError(413, f"The snapshot is over {service.MAX_SNAPSHOT_UPLOAD // (1024 * 1024)} MiB")
    try:
        snap = snapshot.normalize(data)
    except snapshot.BadSnapshot as exc:
        raise TeamError(400, f"Not a usable snapshot: {exc}") from None
    digest = snapshot.digest(snap)
    blob = MERGE_PREFIX + digest.split(":", 1)[-1] + ".tar"
    blobs.put(blob, snap)

    def bump(doc):
        doc = dict(doc or {})
        doc["team"] = {**doc.get("team", {}), "merges": int(doc.get("team", {}).get("merges") or 0) + 1}
        return doc

    seq = store.transact("sessions", session["session_id"], bump)["team"]["merges"]
    from gymhub.envtasks import teamboard

    board = teamboard.load(store, session)
    card = str(card or "") if str(card or "") in board["cards"] else (str(part or "") if str(part or "") in board["cards"] else "")
    report = {k: str((report or {}).get(k) or "").strip()[:MAX_NOTE] for k in ("changed", "checked", "left") if (report or {}).get(k)}
    merge = {"merge_id": doc_id, "session_id": session["session_id"], "seq": seq, "author": mid,
             "part": str(part or "")[:40], "from_rev": from_rev, "snapshot": digest, "snapshot_key": blob, "state": "queued",
             "created_at": now(), "base_rev": None, "components": {}, "reward": None, "conflicts": [],
             "review": None, "forced": False, "member_uids": session.get("member_uids") or [],
             "message": str(message or "")[:MAX_NOTE], **({"planted": planted} if planted else {}),
             # RFC 003: the card it is for, the author's report, and the author's defaults nobody confirmed yet
             "card": card, "report": report, "assumptions": [] if planted else teamboard.assumptions_for(board, mid, card)}
    if hosted_run_id:
        from gymhub.envtasks import hosted_runs

        ledger = store.get(hosted_runs.COLLECTION, session["session_id"]) or {}
        run = ledger.get("runs", {}).get(hosted_run_id, {})
        if run.get("review_by"):
            merge["review_by"] = run["review_by"]
        merge["hosted_run_id"] = hosted_run_id
    store.set("merges", doc_id, merge)
    teamboard.on_merge(store, merge, "asked")
    log(store, session["session_id"], mid, "merge", f"#{seq} asked{f' for part {part}' if part else ''}"
        + (f": {message}" if message else ""))
    advance(store, blobs, session["session_id"])
    return store.get("merges", doc_id)


def _base(store: Store, blobs, session: dict) -> bytes:
    from gymhub.blobs import BlobMissing

    version = store.get("task_versions", session["task_version_id"]) or {}
    try:
        return blobs.get(base_key(version.get("digest") or ""))
    except (BlobMissing, ValueError):
        raise TeamError(503, "This task's starting workspace is not on the board (republish the gym)") from None


def main_snapshot(store: Store, blobs, session: dict) -> bytes:
    main = _team(session)["main"]
    return blobs.get(main["snapshot_key"]) if main.get("snapshot_key") else _base(store, blobs, session)


def base_snapshot_of(store: Store, blobs, session: dict) -> bytes:
    return _base(store, blobs, session)


def rev_snapshot(store: Store, blobs, session: dict, rev: int) -> bytes:
    key = ((session.get("team") or {}).get("revs") or {}).get(str(rev))
    return blobs.get(key) if rev and key else _base(store, blobs, session)


def merges_of(store: Store, session_id: str) -> list[dict]:
    return sorted((doc for _id, doc in store.where("merges", "session_id", session_id)), key=lambda d: d["seq"])


def max_checks(store: Store, session: dict) -> int:
    """Merge checks this attempt may use: its budget's (budget.py; MAX_MERGE_CHECKS by default)."""
    from gymhub.envtasks import budget

    return int(budget.of_session(store, session)["merge_checks"])


def advance(store: Store, blobs, session_id: str) -> None:
    """Start the next queued merge: merge it into main and queue its check. One check at a time."""
    from gymhub.envtasks import service, snapshot

    while True:
        session = store.get("sessions", session_id) or {}
        team = session.get("team") or {}
        merges = merges_of(store, session_id)
        if any(m["state"] == "checking" for m in merges):
            return
        queued = [m for m in merges if m["state"] == "queued"]
        if not queued:
            return
        merge = queued[0]
        if session.get("state") not in ("ready", "running"):
            store.set("merges", merge["merge_id"], {"state": "closed"}, merge=True)
            continue
        try:
            base = tree(rev_snapshot(store, blobs, session, int(merge.get("from_rev") or 0)))
            main = tree(main_snapshot(store, blobs, session))
            branch = tree(blobs.get(merge["snapshot_key"]))
        except (TeamError, snapshot.BadSnapshot) as exc:
            store.set("merges", merge["merge_id"], {"state": "error", "error": str(exc)}, merge=True)
            continue
        merged, conflicts = merge3(base, main, branch)
        rev = team["main"]["rev"]
        if conflicts and merge.get("planted"):
            # The scripted teammate's request went stale under the team's own merges: withdraw it quietly,
            # and the next landing may plant another (for a part main still fails).
            store.set("merges", merge["merge_id"], {"state": "withdrawn", "base_rev": rev}, merge=True)
            store.transact("sessions", session_id, lambda doc: {**doc, "team": {**doc["team"], "planted_done": False}})
            continue
        if conflicts:
            store.set("merges", merge["merge_id"], {"state": "conflict", "conflicts": conflicts[:50], "base_rev": rev}, merge=True)
            log(store, session_id, merge["author"], "conflict", f"#{merge['seq']}: {', '.join(conflicts[:5])}")
            _board(store, {**merge, "conflicts": conflicts[:50]}, "conflict")
            continue
        if merged == main:
            store.set("merges", merge["merge_id"], {"state": "no_change", "base_rev": rev}, merge=True)
            continue
        cap = max_checks(store, session)
        if int(team.get("checks") or 0) >= cap:
            store.set("merges", merge["merge_id"], {"state": "over_budget", "base_rev": rev}, merge=True)
            log(store, session_id, merge["author"], "merge", f"#{merge['seq']}: no merge checks left ({cap})")
            continue
        # Separately valid branches can combine into a tree with a child beneath a link/file.
        # Validate before claiming a check so rejection cannot strand the queue in "checking".
        try:
            candidate = pack(merged)
        except snapshot.BadSnapshot as exc:
            store.claim("merges", merge["merge_id"], {"state": "queued"},
                        {"state": "error", "base_rev": rev, "error": str(exc)})
            continue
        if not store.claim("merges", merge["merge_id"], {"state": "queued"}, {"state": "checking", "base_rev": rev}):
            continue
        digest = snapshot.digest(candidate)
        key = MERGE_PREFIX + "tree-" + digest.split(":", 1)[-1] + ".tar"
        blobs.put(key, candidate)
        store.set("merges", merge["merge_id"], {"candidate_key": key, "candidate": digest,
                                                "files": changed(main, merged)[:50]}, merge=True)
        store.transact("sessions", session_id, lambda doc: {**doc, "team": {**doc["team"], "checks": int(doc["team"].get("checks") or 0) + 1}})
        version = store.get("task_versions", session["task_version_id"]) or {}
        job_id = "mck_" + merge["merge_id"].removeprefix("mrg_") + f"_{rev}"
        if store.get("jobs", job_id) is None:
            store.set("jobs", job_id, {
                "action": service.ACTION, "gym": session["gym"], "slug": session["slug"], "lang": "",
                "uid": session["uid"], "created_by": "", "status": "queued", "created_at": now(), "env": True,
                "requires": routing.env_requires({"gpu": False, "tools": [], "task_host": True}, version.get("requires")),
                "session_id": session_id,
                "merge_id": merge["merge_id"], "snapshot": digest, "snapshot_key": key,
                "task_digest": version.get("digest", ""),
            })
            from gymhub.envtasks import remote

            remote.wake_hosts(store)
        return


def _regressions(before: dict, after: dict) -> list[str]:
    return sorted(k for k, v in (before or {}).items() if k != "reward" and v == 1 and (after or {}).get(k) != 1)


def checked(store: Store, job: dict, final: dict, blobs=None) -> dict | None:
    """The verifier's answer for a merge check (service.finish hands it here)."""
    from gymhub.blobs import open_blobs

    blobs = blobs or open_blobs()
    merge = store.get("merges", str(job.get("merge_id") or ""))
    if not merge or merge.get("state") != "checking":
        return merge
    result = final.get("result") if isinstance(final.get("result"), dict) else {}
    status = result.get("status") if final.get("status") == "done" else "infra_error"
    session = store.get("sessions", merge["session_id"]) or {}
    team = session.get("team") or {}
    if status not in ("passed", "failed") or not isinstance(result.get("reward"), (int, float)):
        store.set("merges", merge["merge_id"], {"state": "error", "error": str(result.get("error") or status)[:300]}, merge=True)
        advance(store, blobs, merge["session_id"])
        return store.get("merges", merge["merge_id"])
    components = {k: v for k, v in (result.get("components") or {}).items() if isinstance(v, (int, float))}
    fields = {"components": components, "reward": float(result["reward"]), "checked_at": now(),
              # main as it was when checked: judgment metrics (profiles.team_metrics) compare against it
              "main_reward": float(team.get("main", {}).get("reward") or 0),
              "main_components": dict(team.get("main", {}).get("components") or {})}
    if team.get("main", {}).get("rev") != merge.get("base_rev"):
        fields["state"] = "queued"  # main moved on while this was checked: check it again on the new main
    elif _regressions(team["main"].get("components"), components) and not merge.get("forced"):
        fields["state"] = "regressed"
        fields["regressions"] = _regressions(team["main"].get("components"), components)
    elif merge.get("review_by") or ((any("reviewer" in r for r in team.get("roles", {}).values()) or _pair_review(session, merge))
          and not (merge.get("review") or {}).get("approve")):
        fields["state"] = "awaiting_review"
        if merge.get("review_by"):
            fields["review"] = None  # A recheck on a different main needs a fresh decision.
    store.set("merges", merge["merge_id"], fields, merge=True)
    merge = {**merge, **fields}
    if "state" not in fields:
        _land(store, merge)
    else:
        log(store, merge["session_id"], "board", "check", f"#{merge['seq']}: reward {fields['reward']:g}, {fields['state'].replace('_', ' ')}")
        if fields["state"] in ("awaiting_review", "regressed"):
            _board(store, merge, "review" if fields["state"] == "awaiting_review" else "regressed")
    advance(store, blobs, merge["session_id"])
    return store.get("merges", merge["merge_id"])


def _pair_review(session: dict, merge: dict) -> bool:
    from gymhub.envtasks import practice_modes

    return practice_modes.needs_person_review(session, merge)


def _land(store: Store, merge: dict) -> None:
    def apply(doc):
        team = doc["team"]
        # Two tabs can approve different candidates while both still see the same main.
        if merge.get("review_by") and team["main"]["rev"] != merge["base_rev"]:
            return doc
        main = {"rev": int(team["main"]["rev"]) + 1, "snapshot_key": merge["candidate_key"],
                "components": merge.get("components") or {}, "reward": merge.get("reward"), "merge_id": merge["merge_id"],
                "at": now()}
        revs = {**(team.get("revs") or {}), str(main["rev"]): merge["candidate_key"]}
        return {**doc, "team": {**team, "main": main, "revs": revs}}

    session = store.transact("sessions", merge["session_id"], apply)
    if session["team"]["main"]["merge_id"] != merge["merge_id"]:
        store.set("merges", merge["merge_id"], {"state": "queued", "review": None}, merge=True)
        return
    store.set("merges", merge["merge_id"], {"state": "merged", "merged_at": now()}, merge=True)
    if merge.get("hosted_run_id"):
        from gymhub.envtasks import hosted_runs

        hosted_runs.complete_merge(store, merge)
    log(store, merge["session_id"], merge["author"], "merged", f"#{merge['seq']}: main reward {merge.get('reward')}")
    _board(store, merge, "merged")
    _plant(store, merge["session_id"])


def _board(store: Store, merge: dict, event: str) -> None:
    """Tell the team's board (teamboard.py: cards, inbox) what happened to a merge request."""
    from gymhub.envtasks import teamboard

    teamboard.on_merge(store, merge, event)


def _plant(store: Store, session_id: str) -> None:
    """After the team's first merge, a team with a reviewer gets one planted request from the task's
    scripted teammate: for a part main does not pass yet (so the check shows no regression), plausible
    and wrong. Approving it is a reviewer's miss, rejecting it a catch (profiles.team_metrics). Which
    requests were planted is shown once the session ends."""
    from gymhub.blobs import BlobMissing, open_blobs

    session = store.get("sessions", session_id) or {}
    team = session.get("team") or {}
    if team.get("planted_done") or not any("reviewer" in r for r in (team.get("roles") or {}).values()):
        return
    version = store.get("task_versions", session.get("task_version_id", "")) or {}
    blobs = open_blobs()
    try:
        plants = json.loads(blobs.get(planted_key(version.get("digest") or "")))
    except (BlobMissing, ValueError):
        return
    components = team.get("main", {}).get("components") or {}
    tried = set(team.get("planted_tried") or [])
    plant = next((p for p in plants if components.get(f"part_{p['part']}") != 1 and p["id"] not in tried), None)
    claimed = []

    def mark(doc):
        if (doc.get("team") or {}).get("planted_done"):
            return doc
        claimed.append(True)
        done = sorted(set((doc["team"].get("planted_tried") or [])) | ({plant["id"]} if plant else set()))
        return {**doc, "team": {**doc["team"], "planted_done": True, "planted_tried": done}}

    store.transact("sessions", session_id, mark)
    if not plant or not claimed:
        return
    import base64

    files = tree(main_snapshot(store, blobs, session))
    for path, data in plant["files"].items():
        old = files.get(path)
        files[path] = ("f", old[1] if old and old[0] == "f" else 0o644, base64.b64decode(data))
    try:
        request_merge(store, blobs, store.get("sessions", session_id), BOT, pack(files), f"planted-{plant['id']}",
                      part=plant["part"], from_rev=int(team["main"]["rev"]), planted=plant["id"], message=plant["message"])
    except TeamError:
        pass


def review(store: Store, blobs, session: dict, mid: str, merge_id: str, approve: bool, comment: str = "",
           *, base_rev: int | None = None) -> dict:
    _team(session)
    _open(session)
    _need(session, mid, "reviewer")
    _mode(session, mid, "review")
    merge = store.get("merges", merge_id)
    if not merge or merge.get("session_id") != session["session_id"]:
        raise TeamError(404, "No such merge")
    if merge["author"] == mid:
        raise TeamError(403, "Nobody reviews their own merge")
    if merge.get("review_by") and merge["review_by"] != mid:
        raise TeamError(403, "Only the sponsoring human lead can review this patch")
    if merge["state"] != "awaiting_review":
        raise TeamError(409, f"This merge is {merge['state'].replace('_', ' ')}")
    from gymhub.envtasks import teamboard

    version = store.get("task_versions", session.get("task_version_id", "")) or {}
    board = teamboard.load(store, session, version)
    if approve and _pair_review(session, merge) and teamboard.member_kind(session, mid) != "human":
        raise TeamError(403, "In Pair programmer mode a person approves every agent change")
    if approve:  # RFC 003: review by risk (fast lane or a person), and never one's own sponsor's work
        why_not = teamboard.approval_error(session, board, merge, version, mid)
        if why_not:
            raise TeamError(403, why_not)
    rev = {"by": mid, "approve": bool(approve), "comment": str(comment or "")[:MAX_NOTE], "at": now(),
           "lane": teamboard.lane(session, board, merge, version)["lane"]}
    if merge.get("review_by"):
        expected = {"state": "awaiting_review", "base_rev": base_rev, "review": None}
        if type(base_rev) is not int or not store.claim("merges", merge_id, expected, {"review": rev}):
            raise TeamError(409, "This review changed. Reopen the patch to review the latest version.")
    if not approve:
        store.set("merges", merge_id, {"state": "rejected", "review": rev}, merge=True)
        _board(store, {**merge, "review": rev}, "rejected")
        log(store, session["session_id"], mid, "review", f"#{merge['seq']} rejected: {rev['comment']}")
        return store.get("merges", merge_id)
    current = store.get("sessions", session["session_id"])["team"]["main"]["rev"]
    if current != merge.get("base_rev"):
        store.set("merges", merge_id, {"state": "queued", "review": None if merge.get("review_by") else rev}, merge=True)
    else:
        store.set("merges", merge_id, {"review": rev}, merge=True)
        _land(store, {**merge, "review": rev})
    log(store, session["session_id"], mid, "review", f"#{merge['seq']} approved{': ' + rev['comment'] if rev['comment'] else ''}")
    advance(store, blobs, session["session_id"])
    return store.get("merges", merge_id)


def force(store: Store, blobs, session: dict, mid: str, merge_id: str) -> dict:
    """The lead takes a merge that lowers a part main already passed (recorded as a regression)."""
    _team(session)
    _open(session)
    _need(session, mid, "lead")
    merge = store.get("merges", merge_id)
    if not merge or merge.get("session_id") != session["session_id"] or merge["state"] != "regressed":
        raise TeamError(409, "Only a merge that lowers a part can be forced")
    store.set("merges", merge_id, {"forced": True, "state": "queued"}, merge=True)
    log(store, session["session_id"], mid, "force", f"#{merge['seq']}: forced despite {', '.join(merge.get('regressions') or [])}")
    advance(store, blobs, session["session_id"])
    return store.get("merges", merge_id)


def submit(store: Store, blobs, session: dict, mid: str, key: str, *, submitted_by: dict,
           agent_cost_usd: float | None = None) -> dict:
    """The lead submits main: an ordinary submission of main's snapshot."""
    from gymhub.envtasks import service

    team = _team(session)
    _need(session, mid, "lead")
    _mode(session, mid, "submit")
    if not team["main"].get("rev"):
        raise TeamError(409, "Nothing is merged yet: main is still the starting workspace")
    if team.get("requires_reviewer") and not any("reviewer" in r for r in team["roles"].values()):
        raise TeamError(409, "This challenge needs a reviewer on the team: name one before the first merge")
    data = blobs.get(team["main"]["snapshot_key"])
    submission = service.submit(store, blobs, session, data, key or f"team-main-{team['main']['rev']}", submitted_by=submitted_by,
                                agent_cost_usd=agent_cost_usd)
    log(store, session["session_id"], mid, "submit", f"main rev {team['main']['rev']} submitted")
    if session.get("where") == "remote":  # the session's own workspace and every member's end now
        from gymhub.envtasks import remote

        fresh = store.get("sessions", session["session_id"]) or session
        if fresh.get("sandbox_id"):
            remote.queue(store, remote.STOP, fresh)
        else:
            remote.stop_members(store, fresh)
    return submission


# ---- a workspace of one's own (remote team sessions; remote.py runs them) -------------------------

AGENT_IDLE_SEC = 900  # an agent's workspace has no terminal connected: it ends this long after its last step


def start_workspace(store: Store, session: dict, mid: str, uid: str, agent: bool = False) -> dict:
    """A browser workspace for this member, starting from main as it is now. An agent's (`agent`) is the
    same sandbox, worked through the MCP tools (mcp.py) instead of the terminal."""
    from gymhub.envtasks import remote

    team = _team(session)
    _open(session)
    if session.get("where") != "remote":
        raise TeamError(409, "Workspaces of your own are for browser sessions: with your own Docker, use task start --session")
    if mid not in (team.get("roles") or {}):
        raise TeamError(403, "Only the team's members have workspaces")
    ws = (team.get("workspaces") or {}).get(mid) or {}
    if ws.get("state") in ("queued", "ready"):
        return ws
    if not remote.available(store):
        raise TeamError(409, "No machine can start browser workspaces right now")
    # A late member cannot extend the attempt with a fresh one-minute minimum.
    left = int(float(session["deadline"]) - now()) if session.get("deadline") else 2700
    if left < 1:
        raise TeamError(409, "No time remains for another workspace")
    refused = remote.take_slot(store, uid, attempt=session["session_id"])
    if refused:
        raise TeamError(429, refused)
    main = team.get("main") or {}
    remote.set_workspace(store, session["session_id"], mid, {
        "state": "queued", "rev": int(main.get("rev") or 0), "requested_at": now(), "sandbox_id": "", "terminal_url": "", "ide_url": "",
        "error": "", "saves": int(ws.get("saves") or 0), "starts": int(ws.get("starts") or 0) + 1, "agent": bool(agent)})
    remote.queue(store, remote.START, session, member_id=mid, snapshot_key=str(main.get("snapshot_key") or ""),
                 wall_sec=left, idle_sec=AGENT_IDLE_SEC if agent else remote.IDLE_SEC, start=int(ws.get("starts") or 0) + 1)
    log(store, session["session_id"], mid, "workspace", f"started a workspace from main rev {int(main.get('rev') or 0)}")
    return (store.get("sessions", session["session_id"])["team"]["workspaces"])[mid]


def save_workspace(store: Store, session: dict, mid: str, part: str = "", card: str = "", report: dict | None = None,
                   *, hosted_run_id: str = "") -> dict:
    """Send this member's browser workspace to the merge queue (it keeps running)."""
    from gymhub.envtasks import remote

    team = _team(session)
    _open(session)
    _mode(session, mid, "merge")
    ws = (team.get("workspaces") or {}).get(mid) or {}
    if ws.get("state") != "ready":
        raise TeamError(409, "Your workspace is not running")
    if ws.get("saving"):
        return ws
    if ws.get("syncing"):
        raise TeamError(409, "Main is being brought into your workspace: try again in a moment")
    saves = int(ws.get("saves") or 0) + 1
    remote.set_workspace(store, session["session_id"], mid, {"saving": True, "saves": saves, "error": ""})
    remote.queue(store, remote.SNAPSHOT, {**session, "sandbox_id": ws["sandbox_id"]}, member_id=mid, save=saves,
                 hosted_run_id=hosted_run_id,
                 part=str(part or "")[:40], from_rev=int(ws.get("rev") or 0), card=str(card or "")[:40],
                 report={k: str(v or "")[:500] for k, v in (report or {}).items() if k in ("changed", "checked", "left")})
    return store.get("sessions", session["session_id"])["team"]["workspaces"][mid]


def sync_workspace(store: Store, session: dict, mid: str) -> dict:
    """Bring the team's latest main into this member's running browser workspace (what `task sync` does
    for a workspace in one's own Docker). The task host merges inside the sandbox; the member keeps working."""
    from gymhub.envtasks import remote

    team = _team(session)
    _open(session)
    _mode(session, mid, "sync")
    ws = (team.get("workspaces") or {}).get(mid) or {}
    if ws.get("state") != "ready":
        raise TeamError(409, "Your workspace is not running")
    if ws.get("saving"):
        raise TeamError(409, "Your workspace is being saved for the merge queue: try again in a moment")
    if ws.get("syncing"):
        return ws
    rev = int((team.get("main") or {}).get("rev") or 0)
    if rev <= int(ws.get("rev") or 0):
        raise TeamError(409, f"Your workspace already has main rev {rev}")
    syncs = int(ws.get("syncs") or 0) + 1
    remote.set_workspace(store, session["session_id"], mid, {"syncing": True, "syncs": syncs, "error": "", "sync_note": ""})
    remote.queue(store, remote.SYNC, {**session, "sandbox_id": ws["sandbox_id"]}, member_id=mid, sync=syncs,
                 from_rev=int(ws.get("rev") or 0), to_rev=rev)
    log(store, session["session_id"], mid, "workspace", f"brings main rev {rev} into their workspace")
    return store.get("sessions", session["session_id"])["team"]["workspaces"][mid]


def stop_workspace(store: Store, session: dict, mid: str) -> None:
    from gymhub.envtasks import remote

    ws = ((_team(session).get("workspaces") or {}).get(mid)) or {}
    if ws.get("state") not in ("queued", "ready"):
        return
    remote.set_workspace(store, session["session_id"], mid, {"state": "ended", "error": ""})
    if ws.get("sandbox_id"):
        remote.queue(store, remote.STOP, {**session, "sandbox_id": ws["sandbox_id"]}, member_id=mid)
    else:
        store.claim("jobs", remote._job_id("sst", session["session_id"], mid), {"status": "queued"},
                    {"status": "cancelled", "finished_at": now()})


def saved(store: Store, blobs, job: dict, data: bytes) -> dict:
    """A member's workspace from the task host (workers.job_workspace): into the merge queue."""
    session = store.get("sessions", str(job.get("session_id") or "")) or {}
    mid = str(job["member_id"])
    merge = request_merge(store, blobs, session, mid, data, f"ws-{job['id']}", part=str(job.get("part") or ""),
                          hosted_run_id=job.get("hosted_run_id", ""),
                          from_rev=int(job.get("from_rev") or 0), card=str(job.get("card") or ""),
                          report=job.get("report") if isinstance(job.get("report"), dict) else None)
    return merge


MAX_DIFF_FILE = 64 * 1024
MAX_DIFF = 256 * 1024


def diff(store: Store, blobs, session: dict, merge_id: str) -> dict:
    """What a merge request changes on main, for its reviewer: a unified diff per text file of the
    checked tree against main as it was when checked (or, before a check, the request against the
    revision it started from). Binary or large files are listed, not shown."""
    import difflib

    merge = store.get("merges", merge_id)
    if not merge or merge.get("session_id") != session["session_id"]:
        raise TeamError(404, "No such merge")
    if merge.get("candidate_key"):
        before = tree(rev_snapshot(store, blobs, session, int(merge.get("base_rev") or 0)))
        after = tree(blobs.get(merge["candidate_key"]))
    else:
        before = tree(rev_snapshot(store, blobs, session, int(merge.get("from_rev") or 0)))
        after = tree(blobs.get(merge["snapshot_key"]))
    files, size = [], 0
    for path in changed(before, after):
        old, new = before.get(path), after.get(path)
        entry = {"path": path, "status": "added" if old is None else "deleted" if new is None else "changed"}
        texts = []
        for side in (old, new):
            data = side[2] if side and side[0] == "f" else (f"-> {side[1]}".encode() if side else b"")
            try:
                texts.append(data.decode() if len(data) <= MAX_DIFF_FILE and b"\0" not in data else None)
            except UnicodeDecodeError:
                texts.append(None)
        if None in texts:
            entry["note"] = "binary or over 64 KiB: not shown"
        elif size < MAX_DIFF:
            lines = difflib.unified_diff(texts[0].splitlines(keepends=True), texts[1].splitlines(keepends=True),
                                         f"a/{path}", f"b/{path}", n=3)
            # difflib leaves unterminated source lines adjacent. Keep the removal
            # and addition distinct when either file lacks a final newline.
            patch = "".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n"
                            for line in lines)
            entry["diff"] = patch[: MAX_DIFF - size]
            if len(entry["diff"]) < len(patch):
                entry["note"] = "Partial diff. The rest of this file exceeds the preview limit."
            size += len(entry["diff"])
        else:
            entry["note"] = "diff too long: not shown"
        files.append(entry)
    return {"merge_id": merge_id, "seq": merge.get("seq"), "against_rev": int(merge.get("base_rev") if merge.get("candidate_key") else merge.get("from_rev") or 0),
            "files": files}


def view(store: Store, session: dict, version: dict | None, *, merges: list[dict] | None = None) -> dict:
    team = session.get("team") or {}
    if merges is None:
        merges = merges_of(store, session["session_id"])
    merges = [m for m in merges if m.get("state") != "withdrawn"]
    keep = ("merge_id", "seq", "author", "part", "from_rev", "state", "created_at", "components", "reward", "conflicts", "files",
            "review", "forced", "regressions", "error", "base_rev", "message", "card", "report", "assumptions", "hosted_run_id", "review_by")
    if session.get("state") not in ("ready", "running"):  # the attempt is over: show which were planted
        keep = keep + ("planted",)
    log_doc = store.get("session_log", session["session_id"]) or {}
    return {"roles": team.get("roles") or {}, "directed": bool(team.get("directed")), "practice_mode": team.get("practice_mode"), "assignments": team.get("assignments") or {},
            "main": {k: team.get("main", {}).get(k) for k in ("rev", "components", "reward", "merge_id")},
            "checks": int(team.get("checks") or 0), "max_checks": max_checks(store, session),
            "declared": {m: float(v) for m, v in (session.get("declared") or {}).items()},
            "requires_reviewer": bool(team.get("requires_reviewer")),
            "parts": ((version or {}).get("team") or {}).get("parts") or [],
            "system": ((version or {}).get("team") or {}).get("system") or None,
            "names": {BOT: "Teammate (bot)",
                      **{m["id"]: m.get("name") or m["id"] for m in (session.get("entrant") or {}).get("members") or [] if m.get("id")}},
            "workspaces": {m: {k: w.get(k) for k in ("state", "rev", "error", "saving", "saves", "syncing")}
                           for m, w in (team.get("workspaces") or {}).items()},
            "merges": [{k: m.get(k) for k in keep} for m in merges[-50:]],
            "log": (log_doc.get("events") or [])[-100:]}
