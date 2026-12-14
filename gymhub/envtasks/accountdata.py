"""A member's environment-task data, for Your data (export) and account deletion (gymhub/accounts.py).

What deletion does, by collection:

    sessions they started          an open one is cancelled first (a browser workspace is stopped), then
      + submissions, results       the session, its submissions and results, its feedback, team log and
      + task_feedback, merges,     merge requests are deleted (and the team's board: cards, asks, notes);
        session_log, team_boards,  a snapshot or merge blob is deleted unless another submission still
        blobs                      points at the same content
    task_feedback they gave        deleted (also on sessions a teammate started)
    interview_requests/{uid}       deleted
    entrants (teams) they own      deleted, with their agent tokens (revoked first, so agents stop)
    teams they are a member of     they are taken off the roster; in those teams' sessions their name in
                                   the frozen roster becomes "deleted account"
    standings rows they own        removed from every competition (a solo row, or a team they owned)
    profiles                       theirs and their agents' (gymhub/envtasks/profiles.py)

Kept: competitions and task versions (nobody's data), and other people's sessions, apart from the
roster name above.
"""

from __future__ import annotations

from gymhub.store import Store

DELETED = "deleted account"
SECRET_FIELDS = {"hash", "token_hash"}
MAX_COMPETITIONS = 520  # ten years of weeks


def _strip(doc: dict) -> dict:
    return {k: v for k, v in doc.items() if k not in SECRET_FIELDS}


def _sessions(store: Store, uid: str) -> list[tuple[str, dict]]:
    return store.where("sessions", "uid", uid)


def _owned_entrants(store: Store, uid: str) -> list[tuple[str, dict]]:
    return store.where("entrants", "owner_uid", uid)


def _member_of(store: Store, uid: str) -> list[tuple[str, dict]]:
    return [(i, d) for i, d in store.where_contains("entrants", "member_uids", uid) if d.get("owner_uid") != uid]


def _standings(store: Store) -> list[str]:
    return [doc_id for doc_id, _doc in store.recent("competitions", "starts_at", MAX_COMPETITIONS)]


def _profiles(store: Store, uid: str) -> dict:
    found = dict(store.where("profiles", "owner_uid", uid))
    if store.get("profiles", uid) is not None:
        found[uid] = store.get("profiles", uid)
    return found


def export(store: Store, uid: str) -> dict:
    sessions = dict(_sessions(store, uid))
    entrants = dict(_owned_entrants(store, uid))
    rows = {}
    for competition_id in _standings(store):
        doc = store.get("standings", competition_id) or {}
        mine = {eid: row for eid, row in (doc.get("entries") or {}).items() if row.get("owner_uid") == uid}
        if mine:
            rows[competition_id] = mine
    return {
        "task_sessions": sessions,
        "task_host_costs": {sid: costs for sid, session in sessions.items()
                            if session.get("where") == "remote" and (costs := store.get("attempt_spend", sid))},
        "task_submissions": dict(store.where("submissions", "uid", uid)),
        "task_results": dict(store.where("results", "uid", uid)),
        "task_feedback": dict(store.where("task_feedback", "uid", uid)),
        "replay_shares": dict(store.where("replay_shares", "owner_uid", uid)),
        "task_merges": {mid: m for sid in sessions for mid, m in store.where("merges", "session_id", sid)},
        "task_team_logs": {sid: store.get("session_log", sid) for sid in sessions if store.get("session_log", sid)},
        "task_team_boards": {sid: store.get("team_boards", sid) for sid in sessions if store.get("team_boards", sid)},
        "interview_request": store.get("interview_requests", uid) or {},
        "teams_owned": {eid: _strip(doc) for eid, doc in entrants.items()},
        "teams_member_of": {eid: {"name": doc.get("name", ""), "owner": "another member"} for eid, doc in _member_of(store, uid)},
        "agent_tokens": {tid: _strip(t) for eid in entrants for tid, t in store.where("agent_tokens", "entrant_id", eid)},
        "standings_rows": rows,
        "profiles": _profiles(store, uid),
    }


