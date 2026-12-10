# Team board replay (C3, first slice)

Status: read-only retained-event projection, 10 December 2026. Part of [#132](https://github.com/ykirpichev/gymhub/issues/132).
No experiment, spend, enablement, new storage, emitters or metrics.

`GET /api/env/sessions/{session_id}/team/replay` returns `{"replay": ...}`: one roster member's
read-only, redacted view of the coordination events the team board already keeps
(`gymhub/envtasks/team_replay.py`). It is a projection of a bounded event log. It is **not**:

- a complete history of the attempt or a state-machine replay;
- an anonymous, public or export-safe artifact (labels are pseudonyms, and teammates know each other);
- evidence of causation, of a result's correctness, of anyone's contribution or ability, or of a
  matched-cohort or human/agent comparison. It computes no scores, rankings, totals or staffing inferences.

## Authorization

The route uses the board's existing `team_routes._ctx` (session read access, team session check) and then
requires that the principal's **own** identity (`Principal.started_by`, both `kind` and `id`) is the
roster member it acts as: exactly one entry of the session's frozen roster has that id, with a role, and
its kind (`human` or `agent`) equals the caller's kind. Agent ids are name slugs deduplicated only among
agents (`rosters._agent`) and human ids are uids, so one string can name both a person and an agent; an
id that appears more than once on the frozen roster identifies nobody: it is refused as a viewer, and
events it authored are omitted (`ambiguous_actor`) instead of attributed to either. The current roster is
not consulted beyond what principal resolution already does (an agent token must still name a current
agent of its sponsor). Legacy role and roster behaviour (the roles map keyed by id, `member_kind`) is
unchanged.

An agent must also match its **frozen sponsor binding**. The frozen roster members carry no sponsor (the
session keeps only kind, id, name, model, harness, declared); the retained evidence is
`session.sponsors[agent_id]`, written once by `service.create_session` from `rosters.sponsor` (the agent's
`sponsor_uid`, or the entrant's owner for agents added before sponsors existed, as resolved at
creation). The route passes the authenticated token's maker (`Principal.agent.owner_uid`, never request
input) and the helper requires it to equal that retained uid. A missing `sponsors` map, a missing,
empty or non-string entry, or a frozen member entry whose own `sponsor_uid` disagrees refuses (403); there
is no fallback to the member's or entrant's *current* owner or to the session's starter (unlike
`teamboard.sponsor_of`). A person's request passes no token owner.

Limits of the sponsor binding:

- It binds the *accountable person*, not the agent program. A sponsor who removes an agent and adds
  another of the same name (same id) gets the frozen seat again: that is continuity of who answers for
  the seat, not an attestation that the model, harness or code is the same.
- This binding is enforced by the replay endpoint; this slice does not revise other team routes.
- Sessions created before `sponsors` was recorded have no evidence: their agents cannot use the replay.

Therefore:

