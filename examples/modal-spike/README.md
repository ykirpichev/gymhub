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
allow operator recovery. The low-level in-process `supervise(provider, ...)` stays
as it was: SIGKILL (or an unhandled external SIGTERM) bypasses its cleanup, and the
detached child may keep running.

### Guarded runs (`guardian.py`)

`supervise_guarded(scenario, directory)` is the caller API for controller death. It
is importable only: there is no CLI, workflow or new trigger. The caller creates the
new 0700 directory and starts one guardian process in a new session. The caller keeps
only the write end of a lifeline pipe and makes no provider calls. The guardian
entry point is internal and fixed. It refuses unless it inherits that pipe and an
empty private directory. It accepts only a profile name, and the production adapter
is still the pinned Modal 1.7.0 SDK.

The guardian takes a nonblocking exclusive lock on `run.lock` and holds it for its
whole life. It writes `journal.private`: one record per line, 0600, fsynced before
the next step, hash-chained, at most 64 KiB, in a fixed order. The records are name,
preflight absence, create intent, then the confirmed immutable app ID (also saved
as `app-id.private`), launch, local termination and cleanup. No creation precedes
a durable absence record. No child starts before the confirmed ID is durable. An
ambiguous create is reconciled only by two equal lookups of that unique name; there
is no global app search or stop. A collision or a mismatched identity is never
stopped, and no child runs on any ambiguous setup path.

The child runs under `lifeline_launcher.py`, which leads a new process group. The
launcher and the fixed script inherit the run lock, and only the launcher holds the
read end of the guardian's lifeline. When that pipe reaches EOF (the guardian
finished, or died even by SIGKILL), the launcher SIGKILLs its whole group. The child
environment, the profile deadline and the 4 MiB output cap are unchanged. Before any
cleanup, the guardian closes the lifeline, SIGKILLs the group and reaps the
launcher. It then requires that the group is gone and that the captured output pipe
reached EOF. Only then is `local_termination` reported as `confirmed`. A report can
pass only with a zero exit, confirmed local termination, an intact journal, no
termination event and `observed_empty`. An empty inventory is an observation, not
proof that nothing leaked.

| Event | Effect |
|---|---|
| Caller cancelled, exits, gets SIGTERM or SIGKILL | Lifeline EOF. The guardian stops the creator, cleans up, writes `result.json` (`controller_lost`). Read it with `read_result`. |
| Guardian SIGTERM | The same path, labelled `guardian_signal`. |
| Guardian SIGKILL | The launcher kills the creator's group. No provider cleanup runs, so it is unverified until `recover` succeeds. |
| Guardian budget expires | `ITIMER_REAL` with no SIGALRM handler. The kernel ends the guardian even if the interpreter or SDK is stalled, then as for SIGKILL. |
| Caller deadline (budget + grace) | The caller SIGKILLs the guardian, then as for SIGKILL. |
| Whole runner, container/cgroup or host lost | Nothing local survives. Only the provider sandbox lifetimes bound the run. |

`recover(provider, directory)` acquires the run lock without blocking before any
provider operation, in every journal phase. While the guardian, launcher or script
still holds it, the result is `refused_run_active` and no provider call is made.
With the lock it does the following, and repeating it is harmless:
- stops and observes the confirmed or reconciled app;
- reconciles an unfinished create by name only;
- touches nothing for a collision or an unstarted create;
- refuses an identity mismatch, or a corrupt, truncated, reordered or oversized
  journal, for manual handling.

There is no caller override for "the creator's host is lost". Fencing a lost host
independently is future work.

Limits that remain:
- The lock and the group kill cover only the trusted creator processes: guardian,
  launcher, script and descendants that stay in the group.
- A descendant that calls `setsid`/`setpgid`, is reparented elsewhere, or drops the
  lock is not covered. One that keeps the output pipe makes the run fail with
  `not_confirmed`; one that also closes it cannot be detected.
- RPC, child and cleanup deadlines are cooperative asyncio deadlines. Only the
  guardian's SIGALRM budget and the caller's SIGKILL are enforced outside the
  interpreter, and the caller's bound exists only while the caller lives.
- The caller must not fork while it holds the lifeline: an inherited write end can
  hide caller death. The fixed child settings are environment overrides, not a
  complete environment allowlist or an interpreter isolation boundary.
- The guardian is a same-host process. If the target runner kills the whole job
  process tree, cgroup or container when the controller ends (job-end orphan
  cleanup, `docker stop`, pod deletion, systemd `KillMode=control-group`), the
  guardian dies too.

Before unattended cloud execution, these gates still remain:
- show that the real runner lets the guardian's session outlive the controller for
  its cleanup budget;
- escrow the recovery identity off the host, or add an independent cleanup boundary
  for runner loss;
- the billing and spending gates below.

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


### Explicit staging configuration and recovery identity

A real guarded run requires `configuration` with exactly `profile`, `environment`
and `app_name`. Profile and environment are bounded names; the literal `main`
environment is refused. The app name is `gymhub-staging-` followed by a caller-generated
32-character lowercase hexadecimal UUID. Generate a fresh name for each run and
retain the configuration, source commit and intended scenario in a private off-host
record **before** calling `supervise_guarded`. Reusing a name that already exists is
refused by the existing preflight; it never resumes a child under an old app.

The guardian receives this configuration as non-secret arguments in its fresh
interpreter. It sets `MODAL_PROFILE` and `MODAL_ENVIRONMENT` before importing Modal,
journals the context and name before any app lookup/create, and passes that context
to the child. The real `ModalProvider(profile=..., environment=...)` requires the
matching environment variables, the pinned SDK's matching import-time profile, and
API credentials stored in that profile, and no ambient token/OAuth credentials,
server URL or remote-mode override. Empty override variables are refused too. Each provider operation
rechecks that context. Name-based lookups explicitly name the environment; stop
and inventory remain scoped to the confirmed app ID. A local profile name selects
credentials; it is not an immutable attestation of workspace identity or ownership.
The operator still verifies the intended credential file, account and environment
before approving a run; `MODAL_CONFIG_PATH` can select a different local file.

`recover` compares the journal's context with the provider before any RPC. A
mismatch returns `refused_context`. Real-provider recovery also refuses older
journals without a context; those require scoped manual investigation. Fake-provider
fixtures can still exercise the legacy context-free API. No implicit configuration
or main-environment fallback is available from the production guardian entry point.

Preallocating the name enables off-host retention; this helper does **not** upload
or escrow it, prove that a lost creator host is gone, or automatically recover after
host loss. The operator must retain the name and context privately, establish that
no creator can still issue work, then reconcile only that name. If the local journal
is lost, this is manual recovery, not `recover`'s lock-protected path. Keep all
configuration and app identities out of public issue comments and public summaries.

This adds no launch workflow and creates no Modal environment. Creating a dedicated
environment, choosing the live runner/configuration and approving provider spending
remain separate steps under issue #125.