def delete(store: Store, uid: str, gone, blobs=None) -> None:
    """Delete it all; `gone(collection, doc_id)` deletes and counts (accounts.delete)."""
    from gymhub.envtasks import rosters, service

    def drop_blob(key: str, collection: str, field: str, digest: str) -> None:
        """Content-addressed: delete only when no remaining document points at the same content."""
        if not blobs or not key or not digest:
            return
        if any(True for _ in store.where(collection, field, digest)):
            return
        try:
            blobs.delete(key)
        except Exception:  # noqa: BLE001 - already gone, or the store refuses: the documents still go
            pass

    for sid, session in _sessions(store, uid):
        if session.get("state") in service.OPEN:
            try:
                service.cancel(store, session)  # stops a browser workspace
            except Exception:  # noqa: BLE001 - the session is deleted either way
                pass
        for sub_id, sub in store.where("submissions", "session_id", sid):
            gone("submissions", sub_id)
            drop_blob(sub.get("snapshot_ref", ""), "submissions", "snapshot", sub.get("snapshot", ""))
            if store.get("results", sub_id) is not None:
                gone("results", sub_id)
        for mid, merge in store.where("merges", "session_id", sid):
            gone("merges", mid)
            drop_blob(merge.get("snapshot_key", ""), "merges", "snapshot", merge.get("snapshot", ""))
            drop_blob(merge.get("candidate_key", ""), "merges", "candidate", merge.get("candidate", ""))
        for share_id, _share in store.where("replay_shares", "session_id", sid):  # teammates' shared copies too
            gone("replay_shares", share_id)
        for collection in ("session_log", "team_boards", "task_feedback", "attempt_spend"):
            if store.get(collection, sid) is not None:
                gone(collection, sid)
        gone("sessions", sid)
    for doc_id, _doc in store.where("submissions", "uid", uid):  # any left without their session
        gone("submissions", doc_id)
    for doc_id, _doc in store.where("results", "uid", uid):
        gone("results", doc_id)
    for doc_id, _doc in store.where("task_feedback", "uid", uid):
        gone("task_feedback", doc_id)
    for doc_id, _doc in store.where("replay_shares", "owner_uid", uid):  # shares of teams' attempts they joined
        gone("replay_shares", doc_id)
    if store.get("interview_requests", uid) is not None:
        gone("interview_requests", uid)

    for eid, _doc in _owned_entrants(store, uid):
        for tid, _token in store.where("agent_tokens", "entrant_id", eid):
            store.set("agent_tokens", tid, {"revoked": True}, merge=True)
            gone("agent_tokens", tid)
        gone("entrants", eid)
        rosters._forget(eid)
    for eid, doc in _member_of(store, uid):
        # They leave, and so do the agents they brought (sponsor_uid): those ran on their keys.
        members = [m for m in doc.get("members") or [] if not (m.get("kind") == "human" and m.get("id") == uid)
                   and not (m.get("kind") == "agent" and m.get("sponsor_uid") == uid)]
        for tid, token in store.where("agent_tokens", "entrant_id", eid):
            if token.get("uid") == uid:
                store.set("agent_tokens", tid, {"revoked": True}, merge=True)
                gone("agent_tokens", tid)
        store.set("entrants", eid, {**doc, "members": members,
                                    "member_uids": [u for u in doc.get("member_uids") or [] if u != uid]})
        rosters._forget(eid)
        for sid, session in store.where("sessions", "entrant_id", eid):
            entrant = session.get("entrant") or {}
            scrubbed = [{**m, "name": DELETED} if m.get("kind") == "human" and m.get("id") == uid else m
                        for m in entrant.get("members") or []]
            store.set("sessions", sid, {"entrant": {**entrant, "members": scrubbed}}, merge=True)

    for competition_id in _standings(store):
        def scrub(doc):
            if not doc:
                return doc
            entries = {eid: row for eid, row in (doc.get("entries") or {}).items() if row.get("owner_uid") != uid}
            return {**doc, "entries": entries}

        doc = store.get("standings", competition_id)
        if doc and any(row.get("owner_uid") == uid for row in (doc.get("entries") or {}).values()):
            store.transact("standings", competition_id, scrub)
    try:
        from gymhub.envtasks import competitions

        competitions.clear_cache()
    except Exception:  # noqa: BLE001
        pass
    for profile_id in _profiles(store, uid):
        gone("profiles", profile_id)
