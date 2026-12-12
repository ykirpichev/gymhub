"""What pilot engineers think of each task, and who will talk to us (RFC 001 M4, docs/design/stateful-tasks/pilot.md).

After a scored attempt the task page asks five short questions (pilot.md "Feedback after each task"), once
per session, and offers a 20-minute call. Admins read the answers and the call list on the Tasks page.

    task_feedback/{session_id}    uid, gym, slug, realistic 1-5, size, verdict_matched, broke, again,
                                  would_pay, comment, learned, at
    interview_requests/{uid}      name, email, at, from_task, note, contacted
"""

from __future__ import annotations

from gymhub.store import Store, now

SIZES = ("too_short", "right", "too_long")
YES_NO = ("yes", "no")
PAY = ("yes", "maybe", "no")
MAX_TEXT = 1000


class FeedbackError(ValueError):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def _choice(body: dict, key: str, allowed: tuple, required: bool = False) -> str | None:
    value = body.get(key)
    if value in (None, ""):
        if required:
            raise FeedbackError(400, f"{key} is required")
        return None
    if value not in allowed:
        raise FeedbackError(400, f"{key} must be one of {', '.join(allowed)}")
    return value


def submit(store: Store, session: dict, uid: str, body: dict, user: dict | None = None) -> dict:
    """Record one person's answers for a finished session (again: replaces their earlier answers)."""
    if not session.get("submission_id"):
        raise FeedbackError(409, "Submit the task first; then tell us what you thought")
    realistic = body.get("realistic")
    if not isinstance(realistic, int) or isinstance(realistic, bool) or not 1 <= realistic <= 5:
        raise FeedbackError(400, "realistic is a number from 1 to 5")
    doc = {
        "session_id": session["session_id"], "uid": uid, "gym": session.get("gym", ""), "slug": session.get("slug", ""),
        "realistic": realistic, "size": _choice(body, "size", SIZES, required=True),
        "verdict_matched": _choice(body, "verdict_matched", YES_NO), "again": _choice(body, "again", YES_NO),
        "learned": str(body.get("learned") or "").strip()[:MAX_TEXT],
        "would_pay": _choice(body, "would_pay", PAY),
        "broke": str(body.get("broke") or "").strip()[:MAX_TEXT], "comment": str(body.get("comment") or "").strip()[:MAX_TEXT],
        "competition_id": session.get("competition_id") or "", "at": now(),
    }
    store.set("task_feedback", session["session_id"], doc)
    store.set("sessions", session["session_id"], {"feedback_at": doc["at"]}, merge=True)
    if body.get("interview") is True:
        user = user or {}
        existing = store.get("interview_requests", uid) or {}
        store.set("interview_requests", uid, {
            "uid": uid, "name": user.get("name") or "", "email": user.get("email") or "",
            "at": existing.get("at") or doc["at"], "from_task": f"{doc['gym']}/{doc['slug']}",
            "note": str(body.get("interview_note") or "").strip()[:300] or existing.get("note", ""),
            "contacted": bool(existing.get("contacted")),
        })
    return doc


def summary(store: Store, limit: int = 500) -> dict:
    """Per task: answers, average realism, size votes, verdict matched, would do another, would pay; plus
    the latest written comments and the call list. Admins only."""
    rows = [doc for _id, doc in store.recent("task_feedback", "at", limit)]
    tasks: dict[str, dict] = {}
    for doc in rows:
        task = f"{doc.get('gym')}/{doc.get('slug')}"
        row = tasks.setdefault(task, {"task": task, "answers": 0, "realistic_sum": 0, "size": {s: 0 for s in SIZES},
                                      "matched": [0, 0], "again": [0, 0], "would_pay": {p: 0 for p in PAY}})
        row["answers"] += 1
        row["realistic_sum"] += int(doc.get("realistic") or 0)
        if doc.get("size") in SIZES:
            row["size"][doc["size"]] += 1
        for key in ("matched", "again"):
            value = doc.get("verdict_matched" if key == "matched" else "again")
            if value in YES_NO:
                row[key][0 if value == "yes" else 1] += 1
        if doc.get("would_pay") in PAY:
            row["would_pay"][doc["would_pay"]] += 1

    def share(pair: list[int]) -> float | None:
        return round(pair[0] / sum(pair), 2) if sum(pair) else None

    out = []
    for row in tasks.values():
        out.append({"task": row["task"], "answers": row["answers"], "realistic": round(row["realistic_sum"] / row["answers"], 2),
                    "size": row["size"], "verdict_matched": share(row["matched"]), "again": share(row["again"]),
                    "would_pay": row["would_pay"]})
    out.sort(key=lambda r: -r["answers"])
    again = [0, 0]
    pay = {p: 0 for p in PAY}
    for doc in rows:
        if doc.get("again") in YES_NO:
            again[0 if doc["again"] == "yes" else 1] += 1
        if doc.get("would_pay") in PAY:
            pay[doc["would_pay"]] += 1
    comments = [{"task": f"{d.get('gym')}/{d.get('slug')}", "at": d.get("at"), "broke": d.get("broke", ""), "comment": d.get("comment", ""),
                 "learned": d.get("learned", "")}
                for d in rows if d.get("broke") or d.get("comment") or d.get("learned")][:30]
    calls = sorted((doc for _id, doc in store.recent("interview_requests", "at", 200)), key=lambda d: -(d.get("at") or 0))
    return {"answers": len(rows), "people": len({d.get("uid") for d in rows}), "tasks": out, "again": share(again),
            "would_pay": pay, "comments": comments, "interviews": calls}


def mark_contacted(store: Store, uid: str, contacted: bool) -> bool:
    if not store.get("interview_requests", uid):
        return False
    store.set("interview_requests", uid, {"contacted": bool(contacted)}, merge=True)
    return True
