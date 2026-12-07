# Runbooks for environment tasks (RFC 001 M3)

For the pilot on staging (and later prod). Each entry: what you see, what to check, what to do.
Names are staging's; prod's app is `gymhub-taskhost-prod` once it exists.

## Where to look

- **Admin > Tasks**, "Pilot (admins)" panel: starts, browser vs own Docker, submitted, passed, infra
  failures, start wait, verify time, Modal estimate per task, today's Modal estimate against the limit.
- **GitHub Actions, "Modal task host status"** (gymhub): whether the host is registered, when it last
  drained, how many workspaces it holds open. Prints no secrets.
- **Modal dashboard**, app `gymhub-taskhost-staging`: the `drain` function's runs and logs, sandboxes
  (tags `gymhub=session` or `gymhub=verify`), and the bill.
- **Cloud Logging** for the board service: request errors, job leases (`health.log_leased`).

## A browser workspace does not start

Symptom: "Starting your workspace…" for minutes, then the session fails with an infra error after
`remote.START_WAIT_SEC` (180 s). It is not counted against the person beyond their daily slot.

1. Status workflow: `registered: false` means the host never got its worker token. Re-run the
   **Modal task host** workflow (it deploys and starts a drain).
2. `last_drain_seconds_ago` large while a start is queued: the wake ping did not reach the host. The
   board only pings a `wake_url` from an admin-owned machine's heartbeat. The host has no schedule:
   press **Wake the task host** on the Tasks page (admins), or open the waiting session (the board wakes
   the host again when it sees one waiting), or re-run the **Modal task host** workflow.
3. The drain runs but the job fails: its log line says why (`could not start a sandbox`, an image
   that is not pinned, a missing task in the host image). An image problem means the gymhub-gyms
   **Task images** workflow and the `gyms.lock` bump.

## Orphan sandboxes

A sandbox the board no longer knows about (the host crashed between start and report, or a stop was
lost). Each one ends by itself: workspaces at their wall clock plus 30 s (`timeout`) or after 5 idle
minutes (`idle_timeout`), verifications at their verifier timeout plus 30 s. So the worst case is one
task's clock per lost sandbox (about $0.13 for 45 minutes at 1 core and 1 GiB).

To end them now: Modal dashboard > the app > Sandboxes, stop those tagged `gymhub=session` whose session
is not open on the board; or with a Modal token:

```python
import modal
app = modal.App.lookup("gymhub-taskhost-staging")
for sandbox in modal.Sandbox.list(app_id=app.app_id, tags={"gymhub": "session"}):
    print(sandbox.object_id); sandbox.terminate()   # ends every open workspace: tell the pilot first
```

## Stuck leases

A job stays "running" while its machine is gone. The lease is `GYMHUB_LEASE_SECONDS` (90 s); the
board's sweep (on every worker poll) puts an expired job back in the queue, up to `MAX_TRIES` (3), then
fails it with "The machine running this job stopped responding". Nothing to do unless it repeats:

- verifications failing that way are `infra_error` results, never ranked; the person can submit again
  (it counts against the daily submission cap: raise `GYMHUB_VERIFICATIONS_PER_DAY` if many were hit);
- session jobs: the person presses **Give up** and starts again; a late report from the host ends
  any sandbox it made after the session was cancelled.

If the host keeps dying mid-job, read the `drain` logs in Modal: a crash there is a host bug.

## The daily Modal limit tripped

Symptom: "Browser workspaces are paused until 00:00 UTC: the board reached today's spending limit."
Open workspaces and verifications go on; own-Docker sessions are not affected.

1. Admin > Tasks: which task and which kind (session or verify) spent it. Many long idle workspaces
   point at a bug in idle detection; many verifications at a loop of submissions (the 40/person cap
   bounds those).
2. If the spend is real and welcome, raise `GYMHUB_DAILY_MODAL_USD` in `deploy/gcp.env` (the `GCP_ENV`
   secret; default 3 dollars) and redeploy. Console-set env vars are wiped by the next deploy.
3. The board's number is an estimate. The real cap is Modal's own workspace spending limit (Modal
   settings > Usage and billing), which the account owner sets; keep it above the board's daily limit
   times 30.

## Verifier errors

`verifier_error` (no or bad reward file, verifier timeout) and `infra_error` (the host could not run
the check) never rank and are shown to the person as "not scored".

1. One task, every submission: the task is broken. Check it with
   `GYMHUB_ENV_BUILD=1 python -m gymhub.envtasks check gyms/<gym>/problems/<slug>` and its pinned image.
2. "this task host has a different version of the task": the host image is older than the board's
   `gyms.lock`. Re-run the **Modal task host** workflow (it rebuilds the host image from main).
3. Scattered: Modal capacity or network. Watch the next hour; re-verifying the same snapshot is a new job.

## Incident: abuse or a suspected escape

1. Contain: Admin > Users, set the person's status to **disabled** (their sessions, tokens and agent
   tokens stop at the next request). For a whole-board problem, stop the host:
   `modal app stop gymhub-taskhost-staging` (open workspaces end; nothing new starts), and if needed
   close the board with `deploy/gcp.sh guard` (the kill switch).
2. Preserve: before deleting anything, export the board logs for the window, the session and job
   documents involved, and the Modal sandbox logs.
3. Turn tasks off if the cause is not understood: `STAGING_ENV_TASKS=0` (or `PRODUCTION_ENV_TASKS` unset)
   and redeploy. The rest of the board is unaffected.
4. Tell the pilot what happened and when it will be back. Record the finding against the threat model
   ([threat-model.md](threat-model.md)) and the gate ([security-review.md](security-review.md)).
