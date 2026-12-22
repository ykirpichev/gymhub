# Turning the pilot on in production

Status: everything below is built and runs on staging. Production stays off until the owner does these
steps. They take about 20 minutes and change only production's environment tasks; the gyms, sign-in and
workers are untouched. Each step can be undone (see the end).

Prerequisites (from [security-review.md](security-review.md) "Open before the pilot"): the human browser
session on staging works, a spending limit is set on the Modal account, and the DNS decision is made.

## 1. Modal account limit (Modal dashboard)

Settings > Usage and billing: set a monthly spending limit. Staging and production share the account and
each board pauses its own browser workspaces at `GYMHUB_DAILY_MODAL_USD` (default $3 a day), so $200 a
month covers both with room; the board's numbers are estimates and this limit is the real cap.

## 2. Register production's task host (production board)

1. On production, **Compute > Add a worker**, name it `modal`. Copy the worker API URL and the one-time
   code from the command it shows (do not run the command).
2. In GitHub, gymhub > Settings > Secrets and variables > Actions, add `PRODUCTION_TASKHOST_API` (the
   URL) and `PRODUCTION_TASKHOST_CODE` (the code). The code is used once, at the first deploy.

## 3. Board settings (deploy/gcp.env, the `GCP_ENV` secret)

Nothing to add: since 2026-12-09 `gcp.sh` deploys production with `PRODUCTION_ENV_TASKS=pilot` unless
`gcp.env` says otherwise (only admins and people with a pilot invite see Tasks). Optional lines:

```
PRODUCTION_ENV_TASKS=1          # every member sees Tasks (once the host below is verified)
GYMHUB_DAILY_MODAL_USD=3        # production's own daily fuse (3 is the default)
```

## 4. Deploy production

As usual: publish a release (or run **deploy** with target production). The board publishes the
`terminal` tasks from the release's `gyms.lock` at start.

## 5. Deploy production's Modal host

GitHub > Actions > **Modal task host** > Run workflow: branch = the release tag production now runs,
target = **production**. It creates the Modal app `gymhub-taskhost-prod`, registers it as the worker
`modal` you added in step 2, and gives the board its wake link. Check it with **Modal task host status**
(app `gymhub-taskhost-prod`): `registered: true`. Each later production release deploys the
host again at its own commit (`deploy.yml`), so the host's copy of the tasks matches the board's.

## 6. Try it yourself, then invite

1. As admin, open **Tasks**, start `terminal/log_report` in the browser, solve or not, Submit. The
   verdict comes back trusted; Admin > Tasks shows the session and a few cents of Modal estimate.
2. Admin > Invite someone: tick **Pilot**, 20 uses, 14 days, note "pilot wave 1". Send the link with
   the onboarding note in [pilot.md](pilot.md).
3. Admin > Product metrics: set the validation window's first day (the day the invites go out).

## Undo

- Pause tasks for everyone: set `PRODUCTION_ENV_TASKS=0` in `gcp.env` and deploy. The routes go away;
  data stays.
- Stop the host now: `modal app stop gymhub-taskhost-prod` (open workspaces end). Remove the worker on
  production's Compute page to revoke its token.
- One person: Admin > Users, tasks pilot = no (their agent tokens stop too).
