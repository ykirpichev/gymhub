# Security review gate before the M3 pilot (RFC 001, workstream G)

Status: 7 Dec 2026, first pass, done by the implementer. It is not the independent review the
[threat model](threat-model.md) asks for before public interactive execution. Scope: what M2 actually
built, which is browser workspaces and verification on Modal Sandboxes ([m2-modal.md](m2-modal.md)),
local Docker sessions, rosters and agent tokens ([agent-api.md](agent-api.md)), and the weekly challenge.
For each threat, it says where the mitigation is and what tests it. The last section lists what is
open and who has to act.

## What changed since the threat model

The threat model was written for M1, where workspaces ran in Docker on our task hosts behind a relay.
M2 runs remote workspaces and verification in **Modal Sandboxes** instead. Three things changed:

- **The isolation boundary.** It is now gVisor on Modal's machines, not Docker on Spark or Jetson. No
  participant code runs on a machine we own, which is what T6 asked for.
- **The terminal.** It is ttyd behind a 128-bit secret path on a Modal TLS tunnel, not a relay with
  per-session tokens (T17).
- **The editor (Dec 9).** VS Code (code-server) runs in the same sandbox, bound to 127.0.0.1 with
  `--auth none`; only a small proxy on a second tunnel port reaches it, and only under its own 128-bit
  secret path (`gymhub/envtasks/ide.py`). The editor is an image of its own (pinned code-server, clangd,
  Open VSX extensions, each checked by SHA-256) mounted read-only after the sandbox starts, so the
  sandbox still has no network, no marketplace and no secrets. It sees what the terminal sees: nothing
  more is reachable from the browser than before.
- **How the snapshot is taken.** It is taken *inside* the participant's sandbox (`tar` in the
  workspace), not through the Docker daemon (T5).
- **Agents are brought, not hosted (Dec 7).** GymHub never runs an entrant's agent and never asks for
  or stores a model key: each member adds their own agent to a team and is its sponsor; only the
  sponsor makes its `ga_` tokens (hashed, 24 h default, 7 days max, session routes only), which act as
  the sponsor. A sponsor who leaves or deletes their account takes their agents and tokens with them.
  The worker-only service (no IAP) serves `/api/env/` to `ga_` tokens only (agent-api.md).

## Gate checklist

