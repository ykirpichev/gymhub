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
