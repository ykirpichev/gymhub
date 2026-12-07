"""Team metrics and the skill profile (RFC 002 §5, step 4).

    results/{id}.team_metrics   a team attempt's coordination and judgment numbers, computed when its
                                result lands (service.finish) from the merge queue and the session:
                                merges, merged, conflicts, regressions, forced, minutes to first merge,
                                parallelism, crossings, reviewer catches / misses / false alarms, and
                                per member: merges, merged, conflicts, crossings, parts fixed.
    profiles/{key}              one per person (key = uid) and per agent (key = agent__<hash of owner,
                                name, model, harness>): per role, the last MAX_SAMPLES values of each
                                metric from verified attempts. Folded once per result (one read, one
                                write per member), like standings.

Roles: `solo` (a roster of one), `member` (a team on an ordinary task), and on team tasks the roles
the team gave itself: `lead`, `worker`, `reviewer`.

A profile shows ranges (low, median, high) with the number of attempts, and nothing for a role with
fewer than MIN_ATTEMPTS. It is private: its owner (the person, or the owner of the team an agent played
for) sees it; anyone signed in sees it only after the owner makes it public, at a random link. A
practice signal, not a credential.

Measures that are proxies until per-member sandboxes exist (documented as such):
- parallelism: members who got a change merged, divided by members on the roster;
- crossings: merged files outside the paths of the part the request named (shared paths and requests
  that named no part don't count).
Judgment: a rejected request whose check did not raise main's reward is a catch, one that did is a
false alarm; an approved request that did not raise it is a miss.
"""

from __future__ import annotations

import hashlib
import secrets
import statistics

from gymhub.store import Store, now

MAX_SAMPLES = 50
MIN_ATTEMPTS = 3
SEEN = 200  # result ids remembered per profile, so a repeat never counts twice
ROLES = ("solo", "member", "lead", "worker", "reviewer")
# role -> the metrics kept for it (a missing value is skipped, never 0)
ROLE_METRICS = {
    "solo": ("reward", "minutes", "cost_usd"),
    "member": ("reward", "minutes", "cost_usd"),
    "lead": ("reward", "minutes", "parallelism", "first_merge_min", "conflicts", "cost_usd", "answer_min", "asks_to_people"),
    "worker": ("parts_fixed", "acceptance", "conflicts", "crossings", "defaults_confirmed", "given_back"),
    "reviewer": ("planted_caught", "planted_missed", "catches", "misses", "false_alarms"),
}


def _covered(path: str, paths: list[str]) -> bool:
    return any(path == p or path.startswith(p.rstrip("/") + "/") for p in paths)