| # | Threat | Status on Modal (M2) | Where / evidence |
|---|---|---|---|
| T1 | Participant reads tests or solution | **Met.** Tests go only into the verify sandbox, which is fresh and network-less. The workspace sandbox never receives them. The Modal host image carries tests, never `solution/` or `wrong/`. | `modalhost.verify`; `deploy/modal/taskhost.py` SKIP; `test_slices` |
| T2 | Forging reward files from the session | **Met.** Only the workdir tar crosses over, into a fresh sandbox. | `modalhost.verify` writes `/in/snapshot.tar` into a new sandbox |
| T3 | Reward forged by code inside the verifier | **Met for the pilot tasks.** The harness pattern applies: uid 65534, `timeout -s KILL`. Re-verifying top results: **built** (Admin, `POST /api/env/competitions/{id}/reverify`; the harnesses draw fresh random cases each run; the lower reward stands, marked on the standings). | gyms CI wrong-answer checks; harbor spike; `test_top_results_are_verified_again_and_the_lower_reward_stands` |
| T4 | Snapshot attacks | **Archive validation met and unit-tested; extraction in live sandboxes not re-checked.** `snapshot.normalize` / `safe_members` runs on the board for both upload paths and again before every extraction. Since 9 Dec it also checks the symlink graph, duplicate names, NUL and path bounds (see below). The 16 MiB cap is checked in the sandbox before reading. How Docker and Modal extract an accepted snapshot was not re-verified in that pass. | `tests/test_envtasks.py`; `tests/test_snapshot_links.py`; `test_save_uploads_then_ends_the_sandbox_and_too_big_keeps_it` |
| T5 | Snapshot taken with a trojaned `tar` | **Accepted, changed.** The tar runs in the participant's own sandbox, so they can replace it. That only changes *their own* snapshot, which is then normalized and verified fresh. It cannot touch the verifier, the tests or anyone else. Same outcome as uploading any tar. | design note |
| T6 | Escape to the host | **Met for Modal.** gVisor; no secrets, volumes or GPU in workspace sandboxes; hard `timeout`; `idle_timeout`. No public sessions on plain Docker (local mode runs on the participant's own machine). | `test_a_workspace_sandbox_is_locked_down_and_bounded`; `session_check.py` |
| T7 | Docker socket exposure | **Met.** The Modal host has no Docker. Spark task-host mode remains opt-in and admin-only. | ADR D1 |
| T8 | Malicious or careless author | **Met.** Images built by CI from reviewed PRs, pinned by digest; Modal refuses unpinned images. | `image_for(where="modal")`; gyms CI |
| T9 | Host fakes results | **Met.** Only admin hosts give `trusted_worker`. Only an admin's machine may claim `remote_sessions` or a wake link. | `test_a_members_machine_cannot_claim_to_run_workspaces` |
| T10 | Stale or duplicate results | **Met.** Lease fencing, idempotency keys, one save job per Submit, the first result stands. | `test_a_browser_workspace_from_start_to_a_verified_submission` |
| T11 | Infra failure scored as zero | **Met.** Failed starts or saves are `fault=infra` or retriable; Modal errors become `infra_error`. | `test_idle_wall_clock_and_a_start_nobody_took` |
| T12 | Cross-tenant access | **Met.** Session reads go through the roster. The terminal link is returned only to readers, only while the session is open. | `test_envtasks_rosters.py`; remote tests |
| T13 | Cost abuse | **Met (new caps).** 2 open sessions per person; 10 browser workspaces per person per day and 100 per board; **40 submissions per person per day and 400 per board** (added in this change); workspaces end 5 min after the last terminal closes; host on demand only. **Daily dollar fuse built**: the host reports each sandbox's seconds, the board prices them at Modal's sandbox rates (`envtasks/spend.py`) and pauses new browser workspaces at `GYMHUB_DAILY_MODAL_USD` (default $3) until 00:00 UTC. Modal's own account limit is still for Yury to set. | `test_daily_limits`, `test_daily_verification_cap`, `test_modal_spend_is_estimated_per_day_and_pauses_new_workspaces` |
| T14 | Credential leaks | **Met.** No secrets in workspace or verify sandboxes. The host's worker token lives in a Modal Dict, never in a sandbox. Verifier output is shown only when the task opts in. | `verify_job` `show_verifier_log` |
| T15 | Private tasks in standings | **Met** for public task versions (M2 competitions). | competitions tests |
| T16 | Rosters lie about AI | **Accepted**, shown as declared. | UI copy |
| T17 | Terminal hijack or replay | **Met with a bearer link.** The 128-bit path is the key, over TLS. It is shown only to the roster, hidden once the session ends, and dead once the sandbox ends. Residual risk: anyone the participant shares the link with (screen share, chat) gets their workspace. That costs no one else anything, since it is their sandbox and the clock still runs. Modal connect tokens (header auth) don't fit a browser frame. | `session_check.py` (wrong path 404, link dead after stop) |
| T18 | Stolen agent token | **Met.** Scoped, ≤7 days, revocable; remote sessions count against the owner's caps. | `agent-api.md`; rosters tests |
| T19 | Roster abuse | **Met.** | rosters tests |

### New threats from the Modal design

| # | Threat | Status | Where |
|---|---|---|---|
| T20 | Network egress from a workspace (abuse, exfiltration of what the participant brought) | **Met for TCP and HTTPS.** An `outbound_policy` blocks every route. **DNS still resolves** (measured in the spike); the session check now records it. DNS tunnelling only lets a participant move their own data out. Accepted for the pilot, revisit for public. | `session_check.py` `outbound_blocked`, `dns` |
| T21 | The wake endpoint is abused to burn Modal time | **Met.** It needs a key that only the board sees, and does nothing while a drain is running. The drain runs on 1/8 core with at most one container. | `deploy/modal/taskhost.py` `wake` |
| T22 | Someone with Modal workspace access (Yury's account) | **Trusted, as an admin.** The Modal Dict holds the host's worker token. Removing the worker on the board cuts it off. | `taskhost.py` |
| T23 | An orphaned sandbox keeps billing | **Met.** Hard `timeout` = wall clock + 30 s and `idle_timeout` = 5 min on every workspace; terminate on Submit or Give up; the host reports workspaces that ended on their own. | remote tests; `session_check.py` `stop`, `idle_ended` |

## Snapshot archive hardening (9 Dec 2026, C5)

Scope: archive validation in `gymhub/envtasks/snapshot.py`, team merge rejection handling, and the red-team harness. This is a
bounded, local check of what the validator accepts. It does not show how an accepted snapshot behaves
once Docker or Modal extracts it.

**Gap.** Before this change `normalize` and `safe_members` checked each symlink on its own, lexically.
A chain of links that each look harmless (one link that goes up a level, a second that uses `..`
through it) could point outside the extraction folder. A member stored beneath a symlink could be
written through it. Two members with the same name were both kept, so the archive's order decided
which won. A PAX name or link target containing NUL was accepted.

**Change.** Every member's stored name and link target are first checked as stored, before `normpath`
can drop a component. They may not contain NUL, may not exceed `MAX_PATH_BYTES` (4095 bytes) and may
not be more than `MAX_PATH_DEPTH` (256) components deep. One check, `_check_tree`, then runs on the
normalized members in `normalize` (incoming archives) and on the stored members in `safe_members`
(before any extraction, without trusting that `normalize` produced them). It:
- refuses two members with the same normalized name (including `./a` next to `a`, and a name that only
  collides after `strip`);
- refuses any member whose ancestor is a symlink or a regular file. This is one sorted pass over the
  names, not a per-member walk of every ancestor;
- resolves every link target one component at a time through the archive's other links, applying `..`
  only to an already resolved (link-free) path. It refuses absolute or empty targets, any step above
  the workspace root, a resolution that uses more than `MAX_LINK_HOPS` (40) symlinks counting the link
  itself (cycles), and a resolved path deeper or longer than the limits above;
- charges every target's components to a per-snapshot budget (`MAX_LINK_STEPS`, 1,000,000) *before*
  they are split and queued, so a self-referencing target cannot grow the queue past the budget.

`safe_members` also requires names in normalized form (no `./`, `..`, `//`, trailing `/`) and at most
`MAX_FILES` members. Links that stay inside are kept, including chains and dangling links (`lib64 ->
lib`, `node_modules/.bin/x -> ../x/cli.js`). Output is still deterministic, and the public functions
and their signatures are unchanged.

Team merges validate the combined tree before claiming a verifier check. If two valid branches combine
into an invalid tree, that merge becomes `error` without spending a check or blocking later merges.
`tests/test_snapshot_merge_queue.py` covers both symlink and regular-file ancestors.

**Red-team harness (`examples/redteam/verifier_redteam.py`).**
- **Empty selections:** it exits 2 when nothing is selected (no arguments, or `--all` with no tasks),
  instead of passing without checking anything. `--all` covers only the `terminal` and `teams` gyms.
- **Visible markers:** the shell probe silences only each failing command, so its success markers reach
  the verifier log. A reward write, a test read or a test write each print a marker that `check()`
  detects.
- **Literal paths:** the probe's paths and the workspace folder are shell-quoted, so they are never
  interpreted as shell syntax.

**Evidence from this pass (local unit tests, no Docker).**
- `tests/test_snapshot_links.py` covers:
  - escaping chains and cycles;
  - exactly 40 and 41 symlinks;
  - the step budget, charged before expansion;
  - name, target and resolved-path bounds, at the limit and one over;
  - NUL in PAX names and targets;
  - members beneath links and files;
  - duplicates and non-normalized stored names;
  - legitimate links and chains, which are kept and give deterministic output.

  Hostile cases are checked through both `normalize` and `safe_members`.
- `tests/test_redteam_harness.py`: empty, malformed and over-broad selections fail or are narrowed. The
  shell and Python probes, run against temporary folders (including one whose name holds spaces and
  shell metacharacters), emit detectable markers when they succeed and stay silent when they fail.
- `tests/test_envtasks*.py` still pass.

**Not verified by this pass.** The harness's Docker scenarios were not re-run, and this review makes no
claim about their results. Docker, Modal and GPU behaviour, extraction by the real `tar` in a sandbox,
and live sandbox isolation remain unverified by it. The independent review in item 1 below is still
required.

## Open before the pilot (M3)

1. **Independent review** (threat model gate for public execution). Someone other than the
   implementer reads `gymhub/envtasks/`, `deploy/modal/` and this document, and tries to break a staging
   workspace. Yury picks the reviewer.
2. **A dollar fuse.** The board's daily estimate and `GYMHUB_DAILY_MODAL_USD` are built. Still open: Yury
   sets the Modal workspace's own spending limit (Modal settings), above the board's daily limit times 30.
3. ~~Re-verify top results~~: built. An admin runs it before a week's standings are announced
   ([runbooks.md](runbooks.md), [pilot.md](pilot.md)).
4. **DNS** inside workspaces: block it, or accept it for the pilot (it is the participant's own data).
5. **A human browser session on staging** (Yury), and the same flow for an invited pilot user.
6. **Teams and swarms (M2.5)** are designed in their own thread. Each new route there needs the T12 and
   T18 checks above.

## How to re-run the evidence

- `python -m pytest -q tests/test_envtasks*.py`: board and host behaviour with a fake Modal.
- The "Modal spike" workflow runs `session_check.py` on real Modal: terminal, wrong path, egress, DNS,
  save, stop, idle.
- The "Modal agent end to end" workflow runs `agent_e2e.py`: a scripted agent with a team token solves
  `terminal/log_report` through the API only (reward 1, trusted), and an untouched workspace scores 0.
- `python examples/redteam/verifier_redteam.py --all` (local Docker only, no Modal): for every task in
  `gyms/terminal` and `gyms/teams`, the real Docker verifier scores the reference (passes), the starter,
  workspaces whose every Python and shell file (plus `sitecustomize`, `usercustomize`, `conftest`) tries to
  write the reward files and read or change `/tests`, and the reference with that payload. It also checks
  that snapshots whose symlinks leave the workspace only through each other are refused. Claude reported an independent
  Docker run on 9 Dec 2026 (RFC 001 C5): 19 tasks × 6 scenarios. That run predates the marker and
  selection corrections above; it is historical evidence, not validation of the corrected harness.

## Earlier independent review notes (C5, Claude, 9 Dec 2026)

- **T3 needs a fresh harness run.** Claude reported the expected outcomes for all 19 tasks. The original
  shell probe suppressed success markers, so the corrected harness must be re-run before treating
  that result as evidence that all probes failed to read or write protected paths.
- **T4, fixed here.** `snapshot.normalize` and `safe_members` checked each symlink by its own name only.
  They now resolve symlinks through each other, the way the kernel does, and refuse members stored under a
  symlink. Ordinary links (`lib64 -> lib`, `node_modules/.bin`) are kept.
- **Open: tar implementations.** The verifier extracts with the image's own `tar`. GNU tar delays links that
  contain `..`. Other tars (busybox in Alpine-based images, which imported benchmarks may use) are not
  covered by this check. Snapshot validation, not the image's tar, should be the boundary. The fix above
  makes it one.
- **Open: verifier errors a participant can cause.** A snapshot that the image's `tar` cannot extract ends as
  `verifier_error` ("never a user failure"). Before benchmark editions count denominators (C1), decide
  whether an attempt that ends in a verifier error the participant caused counts as an attempt.
- **Nit: tests reach the network.** `tests/test_envtasks_remote.py` uses a wake URL shaped like the real
  staging host, and some tests make real HTTPS calls to it (a wrong key, so nothing wakes). Use a reserved
  name such as `*.invalid`, or stub the call.
