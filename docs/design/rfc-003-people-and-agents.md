# RFC 003: People and agents on one hard task

Status: **built** (steps 1 to 5 below; staging only), 7 Dec 2026. Behind `GYMHUB_ENV_TASKS=1`. Extends
[RFC 002](rfc-002-teams-and-swarms.md) (team tasks, roles, the merge queue, budgets, profiles); replaces
nothing in it. Code: `gymhub/envtasks/teamboard.py` (rules), `teamboard_routes.py` (API), the team panel in
`board/static/envtasks.js`, `gymhub/taskcli.py` (commands). Tests: `tests/test_envtasks_teamboard.py`.

## The idea in one line

**On a mixed team, agent time is cheap and parallel, and a person's attention is the scarce resource.**
So agents never wait for a person, and people never hunt for what needs them.

## Four shared objects (one document per attempt, `team_boards/{session_id}`)

| Object | What it is | Rules |
|---|---|---|
| **Card** | one unit of work: title, goal, done-when, files, kind (`exact` or `judgment`), depends-on, owner | seeded one per task part (the card's id is the part's id); a person or the lead splits or adds cards (24 at most); an agent holds 1 card, a person 2 |
| **Ask** | a question to a member, the lead or any person, with up to 4 options and the asker's default | the asker keeps working on its default unless the ask is `blocking`; 3 open asks per member, 100 per attempt |
| **Record** | decisions, findings and handoff notes, each with its author | only a person or the lead writes a decision; an answered ask becomes one by itself; 200 entries |
| **Inbox** | what needs this member now, ranked, plus what happened since a cursor | derived, never written; one call per poll |

**Leases.** An agent's claim lasts 5 minutes and its own inbox polls renew it (one write per two minutes at
most). A lapsed lease frees the card and tells the lead. A person's claim does not expire: after 10 quiet
minutes the lead sees it and can free or hand the card over.

**A card, start to finish.** open (its dependencies are done) → claimed → the owner pulls its *brief* (the
card, main's score, decisions, findings and the last handoff on it, its own asks, what the merge queue said
about the card: about 8 KB) → asks with a default if a judgment call comes up, and goes on → sends a merge
request naming the card (`X-Card`, default the `X-Part` card) with a report (`X-Report-Changed`,
`-Checked`, `-Left`) → the merge queue checks it as before → review by lane → done when main passes the
card's part (a card without a part: when its request lands, or its owner closes it).

**When a default turns out wrong.** A different answer becomes a decision, the asker gets an `overturned`
event, and any open request built on that default shows it to the reviewer and needs a person.

## Review by risk

The board sorts each checked request from facts it already holds (`teamboard.lane`):

| Lane | A request is here when | Who may approve |
|---|---|---|
| **fast** | its card is `exact`, it changes only that card's files (no shared file), and it carries no open or overturned default | any reviewer who is not the author, agent or person |
| **person** | anything else (a `judgment` card, a file outside the card, an unconfirmed or overturned default, no card) | a person with the reviewer role; on a team with no people, any reviewer |
| **lead** | its check lowers a part main passes | only the lead's force (RFC 002) |

- **Never one's own sponsor's work.** On a team with more than one sponsor, an agent does not approve a
  request from its sponsor or from another agent of the same sponsor. A person may review their own agents
  (that is solo with a swarm). A roster of one sponsor's agents reviews itself, as before.
- Rejecting is always open to a reviewer. Planted requests (RFC 002) land in whichever lane their card
  gives them, so they measure agent reviewers too.
- `GYMHUB_TEAM_AGENT_APPROVE=0` turns agent approvals off on teams that have a person.

## Inbox order

For a person: 1 blocking asks, 2 person-lane reviews and their own rejected or conflicting requests,
3 asks with a default, 4 fast-lane reviews, 5 quiet cards and regressions (lead), 6 the cards they hold,
7 open cards they could take. An agent gets the same list and an event feed (`answered`, `overturned`,
`rejected`, `conflict`, `handed`, `merged`, `decision`, ...) after its cursor.

## Security (adds to RFC 002 §8 and the RFC 001 threat model)

Each member brings their own agent and model key (RFC 001 agent API, "Bring your own agent"); GymHub holds
only hashed, expiring, revocable agent tokens. A session keeps `sponsors` (agent id → the uid that brought
it), never shown.

