# Team replay view

The existing completed-team summary offers an on-demand **Coordination replay** disclosure. Open it and
activate **Load replay** to request the member's projection from `GET /api/env/sessions/{id}/team/replay`.
It makes no replay request until the button is activated. Reloading requests a new projection; no replay
is cached or shared across attempts. This view depends on the reviewed C3 replay endpoint.

The view shows recorded event kinds, local actor and entity labels, and elapsed times. It explains that
the retained history is partial, contains at most 300 events, omits many actions, and does not measure
ability or total contribution. Names and message text are absent; labels do not establish anonymity.
Missing history, an empty visible projection, omitted records and failed requests have distinct states.
An unavailable projection is never presented as a successful empty attempt.

Native disclosure and button controls work with the keyboard. A status region announces loading,
success or failure; the button remains focusable during loading and available for retry after transient
errors. A permission denial instead explains the restriction and removes the retry control. Event data is escaped before rendering.
A late reply is ignored if its view was detached or switched to another attempt. No provider, workspace
or execution operation is invoked by the replay control. Existing summary-loading behavior is unchanged.

`tests/test_team_replay_ui.py` runs `tests/ui/check_team_replay.cjs` with the real `envtasks.js` in Chromium
at desktop and phone widths. Synthetic API replies exercise keyboard operation, explicit loading,
missing/empty/partial states, escaped hostile text, retries, permission denial, duplicate clicks and stale responses. The shared API helper retains the HTTP
status on errors so the view can distinguish denied access from a temporary failure. These
are browser component tests; endpoint authorization and redaction are tested by the C3 backend suite.
CI requires the repository's pinned Playwright/Chromium setup. No live participant data or provider is used.

This is only the result/replay portion of C4 (#133). The practice-to-challenge flow, roster/policy picker
and broader trust/coverage/cost experience remain separate work.

## Player (#291)

Once loaded, the replay opens in a player (`gymhub/board/static/replay-player.js`). Play and Pause step
through the events. A slider seeks with the keyboard (Home, End, arrows) or by touch. Previous and next
buttons jump between instructions and questions, change requests, review decisions, and problems
(conflicts, regressions, expired leases). The state panel is rebuilt only from the events up to the
cursor: which cards exist and who holds them, which changes wait for review, how many questions are
open, and each card's review history (for example `merge-1 sent back → merge-2 merged`). Seeking to the
same event always gives the same state, and nothing that happened later is shown. Partial, unordered
or unknown records degrade to "Other recorded event" without breaking the player. The full event list
stays one click away.

The player makes no request. It never starts a worker, calls a model, edits code or changes a score.
Access is the replay endpoint's: roster members, each seeing only their own view.
`tests/test_replay_player_ui.py` (`tests/ui/check_replay_player.cjs`) checks the pure state function
and the keyboard and phone flows.

Not in this slice: code diffs per revision (the replay has no raw merge ids by design) and spending
updates (they are not board events; see the outcome panel, #290).

## Sharing a sanitized copy (#291)

A replay starts private. Under the loaded replay, a person on the roster can open "Share a sanitized
copy" once the attempt has ended (`gymhub/envtasks/replay_share.py`):

1. Preview. `GET .../team/replay/share` builds the exact copy others would see from the projection
   alone: event kinds, pseudonymous labels ("you" becomes "sharer"), elapsed seconds, coverage counts and
   the task's public name. No session, team or member ids, names, text, code, tests, scores, spending or
   wall-clock times. The preview plays in its own player, and comes with a digest of its bytes.
2. Consent. "Make a link" stays disabled until the person ticks consent. `POST` must carry
   `consent: true` and the previewed digest; the board rebuilds the copy and refuses (409) if anything
   changed, so consent never covers more than was shown. One link per person and attempt.
3. Access. `#/replay/<id>` (`GET /api/env/replay-shares/{id}`) is read by signed-in people who may open
   environment tasks on this board (the pilot gate applies). Agent tokens and anonymous visitors are
   refused. Ids are unguessable.
4. Revoke. "Stop sharing" (`DELETE`) erases the stored copy, not just a flag; the link then answers 410.
   Account deletion removes a person's links, and deleting an attempt removes every link to it.

Agents cannot share: consent is a person's. Nothing here starts a worker, calls a model, edits code or
changes a score. `tests/test_envtasks_replay_share.py` covers the server rules and
`tests/test_replay_share_ui.py` (`tests/ui/check_replay_share.cjs`) the preview, consent, link, shared
page and revoke flows at desktop and phone widths.
