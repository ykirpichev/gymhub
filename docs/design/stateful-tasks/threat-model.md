# Threat model: environment tasks (RFC 001, workstream G)

Status: M0 draft, 6 Dec 2026. Scope: sessions, snapshots, verification, results and standings for
environment tasks ([adr.md](adr.md)). Existing gyms keep their own model (`docs/self-hosting.md`,
`SECURITY.md`, `docs/design/worker-v2.md` §1).

## Assets

1. Private verifier material: `tests/`, `solution/`, hidden cases. Leaking them ends a task's value.
2. Integrity of results and standings (verified tier above all).
3. Task hosts: Yury's machines today (Spark, Jetson), later volunteers'. The host's Docker engine is
   root-equivalent.
4. Board credentials and budget: Firestore quota, GCS, Cloud Run, the AI cap, worker tokens.
5. Participants' data: snapshots, identities, roster membership, agent declarations.

## Actors

| Actor | Trust | Can |
|---|---|---|
| Participant (human or agent) | untrusted | run anything in their session container; submit any snapshot; call the API with their token |
| Agent client | untrusted, scoped | the same, with a short-lived token for one entrant |
| Task author | semi-trusted (reviewed) | write tests, Dockerfiles, reward logic; mistakes are likely, malice possible |
| Task-host owner | trusted for their own runs only | read everything on their machine: snapshots, tests, results before upload |
| Other tenants | untrusted | try to reach another session, snapshot or result |
| Board operator (admin) | trusted | everything |

## Threats and mitigations

| # | Threat | Mitigation (M1 unless noted) | Evidence / test |
|---|---|---|---|
| T1 | Participant reads the tests or the solution | `environment_mode = "separate"` required; tests copied only into the verifier container; `solution/` never leaves the package's private part; the browser API never returns `verifier_ref` | `harbor.validate` refuses `shared`; spike scenario `tamper-outside-workspace` |
| T2 | Participant forges the reward by writing `/logs/verifier/*` from the session | Only the workspace (`/app`) crosses into verification, via a snapshot; the verifier container is fresh | spike `tamper-outside-workspace`: reward 0 |
| T3 | **Participant code forges the reward inside the verifier** (imports run in the test process: `atexit`, monkeypatching, `os._exit(0)`) | Authoring rule: the process that writes the reward never imports participant code; participant code runs in a separate process as uid 65534 that cannot read `/tests` or write `/logs/verifier`; hidden randomized cases. Lint in M1: flag tests that `import` from the workspace in `test.sh`'s own interpreter. Re-verify top results with fresh random cases (M3). | spike `forge-reward-from-solution-code`: with tests that import `/app` in the reward-writing process (the spike's first version) the forge **scored 1**; with the harness pattern it scores 0. Harbor's own template (`pytest ... && echo 1`) is open to the same class: `os._exit(0)` on import makes pytest exit 0 |
| T4 | Snapshot attacks: path traversal, symlinks out, device files, zip bombs, huge files | `snapshot.normalize` and `safe_members`: relative regular files, folders and in-tree symlinks only; 64 MiB and 20,000 files; deterministic bytes | `tests/test_envtasks.py` snapshot tests |
| T5 | Snapshot taken with the participant's own tools (a trojaned `tar`) | Snapshot through the Docker daemon (`docker cp`) after `docker pause` | spike `take_snapshot` |
| T6 | Container escape to the task host | No socket, no host mounts, `--cap-drop ALL`, `no-new-privileges`, no network, pids/CPU/memory limits, gVisor (`--runtime runsc`) where installed; pilot only for invited users; **no public sessions on plain Docker** | gate for M3 |
| T7 | The task host's Docker socket is exposed through the worker | Socket only in the worker container in opt-in task-host mode, on the owner's own machine; never in participant or verifier containers; the worker container itself runs no participant code | ADR D1 |
| T8 | Malicious or careless task author: Dockerfile that downloads at build, `network_mode = public`, secrets in images, reward logic that is wrong | Images built only by trusted CI from reviewed PRs, pinned by digest; `no-network` required; starter fails, reference passes, one plausible wrong answer fails, in CI; Harbor conformance (`oracle`, `nop`) in CI | M1 importer |
| T9 | Malicious task-host owner fakes results or leaks tests | Only admin-owned hosts produce `trusted_worker` results (`leaderboard.trusted` rule); volunteer hosts give `self_reported`; no high-stakes verification on volunteer hosts | `Result.rankable` test |
| T10 | Stale or duplicate results (retry, lost lease, two workers) | Lease fencing (`lease_id`, as `jobs/` does); deterministic `submission_id` from session and idempotency key; one result per submission; lost verifier lease re-verifies the same snapshot | state machine tests |
| T11 | Infrastructure failure scored as zero | `fault = infra`, `status = infra_error | verifier_error`, `reward = null`; such results never rank | contract tests |
| T12 | Cross-tenant access to sessions, snapshots, results | Every session/submission/result read checks the frozen roster (`service.may_read`/`may_write`) or admin; an agent token reads only its own team's sessions; snapshot blob keys are content hashes but only served through an authorized route | M1 + M2 API tests (`test_envtasks_rosters.py`) |
| T13 | Cost abuse: many sessions, long sessions, huge snapshots, verification storms | Quotas before admission: 2 concurrent sessions per user, daily verification cap, snapshot size cap; the existing daily fuse and kill switch (`guard.py`); local sessions cost us nothing | M1 |
| T14 | Credential leaks: API keys in workspaces, logs or images | No credentials in session env; agent model calls stay in the participant's own client; verifier output redacted and size-capped before storage | M1 |
| T15 | Private gyms or tasks leak through standings or public artifacts | Standings only for competitions over public task versions; private task versions never listed | M2 |
| T16 | Self-declared rosters lie about AI use | Shown as declared; verified execution proves only that the snapshot passes, never the absence of AI help (RFC 001 §5) | UI copy |
| T17 | Terminal relay (M2) hijack or replay | Per-session short-lived relay tokens, bound to user and session; worker connects outbound; no inbound ports on hosts | M2 |
| T18 | A leaked or stolen agent token | `ga_` tokens: one agent on one team, 7 days at most (24 h default), hash stored, shown once; only the session routes accept them (no rosters, tokens, settings, gyms, admin); revoke, removing the agent or archiving the team stops them (30 s cache across instances); runs count against the owner's quota | M2 (`agent-api.md`) |
| T19 | Roster abuse: joining a team uninvited, exposing members | Single-use hashed invite codes, 7 days; only the owner edits; standings and outsiders get `rosters.public_roster` (counts, team name, declared agents; no uids, emails or people's names) | M2 |

## Residual risks the pilot accepts

- Docker without gVisor is not a strong boundary against a determined attacker with a kernel exploit:
  acceptable only for invited users on hosts Yury owns.
- A local session's work cannot be observed: local results are practice unless verified on a trusted
  host, and even then they say nothing about how the work was done.
- Task authors are trusted after review; a wrong test can mis-score until fixed (task versions are
  immutable, so a fix is a new version; old results stay attached to the old one).

## Gates

- **Remote beta (M2):** T6, T7, T12, T13, T17 implemented and tested; cleanup on cancel, timeout, worker
  restart verified; gVisor on the task host if it runs on Spark/Jetson.
- **Public interactive execution:** a sandbox provider or Cloud Run Jobs (gVisor), egress allowlists,
  abuse controls, and an independent review. Not before M3.
