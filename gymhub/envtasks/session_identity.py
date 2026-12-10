"""Bind a request to retained session identity evidence, never current roster ownership."""


def member(session: dict, kind: str, mid: str) -> dict | None:
    """Roles and workspaces use bare IDs: duplicates across kinds are ambiguous too."""
    members = (session.get("entrant") or {}).get("members")
    if not isinstance(mid, str) or not mid or not isinstance(members, list):
        return None
    matches = [m for m in members if isinstance(m, dict) and m.get("id") == mid]
    return matches[0] if len(matches) == 1 and matches[0].get("kind") == kind else None


def agent_seats(session: dict, agent) -> dict[str, dict]:
    """Authenticated agent's frozen seats. Swarms must be scoped to this exact session.

    Token validity/current membership is checked by rosters.token_agent before this function.
    The retained sponsors map is required; missing legacy evidence grants no agent access.
    """
    if not agent or not agent.entrant_id or agent.entrant_id != session.get("entrant_id"):
        return {}
    if agent.session_id and agent.session_id != session.get("session_id"):
        return {}
    if agent.swarm and not agent.session_id:
        return {}
    if not isinstance(agent.owner_uid, str) or not agent.owner_uid:
        return {}
    sponsors = session.get("sponsors")
    if not isinstance(sponsors, dict):
        return {}
    ids = agent.member.get("seats", []) if agent.swarm else [agent.member.get("id")]
    if not isinstance(ids, list):
        return {}
    seats = {}
    for mid in ids:
        frozen = member(session, "agent", mid)
        if (frozen is not None and sponsors.get(mid) == agent.owner_uid
                and ("sponsor_uid" not in frozen or frozen["sponsor_uid"] == agent.owner_uid)):
            seats[mid] = frozen
    return seats
