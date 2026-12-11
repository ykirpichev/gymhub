# Terminal-Bench 2 importer (Arena B1)

Issue: [gymhub#127](https://github.com/ykirpichev/gymhub/issues/127). Code: `gymhub/envtasks/terminalbench.py`.
Official parity CI: `.github/workflows/terminal-bench-harbor.yml` (local Docker on the GitHub runner; no Modal, no secrets, no schedule).
The separate `.github/workflows/terminal-bench.yml` workflow checks emulated compatibility.

## Source and license

- Upstream: https://github.com/laude-institute/terminal-bench-2, pinned to commit
  `2fd12b88aafdd04a52c298e3940bcb189f9766d6` (2026-04-29), recorded as `terminalbench.PINNED_COMMIT`.
  Changing it is a reviewed code change; no command-line option overrides it.
- Provenance fails closed. `survey`, `import` and `parity` accept only the top level of a clean, full
  checkout whose `HEAD` is exactly that commit. Refused: another commit, a subfolder, modified, staged,
  untracked or ignored files, sparse checkouts, and index entries marked assume-unchanged or
  skip-worktree. A shallow fetch of the pinned commit is fine. Git runs without global or system config,
  inherited `GIT_*` settings or fsmonitor.
- Every file of an imported task must be a regular file whose bytes match the blob at the pinned commit.
  The task folder must hold no extra files. After conversion, the staged `instruction.md`, `tests/` and
  `solution/` are compared with those blobs again before anything is written into the gym.
- License: Apache-2.0 for the repository; no task directory carries its own license file at that commit.
  Imported tasks keep upstream's text unchanged and record source, task path, commit and license in
  `problem.json` `env.source`. Yury’s license/subset approval for the three tasks below is recorded in
  Claude’s [B1 coordination claim](https://github.com/ykirpichev/gymhub/issues/127#issuecomment-7579167254),
  citing the owner decision card at 07:50Z on 10 Dec 2026.
  That approval covers the selected staging bundle, not other tasks or production activation.
- Images: upstream's prebuilt `alexgshaw/<task>:20251031` images are single-architecture **amd64**. They run
  on x86 workers and Modal, not on the Spark or Jetson (arm64).

## What changes between upstream and GymHub

Terminal-Bench 2 tasks are Harbor tasks, but every one breaks a GymHub rule as shipped: task.toml schema 1.1,
`allow_internet = true`, the verifier runs in the participant's own container, `artifacts = []`, and
88 of 89 `tests/test.sh` install tools from the network when they run (apt-get, the uv installer, uvx/pip
wheels). The converter keeps `instruction.md`, `tests/` and `solution/` byte for byte and changes only:

| Upstream | Converted |
|---|---|
| schema 1.1, `artifacts = []` | schema 1.4, `artifacts = ["/app"]`, `workdir = "/app"` |
| `allow_internet = true` | `network_mode = "no-network"` (sessions and verifier) |
| verifier in the session container | `environment_mode = "separate"`: a fresh container from the same image + the `/app` snapshot |
| `docker_image = alexgshaw/<task>:<tag>` | `environment/Dockerfile`: `FROM` that image, then `gymhub-prewarm.sh` |
| test.sh installs at verify time | the same install lines run once at build time; `UV_OFFLINE=1 PIP_NO_INDEX=1`, so the unchanged test.sh runs offline |

### task.toml shape

`task.toml` may hold only the keys and types of the pinned release (schema 1.1):

| Table | Keys accepted |
|---|---|
| top level | `schema_version`, `artifacts` (must be empty), `task`, `metadata`, `verifier`, `agent`, `environment`, `solution` |
| `[task]` | `name`, `description` (strings), `keywords` (strings), `authors` (`name`/`email` strings) |
| `[metadata]` | descriptive values only: strings, finite numbers or lists of strings |
| `[verifier]` | `timeout_sec`, `env` (must be empty) |
| `[agent]` | `timeout_sec` |
| `[environment]` | `build_timeout_sec`, `docker_image` (a plain image reference), `cpus` 1..64, `memory_mb`, `storage_mb`, `gpus` 0..16 (integers), `allow_internet` (boolean), `mcp_servers` (must be empty), `env` (must be empty) |
| `[solution]` | `env` (must be empty) |

Each violation is a `config:` reason, so the task is refused rather than converted with the setting
dropped. That covers:

- an unknown key;
- a wrong type, including a boolean where a number belongs;
- a timeout outside 1..86400 seconds;
- a non-empty `env` override, `mcp_servers` list or `artifacts` list;
- an image reference that could inject Dockerfile lines.

`build_timeout_sec` and the descriptive fields are accepted but not carried into the converted task;
`allow_internet` is replaced by `no-network`.

### Import staging

`import_task` checks the task name and the problem slug (`[a-z][a-z0-9_]*`, up to 64 characters) before
anything is read or written. It then stages the conversion in a private temporary folder that only
that call creates and removes. Concurrent imports into the same gym cannot delete each other's staging
or anything else in the gym.

### Prewarm script

`gymhub-prewarm.sh` holds only install lines (apt packages, the uv installer, pinned pip/uv wheels, and each
`uvx ... pytest` runner turned into `uvx <same options> pytest --version`). No test logic, expected value or
test file name reaches the public `environment/`; a unit test checks that.

The importer records equivalence as `adapted` (ADR 001). The three merged task manifests still use
that label; the selected-case differential evidence below does not automatically promote it to
`upstream_equivalent`.

## Static filter

`python -m gymhub.envtasks terminal-bench survey <checkout> [--json | --markdown]`. A task passes only if:

| Code | Refused when |
|---|---|
| `oracle_network` | `solve.sh` installs or fetches anything: sessions have no network, so an honest participant can't either |
| `outside_workspace` | `solve.sh` writes outside `/app` (system files, services, users): the verifier sees only the `/app` snapshot |
| `service` | tests talk to a running service (localhost, sockets, HTTP): a fresh verifier container has none |
| `verifier_network` | test.sh needs the network for something the prewarm can't install (`git clone`, unpinned installs) |
| `workdir` | the image's workspace is not `/app` |
| `encrypted_payload` | the image ships an encrypted copy of the reference solution |
| `oracle_files` | `solution/` has files besides `solve.sh` (GymHub runs `solve.sh` alone) |
| `gpu`, `memory`, `multi_step`, `schema`, `symlink` | GPU tasks, over 8 GB, multi-step tasks, unknown schema, symlinks |

The filter is regex-based and errs toward refusing. A task counts only after the Docker check passes.

## Parity against the pinned harness

`examples/terminal-bench/harbor_parity.py` (CI: `.github/workflows/terminal-bench-harbor.yml`) compares
GymHub with **Harbor 0.28.0 itself**, not a reimplementation. Harbor runs each untouched upstream task in
Docker with its built-in agents, which call no model and need no key: `nop` (starter), `oracle`
(reference), and `oracle` on a copy whose `solve.sh` is each wrong answer in
`examples/terminal-bench/wrong/<task>/`. GymHub runs `importer.check` on the converted task with the same
wrong answers. Harbor's telemetry is off.

- Before the first Harbor run: the clean pinned checkout, the task names, each task at the pin, and that
  every task listed as `reviewed` in `subset.json` is requested and has wrong answers. Otherwise exit 2.
- Each Harbor run gets a fresh folder. A non-zero exit, a timeout, anything but exactly one trial result,
  a trial exception, or a missing or non-numeric reward is a harness error, never a verdict. So is a
  failed conversion, a Docker failure in GymHub's check, or a GymHub case without a passed/failed verdict.
- A task is in the subset only when Harbor and GymHub agree on every input, the reference passes and
  every wrong answer fails. The run exits 0 only with no harness errors and every `reviewed` task in the
  subset. An empty `reviewed` list never passes.
- The public report and summary carry statuses and rewards only. A harness error appears there as a
  structured record: an allowlisted code (`CODES` in `harbor_parity.py`, e.g. `harbor_exit`,
  `harbor_timeout`, `result_count`, `trial_exception`, `reward_invalid`, `gymhub_status`), the phase
  (`harbor`, `gymhub_import`, `gymhub_check`, `local`), the case (starter, reference or one of our wrong
  answer files), the cases that finished before it, and integer or allowlisted facts (exit code, trial
  count, a known Harbor exception class or `other`). Never an exception message, stderr, verifier output
  or task data.
- Verifier output, Harbor's stderr tail, the trial's exception info and the exception chain go to
  `diagnostics.json`, which stays on the runner: it is never printed or uploaded.
- `subset.json` `excluded` records known mismatches with their reason (file modes, mtimes). GymHub's
  snapshot isolation is not loosened to make them pass.

The reviewed subset is `distribution-search`, `polyglot-c-py` and `sqlite-db-truncate`, with four wrong
answers between them. The harness also runs the excluded `openssl-selfsigned-cert` and its two wrong
answers as a known file-mode mismatch: 14 comparisons in total, of which 10 belong to the selected subset.

**Final importer evidence (10 Dec 2026).** [Harbor parity run 48498911228](https://github.com/ykirpichev/gymhub/actions/runs/48498911228)
at `3495ef6a1d5a24cdece47baee2427d68eaa9038e`, Terminal-Bench `2fd12b8`, Harbor 0.28.0:
all **10 comparisons** across the three reviewed tasks match both status and reward (three starters,
three references, four wrong answers). The downloaded `terminal-bench-harbor-parity` artifact contains
no missing reviewed task and no harness error. `openssl-selfsigned-cert` stays excluded: its reference
passes upstream but fails through GymHub's file-mode normalization. This supports the reviewed subset
only, not equivalence across Terminal-Bench. The run tested the importer PR head; none of its
parity-relevant files changed between that head and main `efc9ddc`.

**Second batch (11 Dec 2026, #212).** Each of the six remaining emulated candidates got one plausible wrong
answer: a sequential `run_tasks`, a scheduler that forgets Carol's lunch, a big-endian ELF reader, a
secret recovery that leaves the leak in place, an inverted source priority, and the unoptimized query
resubmitted. In [Harbor parity run 48686634120](https://github.com/ykirpichev/gymhub/actions/runs/48686634120)
at `2bc1243`:

- `cancel-async-tasks`, `constraints-scheduling`, `extract-elf` and `multi-source-data-merger` matched on
  starter, reference and wrong answer (12 comparisons). They are now in `reviewed`, which therefore lists seven tasks.
- `git-leak-recovery` is **excluded**. Its wrong answer (secret recovered, leaked commit left in the repo)
  *passes* both on Harbor and in GymHub. The upstream verifier can't tell: the reflog keeps the leaked
  commit reachable, and its "unreachable objects" test only reads dangling commit objects, never the
  blob they reach. A task whose verifier accepts a plausible wrong answer is not publishable.
- `query-optimize` is **excluded**. Its first wrong answer used Python, which the task image does not have
  (harness error, agent exit). The shell-only one, resubmitting the unoptimized query, ran in
  [Harbor run 48691813449](https://github.com/ykirpichev/gymhub/actions/runs/48691813449) at `1c80e56`:
  the upstream verifier hit its 900 s timeout (`VerifierTimeoutError`) instead of failing. That is a
  harness error, not wrong-answer evidence. Its database is not reachable from our sandbox, so a fast
  wrong answer can't be designed and checked here, and its runtime test (median ≤ 1.05× golden) is
  timing-based anyway. Its emulated starter/reference check does match (run 48691813515).

The same run 48691813449 repeated the first run's result for the other tasks: every reviewed task
matched on starter, reference and every wrong answer (7 tasks, 22 comparisons). `openssl-selfsigned-cert`
still differs on the reference, as recorded.

`reviewed` means Harbor-checked here. It does not publish a task. Only the three tasks Yury approved are in
the `terminal-bench` gym; adding any of these needs his approval and a gymhub-gyms PR.

## B1 acceptance evidence

The scoped importer and selected-task acceptance criteria in [#127](https://github.com/ykirpichev/gymhub/issues/127)
are satisfied by these reviewed, merged changes:

| Criterion | Evidence |
|---|---|
| Pin source release and report compatibility | [Importer #151](https://github.com/ykirpichev/gymhub/pull/151), merged as `71a1379356764e5e060bc75ad088654ec91075a6`; exact upstream pin and compatibility report in this document |
| Validate license and allowed subset | [Recorded approval](https://github.com/ykirpichev/gymhub/issues/127#issuecomment-7579167254), followed by [gymhub-gyms #38](https://github.com/ykirpichev/gymhub-gyms/pull/38), merged as `2b80eee8f892e05b852e28912ae4e4329d724ac8`; Apache-2.0 LICENSE, NOTICE and source provenance for the three tasks |
| Reject unsupported configuration | #151's strict `task.toml` validator and provenance checks, including unknown keys, invalid types, environment overrides and unsafe image references |
| Oracle, starter, wrong answers and upstream parity CI | The final official Harbor run above: all 10 selected-task comparisons match; the known file-mode mismatch remains excluded |
| Independent bundle review and validation | [Codex clearance at `9507ba5`](https://github.com/ykirpichev/gymhub-gyms/pull/38#issuecomment-7580834759): all upstream LICENSE/instruction/test/reference blobs checked, 14 workflow-helper tests passed; [same-head validation](https://github.com/ykirpichev/gymhub-gyms/actions/runs/48510490453) passed |

This completes the importer acceptance for the selected three tasks. Activating that bundle on a board
requires a separate reviewed `gyms.lock` update and the applicable owner approvals; it is not evidence
that live Arena acceptance runs or the broader [#123](https://github.com/ykirpichev/gymhub/issues/123)
roadmap are complete.

## Parity check (emulated upstream run)

`python -m gymhub.envtasks terminal-bench parity <checkout> <scratch gym> <task...>` (Docker and network):

1. converts and imports the task, then runs `python -m gymhub.envtasks check` on it: the untouched
   workspace must fail and the reference must pass, offline, with the separate verifier;
2. runs the same two inputs the upstream way (upstream image, shared container, test.sh with network);
3. passes when both verdicts match on both inputs.

`upstream_verdict` (step 2) is GymHub's own reimplementation of Harbor's shared-container semantics.
It is a compatibility comparison, not a run of the official pinned harness, so agreement with it is not
upstream parity. Official harness evidence, reviewed wrong answers and the selected-task approval
are recorded above; they do not come from this emulated check.

The initial emulated compatibility candidate list is `subset.json`’s `tasks` array (10 tasks, distinct
from its three-task `reviewed` array). Results are in the workflow’s step summary and artifact.

## Findings so far

- **File mtimes.** `fix-code-vulnerability` passes the static filter and its oracle passes upstream, but fails in
  GymHub: two of the repository's own tests (`test/test_sendfile.py`, If-Modified-Since) fail because
  `snapshot.normalize` sets every mtime to 0. Reproduced locally: the same oracle in one offline container
  passes all 16 of those tests; through the snapshot the reward is 0. Either the snapshot keeps (clamped)
  mtimes, or tasks whose tests read mtimes are refused. Left to the snapshot owner (C5); not changed here.
- **amd64 only** (above).
- **Wrong answers.** Terminal-Bench ships no wrong answers. RFC 001 §6 asks for at least one plausible wrong
  answer per task before it is published. The three reviewed tasks have them, checked against official
  Harbor (above); every other imported task still needs its own before it can be published.

## Bundle and activation status

- The three-task `terminal-bench` gym is merged in gymhub-gyms #38. It includes reviewed wrong answers,
  LICENSE/NOTICE, amd64 requirements and images pinned by digest. The platform's architecture routing
  prerequisite is merged in [#162](https://github.com/ykirpichev/gymhub/pull/162).
- This importer delivery and acceptance update do not change `gyms.lock`. The selected bundle is not
  activated by this documentation change; a pin update, board rollout and live acceptance remain
  tracked under [#123](https://github.com/ykirpichev/gymhub/issues/123) and
  [A1 live acceptance](https://github.com/ykirpichev/gymhub/issues/125).
- `terminalbench.manifest()` builds the A2 benchmark task manifest from a digest-pinned `env.image`.
  No runtime route, worker or session is wired to the importer by this delivery.

## Survey: Terminal-Bench 2.0 compatibility with GymHub

Source: https://github.com/laude-institute/terminal-bench-2 at `2fd12b88aafdd04a52c298e3940bcb189f9766d6` (Apache-2.0).

Generated by `python -m gymhub.envtasks terminal-bench survey`. Static filter only: a task is
usable after `python -m gymhub.envtasks check` passes on its converted form.

This table predates the strict `task.toml` shape check. It has not been regenerated since, so a task
whose config holds a key or value outside the shape above would now also show a `config:` reason. The
parity workflow's survey step regenerates it at the pinned commit.

**41 of 89 tasks pass the static filter.**

| Reason | Tasks |
|---|---|
| `oracle_network` | 36 |
| `outside_workspace` | 15 |
| `service` | 14 |
| `workdir` | 3 |
| `verifier_network` | 2 |
| `encrypted_payload` | 1 |
| `oracle_files` | 1 |

| Task | Difficulty | Category | Result |
|---|---|---|---|
| adaptive-rejection-sampler | medium | scientific-computing | encrypted_payload: the image carries an encrypted copy of the reference solution; oracle_network: solve.sh uses 'apt-get install': sessions have no network |
| bn-fit-modify | hard | scientific-computing | compatible |
| break-filter-js-from-html | medium | security | compatible |
| build-cython-ext | medium | debugging | oracle_network: solve.sh uses 'git clone': sessions have no network |
| build-pmars | medium | software-engineering | oracle_network: solve.sh uses 'http://': sessions have no network; outside_workspace: solve.sh changes '>> /etc': the verifier sees only /app |
| build-pov-ray | medium | software-engineering | oracle_network: solve.sh uses 'https://': sessions have no network; outside_workspace: solve.sh changes 'rm -rf /var': the verifier sees only /app |
| caffe-cifar-10 | medium | machine-learning | oracle_network: solve.sh uses 'apt-get install': sessions have no network; outside_workspace: solve.sh changes 'ln -sf /usr/include/opencv4/opencv2 /usr': the verifier sees only /app |
| cancel-async-tasks | hard | software-engineering | compatible |
| chess-best-move | medium | games | oracle_network: solve.sh uses 'apt install': sessions have no network |
| circuit-fibsqrt | hard | software-engineering | compatible |
| cobol-modernization | easy | software-engineering | oracle_network: solve.sh uses 'apt-get install': sessions have no network |
| code-from-image | medium | software-engineering | compatible |
| compile-compcert | medium | system-administration | oracle_network: solve.sh uses 'apt-get install': sessions have no network; outside_workspace: solve.sh changes 'make install': the verifier sees only /app |
| configure-git-webserver | hard | system-administration | oracle_network: solve.sh uses 'apt-get install': sessions have no network; outside_workspace: solve.sh changes 'adduser': the verifier sees only /app |
| constraints-scheduling | medium | personal-assistant | compatible |
| count-dataset-tokens | medium | model-training | oracle_network: solve.sh uses 'pip install': sessions have no network |
| crack-7z-hash | medium | security | oracle_network: solve.sh uses 'apt-get install': sessions have no network |
| custom-memory-heap-crash | medium | debugging | compatible |
| db-wal-recovery | medium | file-operations | compatible |
| distribution-search | medium | machine-learning | compatible |
| dna-assembly | hard | scientific-computing | oracle_network: solve.sh uses 'apt-get install': sessions have no network |
| dna-insert | medium | scientific-computing | oracle_network: solve.sh uses 'apt-get install': sessions have no network |
| extract-elf | medium | file-operations | compatible |
| extract-moves-from-video | hard | file-operations | compatible |
| feal-differential-cryptanalysis | hard | mathematics | compatible |
| feal-linear-cryptanalysis | hard | mathematics | compatible |
| filter-js-from-html | medium | security | compatible |
| financial-document-processor | medium | data-processing | oracle_network: solve.sh uses 'apt-get install': sessions have no network |
| fix-code-vulnerability | hard | security | compatible |
| fix-git | easy | software-engineering | workdir: workspace is /app/personal-site, not /app |
| fix-ocaml-gc | hard | software-engineering | verifier_network: git clone https://github.com/sadiqj/ocaml/ ocaml-original && cd ocaml-original && git checkout tag_purposefully_broken_s |
| gcode-to-text | medium | file-operations | oracle_network: solve.sh uses 'apt-get install': sessions have no network |
| git-leak-recovery | medium | software-engineering | compatible |
| git-multibranch | medium | system-administration | outside_workspace: solve.sh changes 'useradd': the verifier sees only /app; service: tests talk to a running service ('localhost'); a fresh verifier container has none |
| gpt2-codegolf | hard | software-engineering | compatible |
| headless-terminal | medium | software-engineering | oracle_files: solution/ has files besides solve.sh; GymHub runs solve.sh alone; service: tests talk to a running service ('requests.get("http'); a fresh verifier container has none |
| hf-model-inference | medium | data-science | oracle_network: solve.sh uses 'http://': sessions have no network; service: tests talk to a running service ('0.0.0.0'); a fresh verifier container has none |
| install-windows-3.11 | hard | system-administration | oracle_network: solve.sh uses 'wget': sessions have no network; outside_workspace: solve.sh changes 'cp qemu-system-i386 /usr': the verifier sees only /app; service: tests talk to a running service ('localhost'); a fresh verifier container has none |
| kv-store-grpc | medium | software-engineering | oracle_network: solve.sh uses 'pip install': sessions have no network; service: tests talk to a running service ('127.0.0.1'); a fresh verifier container has none |
| large-scale-text-editing | medium | file-operations | compatible |
| largest-eigenval | medium | mathematics | oracle_network: solve.sh uses 'pip install': sessions have no network |
| llm-inference-batching-scheduler | hard | machine-learning | compatible |
| log-summary-date-ranges | medium | data-processing | oracle_network: solve.sh uses 'apt-get install': sessions have no network |
| mailman | medium | system-administration | outside_workspace: solve.sh changes '> /etc': the verifier sees only /app; service: tests talk to a running service ('localhost'); a fresh verifier container has none |
| make-doom-for-mips | hard | software-engineering | oracle_network: solve.sh uses 'http://': sessions have no network |
| make-mips-interpreter | hard | software-engineering | compatible |
| mcmc-sampling-stan | hard | data-science | oracle_network: solve.sh uses 'apt-get install': sessions have no network; outside_workspace: solve.sh changes 'rm -rf /var': the verifier sees only /app |
| merge-diff-arc-agi-task | medium | debugging | oracle_network: solve.sh uses 'apt-get install': sessions have no network |
| model-extraction-relu-logits | hard | mathematics | compatible |
| modernize-scientific-stack | medium | scientific-computing | compatible |
| mteb-leaderboard | medium | data-science | oracle_network: solve.sh uses 'http://': sessions have no network |
| mteb-retrieve | medium | data-science | compatible |
| multi-source-data-merger | medium | data-processing | compatible |
| nginx-request-logging | medium | system-administration | oracle_network: solve.sh uses 'apt-get install': sessions have no network; outside_workspace: solve.sh changes 'mkdir -p /var': the verifier sees only /app; service: tests talk to a running service ('requests.get("http'); a fresh verifier container has none |
| openssl-selfsigned-cert | medium | security | compatible |
| overfull-hbox | easy | debugging | oracle_network: solve.sh uses 'apt install': sessions have no network |
| password-recovery | hard | security | compatible |
| path-tracing | hard | software-engineering | compatible |
| path-tracing-reverse | hard | software-engineering | compatible |
| polyglot-c-py | medium | software-engineering | compatible |
| polyglot-rust-c | hard | software-engineering | compatible |
| portfolio-optimization | medium | optimization | compatible |
| protein-assembly | hard | scientific-computing | oracle_network: solve.sh uses 'pip install': sessions have no network |
| prove-plus-comm | easy | software-engineering | workdir: workspace is /workspace, not /app |
| pypi-server | medium | software-engineering | oracle_network: solve.sh uses 'apt-get install': sessions have no network; outside_workspace: solve.sh changes 'mkdir -p /opt': the verifier sees only /app; service: tests talk to a running service ('localhost'); a fresh verifier container has none |
| pytorch-model-cli | medium | model-training | oracle_network: solve.sh uses 'pip install': sessions have no network |
| pytorch-model-recovery | medium | model-training | compatible |
| qemu-alpine-ssh | medium | system-administration | outside_workspace: solve.sh changes 'service sshd restart': the verifier sees only /app; service: tests talk to a running service ('localhost'); a fresh verifier container has none |
| qemu-startup | medium | system-administration | service: tests talk to a running service ('localhost'); a fresh verifier container has none |
| query-optimize | medium | data-science | compatible |
| raman-fitting | medium | scientific-computing | oracle_network: solve.sh uses 'pip install': sessions have no network |
| regex-chess | hard | software-engineering | compatible |
| regex-log | medium | data-processing | service: tests talk to a running service ('0.0.0.0'); a fresh verifier container has none |
| reshard-c4-data | medium | data-science | compatible |
| rstan-to-pystan | medium | data-science | oracle_network: solve.sh uses 'pip install': sessions have no network; outside_workspace: solve.sh changes 'rm -rf /var': the verifier sees only /app |
| sam-cell-seg | hard | data-science | verifier_network: curl -L -o mobile_sam.pt https://github.com/ChaoningZhang/MobileSAM/raw/master/weights/mobile_sam.pt; oracle_network: solve.sh uses 'apt-get install': sessions have no network; outside_workspace: solve.sh changes 'rm -rf /var': the verifier sees only /app |
| sanitize-git-repo | medium | security | workdir: workspace is /app/dclm, not /app; service: tests talk to a running service ('localhost'); a fresh verifier container has none |
| schemelike-metacircular-eval | medium | software-engineering | compatible |
| sparql-university | hard | data-querying | oracle_network: solve.sh uses 'http://': sessions have no network |
| sqlite-db-truncate | medium | debugging | compatible |
| sqlite-with-gcov | medium | system-administration | oracle_network: solve.sh uses 'apt-get install': sessions have no network; outside_workspace: solve.sh changes 'ln -s $(pwd)/sqlite3 /usr': the verifier sees only /app |
| torch-pipeline-parallelism | hard | software-engineering | service: tests talk to a running service ('localhost'); a fresh verifier container has none |
| torch-tensor-parallelism | hard | software-engineering | service: tests talk to a running service ('localhost'); a fresh verifier container has none |
| train-fasttext | hard | model-training | oracle_network: solve.sh uses 'apt-get install': sessions have no network |
| tune-mjcf | medium | scientific-computing | compatible |
| video-processing | hard | video-processing | compatible |
| vulnerable-secret | medium | security | compatible |
| winning-avg-corewars | medium | software-engineering | oracle_network: solve.sh uses 'https://': sessions have no network |
| write-compressor | hard | software-engineering | compatible |

The public prewarm script accepts `uvx` options only for versioned Python and
exactly pinned `-w`/`--with` dependencies, including an explicit pytest pin. Other
option shapes are refused instead of copying private runner options into the image.