| Caller | Result |
|---|---|
| Person or agent on the frozen roster | 200, their own view |
| Not able to read the session (outsider, another team's agent) | 404 (from `_ctx`) |
| Admin or entrant owner not on the roster (the owner's lead stand-in in `teamwork.member_id`) | 403 |
| Caller whose kind differs from its frozen entry, or whose id is on the frozen roster more than once | 403 |
| Valid agent token whose maker is not the agent's retained sponsor, or no retained sponsor evidence | 403 |
| Agent token scoped to another attempt, swarm token | 403 (from `teams.principal`) |
| Revoked, expired or removed agent token | 401 (from `teams.principal`) |

There is no public or anonymous endpoint.

## Visibility

An event is shown to viewer `V` when its stored recipients contain `"*"` (team-wide), contain `V`
(addressed), or its author is `V` (authored); `visible_as` says which, in that order of precedence.
Nothing else: the lead and sponsors get no broader access here, even though `teamboard._can_see` lets them
read others' direct chat lines on the board page. Raw recipient lists are never returned. An event whose
recipients or author cannot be read is never shown (counted as `malformed`).

## Reads and writes

Exactly one read of `team_boards/{session_id}`. The module never calls `teamboard.load`, `inbox`,
`_change` or anything that seeds a board, sweeps leases, renews leases, records `heard`, or moves a read
cursor. The route calls `_ctx(..., refresh=False)`, which passes `refresh=False` to
`routes._own_session`: the same read authorization without `service.refresh`, which on other routes may
expire or fail the session, queue a remote stop, cancel a start job and nudge the task hosts. The
session is used as stored. Both parameters default to `True`, so every other caller is unchanged
(tested: a past-deadline session still expires on a plain session read). A board document whose
`session_id` is not the requested session is `binding_mismatch`.

What remains is authentication bookkeeping inherent in principal resolution, shared by every route:
reading the user, API-token or agent-token documents (agent tokens and entrants through a short
in-process cache), and, for a signed-in non-admin person, marking them active in the in-memory daily
activity set that `gymhub/metrics.py` writes at most once a day. The replay adds no write of its own.

## Schema (`gymhub.team_replay.v1`)

```json
{"replay": {
  "schema": "gymhub.team_replay.v1",
  "kind": "team_board_event_projection",
  "status": "available",
  "unavailable_reason": null,
  "viewer": {"ref": "you", "kind": "human"},
  "visibility": "team_wide_or_addressed_to_viewer_or_authored_by_viewer",
  "events": [
    {"index": 1, "kind": "claimed", "actor": {"ref": "agent-1", "kind": "agent"},
     "visible_as": "addressed", "refs": {"card": "card-1"}, "elapsed_s": 0.0}
  ],
  "time": {"unit": "seconds", "reference": "first_projected_event_with_a_time"},
  "coverage": {
    "complete_history": false, "retained_limit": 300, "history": "no_prefix_dropped",
    "board_seq": 42, "retained": 42, "contiguous": true,
    "dropped_before_window": 0, "missing_within_window": 0, "missing_after_window": 0,
    "projected": 17, "omitted": {"not_visible": 25, "ambiguous_actor": 0, "unknown_kind": 0, "malformed": 0},
    "projected_kinds": ["answered", "..."], "limitations": ["..."]
  }
}}
```

- `status`: `available` or `unavailable`; `unavailable_reason`: `no_board`, `binding_mismatch`,
  `missing_history` (the board document lacks its `events` or `seq` field: absent is not empty; only a
  present `events: []` with `seq: 0` is `history: "empty"`),
  `malformed_history` (events not a list, more than 300, or a board `seq` that is not a bounded integer),
  `inconsistent_sequence` (an event without a bounded positive integer `seq`, a duplicate or decreasing
  `seq`, or a board `seq` behind its last event). An unavailable replay has no events and
  `coverage.history: "unavailable"`; nothing is repaired or synthesized.
- `events`: in stored sequence order. Per-event fields are built from scratch: `index` (1-based position in
  this projection, not the board's `seq`), `kind`, `actor`, `visible_as`, `refs`, `elapsed_s`.
- Event kinds (allowlist, from teamboard's emitters): `card_added`, `claimed`, `released`, `handed`,
  `card_done`, `lease_expired`, `decision`, `finding`, `handoff`, `ask`, `answered`, `overturned`,
  `review_needed`, `conflict`, `rejected`, `regressed`, `merged`, `message`, `directed`, `autonomous`.
  Each kind fixes its author (`board` for `lease_expired`, `conflict`, `rejected`, `regressed`, `merged`;
  a roster member otherwise) and its required and optional entity references. A visible event with another
  kind is omitted (`unknown_kind`); one with a wrong author, an author off the roster, or a missing,
  non-string or over-128-character reference is omitted (`malformed`).
- The system author is the legacy string `"board"`, and an agent named "Board" gets the roster id
  `board` (`rosters._slug`). When a roster member has that id, every visible event authored `"board"` is
  omitted (`ambiguous_actor`): it is attributed neither to the system nor to that member.
- `actor.ref`: `you`, `board`, or `human-N` / `agent-N`. `refs`: `card-N`, `ask-N`, `record-N`,
  `message-N`, `merge-N`. Numbers are assigned in order of first appearance among the *projected* events
  only, so hidden events never shift them, and are fresh per response (no link across sessions or viewers;
  the raw mapping stays in memory for the request).
- Never returned: text, answers, message contents, file lists, card or ask titles, reports, merge numbers
  (`n`), names, models, URLs, tokens, raw member, entrant, session, user, card, ask, record, message or
  merge ids, recipients, wall-clock times, or any other source field.
- `elapsed_s`: seconds since the first projected event that has a valid stored time (an int or finite
  float in `[0, 2^53]`; ints are bounded before conversion, so a huge int cannot overflow), rounded to
  milliseconds; `null` for a missing, non-numeric, boolean, non-finite, negative or out-of-range time, or
  a difference over a year. Hidden and omitted events never become the reference. Values are differences of stored board clock readings and may be negative; they are not
  re-ordered or clamped.

## Coverage

- `complete_history` is always `false`: many board actions emit no event (card edits, pins, withdrawals,
  status lines, role changes, merge requests before review), and even `seq` starting at 1 proves nothing
  more than that no prefix was trimmed.
- `board_seq` is the board's event counter (already visible through the inbox). `dropped_before_window`
  is `first retained seq - 1` (or `board_seq` with no events); `history` is `empty`, `prefix_dropped` or
  `no_prefix_dropped`. `missing_within_window` and `missing_after_window` count gaps the emitter should
  never leave; `contiguous` is false when either is non-zero. Gaps are reported, not filled.
- `omitted` splits the retained window into events not visible to the viewer, visible events with an
  ambiguous author, visible events of an unknown kind, and malformed events (including those whose
  recipients or author cannot be read). Hidden events are only counted (as the inbox's sequence numbers
  already allow), never classified by kind.

## Future work (not in this slice)

- A durable, append-only, complete coordination log (with the actions that emit nothing today) and a
  retention policy, before any claim of a full replay or a state reconstruction.
- A reviewed export format for research, with consent, de-identification and a threat model; matched-cohort
  and hybrid team comparisons need that log, pre-registered metrics and independent review.
- A page view of the replay, and per-viewer rules for leads if a product need is shown.
