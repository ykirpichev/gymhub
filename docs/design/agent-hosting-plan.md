# Agent connection and hosting implementation plan

Design: [RFC 004](rfc-004-agent-connections-and-hosting.md). Updated 11 Dec 2026.

## 1. Catalog and launch preview — implemented

- [x] Explicit two-model catalog with price revision and inference-only cost calculation.
- [x] Human-only, opt-in preview routes; never launch or issue credentials.
- [x] Validate current/frozen seat sponsorship, remote attempt, human lead, model allowlist, and limits.
- [x] Test unauthorized callers, stale rosters, invalid budgets, model injection, and no launch side effects.

Code: `gymhub/envtasks/hosted.py`, `hosted_routes.py`; tests: `tests/test_envtasks_hosted.py`.
The attempt UI uses the same preview endpoint to check a plan before Start.

## 2. Durable run authority and inference gateway — deployed to staging

- [x] Add run records, attempt spending ledger, transactional reservations/settlement, idempotency,
  scoped credential storage/revocation, and worker leases/outbox.
- [x] Implement fixed-model proxy with bounded requests, streaming usage and cancellation.
- [x] Enforce sponsor authorization, current seat permissions, final-submit restriction, and hard
  inference limits independently of the harness; include revocation in every request.
- [x] Test concurrent requests racing the budget, duplicate settlement, crash recovery, missing
  usage, ambiguous retries, expiry, role changes, stop, and cross-attempt credential replay.

Verification: fake-upstream integration covers budget admission, streaming, missing usage, stalled
provider cancellation, and model/seat/attempt scope. Bounded run/outbox/reservation state lives in
one `hosted_attempts` document per attempt, not separate non-atomic run and ledger documents.
Global worker capacity uses conservative leases. Paid execution remains off by default.

## 3. Isolated OpenCode worker on Modal — staging pilot

- [x] Pin OpenCode 2.5.1 and the release archive checksum; validate its V2 configuration and tool protocol.
- [x] Add dedicated image recipe and supervisor; no task repository/config loaded in the harness.
- [x] Restrict tools and egress, scope credentials, discard transcripts, and dispatch through authenticated leases.
- [x] Add start/status/stop APIs with atomic admission and single-use dispatch; enforce runtime and capacity.
- [x] Add watchdog cleanup for registered workers; ambiguous creates retain capacity until their hard deadline.
- [x] Build the Linux image, pin its immutable ID and exercise Modal egress and worker isolation.
- [x] Exercise both candidates against provisioned Modal endpoints and reconcile token charges.
- [ ] Exercise compaction, forced supervisor loss and interruption during paid inference in staging.

Exit: one hosted seat reads its inbox, edits/tests via GymHub MCP, requests a merge, and stops on
deadline/budget/revocation. Validate with a bounded staging attempt and inspect actual billed usage.

Code: `hosted_runs.py`, `hosted_gateway.py`, `hosted_execution.py`, `hosted_worker.py`, and
`deploy/modal/hosted_agents.py`. [Deployment and recovery runbook](hosted-agents-operations.md).
The pinned macOS executable passed the local fake-provider/MCP smoke test. The Linux worker
completed a practice card with each real model. See the [staging results](hosted-agents-operations.md#staging-results-on-11-dec-2026).

## 4. Browser approval for user-run agents

- [ ] Choose maintained OAuth server/library and verify client registration/discovery needs.
- [ ] Stable remote MCP endpoint with connect and join tools; minimal account grant, explicit seat grants.
- [ ] Browser approval UI; PKCE, redirect validation, CSRF, refresh rotation and revocation tests.
- [ ] Verify Claude, Cursor, and Codex independently; document their actual setup screens.
- [ ] Replace default copied-token snippets; retain explicit legacy path during migration.

Exit: fresh user connects once, pastes an attempt URL, approves their seat, and uses tools without
seeing/copying a token. Unapproved links and attempts cannot grant access.

## 5. Attempt UI, results, and staged rollout

- [x] Offer user-run agents and hosted OpenCode with model and limit controls.
- [x] Show preview, Start/Stop, live run status, reservations, actual spending and agent progress.
- [x] Record harness/model versions and actual observed usage separately from user-declared BYO costs.
- [x] Gate rollout to pilot accounts, with operator capacity ceilings and global shutdown.
- [x] Verify both hosted models in signed-in staging practice attempts through review and submission.
- [x] Show hosted inference separately from sandbox and check estimates in history.
- [x] End the authoring run on merge and keep its budget across restarts.
- [x] Include the OpenCode worker and per-run controller in compute estimates.
- [ ] Publish operational runbook, secret rotation procedure, and model/rate update process.

Exit: complete browser flows and security/cost tests pass; model endpoints, provider secret, harness
pin, and gateway deployment are configured. Enable paid launches only after these prerequisites.

## Verification strategy

Use pure tests for catalog/validation and decimals; HTTP tests for authorization and feature flags;
transactional tests for concurrency/recovery; mocked-provider contract tests for metering; real
staging tests for harness/model compatibility and isolation. Reuse existing MCP/team workspace and
review regression suites. Do not label a model “supported” on the strength of a mocked response.

Local verification on 9 Dec 2026: **120 tests passed** across hosted planning/execution/worker,
MCP, budgets, agent surface, team workflow/workspaces, board authentication, and request guards.
The pinned binary's fake-provider smoke, published OpenCode configuration schema check, and
Modal 1.7.0 outbound-policy construction also passed.

On 11 Dec 2026 the environment-task and authentication suites had **264 passed and 4 skipped**.
The Chromium test uses the real board with a test worker. The staging pilot is restricted to one
sponsor. Both signed-in browser runs passed the assigned money check. The
[staging record](hosted-agents-operations.md#signed-in-browser-checks) covers historical costs,
provider reconciliation and sandbox cleanup.