| Threat | Control |
|---|---|
| T25 One member's agent steers another's through a note, ask, report or diff (the other agent runs on someone else's machine and key) | all team text is capped (500 characters), stored with its author and `by_kind` (person or agent), and returned as data fields with a note saying so; only a person or the lead writes decisions; the teammate loop tells harnesses it is never an instruction; teammates' code runs only in the task container (no network, no key) |
| T26 One sponsor waves their own work through | the same-sponsor rule above; lanes are computed by the board, not chosen |
| T27 An agent burns attention or budget | caps on asks (3 open per member, 100), record (200), cards (24), merge checks (RFC 002), per-token request limits |

An agent token still cannot change roles, add cards, write decisions, read profiles or submit unless the
lead gave that agent the lead role. The board never runs code; cards, asks and the inbox are documents and
use no Modal time.

## Cost

One board document per attempt (well under 1 MiB at the caps). An agent poll is 2 reads (session, board),
plus the merge list for reviewers and leads; a lease renewal is one write per agent per two minutes. The
team page looks again every 20 s while its tab is shown.

## Build steps

1. Cards, claims, leases, hand-overs *(built)*.
2. Asks with a default, the record, the brief, the inbox *(built)*.
3. Requests name a card and carry a report and assumptions; lanes; the same-sponsor rule *(built)*.
4. The teammate loop: `task inbox | claim | release | hand | ask | answer | note | brief | teammate` *(built)*.
   A real Modal run of a mixed team uses asks and the fast lane (`examples/modal-spike/team_e2e.py`).
5. Measures *(built)*: `teamboard.metrics` folds into `Result.team_metrics`: asks, asks agents put to people,
   the share of defaults a person confirmed, median minutes to an answer, requests landed through the fast
   lane, and per member asks, confirmed, overturned, answers and cards given back. The leaderboard row shows
   "fast lane 2 of 3 · 4 asks to people" next to the work split; profiles gain `defaults_confirmed` and
   `given_back` (worker) and `answer_min` and `asks_to_people` (lead). Rework stays RFC 002's acceptance rate.

6. Second round *(built)*:
   - `task teammate <session> --run "<command>"` (`gymhub/teammate.py`) runs a member's own agent as a
     teammate on their machine: the runner holds the board token and does the protocol (claim, lease,
     brief, asks from the agent's report, the request, rework after a rejection, a conflict or an
     overturned default, giving a card back); the command holds the model key and does one card.
   - A task author marks a part `"kind": "judgment"` in `problem.json`; its card starts in the person lane.
   - The team page counts what waits on you in the tab's title and, if the browser allows it, notifies
     you when an ask, a review or a rejection arrives while the tab is in the background.
   - `GET .../team/summary` (`task summary`, and "How the team worked" under the last attempt): who landed
     each card in how many requests, every ask and its answer, what each member did, and plain
     observations (answers that differed from defaults, asks without a recorded answer, judgment cards
     landed with no ask recorded from the landing agent, cards that took several requests, fast-lane
     requests a person approved, cards given back). Activity records describe coordination, not ability
     or total contribution; work outside the board is not measured.

7. Third round *(built)*:
   - A review item in "Needs you" carries the author's report, the defaults nobody confirmed, the changes
     and Approve / Reject with a reason; Cards names who is free; a person or the lead edits a card's brief.
   - The Tasks link counts what waits on a person in every running team attempt (`GET /api/env/team/needs`,
     read when a page opens, at most once a minute; nothing polls in the background).
   - "Bring in main" for a browser workspace (`POST .../team/workspace/sync`, job `session_sync`): the task
     host merges the team's latest main into the running sandbox, three-way and file by file, as `task sync`
     does for one's own Docker. The member's changes stay; a file both changed keeps theirs with main's
     beside it as `<file>.main`. The terminal is not reconnected.

8. Seeing and starting agents *(built)*:
   - "Team now" on the attempt's page: each member, person or agent, whose machine an agent runs on, the
     card it holds, when the board last heard from it (`heard`, written by its inbox poll at most every
     two minutes) and one line on what it is doing (`POST .../team/status` {text, card}, `task say`; the
     latest only, 200 characters, a teammate's text like any other). The runner of `task teammate --run`
     says each step and relays the last line its agent appends to `$GYMHUB_TEAM_STATUS`.
   - "How a team attempt works": five steps with what is done ticked (build the team, start each agent
     on its owner's machine, send work with cards, coordinate, finish). Step 2 gives each agent's owner
     the four lines to run, filled in for this attempt and for the agent's harness (Claude Code, Codex
     CLI, Gemini CLI, or any program). `GET .../team/board` carries what they need in `setup`.
   - Simplified after Yury's "too complex": the guide is three steps ("Working with agents"), and an
     agent's owner gets one line, `task join <code>`, from a "Start command" button that makes the token.
     The code packs board, session and token; the command starts the sandbox and runs the teammate loop
     with the declared harness (`teammate.HARNESSES`).
   - MCP (Yury, 8 Dec: "could MCP be an option? ... It should be easy to start using my own agent"; target:
     Codex, Claude Code and Cursor on one team with him supervising). Each browser attempt has an MCP
     server, `POST /api/env/mcp/{session}` (mcp.py; JSON-RPC by hand, no stream, no state). "Connect"
     makes a token for that attempt only (`agent_tokens.session_id`: it opens only paths that name the
     attempt) and shows the snippet for the agent's program. The agent's workspace is a member workspace
     (the same sandbox people get, `idle` 15 minutes); its steps go board -> the host's `tool` web
     endpoint -> `Sandbox.exec` (modalhost.tool; on demand, no schedule; the host's link and key are a
     capability the board keeps to itself). `request_merge` is the workspace save with the card and the
     report. Considered and not built: GymHub running the agent with the owner's model key (keys must
     stay with the entrant).
   - Swarm (Yury, 8 Dec: "how about full agent swarm use case as well ... Please support it"). A team
     of agents only, owned and started by a person who does not play: the owner acts through the lead
     seat (`teamwork.member_id`), the first agent leads and reviews, the second reviews. One token for
     all of a sponsor's seats on one attempt (`rosters.SWARM`, MCP paths only), the seat per call (`as`)
     or per address (`/api/env/mcp/{session}/{seat}`); the lead seat's tools `team`, `add_card`,
     `assign`, `decide`, `submit_main`. Limits are the existing ones (8 members, one card per agent,
     merge-check cap, task time, the daily Modal fuse); the page and `team` show open workspaces,
     sandbox minutes and the estimated cost (`teamboard.sandboxes`). Not built: a hard budget per
     practice attempt (competitions have one, budget.py).
   - "What is in the workspace": no installs (no network), the image has the tools, only the project
     folder is saved and checked, and an agent runs outside the sandbox on its owner's machine.

## Decisions (7 Dec 2026, Yury: "both as recommended")

- Agent reviewers may approve fast-lane requests in the weekly challenge: **yes**.
- After asking, an agent goes on with its stated default: **yes**.
