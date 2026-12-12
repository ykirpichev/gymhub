# RFC 004: Bring your agent, or run OpenCode on GymHub

**Staging pilot deployed on 11 Dec 2026.** Both models completed a scoped practice card using
OpenCode and the metered gateway. [Staging results](hosted-agents-operations.md#staging-results-on-11-dec-2026)
cover the task, billing and cancellation checks. Browser launch controls are deployed for
the pilot. OAuth connections for user-run agents and the remaining rollout checks are pending.

Extends [RFC 003](rfc-003-people-and-agents.md), preserving its cards, workspaces, merge checks,
review lanes, and sponsor restrictions. Delivery checklist: [implementation plan](agent-hosting-plan.md).

## Product decision

The attempt page offers two choices:

| Choice | Agent process | Model inference | Who pays for the model |
|---|---|---|---|
| **Use my agent** | User's Claude Code, Codex, or Cursor | Their app's configured provider | User, under their app's account or API billing |
| **Run OpenCode on GymHub** | Isolated GymHub worker on Modal | Modal managed Model APIs | GymHub; no participant model key |

“User-run” refers to the harness. GymHub does not self-host proprietary model weights, collect
provider sessions, or transfer a user's subscription quota into a GymHub-hosted process.
Claude's web connector is another client option; its tool requests originate from provider infrastructure.

Hosted v1 has one harness, OpenCode, and two candidate models: DeepSeek V4.1 Flash 1017
(default) and Kimi K3.1 Pro. Model selection is explicit, fixed for a run, and recorded in results.
No arbitrary provider URL, uploaded harness, automatic model fallback, or hosted closed-agent login.
Pin the exact OpenCode release and image digest after compatibility testing, before enabling launches.

## User journeys

**Use my agent — once:** add the stable GymHub remote MCP connector in the app, then approve in
the browser. The app stores its OAuth credentials. GymHub never asks the user to copy a bearer
token. An installed, signed-in client is a prerequisite; the connector does not launch that app.

**Use my agent — each attempt:** give the agent the attempt URL and say “Join this attempt.”
The connector asks GymHub to join; GymHub identifies the signed-in sponsor and offers eligible
seats in a browser approval screen. After approval, tools act as that seat in that attempt. A URL
identifies an attempt but grants no authority. Existing app integrations may differ in their setup UI;
verify each client before promising a universal install link.

**Run OpenCode on GymHub:** choose an existing sponsored agent seat, model, inference budget,
time limit, and concurrency; review the summary; press Start. No account at Modal or model key
is needed. New-seat creation can use the existing roster API before the attempt freezes its roster.
The page shows Starting / Working / Waiting / Stopping / Stopped / Failed, usage, and a Stop button.
Preview incurs no inference charges. Only the confirmation button launches a hosted worker.

```mermaid
flowchart LR
  U[User's Claude / Codex / Cursor] -->|MCP + OAuth| G[GymHub authorization and team tools]
  B[Attempt page] -->|Start / stop| C[Hosted run controller]
  C --> O[Isolated OpenCode worker on Modal]
  O -->|Seat-scoped tool access| G
  O -->|Run-scoped inference access| I[GymHub inference gateway]
  I -->|Provider credential| M[Modal Model APIs: DeepSeek or Kimi]
  G --> S[Separate task sandbox per seat]
  S --> R[Merge checks and team review]
  R --> H[Human lead submits]
```

The OpenCode worker and task sandbox are separate security boundaries. OpenCode receives tool
results; commands on task files run only through GymHub's tools in the existing network-isolated
task sandbox. Do not mount task repositories into the harness process: project config, plugins,
and startup hooks must not override the managed harness configuration.

## Authentication and authority

Use a maintained OAuth authorization-server library/service, authorization code with PKCE S256,
exact redirect allowlists, metadata discovery, short-lived access tokens, rotating refresh tokens,
hashed token storage, and revocation. Choose and test client registration support against Claude,
Cursor, and Codex; do not implement a partial OAuth protocol by hand.

An account connection grants discovery and requests to join, not blanket access to all attempts.
An approved grant binds connection, sponsor, attempt, seat, expiry, and allowed tools. Browser
approval requires the existing signed-in human session and CSRF protection. Recheck the current
roster, frozen attempt roster, sponsor eligibility, attempt state, and role on every tool call.
Agents cannot select a different seat with an `as` argument. With multiple grants, a requested
attempt/seat must match an approved grant; no ambient “last selected seat” shared across chats.
Cancel, roster removal, sponsor disablement, and grant revocation invalidate access immediately.

Hosted workers receive separate short-lived credentials for MCP and inference, bound to one run
and one seat. Neither is a reusable account token. The Modal provider credential exists only in
the gateway. No credentials in prompts, URLs, transcripts, task files, or public run documents.
The worker receives no cloud-admin credentials, Docker socket, or board worker-wide token.
Enforce egress to the board/gateway and deny local shell/file/network tools in managed OpenCode
configuration. Configuration and prompts complement OS isolation; they are not its replacement.

Existing copied `ga_` tokens stay supported during migration. New OAuth/hosted grants must not
inherit the old swarm token's authority over multiple seats. Remove token snippets from the default
connection UI only after the browser flow works in all supported clients.

## Hosted control and spending

Each run within a bounded `hosted_attempts/{session}` document holds run id, sponsor, attempt/seat, model catalog revision and rates,
immutable model endpoint mapping, harness version/image digest, limits, lease, timestamps, state,
usage, and sanitized failure reason. Only credential hashes are stored. The same document holds shared
reservations, settled usage, and the queued dispatch outbox, so concurrency and budget changes are atomic.
Pilot bounds are 32 historical runs and 512 inference requests per attempt, keeping documents bounded.

Launch is human-only and idempotent. Revalidate current authority, then transactionally enforce one
active run per seat and the attempt's spending envelope. Persist a queued run and its outbox state;
an authenticated dispatcher obtains a global/per-sponsor capacity slot and claims the run with a lease.
Authority is rechecked at claim, before inference, and on each tool call. Dispatch retries must
not create duplicate workers. Restarting a run does not reset the attempt's spent amount.

Only the sponsor starts their agent. Sponsor or team lead can stop it; authorization never comes
from a user-supplied sponsor id. Hosted v1 requires a human lead and gives hosted seats worker or
reviewer roles. Enforce the final-submission restriction at the tool gateway, including after role
changes. Existing review restrictions still apply; being hosted gives no extra review privilege.

The inference gateway supports only the protocol required by the pinned OpenCode build. It maps
the catalog key to an operator-configured Modal model endpoint hostname, accepts only the chosen
model, enforces request/output/context limits, and never forwards caller-supplied authorization,
upstream URLs, or routing headers. Streaming must meter usage and propagate cancellation.

Before contacting Modal, transactionally reserve a conservative maximum charge for input plus
bounded output (including billable reasoning tokens). The initial gateway reserves the entire
1,048,576-token model context at uncached input rates plus up to 8,192 output tokens. This avoids
depending on an unverified tokenizer. JSON byte length alone is not a proven token bound.
Reconcile against provider usage exactly once. Keep uncertain charges reserved on timeout, broken
streams, or missing usage; never treat missing usage as zero or automatically retry an ambiguous
paid request. Reserve each independent retry and enforce per-model concurrency/backoff.

Initial preview limits: $5 inference shared across listed seats, 30 minutes, up to 2 parallel agents;
accepted ceilings: $25 inference, 60 minutes, 4 seats/concurrency. These are pilot configuration
defaults, not public price promises. Worker and task sandbox compute is **separate**. Runtime and
concurrency bound compute exposure; show an estimate before paid launch and disclose its basis.
A hard total-dollar cap requires compute reservation/accounting as well as inference metering.
Never reuse the existing competition budget as a hard financial guard: it currently marks results
over budget rather than stopping model requests.

On Stop, revoke gateway/MCP authority first, cancel inference, then terminate the worker. Keep
already accepted provider charges in the ledger. A watchdog reaps expired leases and workers;
attempt completion, sponsor revocation, or deadline expiry stops all associated runs. Preserve
submitted work and existing merge requests; task sandbox cleanup follows its existing lifecycle.

## Initial API and implementation boundary

With environment tasks enabled and `GYMHUB_HOSTED_AGENTS=preview`:

- `GET /api/env/hosted-agents/catalog`: authenticated human with run permission; two candidates,
  prices, revision, limits, and `launch_available: false`.
- `POST /api/env/sessions/{id}/hosted-agents/preview`: same permission plus attempt access and
  sponsor checks against live and frozen rosters; validates an ephemeral plan without storing it.

```json
{
  "agents": [{"seat": "helper", "model": "deepseek-v4-1-flash-1017"}],
  "limits": {"inference_budget_usd": 5, "runtime_minutes": 30, "max_parallel": 1}
}
```

Unknown fields are rejected, including caller-supplied harnesses, endpoints, keys, and roles.
The response names live-execution blockers. Neither endpoint starts a worker, issues credentials,
or calls a model. With separate `pilot` mode and all operator gates configured, a human can use
`POST /api/env/sessions/{id}/hosted-agents/runs` with an Idempotency-Key. GET on the same path lists
runs; POST `.../runs/{run}/stop` revokes a run. Preview is not an authorization artifact: Start
revalidates it against current state. The operator runbook lists the mandatory validation gates.

## Model catalog and validation

| Catalog key | Model | USD / million input | Cached input | Output |
|---|---|---:|---:|---:|
| `deepseek-v4-1-flash-1017` | DeepSeek V4.1 Flash 1017 | 0.25 | 0.005 | 1.00 |
| `kimi-k3-1-pro` | Kimi K3.1 Pro | 2.00 | 0.20 | 10.00 |

Rates are a dated catalog snapshot, not a billing contract. Cached input is a subset of input;
compute is excluded. Operators must refresh rates and validate endpoint access before launch.
Each candidate must pass multi-step tool calls, file edits, tests, merge requests, context compaction,
streaming usage, cancellation, and budget exhaustion using the pinned harness. Record task outcomes,
latency, and actual cost; do not infer quality from a model name or price.

Sources checked 9 Dec 2026: [Modal prices](https://modal.com/docs/guide/model-api-pricing),
[Modal agent integration and endpoint IDs](https://modal.com/docs/guide/endpoint-integrations),
[OpenCode configuration](https://opencode.ai/docs/config/),
[OpenCode permissions](https://opencode.ai/docs/permissions/),
[OpenCode MCP](https://opencode.ai/docs/mcp-servers/). OpenCode's current V2 configuration differs
from V1; implement against the selected pinned release, not a mixture of examples.
