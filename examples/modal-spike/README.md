# Scripted Modal staging checks

`agent_e2e.py` and `team_e2e.py` drive the platform with scripted reference fixes.
They check a platform workflow; they do not measure agent or human ability.
Their existing workflows require Modal credentials and incur provider usage.
The Arena staging runs in gymhub#125 still need an approved run configuration.

The workflows keep both raw process streams and the raw JSON report under
`RUNNER_TEMP`. They publish only `public_summary.py` output, with a 1 MiB input
limit, fixed scenario/status labels, bounded counts and numeric timings. Raw
reports can contain terminal/reference text, internal identifiers and detailed
errors; they are not workflow logs, summaries or uploaded artifacts. An invalid,
missing or oversized report, nonzero runner exit, failed assertion or unexpected
verdict fails the public gate. Diagnostics remain on the disposable runner only.

`cost.estimated_usd` comes from the board's usage estimate. It is not a provider
invoice, and `actual_provider_usd` remains null. `provider_cleanup=not_verified`
is deliberate: the scripts' host-local live map cannot prove a provider-wide
inventory is empty, including resources created by an interrupted request.

Board startup polling stops after 30 seconds; workspace/session readiness after
300 seconds; verdict polling after 600 seconds. A late response is refused and no
new poll starts after the deadline. These are cooperative limits: a synchronous
HTTP request already in progress retains its 60-second socket timeout, which is
not a hard wall-clock timeout against a trickling response. HTTP bodies are capped
at 4 MiB. Terminal connections have a 180-second operation deadline, 60-second
marker waits, 64 KiB messages and a 4 MiB total receive allowance (including control
messages). Timeout or output exhaustion fails the check. Team actors use one
60-second join allowance; unfinished actors prevent submission, and their next
HTTP call is refused after the stop signal. They are daemon threads.

These bounds do not stop in-flight host/provider operations or establish a hard
end-to-end script deadline. A hard runner boundary, an isolated run namespace, independent
provider inventory/cleanup confirmation, failure/revocation scenarios and actual
provider cost evidence remain necessary before claiming A1 staging acceptance.
No new workflow trigger, schedule or cloud run is added by this report boundary.

`supervisor.py` provides the next, opt-in orchestration layer. It is importable;
there is no cloud-launch CLI or new workflow trigger. An authorized caller uses a
new private directory and a unique app name, records the app ID before launching
one of the two fixed scripted scenarios, and passes `GYMHUB_MODAL_APP_ID` to the
child, forces local blob storage/execution, and disables GPU fallback and the IDE.
The task host looks up that existing ID with creation disabled; shutdown
cannot cause it to recreate the app under a reusable name.

The local child has a 900-second (agent) or 1200-second (team) deadline and a 4 MiB
captured-output limit. Its process group is killed and reaped before cleanup.
Provider operations have 30-second RPC allowances; cleanup gets 90 seconds to stop
the owned app and observe two consecutive inventories with zero live sandboxes.
A live resource triggers another scoped stop. Missing, malformed, oversized or
failed observations stay `not_verified`, with an unknown live count. Only the
unique app is inspected or stopped. A lost app-creation reply is reconciled by its
preflight-absent name, and never starts the child. The private app-name/ID files
allow operator recovery if the controller is externally killed. In particular,
SIGKILL (or an unhandled external SIGTERM) bypasses its cleanup: the detached
child may keep running. A separate runner/watchdog boundary and operator cleanup
are still required before enabling unattended cloud execution.

`process_and_cleanup_passed` concerns the child exit and these observations only;
callers must also run the bounded `public_summary.py` verdict checks. It is not a
claim that A1 acceptance passed, that no delayed provider request can ever finish,
or that a bill was reconciled. `actual_provider_usd` remains null. The supervisor
requires the existing pinned Modal 1.7.0 SDK; its provider semantics still require
validation in approved staging. Provider validation of the fixed resource profiles below, a reviewed
spending envelope, the full failure/revocation matrix and actual-cost evidence
remain gates before a cloud-launch workflow is enabled. No approval is inferred
from importing these helpers or passing their fake-provider tests.