def team_metrics(store: Store, session: dict, version: dict | None) -> dict:
    """Coordination and judgment numbers of one team attempt (see the module notes)."""
    team = session.get("team") or {}
    spec = (version or {}).get("team") or {}
    paths = {p["id"]: list(p.get("paths") or []) for p in spec.get("parts") or []}
    shared = list(spec.get("shared") or [])
    merges = [doc for _id, doc in store.where("merges", "session_id", session["session_id"])]
    members = list((team.get("roles") or {}).keys())
    per = {m: {"merges": 0, "merged": 0, "conflicts": 0, "crossings": 0, "parts_fixed": 0, "reviews": 0} for m in members}
    judged = {"catches": 0, "misses": 0, "false_alarms": 0, "reviewed": 0, "planted_caught": 0, "planted_missed": 0}
    merged_at = []
    for merge in merges:
        mine = per.setdefault(merge.get("author", ""), {"merges": 0, "merged": 0, "conflicts": 0, "crossings": 0, "parts_fixed": 0,
                                                        "reviews": 0})
        mine["merges"] += 1
        state = merge.get("state")
        if state == "conflict":
            mine["conflicts"] += 1
        raised = merge.get("reward") is not None and float(merge["reward"]) > float(merge.get("main_reward") or 0)
        review = merge.get("review") or {}
        if review.get("by") in per:
            per[review["by"]]["reviews"] += 1
        if review and merge.get("planted"):  # a scripted, plausible, wrong request: weighs most
            judged["planted_caught" if not review.get("approve") else "planted_missed"] += 1
        elif review:
            judged["reviewed"] += 1
            if not review.get("approve"):
                judged["false_alarms" if raised else "catches"] += 1
            elif not raised:
                judged["misses"] += 1
        if state != "merged":
            continue
        mine["merged"] += 1
        merged_at.append(float(merge.get("merged_at") or now()))
        part = merge.get("part") or ""
        if part in paths:
            mine["crossings"] += sum(1 for f in merge.get("files") or [] if not _covered(f, paths[part] + shared))
        before, after = merge.get("main_components") or {}, merge.get("components") or {}
        mine["parts_fixed"] += sum(1 for k, v in after.items() if k.startswith("part_") and v == 1 and before.get(k) != 1)
    started = float(session.get("started_at") or session.get("created_at") or 0)
    authors = sum(1 for m in members if per.get(m, {}).get("merged"))
    from gymhub.envtasks import teamboard

    board = teamboard.metrics(store, session, merges)  # RFC 003: asks, defaults, answer time, fast lane
    for member, numbers in (board.pop("members", None) or {}).items():
        if member in per:
            per[member].update(numbers)
    return {**board, "merges": len(merges), "merged": sum(p["merged"] for p in per.values()),
            "conflicts": sum(p["conflicts"] for p in per.values()),
            "regressions": sum(1 for m in merges if m.get("regressions")),
            "forced": sum(1 for m in merges if m.get("forced")),
            "first_merge_min": round((min(merged_at) - started) / 60, 1) if merged_at and started else None,
            "parallelism": round(authors / len(members), 2) if members else None,
            "crossings": sum(p["crossings"] for p in per.values()),
            **judged, "members": per}


def agent_key(owner_uid: str, member: dict) -> str:
    raw = "|".join([owner_uid, member.get("name", ""), member.get("model", ""), member.get("harness", "")])
    return "agent__" + hashlib.sha256(raw.encode()).hexdigest()[:20]


def _samples(role: str, result: dict, metrics: dict | None, member: str) -> dict:
    usage = result.get("usage") or {}
    base = {"reward": result.get("reward"), "minutes": round(int(result.get("elapsed_ms") or 0) / 60000, 1),
            "cost_usd": usage.get("cost_usd")}
    if role in ("solo", "member"):
        return base
    metrics = metrics or {}
    mine = (metrics.get("members") or {}).get(member) or {}
    if role == "lead":
        return {**base, "parallelism": metrics.get("parallelism"), "first_merge_min": metrics.get("first_merge_min"),
                "conflicts": metrics.get("conflicts"), "answer_min": metrics.get("answer_min"),
                "asks_to_people": metrics.get("asks_to_people") if metrics.get("asks") else None}
    if role == "worker":
        judged = int(mine.get("confirmed") or 0) + int(mine.get("overturned") or 0)
        return {"parts_fixed": mine.get("parts_fixed"), "conflicts": mine.get("conflicts"), "crossings": mine.get("crossings"),
                "acceptance": round(mine["merged"] / mine["merges"], 2) if mine.get("merges") else None,
                "defaults_confirmed": round(mine["confirmed"] / judged, 2) if judged else None,
                "given_back": mine.get("given_back") if mine.get("asks") or mine.get("given_back") else None}
    if role == "reviewer":
        keys = ("catches", "misses", "false_alarms", "planted_caught", "planted_missed")
        return {k: metrics.get(k) for k in keys} if metrics.get("reviewed") or metrics.get("planted_caught") or metrics.get("planted_missed") else {}
    return {}


def _roles(session: dict, member: str, solo: bool) -> list[str]:
    team = session.get("team")
    if team:
        return [r for r in (team.get("roles") or {}).get(member) or [] if r in ROLES]
    return ["solo" if solo else "member"]


