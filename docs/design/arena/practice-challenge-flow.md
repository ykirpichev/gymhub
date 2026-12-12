# Practice and weekly challenge choice

The task page offers an explicit attempt-type choice when the task permits practice and belongs to the open weekly challenge. The existing weekly default remains selected. Practice uses the existing practice-session endpoint; challenge uses that week's competition-session endpoint, with its pinned task and existing limits. The task API now includes the published modes so the browser does not offer practice on a challenge-only task.

The same choice applies to a selected existing roster, solo work and quick-agent team creation, in either a browser workspace or local Docker. Quick-team submission captures the choice before waiting for team creation. Changing the control during that request does not change the attempt already requested. Errors preserve the choice and do not fall back to another mode.

Completed practice results are labelled as outside the weekly leaderboard. Competing requires a new attempt; practice results are never promoted into challenge results. The existing competition tests verify separate sessions and exclusion of practice results from standings.

The status region updates as the participant changes attempt type or roster. It shows the effective submission limit, task budget, the role of declared model spend and how the workspace was observed. Weekly team tasks require at least two members. A challenge-only task with no open week keeps earlier outcomes visible and offers no new start. If Markdown or its sanitizer fails to load, task text appears as escaped plain text.

The weekly page and task page share a digest of the week, time window, ranking rule, submission limits, normalized budget and pinned task versions. The web client includes this digest on a weekly start and the current task version on a practice start. A mismatch returns HTTP 409 before session creation. Older clients can omit these fields. The digest detects stale selections at request time. It provides neither authorization nor a price guarantee.

Chromium tests cover keyboard selection and start, roster changes, retry, mobile layout and delayed quick-team creation. The controls apply to existing practice and weekly sessions. Provider qualification, physical cost enforcement and schema-2 execution have separate acceptance checks.