The app-ID binding covers Modal verification and browser-session sandboxes. It is
not a general binding for the separate GPU fallback or IDE image warmer; the
supervised child explicitly disables those paths. SDK review used the published
`modal==1.7.0` wheel (SHA-256
`bdabc75f7946dbf0666f5f466cdda1c86878747856e4b807ac91abd44f1bd859`):
`modal/app.py` documents `App.lookup` by app ID and implements `App.stop`, and
`modal/sandbox/_sandbox.py` implements app-scoped listing and status polling.


The supervised child sets a fixed `GYMHUB_STAGING_PROFILE` together with its app ID.
The task host refuses partial, unknown or changed bindings. Its creation factory
uses Modal's `(request, hard_limit)` CPU and memory parameters and rejects a
request outside these bounds before creating a sandbox. Only the sandbox options
used by the workspace and verifier are accepted; additional provider options are refused.
CPU requests below one millicore are rejected because the pinned SDK rounds their limit to zero:

| Profile | Maximum CPU | Maximum RAM (MiB) | Maximum sandbox lifetime (seconds) | Creation attempts |
|---|---:|---:|---:|---:|
| `agent-v1` | 1 | 2048 | 1830 | 4 |
| `team-v1` | 2 | 4096 | 5430 | 16 |

The lifetime includes the host's 30-second grace allowance. The profiles cover the
currently pinned `terminal/log_report` and `teams/inference_slo` task envelopes.
A thread-safe counter reserves each call before the provider RPC; an ambiguous
failure consumes its slot, and termination never refunds it. The binding cannot
be removed or changed to reset that counter. GPUs, secrets, mounted volumes and
IDE image builds are refused on this path, including direct calls to the GPU fallback. Ordinary hosts without an isolated
context keep their existing resource arguments and behavior.

This bounds calls from the one trusted child process, not provider-internal retry
fan-out or other processes. Never restart a child under the same app ID. There is
still no dollar-cap or actual-billing claim: image import/build costs, provider
rounding, SDK retry behavior, provider enforcement, cancellation/watchdog behavior
and the full staging matrix need review and approved live evidence. These local
limits do not replace Arena's authenticated executor registry or budget ledger.

Staging requests cannot burst above their CPU/RAM request. An understated task memory
requirement may therefore fail here even when an ordinary host could burst; these
profiles are not a production performance comparison. The agent profile has exactly
two workspace and two verifier attempts: retries consume those same slots. Exhaustion
is a staging allowance failure, not by itself evidence of a host defect.

The option allowlist restricts provider features, not arbitrary hostile callers. Network
policy values still come from the existing trusted host call sites; this helper does
not independently validate every Modal policy object.

Pinned SDK source review also checked `modal/_resources.py`: tuple values populate
`milli_cpu_max` and `memory_mb_max`, and equal request/limit values are accepted.
That confirms serialization, not live provider enforcement.


## Provider billing observations

`billing_evidence.py` is an importable, read-only collector for the pinned SDK's
`Environment.billing.report` API. An explicit caller supplies an existing non-main
environment, the isolated app ID, a UTC range of complete past hours (at most one
day), and the observation time. There is no CLI, polling loop, workspace-wide
fallback or environment creation. The adapter requests no tags.

The public result includes only fixed labels, times, row counts and the app's
`provider_metered_usd` as an exact decimal string. It omits identities, descriptions,
tags and resource labels. A missing app row stays `not_reported` with unknown cost;
an explicitly reported zero is distinct. Duplicate buckets, wrong environments,
invalid amounts and malformed or oversized reports invalidate the whole observation.
The accepted report is capped at 4,096 rows, but the SDK materializes its response
first; this is not a transport-memory bound. The RPC timeout is cooperative.

This is an as-of provider billing observation, not a final invoice or proof of
complete attribution. Reports can change; absent hourly buckets do not prove no
usage. Costs on other objects, image imports and adjustments may require separate
reconciliation. `actual_provider_usd` stays null and `final_invoice` stays false.
Do not substitute sandbox statistics or board estimates for these rows, or declare
A1 cost acceptance from synthetic tests. Run-to-object attribution, provider
billing latency and final cost reconciliation still need approved live evidence.