def record(store: Store, result: dict, session: dict) -> int:
    """Fold a verified result into its members' profiles. Returns how many profiles changed."""
    try:
        from gymhub.envtasks import contracts

        if not contracts.Result.from_dict(result).rankable():
            return 0
    except Exception:  # noqa: BLE001 - a malformed result never reaches a profile
        return 0
    entrant = session.get("entrant") or {}
    members = list(entrant.get("members") or []) or [{"kind": "human", "id": session.get("uid", ""), "name": ""}]
    owner = entrant.get("owner_uid") or session.get("uid", "")
    solo = len(members) == 1
    metrics = result.get("team_metrics")
    changed = 0
    for member in members:
        mid = member.get("id") or ""
        if not mid:
            continue
        key = mid if member.get("kind") == "human" else agent_key(owner, member)
        roles = _roles(session, mid, solo)
        if not roles:
            continue
        sample = {role: {k: v for k, v in _samples(role, result, metrics, mid).items() if isinstance(v, (int, float))}
                  for role in roles}

        def fold(doc, key=key, member=member, sample=sample):
            doc = dict(doc or {"key": key, "kind": member.get("kind", "human"), "public": False, "public_id": "",
                               "owner_uid": mid if member.get("kind") == "human" else owner, "roles": {}, "seen": []})
            if result["submission_id"] in (doc.get("seen") or []):
                return doc
            doc["seen"] = (list(doc.get("seen") or []) + [result["submission_id"]])[-SEEN:]
            if member.get("kind") == "agent":
                doc.update(name=member.get("name", ""), model=member.get("model", ""), harness=member.get("harness", ""))
            elif member.get("name"):
                doc["name"] = member["name"]
            roles_doc = dict(doc.get("roles") or {})
            for role, values in sample.items():
                entry = dict(roles_doc.get(role) or {"attempts": 0, "samples": {}})
                entry["attempts"] = int(entry.get("attempts") or 0) + 1
                samples = dict(entry.get("samples") or {})
                for metric, value in values.items():
                    samples[metric] = (list(samples.get(metric) or []) + [value])[-MAX_SAMPLES:]
                entry["samples"] = samples
                roles_doc[role] = entry
            doc["roles"] = roles_doc
            doc["updated_at"] = now()
            return doc

        store.transact("profiles", key, fold)
        changed += 1
    return changed


def view(doc: dict | None) -> dict:
    """What a profile shows: per role, attempts and ranges of each metric (none below MIN_ATTEMPTS)."""
    doc = doc or {}
    roles = {}
    for role in ROLES:
        entry = (doc.get("roles") or {}).get(role)
        if not entry:
            continue
        attempts = int(entry.get("attempts") or 0)
        ranges = {}
        if attempts >= MIN_ATTEMPTS:
            for metric in ROLE_METRICS[role]:
                values = (entry.get("samples") or {}).get(metric) or []
                if len(values) >= MIN_ATTEMPTS:
                    ranges[metric] = {"low": min(values), "median": round(statistics.median(values), 2), "high": max(values),
                                      "n": len(values)}
        roles[role] = {"attempts": attempts, "ranges": ranges}
    return {"kind": doc.get("kind", "human"), "name": doc.get("name", ""), "model": doc.get("model", ""),
            "harness": doc.get("harness", ""), "public": bool(doc.get("public")),
            "public_id": doc.get("public_id", "") if doc.get("public") else "", "roles": roles,
            "min_attempts": MIN_ATTEMPTS}


def set_public(store: Store, key: str, public: bool) -> dict:
    def flip(doc):
        doc = dict(doc or {"key": key, "kind": "human", "roles": {}, "seen": [], "owner_uid": key})
        doc["public"] = bool(public)
        if public and not doc.get("public_id"):
            doc["public_id"] = "pf_" + secrets.token_urlsafe(12)
        return doc

    return store.transact("profiles", key, flip)


def by_public_id(store: Store, public_id: str) -> dict | None:
    if not public_id.startswith("pf_"):
        return None
    for _id, doc in store.where("profiles", "public_id", public_id):
        if doc.get("public"):
            return doc
    return None


def owned_agents(store: Store, uid: str) -> list[dict]:
    return [doc for _id, doc in store.where("profiles", "owner_uid", uid) if doc.get("kind") == "agent"]
