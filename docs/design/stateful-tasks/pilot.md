# The environment-task pilot (RFC 001 M3)

Status: built 7 Dec 2026. Code: `gymhub/envtasks/__init__.py` (`mode`, `allowed`), `teams.principal`,
`gymhub/board/auth.py` (`redeem_pilot_invite`); tests `tests/test_envtasks_pilot.py`.

M3 invites 10 to 20 engineers before anything is public. The board stays as it is for everyone else:
only the people in the pilot see **Tasks** and the weekly challenge.

## Turning it on

| `GYMHUB_ENV_TASKS` | Who sees environment tasks |
|---|---|
| unset | nobody (the routes are not mounted) |
| `pilot` | admins, and members marked `pilot: true` |
| `1` | every member |

`deploy/gcp.sh` sets it from `STAGING_ENV_TASKS` (default `1`) and `PRODUCTION_ENV_TASKS` (default
`pilot`, since the owner turned tasks on for production on 2026-12-09), each `1`, `pilot` or `0` (off),
set in `deploy/gcp.env` (the `GCP_ENV` secret). Changing production's value needs the owner's OK like any
prod change.

Off for everyone else means a 403 "Environment tasks are in a closed pilot" on every `/api/env/*` route
and no **Tasks** link (`/api/me` `env_tasks` is false). Agent tokens work only while their team's owner
is in the pilot; taking someone out stops their tokens at the next request (user cache, up to a minute).

## Letting someone in

- **New or existing account: a pilot invite.** Admin > Invite someone, tick **Pilot**, optionally the
  person's email (then only that Google account can use it), uses and days. Send the link. A new
  account joins as a member in the pilot. An existing account joins the pilot when it opens the link
  while signed in (the page posts it to `/api/me/invite`) or signs in with it. Someone on the waitlist
  is let in at the same time. A person already in the pilot doesn't spend a use.
- **Existing account: the Users table.** Admin > Users, column **tasks pilot**, set to yes or no.

One multi-use link (say 20 uses, 14 days, note "pilot wave 1") is the simplest for a first wave; a
link per person (email set, 1 use) tells you who joined from which channel.

## What a pilot engineer does

Send this with the invite link (edit the dates):

> Thanks for trying the GymHub task pilot. Each task is a small, broken or unfinished system in a real
> Linux workspace: a repo, a service, logs. You fix it, press Submit, and a verifier scores it from
> 0 to 1 with fresh tests you can't see.
>
> 1. Open the invite link and sign in with Google. You'll see **Tasks** in the menu.
> 2. Pick a task and press **Start in the browser**. A terminal opens in about five seconds. It has no
>    internet access, by design. If you prefer your own machine, **Use my own Docker instead** shows
>    the command.
> 3. Work as you would at your job: read, run the tests, edit with vim or nano. The clock is on the page.
>    A workspace idle for 5 minutes ends; Submit saves your work first.
> 4. Press **Submit**. The verdict comes back in about ten seconds. You can submit up to 40 times a day.
> 5. **Challenge** has this week's tasks and the standings (Monday to Monday, UTC). Practice attempts
>    don't count there.
> 6. After each task, tell us in two minutes what you thought (questions below). That's what the pilot
>    is for.
>
> You may use AI assistants when practicing. In the weekly challenge, say so: humans, agents and
> human+agent teams are ranked in separate views. We never train models on your work.

### Feedback after each task

Ask these (a form, a reply to the invite email, or a call for the first five people):

1. Was the task realistic? (1 to 5) What felt fake?
2. Was it the right size for the clock? (too short / right / too long)
3. Did the verdict match what you thought you had done? If not, what did it miss?
4. Did anything break (terminal, saving, submit, verdict)? When, roughly?
5. Would you do another one next week? Would you pay for a new set every month?

The task page asks these itself after each scored attempt (once per session, `gymhub/envtasks/feedback.py`)
and offers a 20-minute call; answers and the call list are on Admin > Tasks. Answers to 3 and 4 go
straight into fixes; RFC 001's M4 go/no-go reads 1, 2 and 5. The call script is [interviews.md](interviews.md).

## Go / no-go (M4)

Admin > Product metrics shows each RFC target (100 sign-ups, 30 active in 30 days, 15 weekly returners,
5 paying) against the validation window: met, on track (at or above the share of the target that the
share of the window gone by asks for), or behind, and the verdict (go when all are met, no-go when the
window ends without that). Set the window's first day and length (default 6 weeks) there; there is no
payment system, so enter the number of paying people by hand. "Copy as Markdown" gives the table for an
update. The pilot's feedback (would do another, would pay) sits next to it.

## Spending

The Modal host reports how long each sandbox ran; the board prices that at Modal's sandbox rates
(`gymhub/envtasks/spend.py`: $0.00003942 per core second, $0.00000667 per GiB second, 7 Dec 2026) into
`modal_spend/{day}`. A 45-minute workspace at 1 core and 1 GiB is about $0.12; a verification about
$0.0002. At `GYMHUB_DAILY_MODAL_USD` (default $3, so at most about $90 a month) new browser workspaces
pause until 00:00 UTC; open ones and verifications go on. Admin > Tasks shows today's estimate, the last
7 days and the estimate per task, next to starts, completions, infra failures and start waits. It is an
estimate: Modal's own account spending limit is the real cap.

## Before announcing a week's standings

On the week's challenge page, an admin presses **Check the top 10 again**: the hidden tests run again on
the top entrants' best attempts, with fresh random cases (threat T3). A result that scores lower keeps the
lower reward and shows ↓ on the leaderboard; one that holds shows ✓. Do it after the week closes and
before you share the standings.

## Before inviting anyone

The M3 gate is in [security-review.md](security-review.md). Still open as of 7 Dec 2026: one human
browser session on staging, an independent reviewer, a Modal spending limit, and the DNS decision.
