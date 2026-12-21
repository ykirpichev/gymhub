# Hosted OpenCode pilot: deployment and recovery

The staging pilot uses paid Modal Model APIs for one allowlisted operator.
[RFC 004](rfc-004-agent-connections-and-hosting.md) defines the product and the
[delivery plan](agent-hosting-plan.md) tracks browser and OAuth work.

## Staging results on 11 Dec 2026

Use regular staging with the allowlisted Google account. The first browser checks used temporary tagged revisions.
The integrated pilot uses the default staging frontend and worker URLs.

The Modal controller must use the same untagged worker origin as the board. After changing
the controller secret, recreate the deployment and verify polling reaches that revision.
An earlier controller kept the previous origin and the first DeepSeek launch lost its
lease after 26 seconds with zero provider calls. The controller now checks the claim
origin before starting a sandbox. Restarting through the browser kept the attempt's
original deadline and inference cap.

### Using the pilot

1. On a team task with browser workspaces, choose **Set up hosted agent** for one worker.
   On builds with [Team lead](../agents.md#lead-two-hosted-agents-in-practice), choose
   **Set up two agents** for directed practice. Both options open a timed workspace.
   An existing remote team can also use a sponsored agent seat.
2. Select **Require my review** to inspect changes before they merge. Team lead requires
   this setting. Select each seat and model. The initial limits are $5 for inference
   and 30 minutes, shortened by the task deadline. Compute is separate. For multiple
   seats, choose the parallel limit before the first launch.
3. Choose **Review launch** and check the shared limits. Confirm **Start agent** for a
   single worker or **Start both agents** for Team lead. Send shared questions in team
   chat and use a direct message for one worker. The human lead submits.
   A hosted worker can finish answering and wait for the next message in the same
   session. The sandbox checks for new messages and review events about every five
   seconds while idle. Waiting uses compute time and makes no model requests.
   Use **Stop** when you are done. Runs already launched keep their original image.
   Each run finishes when its first change lands on main. Rejected changes and requests
   awaiting review do not end the run. Start a new run to work on another card.
4. While a run is active, the panel normally refreshes every four seconds. It shows spending,
   reservations, remaining funds, settled calls and tokens, and the latest activity or card.
   **Stop** revokes one run. The shared budget, parallel limit and deadline persist across
   restarts. Closing the tab leaves the worker running.

### Signed-in browser checks

On 11 Dec 2026 Pacific time, the pilot account used **Set up hosted agent** twice on
Checkout Ledger in practice mode. Each attempt had a $3 inference cap and a ten-minute
limit. DeepSeek was preselected. Selecting Kimi with $1 disabled launch and showed its
$2.18 minimum. The browser showed settled spend, reservations, card progress and pending
review. Reloading during the run restored the live panel.

Both workers were asked to fix only the money card. Each proposed a single change to
`shop/money.py` and reported focused tests. The lead inspected the diff in **Changes**,
approved merge #1, left the bot's pricing proposal unapproved and submitted revision 1.
Both final graders marked the money card fixed (`part_money=1`). Each whole attempt
was marked `failed` with 0.2 reward because four of five checks were out of scope.
Neither attempt entered the weekly leaderboard.

| Model | Calls | Input (cached subset) | Output | Inference |
|---|---:|---:|---:|---:|
| DeepSeek V4.1 Flash 1017 | 32 | 383,854 (363,264) | 9,878 | $0.01684182 |
| Kimi K3.1 Pro | 20 | 144,490 (130,944) | 6,309 | $0.11637080 |

In the initial checks the agents stayed active after merge. **Stop** ended DeepSeek before submission.
**Submit main** closed Kimi's attempt and revoked its worker authority. Both ledgers
closed with zero reservations, all capacity slots were released and all six observed
sandboxes terminated. Modal's 02:00 UTC hourly token report on 12 Dec matched both
ledger amounts exactly, totaling $0.13321262 before compute, networking and storage.

The initial result page showed **Cost unknown** for these attempts. The integrated
version adds settled hosted inference to the sandbox and checks estimate, plus any
self-run declaration. Outstanding reservations keep the total pending. Leave the
self-run field blank for hosted-only runs. The four practice summaries were corrected
from their ledgers, including two earlier submissions that had manually reported the
exact same charge. Their original submissions and grades are unchanged.

### Earlier service-level checks

Each OpenCode 2.5.1 worker received the same money-handling card in a separate practice
attempt on `teams__checkout_ledger__2b9ddf02817e6273`. Each had 10 minutes and a $3 inference
cap. Both claimed the card through MCP, changed only `shop/money.py`, reported focused
tests and requested a merge. The staging operator reviewed the diffs and submitted revision 1
through the service layer. Both final verifiers awarded `part_money=1`. The whole-task
status was `failed` with reward 0.2 because the other four components were outside the test.

| Model | Queue to finish | Calls | Input (cached subset) | Output | Modal tokens billed |
|---|---:|---:|---:|---:|---:|
| DeepSeek V4.1 Flash 1017 | 85 s | 15 | 90,514 (78,848) | 4,730 | $0.00804074 |
| Kimi K3.1 Pro | 161 s | 12 | 68,958 (47,104) | 5,145 | $0.10457880 |

The endpoint token lines in Modal's hourly report matched the ledger to the last recorded
digit. The combined $0.11261954 excludes compute, networking and storage. Both workers exited
with code 0, both capacity slots were released, all four task sandboxes stopped and the ledger
had zero outstanding reservations. These are single runs with different cache hit rates.

A separate two-seat attempt checked preview, duplicate launch, status, Stop and budget refusal.
The stopped worker received HTTP 409 on subsequent MCP and inference requests. The other
worker received HTTP 402 before inference under a $0.01 cap. Both were cleaned up with zero
provider requests recorded. The operator used local service functions and a local HTTP test
client with the staging principal against the real staging store. The deployed controller,
worker API, gateway, sandboxes and verifiers were live. Browser access redirected to Google
sign-in during these earlier checks. The signed-in browser checks above cover launch and review.

The worker sandbox probe confirmed UID/GID 10001, zero effective
capabilities, connectivity to the worker origin and blocked access to example.com.

## Components and authority

| Component | Deployment | Credentials |
|---|---|---|
| Human launch/status/stop | Existing board | Existing human login; launch restricted to named pilot sponsors |
| Inference gateway and hosted MCP | Board's environment-task routes | Three independent run scopes: inference, MCP, control |
| Trusted controller/watchdog | `deploy/modal/hosted_agents.py` | Dispatcher key; Modal's own workload identity |
| OpenCode process | `deploy/hosted-agent/Dockerfile`, separate sandbox per run | Only the run's MCP and inference credentials |
| Task commands/files | Existing task host's separate sandbox | Existing task host authority, never model credentials |

The controller never receives the Modal inference key. The OpenCode sandbox receives neither that
key nor the dispatcher/control credentials. Stored run records contain hashes, never raw tokens.
Task tool output and model transcripts are discarded from worker stdout/stderr; use GymHub's team
board and sanitized run state for progress. Do not enable HTTP request-body/header logging.

## Production pilot

The production board uses in-app Google sign-in. A launch requires an active account,
permission to run code, team task access, an exact account ID in `GYMHUB_HOSTED_SPONSORS`
and sponsorship of the selected seat. Grant the task pilot separately to members who
need it. Keep the sponsor list private and never match on display names at runtime.

Open a team task and select a model under **OpenCode on Modal**. **Set up hosted agent**
opens a timed browser workspace. Select **Require my review** before starting the agent
if every merge needs your approval. Check the inference budget, then choose **Review
launch** and **Start agent**. Model selection alone does not start inference.

The controller runs in the separate Modal environment `gymhub-hosted-prod` as
`gymhub-hosted-agents-prod`. Its `gymhub-hosted-controller` secret carries the untagged
production Cloud Run origin and the production dispatcher credential. The board uses
versioned Secret Manager references for dispatch and inference. Only the board calls
the model API. A successful authenticated poll returns HTTP 200 every two minutes in production.

For a full production rebuild, `deploy/gcp.sh` preserves an existing pilot from the
revision serving 100% of traffic. It does not enable a pilot for a new installation.
Set `PRODUCTION_HOSTED_AGENTS=off` to drop hosted settings on the next production
deploy. Stop active runs and verify cleanup before retiring the controller. The
staging configuration below remains independent.

## Regular staging deployments

For an existing IAP staging board and separate worker service, set `STAGING_HOSTED_CONFIG`
as a GitHub Actions secret for the deploy workflow or an environment variable for
`deploy/gcp.sh deploy staging`. Supply a JSON object with four fields. `sponsors` is the
comma-separated allowlist of account IDs, `image` the immutable worker image, `endpoints`
the model ID to hostname object, and `validated` the harness validation marker listed below.
The deploy script derives the worker URL from Cloud Run and validates these values before
building. Omitting the setting disables launch on the next deploy. Production ignores it.

The worker references Secret Manager version 1 of `gymhub-hosted-staging-inference` and
`gymhub-hosted-staging-dispatch`. Provision these and grant the runtime identity access
before enabling the pilot. Update the pinned version references in `deploy/gcp.sh` during
rotation. Never put credential values in the JSON. Verify the controller's poll on the
default worker URL before launching an attempt.

## Operator configuration

Both services share the staging store and nonsecret configuration. On the IAP frontend set
`GYMHUB_WORKER_URL` to exactly `GYMHUB_HOSTED_BOARD_URL`. Mount the two secrets only on
the worker service. The existing board service account has access to both staging secrets
and is shared across services. Use separate runtime identities before expanding access.

| Setting | Value / source |
|---|---|
| `GYMHUB_ENV_TASKS` | Existing `1` or `pilot` environment-task gate |
| `GYMHUB_HOSTED_AGENTS` | `preview` by default; `pilot` enables configured execution |
| `GYMHUB_HOSTED_SPONSORS` | Comma-separated exact GymHub user IDs admitted to the pilot |
| `GYMHUB_HOSTED_BOARD_URL` | HTTPS origin reachable by the controller and sandbox, no path/query; use worker surface when primary board is behind IAP |
| `GYMHUB_OPENCODE_IMAGE` | Immutable Modal image ID (`im-...`) or registry image pinned with `@sha256:...` |
| `GYMHUB_HOSTED_MODEL_ENDPOINTS` | JSON mapping the two catalog keys to their US-west Modal Model API endpoint hostnames |
| `GYMHUB_MODAL_PROXY_TOKEN` | Secret available to the gateway only; proxy token for these model endpoints |
| `GYMHUB_HOSTED_DISPATCH_KEY` | Independent random secret, at least 32 characters; shared only with trusted controller |
| `GYMHUB_HOSTED_VALIDATED` | `opencode-2.5.1` for the operator-only acceptance run. Keep broad access disabled until the checklist passes. |

No arbitrary inference URLs are accepted. Upstream is fixed to Modal's US-west Chat Completions
endpoint; server-owned run records snapshot the selected model endpoint and price revision.
The managed OpenCode config pins one provider, turns title generation off, denies local tools,
plugins and other connectors, and enables only GymHub MCP. Config is root-owned and the agent
runs as an unprivileged user in an empty workspace.

Build the Linux image using `deploy/hosted-agent/Dockerfile`. The recipe pins OpenCode
**2.5.1** and verifies its release archive SHA-256. For a native Modal build, copy just the
Dockerfile and `gymhub/envtasks/hosted_worker.py` into a temporary build context, preserving
the worker path. Use `modal.Image.from_dockerfile(..., context_dir=root).build(app).object_id`
in the controller's environment. The observed Modal builder ignored Dockerfile USER, so the
entrypoint drops groups, GID and UID itself before opening the start barrier.

Create the controller's `gymhub-hosted-controller` Modal secret with only the board URL and
dispatcher key. Deploy `deploy/modal/hosted_agents.py` under the intended staging Modal app.
The staging dispatcher polls every five minutes. Both dispatchers release idle containers after a two-second scale-down window. Active supervisors keep their existing heartbeat cadence.
It can supervise at most 16 workers; database capacity also caps a sponsor at 4. Workers use
1 CPU / 2 GiB; compute is separate from the inference budget. The controller passes an exact-host
HTTPS egress policy (including Host validation), no inbound ports, no volumes, and no OIDC token.

## Staging acceptance before broad enablement

Keep the public board in preview mode. Configure a dedicated staging board with one operator UID
and candidate image/endpoints for the controlled acceptance run; the validation marker permits that
run, it is not evidence on its own. Leave other environments disabled until evidence is recorded.

1. Run the unit/HTTP suites and the pinned-binary fake-provider smoke test.
2. Build and inspect the Linux image. Check `opencode --version`, managed config precedence,
   nonroot execution, and that a project override cannot enable shell/file/network tools.
3. Confirm real Modal egress blocks arbitrary domains and private/link-local addresses. Confirm
   the sandbox cannot discover cloud credentials or the provider/dispatcher key.
4. Use each model for one bounded attempt: inbox, card, read/write/run, tests, request merge, and
   human review. Verify streaming, reasoning output limits, tool schemas, and context compaction.
5. Stop during inference and while idle; disable sponsor/remove seat/change role/end attempt;
   verify requests stop and the sandbox is terminated. Kill the supervisor to exercise lease expiry.
6. Compare recorded input/output/cache usage with Modal billing. Confirm reservation bounds include
   reasoning and framing, and refresh catalog rates if necessary before broad enablement.

An inference budget below the maximum single-request reservation may not permit any request.
At the pinned rates the maximum reservation is about **$0.27 for DeepSeek** or **$2.18 for Kimi**.
It is released down to actual cost when valid final usage arrives; it is not a per-request charge.
The worker uses a smaller 65,536-token context to bound request sizes while the gateway retains
the full-model safety reservation. Neither model is marked generally supported by local fake tests.

## State and recovery rules

`hosted_attempts/{session}` contains bounded run history, a queued outbox, launch idempotency keys,
request hashes, reservations, settled usage, and the immutable shared envelope. Budget, original
deadline, and concurrency cannot be reset by restarting a seat. All amounts are integer nano-USD.
Ledger records are not TTL scratch data. No prompts or provider responses are persisted there.

The dispatcher claims a queued run exactly once and receives three scoped credentials. It starts
the sandbox behind a start barrier, registers its ID, then opens the barrier. An ambiguous create
is never retried automatically. A missing heartbeat revokes access after 120 seconds; the watchdog
terminates identifiable sandboxes. If no ID was returned, the sandbox entrypoint and Modal timeout
bound its lifetime; the capacity slot remains held through its hard deadline plus 60 seconds.
Confirmed termination releases worker capacity early, but never refunds an inference reservation.

Each run permits one inference request in flight. Identical accepted bodies cannot be replayed,
including after successful settlement: there is no stored response to replay. Concurrent unrelated
requests are rejected. Title generation is disabled so it cannot compete with task inference.
The gateway does not retry upstream failures; request and response sizes are bounded.

On Stop, run authority is revoked first. The gateway checks it while waiting for headers and
between stream chunks, normally within one second; the supervisor polls every five seconds.
Already accepted task-tool calls may finish under their existing timeout. Accepted inference may
still be billed by Modal after disconnection. Final known usage is settled once even after Stop.

The board saves confirmed compute and inference charges in a private pending list in
the same transaction as their evidence. A stopped, never-claimed run can release
its reservation at zero. A claimed run requires an identified sandbox and confirmed
termination. A late metered response reopens the attempt for reconciliation even if
the last worker has exited. The next worker poll retries incomplete transfers to
the shared attempt budget and clears only acknowledged entries. An interrupted
acknowledgement does not bill a second time or authorize another provider call.
Single-use run IDs stay closed in the meter so a delayed poll cannot create a new
hold after settlement.

This handles interruptions on new handoffs. It does not infer refunds, reprice old
runs, resolve missing provider responses or scan closed historical ledgers. A
successful poll alone cannot establish provider settlement.

Missing/invalid usage, dropped streams, provider errors, or an ambiguous timeout retain the full
reservation and fail the run. A provider exceeding its bound records the actual cost and blocks
the whole attempt. Never reset a reservation to zero to “unstick” a run. Reconcile with provider
evidence offline; this pilot intentionally has no automatic refund or billing-repair endpoint.

For an emergency, set `GYMHUB_HOSTED_AGENTS=preview` on both board surfaces. Keep the trusted
controller running until it confirms termination. Its polling/cleanup endpoints and human Stop
remain available while launches are disabled. Then stop the controller if needed. Rotating the
dispatcher key prevents new claims but does not by itself revoke existing run credentials; use
the kill switch or stop the affected runs first.

## Local verification

Run the relevant pytest suites, including `test_envtasks_hosted_execution.py` and
`test_envtasks_hosted_worker.py`. For the actual harness protocol, run:

```sh
python tests/hosted_opencode_smoke.py /absolute/path/to/opencode
```

Use the verified 2.5.1 binary. The smoke test gives it isolated config/data directories, dummy
credentials, a localhost fake provider, and a fake MCP server. It verifies three simulated responses,
one inbox call and a reply to the lead for each model. The macOS executable passed this test. It does not
replace Linux/Modal/model acceptance above.

### Two-seat acceptance check

Fetch the pinned gyms, install Playwright with Chromium, and run the following from the repository root.

```sh
GYMHUB_UI_CHECKS=required python -m pytest -q tests/test_envtasks_hosted_ui.py::test_team_lead_launch_prefix_cache
```

The browser selects DeepSeek and Kimi. With the current catalog the combined maximum
reservation is $2.449408. The test verifies that $2.44 blocks confirmation, then uses
a simulated $3 cap and ten minutes. Opening the preview and reloading the running
attempt must never dispatch extra workers. Both seats receive distinct requests
and replies. A rejected change leaves its worker available for a correction.

The test uses the pinned task's reference edits and a simulated task host. It verifies
both files on team main before running the real public `blocks` and `prefix` checks.
Replacement workers reuse seats with new credentials under the original cap and
deadline. After five reviewed changes, the lead submits main. The offline check
requires a byte match against the known reference files, runs the pinned scenarios
in local Python and feeds the result to the simulated worker API. The test checks
that mismatched evidence fails verification and uncertain charges remain unknown.
A passing test provides no provider billing or live sandbox evidence. Keep separate
records for each opt-in model run.
