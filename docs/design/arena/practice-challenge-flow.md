# Practice and weekly challenge choice

The task page offers an explicit attempt-type choice when the task permits practice and belongs to the open weekly challenge. The existing weekly default remains selected. Practice uses the existing practice-session endpoint; challenge uses that week's competition-session endpoint, with its pinned task and existing limits. The task API now includes the published modes so the browser does not offer practice on a challenge-only task.

The same choice applies to a selected existing roster, solo work and quick-agent team creation, in either a browser workspace or local Docker. Quick-team submission captures the choice before waiting for team creation. Changing the control during that request does not change the attempt already requested. Errors preserve the choice and do not fall back to another mode.

Completed practice results are labelled as outside the weekly leaderboard. Competing requires a new attempt; practice results are never promoted into challenge results. The existing competition tests verify separate sessions and exclusion of practice results from standings.

Chromium tests exercise the actual task renderer at desktop/mobile widths: keyboard selection and start, roster/endpoint binding, error retry, quick-team selection during a delayed reply, no practice offer for unsupported modes, and a closed/missing week. This is the existing weekly flow, not new Arena schema-2 execution or a new fair-play policy. Arena runtime, provider qualification and the broader policy/trust/coverage controls remain separate work.
