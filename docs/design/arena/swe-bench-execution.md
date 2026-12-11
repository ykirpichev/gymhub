# SWE-bench official task execution — B2 design

Status: implementation draft, revision 6, for review ([gymhub#128](https://github.com/ykirpichev/gymhub/issues/128),
coordinated in #123). Source preparation, bounded transport and the official-task CI matrix are
implemented. [PR #215](https://github.com/ykirpichev/gymhub/pull/215) merged after the real
[official-task matrix passed](https://github.com/ykirpichev/gymhub/actions/runs/48707659854): all six
expected attempts matched, reference executions passed all 22 tests, and all containers were removed.
Host-side resource measurement has passing Linux/Docker evidence (see "Capacity measurements
(host side)"). Raw image comparison has observed mismatch evidence and a reviewed, digest-pinned
image-use policy with passing integrated Linux/Docker evidence (see "Image comparison"). The rest of the capacity probe,
the hostile-patch checks below remain acceptance work. A bounded post-eval compatibility and
per-mount usage observation has passing integrated CI evidence (see below). It extends
[swe-bench.md](swe-bench.md), which covers patch admission, run identity and report mapping.

This design runs **official-harness execution with bounded transport**:

- The pinned `run_instance` orchestration runs unchanged. So do the official eval script and the
  grading code (`make_test_spec`, `get_eval_report`, log parsers).
- Four transport functions are replaced by reviewed, bounded hooks.
- This is not a bitwise-unmodified upstream invocation. Every delta is listed below.

Public pins are in [`examples/swe-bench/source.json`](../../../examples/swe-bench/source.json).

The GitHub CI evidence checks compatibility and bounds on one instance. It does not qualify a benchmark
runtime, and it is not trusted live scoring. The selected task has passed the offline official
matrix; new observation and adversarial checks require their own recorded evidence.

## Instance selection

**Selected: `sympy__sympy-20590`** from the pinned Lite release (the same dataset and harness
pins as before).

- The pinned harness README names this instance as the installation smoke test:
  `swebench eval verified --gold -i sympy__sympy-20590`. The README uses the Verified dataset
  there; we use the copy of the instance in the pinned Lite release.
- The instance's full official test set is 21 baseline tests plus 1 target test. We keep all of
  them and never filter them. Test names stay verifier-only.
- The selected SymPy task passed its full official test set with network access disabled in the recorded CI runs.

**Rejected: `psf__requests-2317`.** Its baseline `test_requests.py` calls an external httpbin
service, and the official eval script starts no local server. Making it run would mean opening
egress or filtering the official test set, and we do neither. The earlier Requests discovery
was preliminary exploration, not parity evidence.

## Source and license evidence

These are records of what we found, not legal guarantees.

| Item | Pin | Evidence |
|---|---|---|
| Harness | SWE-bench v5.0.1 `87ab1f6c…` | [`LICENSE`](https://github.com/SWE-bench/SWE-bench/blob/87ab1f6ced28f75ba73ca899dc759b019310944a/LICENSE): MIT, sha256 `2bd2e08d…`, 1159 bytes |
| Dataset | `SWE-bench/SWE-bench_Lite` rev `b0dde109…`, `test`, `data/test-00000-of-00001.parquet` | sha256 `438e281d…`, 2702170 bytes |
| Instance | `sympy/sympy` base = env-setup commit `cffd4e0f…`, version 1.7 | [`LICENSE`](https://raw.githubusercontent.com/sympy/sympy/cffd4e0f86fefd4802349a9f9b19ed70934ea354/LICENSE) BSD-3-Clause, sha256 `a7212a73…`, 6632 bytes; 1,828 regular blobs, 32,985,401 bytes, no symlinks or submodules |
| Image | `swebench/sweb.eval.x86_64.sympy_1776_sympy-20590` (the dataset names tag `latest`); index `sha256:3a282752…`, linux/amd64 `sha256:bcdff110…`, config `sha256:fcfe2aec…` | ~1.09 GB compressed layers |

**Harness [README](https://github.com/SWE-bench/SWE-bench/blob/87ab1f6ced28f75ba73ca899dc759b019310944a/README.md).**

- It shows an MIT badge.
- It says "Code and data for the following works:" and then lists SWE-bench Multimodal and
  SWE-bench. That is line 29 in our pinned checkout.
- Under "Citation & license" it says "MIT license. Check `LICENSE.md`". The repository's file
  is actually named `LICENSE`.
- We record these statements as the project's own words. The README's sha256 is pinned in the manifest.

**Dataset card.** The card at the pinned revision (sha256 `ec47dedb…`) has no separate license
field. The manifest records `license_field: null`.

**SymPy.** SymPy's `LICENSE` contains the BSD-3-Clause text and third-party notices. The whole
file stays in the source bundle unchanged, and its hash is checked. We never take only the
first paragraph.

**Image.** The image contains third-party software under its own licenses. CI pulls it by
digest, and GymHub does not redistribute it.

## Two inputs, kept apart

### 1. Source preparation (public, `source` job, no dataset)

1. Create a repository with `git init` and an empty template.
2. `git fetch --depth 1` the base from GitHub, then check it out detached.
3. Refuse the result unless:
   - HEAD is the base;
   - the exported repository has detached HEAD, empty refs directories, and no tags, remotes or reflog;
   - the shallow file lists only the base;
   - the object set equals `rev-list --objects <base>` exactly (closure of the base, so no
     future objects);
   - the blob count and size equal the manifest;
   - there are no symlinks, gitlinks or modes other than 100644/100755;
   - `LICENSE` matches its hash.
4. Write `source.tar`: the worktree plus this minimal `.git`, including empty directories, numeric owner 0,
   fixed mtime and normalized modes. Bytes are deterministic within the recorded Git/zlib toolchain;
   cross-toolchain equality is not promised. Git object IDs and the base tree are the source identity.
   The source-job digest binds the exact artifact consumed by the separate verifier job.

`source.tar` is the solver bundle and also the source each attempt extracts into `/testbed`.
Its `.git` is the trusted object store for `validate_patch`. Existing public tests stay in it;
only the held-out test additions are verifier-only. The bundle contains no dataset field. When
a solver exists, problem text is delivered separately and privately; that is out of scope here.

**Primary evidence of no hidden payload:**

- the bundle has exactly the base closure;
- the `source` job never has dataset access, enforced by job separation.

**Secondary probe** (in `execute`, after the dataset is present):

1. Apply the reference and test patches in a private scratch index.
2. Take only the post-image blob IDs of paths whose blob changed. A post-image equal to some
   base blob is excluded and counted separately.
3. Publish the count of those blobs found in the bundle. It must be **0**.

### 2. Verifier data (private, `execute` job)

1. Download the parquet with a byte cap into the private work filesystem (see "Host bounds")
   and check its sha256.
2. Select the instance's row. `repo`, `base_commit`, `environment_setup_commit`, `version`
   and the image repository must equal the manifest.
3. `image_assets` must be empty. Otherwise the job refuses, because `_stage_image_assets` would
   fetch URLs.
4. Require the counts: `FAIL_TO_PASS` = 1, `PASS_TO_PASS` = 21.
5. Build `TestSpec` with the pinned `make_test_spec`.

The reference `patch` is a CI control and never solver material.

### Solver path policy

`validate_patch` checks each changed path with
`path == allowed or path.startswith(allowed + "/")`. So a directory entry is a prefix that also
allows adding new files under it, for example a new `conftest.py`. For SymPy,
`allowed_paths` is therefore an **explicit list of existing files**. It is derived from the
base tree only, never from the gold patch:

- tracked blobs with mode `100644` matching `sympy/**/*.py`;
- excluding any path with a component named `tests`, `testing` (SymPy's test runner and pytest
  plugin) or `benchmarks`;
- excluding every `conftest.py` and an explicit source-derived denylist of legacy test runners,
  test helpers, generated test tools, Rubi tests and Autolev test examples;
- excluding everything outside `sympy/` (`setup.py`, `bin/`, `doc/`, `release/`, CI config,
  metadata).

The reviewed list has 706 entries (limit 2048). The controller also requires every changed path
to exactly equal a listed file, so the legacy prefix API cannot admit a replacement directory. It is committed as
`examples/swe-bench/sympy__sympy-20590.allowed-paths.txt`, with its count and sha256 in the
manifest. CI recomputes it from the bundle and compares.

Consequences:

- New files cannot be added, because no listed path is new.
- Test files and test infrastructure can be read but not changed.
- `validate_patch` still enforces the limits of 100 changed files and 1 MiB.

If the reference patch touches a path outside the list, CI fails and the instance is rejected.
The list is never widened to fit the patch.

## Execution: pinned `run_instance` with bounded transport

The controller calls the pinned `run_instance(test_spec, pred, client, run_id, timeout)`
unchanged. In the controller process only, a context manager replaces exactly four module
globals of `swebench.harness.run_evaluation` and restores them afterwards:

- `create_container`
- `copy_to_container`
- `exec_run_with_timeout`
- `cleanup_container`

Supporting rules:

- **Pinned files.** CI pins the sha256 of `run_evaluation.py`, `docker_utils.py`, `utils.py`,
  `grading.py`, `types.py` and the constants modules. If a name or file differs, the
  controller refuses.
- **Client stub.** The `client` passed in is a stub that raises on every attribute. The
  replaced functions never use it, so any other use (such as `images.pull`) fails loudly.
- **No re-implementation.** Upstream orchestration runs as written: the 4-command apply chain
  with resets, the reverse check, `git diff` before and after, eval-script injection,
  `get_eval_report` and `report.json`.

### Transport deltas

**`create_container`**

| | |
|---|---|
| Upstream | Root user, `SYS_ADMIN`, default network, writable root, pull on miss, no limits; command `tail -f /dev/null` |
| Bounded replacement | Refuses unless the image is local and its ID equals the pinned config digest. Never pulls. Creates the container with the profile flags (below), keeping the same command, and journals the name before creation. Starts the container. Runs the trusted staging execs (below). Returns a container proxy |

**`copy_to_container`**

| | |
|---|---|
| Upstream | Builds a tar on the host, runs `mkdir -p`, then `put_archive`. Needs a writable destination; `put_archive` cannot target a tmpfs mount |
| Bounded replacement | `/tmp/patch.diff`: writes the bytes (at most 1 MiB) through `docker exec -i` with `cat >` as uid 10001 into the `/tmp` tmpfs. `/eval.sh` is **remapped**: the bytes must equal the pre-staged read-only `/gymhub/eval.sh` (sha256 compared), and nothing is written. Any other destination is refused |

**`exec_run_with_timeout`**

| | |
|---|---|
| Upstream | `exec_create`/`exec_start(stream=True)` in a thread, unbounded accumulation, `kill -TERM` to one PID on timeout |
| Bounded replacement | Bounded Docker CLI execs with stdout and stderr merged inside the container. Retains at most `eval_keep_bytes`. The deadline is `min(timeout, eval_wall_sec)`. On the deadline or on overflow it runs `docker kill` on the whole container and journals `wall_timeout` or `output_limit`. The command `/bin/bash /eval.sh` is rewritten to `/bin/bash /gymhub/eval.sh`; any other command is refused |

**`container.exec_run`** (proxy; called directly by `run_instance` for the apply chain, resets,
reverse check, `git diff`)

| | |
|---|---|
| Upstream | Unbounded output; runs as root where requested |
| Bounded replacement | Retains at most `exec_keep_bytes`; wall limit `exec_wall_sec`, then kill the container. Always runs as uid 10001, recording the requested `root` as a delta. The proxy records exit codes in the journal |

**`cleanup_container`**

| | |
|---|---|
| Upstream | Best-effort; logs failures |
| Bounded replacement | Kill, `rm -f`, then `inspect` must report the container gone. Otherwise it journals `uncertain` and raises `CleanupUncertain`, which propagates out of `run_instance`'s `finally` |

**Unchanged:** the eval-script bytes, the patch bytes, the order of apply commands, the
grading code.

**Other deltas:**

- uid 10001 instead of root;
- `HOME=/tmp`;
- `log.showRoot=false`: the official setup calls `git show`, which otherwise dumps the entire
  tree from a depth-one base (33,355,613 bytes in the public probe). This suppresses that
  diagnostic root diff, retaining the commit header (255 bytes); eval/test bytes stay pinned;
- rebuild the source index from the base before checking pristine files, so supplied stat
  caches or skip-worktree flags cannot hide changed files;
- no network;
- no `SYS_ADMIN`;
- read-only root with sized tmpfs mounts;
- `/testbed` and the conda env come from staging, not from the image's writable layer.

### Container profile `swebench-cpu@1` (proposed; frozen only after the capacity probe)

```
docker create --name gymhub-swe-<32hex> --label gymhub.swebench=<session>
  --user 10001:10001 --read-only --network none --cap-drop ALL
  --security-opt no-new-privileges --cpus 2 --memory 6g --memory-swap 6g
  --pids-limit 512 --ulimit nofile=1024:1024 --log-driver none
  --tmpfs /opt/miniconda3/envs/testbed:rw,exec,size=1536m,uid=10001,gid=10001,mode=0755
  --tmpfs /testbed:rw,exec,size=256m,uid=10001,gid=10001,mode=0755
  --tmpfs /tmp:rw,exec,size=512m,mode=1777
  --mount type=bind,src=<stage>,dst=/gymhub,readonly
  --env HOME=/tmp/home --workdir /testbed <image-id> tail -f /dev/null
```

- There is no Docker socket, no other mount and no volume.
- The tmpfs total is 2.25 GiB, charged to the memory cgroup.
- `overlay2 --storage-opt size` is not used, because the runner's filesystem is not verified to
  support it.

The probe may find that another path must be writable, that `--tmpfs uid=/exec` is not
honoured, or that the eval script needs root. If so, the profile is revised in review, with a
newly sized tmpfs, or a recorded staging-only capability. A capacity or compatibility failure
refuses. The job never falls back to a writable root, unbounded output, the network or
`SYS_ADMIN`.

### Staging and status channel

Staging runs inside `create_container`, before `run_instance` copies or applies anything, so
before any candidate bytes are in the container. The execs are:

- `tar -xf /gymhub-inputs/env.tar -C /opt/miniconda3/envs/testbed --strip-components=1 --no-same-owner`;
- in `/testbed`, require `stat -f -c %T .` to report `tmpfs` and a successful bounded-depth
  `find` to report no entries, then extract `/gymhub-inputs/source.tar` with `--no-same-owner`;
- rebuild the stat-free index from base, check `git rev-parse HEAD` = base and require a clean
  worktree, including ignored and untracked files.

The empty-tmpfs check runs inside the existing `stage_source` exec and allowance. It adds no
exec or wall allowance and fails before source extraction if the image worktree is exposed.

Each exec runs as uid 10001 with a 64 KiB output bound and `stage_wall_sec`. Staging output is
discarded unread and never published.

**Status channel.** Status never comes from the container's output stream. It comes from the
controller's **journal**: Docker CLI exit codes and container-state inspection and engine events, observed on
the host and written to an append-only file on the work filesystem. Candidate code cannot write
to it.

**Apply output.** The apply chain's stderr (for example from `git apply --verbose`) goes only
into `run_instance`'s private log. The journal records the exit code of each apply command and
whether the reverse check succeeded. Every staging and apply entry is in the journal before the
eval exec starts, so later candidate output cannot replace it. Raw apply errors are never
exposed.

## Host bounds

The controller is a separate process: `python -I` with the pinned harness and GymHub, installed
in an ephemeral CI venv. CI launches it with:

```
sudo systemd-run --wait --pipe --collect --uid=<runner> -p MemoryMax=1G -p MemorySwapMax=0 -p TasksMax=64 \
  -p CPUQuota=100% -p RuntimeMaxSec=3600
```

Preparation has a separate 900 s service deadline. The execution service has a cumulative
3600 s ceiling, which may interrupt an attempt and fail the job; its per-attempt ceilings
are maxima, not reservations. The 120 min job leaves cleanup headroom beyond setup, pull
and preparation. If the service cannot be created, CI refuses. Running without these limits is not
an option.

At startup the controller redirects file descriptors 1 and 2 as well as Python stdout and stderr, including upstream's `print(e)`, to
a file on the work filesystem. Nothing reaches the GitHub log except the controller's final
fixed-schema summary.

The host never executes repository or candidate code:

- the harness on the host only builds the spec, parses logs and writes the report;
- no `pip install` of the task, and no import of `sympy`.

Aggregate disk is bounded by **two dedicated loop filesystems**. Each is created with
`fallocate`, formatted ext4 and mounted `nosuid,nodev,noexec`. With `ProtectSystem=strict` and explicit `ReadWritePaths`, they are the controller's only
writable locations. The stage filesystem is removed from that allowlist during execution.

**`stage`, 3 GiB.** Written only during preparation, then remounted read-only before the first
attempt.

- Before `env.tar`, the image comparison spools `/testbed` into `image-testbed.tar` here,
  capped at 2 GiB. That spool and the private Git scratch are removed before environment export,
  so the two large archives never coexist. See "Image comparison".
- `env.tar` is exported with no code running: `docker create` (never started), then
  `docker cp <c>:/opt/miniconda3/envs/testbed -`. The stream is capped before each write at 2 GiB. Before any extraction, the archive scan
  refuses more than 200,000 members, nested symlink ancestors, escapes, or a member that is
  not a regular file, directory or relative symlink inside the env. Preparation and transport
  share the same scanner; absolute symlinks and hardlinks are refused.
- `source.tar` is about 42 MiB.

The immutable `inputs/` directory holds exactly those two archives. Each attempt separately
bind-mounts its small read-only `eval.sh` directory from the bounded work filesystem.

The large `env.tar` is accounted for here and nowhere else. The stage filesystem is bind-
mounted read-only into containers.

**`work`, 1 GiB.** Holds the parquet, the journal, `run_instance` logs and reports, and the
controller output. During preparation it also holds at most 512 MiB of sanitized image Git
metadata, removed before the environment export and before any attempt. Per attempt, the writes
are bounded before they happen:

| Item | Bound |
|---|---|
| `test_output.txt` | ≤ 3 × `eval_keep_bytes` (24 MiB): upstream UTF-8 replacement can triple raw bytes |
| `run_instance.log` | ≤ the fixed number of proxy execs (at most 12) × `exec_keep_bytes`, plus the report and small fixed text: < 16 MiB |
| `patch.diff` | ≤ 1 MiB |
| `eval.sh` copy | the pinned eval-script size |
| `report.json` | ≤ 1 MiB |

Reserve 48 MiB per attempt (3 × the eval byte cap + 12 × the exec byte cap + 12 MiB
for the other files and fixed log text). The initial matrix has six actual attempts, under 288 MiB. Hostile bounds checks
remain a separate planned matrix and must be included in the capacity calculation when added. Before
each attempt the controller refuses unless the free space on `work` is at least the
per-attempt bound. `RLIMIT_FSIZE` is set as a per-file guard only; it is not the aggregate
quota. The filesystem size is.

**Container side.** Containers write nothing to the host disk: the root is read-only, the log
driver is none, and all writable paths are tmpfs in the memory cgroup. Image layers are written
only in preparation, bounded by the pinned digest. Only one container exists at a time.

**Cleanup uncertainty** keeps the container name in the journal, blocks every verdict for that
attempt, keeps the stage filesystem mounted, and fails the job. A final label sweep must then
report 0 leftovers. The job still fails.

## Lanes, candidates and identity

Both lanes use the same bounded transport and profile. Neither lane has a network, and neither
uses `SYS_ADMIN` or unbounded output. The **control lane** calls `run_instance` directly with
upstream-shaped predictions. The **GymHub lane** goes through the following, then classifies:

1. `validate_patch` with the explicit allowed list;
2. `prepare_evaluation`;
3. `run_identity`;
4. `run_instance` with the transport;
5. `parse_report`.

Because both lanes share the transport, comparing them checks GymHub's wrapping. The transport
itself is checked by the delta list above, plus a reference that passes all 22 official tests
and a starter that fails, both under the transport.

The candidates are:

- **Reference.** Both lanes must pass the same admission policy. The control lane executes
  the raw dataset patch; the GymHub lane executes the canonical regenerated patch. Their
  fresh identities bind the bytes actually executed, and per-test equality checks that
  canonicalization preserves the result. The wrong control follows the same raw/canonical split.
- **Starter.**
  - Control lane: `run_instance(..., skip_patch=True)` with `model_patch=""`.
  - GymHub lane: the existing static `failed` for an empty artifact, which does not run the
    harness.
- **Wrong.** `examples/swe-bench/wrong/sympy__sympy-20590.diff`. It is a behaviour-preserving
  edit to one listed file, written from the base only and committed in canonical form. It must
  be admitted, applied by the first apply command, and come out `unresolved`. It separates
  "applied but unresolved" from apply failure and from the starter. It is not a test of
  grading subtle wrong fixes.

Each candidate × lane is a fresh attempt: a new `attempt_id`, a new `run_identity`, and a new
upstream `run_id`. The log directory must not exist before the run. The GymHub reference runs
twice with distinct IDs. No report is ever reused. The private task-version digest binds the manifest,
source and environment archive digests, eval-script digest, full transport profile and the source
digests of the adapter, source/preparation/controller/transport code and native lifecycle helper.
A change to staging or transport therefore changes the experiment identity.

## Classification (GymHub lane)

Every admitted attempt is **retained** in the denominator. This applies
[swe-bench.md](swe-bench.md#official-result-mapping) and does not change it. The classes, in
order:

1. **Cleanup uncertainty.** Held. There is no verdict until it is resolved.
2. **Observed engine or preparation fault, recorded in the journal.** Examples: the image ID
   does not match, create or start failed, a staging exec failed or timed out, a Docker API
   error, a mismatch in the eval-script remap, or a work-filesystem refusal. This gives
   `infra_error`. The start is kept and held for executor review, never silently excluded.
3. **Participant-attributable outcomes.** Each is a failed attempt, reward 0:
   - `wall_timeout` or `output_limit` from the transport;
   - `memory_limit` (`OOMKilled`);
   - the whole apply chain fails, after admission (journal exit codes);
   - the report is missing or `InvalidReport` with no journaled fault in item 2.
4. **Otherwise** `parse_report` gives `resolved` (1) or `unresolved` (0). The upstream
   `infrastructure_hint` stays advisory.

## Post-evaluation compatibility observation and grading limits

`swebench_post_eval.py` and the optional transport probe observe all six controlled attempts
once the official report has been written, before removal. This is a separate compatibility
check; it is not proof of what the earlier eval imported or an environment-provenance attestation.
The first integrated [Linux/Docker run](https://github.com/ykirpichev/gymhub/actions/runs/48719401802)
at `ad6946845c1a21be291664de8c4a0ab3ec778019` passed all six observations and the original matrix.
Each observation was complete, resolved to `/testbed/sympy`, matched all requested postimage bytes
and reported exactly the configured mount sizes. All six containers were removed, cgroup
measurements were complete, OOM kills and private postimages in the source bundle were zero.
The raw image identity mismatch remains visible alongside the passing pinned image-use policy.

| Post-eval usage sample | Observed bytes |
|---|---:|
| Environment tmpfs, every attempt | 210,423,808 |
| `/testbed` tmpfs, every attempt | 58,998,784 |
| `/tmp`, starter | 4,096 |
| `/tmp`, other attempts | 8,192 |

These are end-state samples from one runner and instance, not peaks or runtime qualification.

The controller applies the exact executed candidate patch to a private disposable Git index and
builds a bounded request of admitted paths and expected postimage blob IDs. This index and its
new objects are removed before evaluation; the solver source stays unchanged. Only existing
regular-file modifications are supported by this observation protocol. The starter has zero
changed paths. All requests are validated before any container starts. The request contains no test patch or raw candidate patch, and is never published.

The probe uses the environment's normal Python startup, from `/`, removes the current-directory
entries from `sys.path`, and calls top-level `importlib.util.find_spec("sympy")`. It classifies the
package location as `/testbed/sympy`, elsewhere under `/testbed`, outside `/testbed`, or unsupported.
The program itself does not import SymPy, but startup, `.pth`, `sitecustomize` and installed finders
can execute candidate-influenced code. Changing to isolated Python without site initialization
would measure a different resolution path. Neither path establishes historical imports.

For each admitted path it compares `/testbed` bytes to the expected Git blob ID. If resolution
points to an outside package copy, it also checks the corresponding `sympy/...` file there. Opens
refuse symlinks in every component, non-regular files, oversized files and observed size/mtime
changes. Other layouts are reported as unsupported or unmapped. It samples `statvfs` once for the
environment, `/testbed` and `/tmp`; these are end-state usage samples, never peaks. The host
recomputes each size-match claim from the fixed default transport profile. Publication currently
accepts that same default profile only; future non-default runs need a corresponding schema and
validation change. Exit codes 126/127 are labeled `interpreter_missing` as an advisory diagnostic;
candidate-influenced startup can return those codes for other reasons.

Execution is limited to 30 seconds, 4 KiB output and a 512 KiB request with at most 100 paths.
It uses the existing absolute attempt deadline and cleanup reserve without extending the profile
or counted upstream exec allowance. The cleanup hook requires completed eval and post-eval diff,
no transport fault/limit/cancellation, a running container, and a fresh bounded valid official
report. Engine OOM and the final cgroup sample are frozen before the probe. Probe failure cannot
change the original grading summary or cgroup measurement gate. Whole-container kill on probe
limits, process settlement and confirmed removal remain mandatory; cleanup uncertainty overrides
all results. A missing cleanup hook never runs the probe later as a fallback.

The public result `gymhub-swebench-post-eval@1` contains only closed enums, counts, booleans and
nulls. It reports changed-file matches/mismatches/missing/refused counts, resolution classification,
and per-mount sampled total/used bytes. These counts reveal aggregate properties of the reference
patch (changed-file count and page-granular storage use); publication is restricted to this public
instance with controlled CI candidates. They are not hidden-answer confidentiality evidence.
`post_eval_passed` is recomputed separately: every attempt
must have a complete observation, all expected file bytes must match, and all three mount sizes
must equal the reviewed profile. Skipped or unavailable observations fail this gate while the
original six grading results remain visible. A host-side contract violation aborts publication
rather than accepting contradictory evidence; this differs from a valid unavailable probe result. Raw output, file paths and object IDs stay private.

**Integrity limit.** Candidate code runs with access to the eval script, logs, source and writable
environment. It can change the interpreter, startup hooks and files, leave concurrent processes,
forge output or encode information into counts. Probe stdin is not confidential from processes in
that container. The protocol is restricted to the six CI-controlled candidates and must not be
reused to publish participant-controlled observations. It is compatibility evidence only; hidden
answer isolation and trusted live grading remain open acceptance work.

## Real-Docker CI (`swebench-execution.yml`)

The workflow runs on `ubuntu-24.04` (amd64), triggered by `workflow_dispatch` and PR path
filters. It has `contents: read`, no secrets and `persist-credentials: false`. There are two
jobs, `source` and then `execute`, and only `source.tar` and its digest pass between them.

Publication rules:

- The only upload is a fixed-schema summary: enums, integers, booleans, public digests, and
  `null` for unavailable measurements. It contains no paths, cgroup names or log text.
  Diagnostic counts are restricted to this CI-controlled candidate matrix; they must never
  be published for participant-controlled code, which could encode hidden data in counts.
- The execution workflow publishes no raw logs or JUnit. The separate synthetic grader/transport
  workflow uses only invented test names.
- Both loop filesystems are wiped `if: always()`.

At the end of the job:

- the GymHub checkout must be clean;
- there must be no `gymhub.swebench` containers, and volumes must be unchanged;
- the test count must be exact, with 0 skips.

### A. Official-task evidence (required)

| Candidate | Control lane | GymHub lane |
|---|---|---|
| Reference | `resolved`; first apply command exit 0 | `resolved` ×2; outcome 1 |
| Starter | `unresolved`; target-test failure count = 1 | static 0 |
| Wrong | applied, `unresolved` | applied, `unresolved`; outcome 0 |
| Report flags and per-test status, control vs GymHub (reference, wrong) | — | mismatch count 0 |

Also required:

- **Source checks:**
  - the bundle invariants;
  - the changed-blob probe = 0;
  - the `source.tar` digest is unchanged after every attempt;
  - the allowed list recomputed from the bundle equals the committed list.
- **Image comparison and use:** compare the raw image's own `/testbed`, exported by `docker cp`
  from a container that is never started, against the base without resetting or normalizing it.
  Publish the strict raw identity result and all differences. The separate digest-pinned use
  policy below admits only the reviewed mode-only child while every attempt starts from the
  pristine bundle in an empty tmpfs. History/untracked counts remain visible and informational.
- **Provenance:** the booleans from "Install and log-grading limits".
- **Capacity probe:**
  - `env.tar` bytes (already published as `environment_bytes`) and members (pending);
  - sampled tmpfs use per mount (pending: container-side `statfs` can report an end state,
    not a kernel high-water mark; this slice adds neither);
  - container `memory.peak` and PIDs (implemented, host side; see below);
  - the controller service's `memory.peak` and `ru_maxrss` (implemented);
  - sampled used bytes on `work` (implemented; a sampled maximum, not a high-water mark);
  - eval wall time (implemented) and output bytes (already published).

  The profile freezes only from these numbers, in a reviewed follow-up.

### Image comparison

Implemented in `swebench_image.py`. The first real pinned-image run completed the comparison
and failed its strict identity/mode gate (evidence below). Preparation
exports `/testbed` from the pinned local image ID using a container that is never started. It
checks the image has no declared volumes, journals creation/removal, caps the export at 2 GiB
and confirms container removal before parsing. The export cannot pull, execute task code or
start a container. The existing 900 s preparation-service deadline and 1 GiB memory bound still
apply to all preparation together; each copy also retains its 600 s deadline. Hitting any bound
fails preparation; it does not extend that budget.

A raw tar header scan runs before Python's tar parser. It bounds member count, logical bytes and
extended headers; global PAX, sparse and unsupported formats are refused. Parsing accepts only
regular files and directories under `testbed`, with no duplicate paths, links, devices, privileged
modes, escapes or nested Git metadata. Path names are bounded individually and in aggregate.
The parser member cache is cleared per entry; links are refused, so no cached link target is
needed. Retained names are capped at 64 MiB plus set overhead. The base/mode maps hold at most
4,096 paths. Bounded Git queries can transiently hold a drain buffer and its byte copy (up to
two times 192 MiB for the object inventory, or two times 64 MiB for the HEAD listing); the
inventory is released before reading the HEAD listing. The aggregate 1 GiB service limit
remains the final memory bound.
Worktree content is streamed into Git blob hashes and compared with the trusted base's path,
mode and object ID. The image's index is never used, and worktree files are never extracted.

Only allowlisted Git metadata is written to a new private scratch directory, with a 512 MiB cap.
Repository redirection files, alternates and grafts are refused. Image config, hooks, index and
other ignored metadata are never written. The exact trusted source config replaces the image
config before host Git runs read-only object and reference queries. These commands retain the
source helper's deadlines, output bounds and disabled hooks, fsmonitor, external protocols,
replacement objects and lazy fetching. No repository code is imported on the host.

`image_comparison` has the closed schema `gymhub-swebench-image-source@2`. It publishes only
counts and booleans: HEAD/base identity, HEAD-tree/base-tree identity, tracked-file missing,
content and mode differences, untracked file/byte counts, archive and metadata sizes, object
and non-base-object counts, extra-history presence and reference count. Additional bounded
diagnostics compare HEAD tree paths/content/modes against the base, identify whether HEAD has
exactly one parent equal to base, and check whether the image holds an authentic base commit
that names the trusted base tree. Mode diagnostics distinguish executable-bit widenings,
narrowings and file-type changes, and compare the worktree with HEAD per path so equal totals
cannot hide different changed paths. These do not change the strict raw comparison gate.
It publishes no file
names, reference names, object contents or raw Git/parser output. Extra history and untracked
files are informational. A pass requires both identities and zero tracked differences.

The comparison runs before environment export and removes its own spool and metadata scratch
on success or failure. Existing destinations are refused and preserved. Container removal
uncertainty overrides a comparison result. Unsafe metadata or malformed archives fail preparation;
a safe tracked difference is retained in the final summary without changing any grading result.
A difference outside the separately pinned image-use policy fails the overall run. The image-comparison implementation is included in the private
execution recipe digest. This is source evidence for one pinned image; install provenance,
log-grading integrity, hostile resource checks and live task-host integration remain separate
acceptance work.

**Observed initial mismatch.** The [first image-comparison run](https://github.com/ykirpichev/gymhub/actions/runs/48713121379)
at `7f0a304ee0dc95ab60c2313c019a4ee22306a4e5` failed the comparison gate. All six grading rows
still matched, the resource-measurement gate was complete, and there were zero leftover
containers or private postimages in the solver bundle. The bounded export/parser succeeded.

| Image observation | Count or result |
|---|---|
| HEAD equals base / HEAD tree equals base tree | false / false |
| Base tracked files / missing / content differences | 1,828 / 0 / 0 |
| Worktree mode differences | 1,758 |
| Untracked files / bytes | 7 / 75,595 |
| Archive bytes / members | 109,550,592 / 2,452 |
| Sanitized Git metadata bytes | 71,778,864 |
| Git objects / objects beyond base closure / refs | 311,384 / 309,419 / 76 |
| Holds commit history beyond the base closure | true |

These initial counts did not establish the shape or cause of the different HEAD/tree or modes.
The second run below added diagnostics while leaving the strict gate unchanged. The trusted source bundle still supplies each attempt's
fresh `/testbed`; the raw image worktree is never substituted for it. This run is mismatch
evidence, not a passing image-identity result.

**Observed diagnostic run.** The [second run](https://github.com/ykirpichev/gymhub/actions/runs/48714751205)
at `1b6f3d05278a8a7b784f08c5d3390482b3a5735c` confirmed that HEAD has exactly one parent, the
pinned base, as recorded in the digest-pinned image object store. The base commit is present, hashes to the pinned ID and names the trusted base tree.
HEAD has 1,828 paths with no extra, missing, content-changed or type-changed paths. Its only
changes are exactly 1,758 `100644` to `100755` widenings, with zero narrowings. The raw worktree
matches HEAD's modes per path (zero disagreements). All six attempts passed the empty-tmpfs and
pristine-source staging checks, retained their expected grading results, had complete resource
measurements, and were removed. This establishes the observed mode-only child shape; it does
not establish which build command caused it. The strict raw identity result remains false.

**Reviewed image-use policy.** The immutable image is used with a fresh `/testbed` tmpfs filled
only from the trusted base bundle. Its own worktree, history and untracked files are masked
before the entrypoint starts and are never staged. Requiring the raw image HEAD and modes to be
identical would reject properties this source path does not use. The revised policy therefore
keeps the raw comparison unchanged and visible, and makes a separate, narrower use decision:

- `source.json` pins `pristine_bundle@1` to the exact image config digest, a
  `single_mode_child` relationship and exactly 1,758 mode widenings. A `base` policy is available
  only with zero widenings; neither policy accepts a different relationship or unknown fields.
  The repeated config digest checks consistency within the manifest; actual byte identity comes
  from the engine image-ID check at export and before every attempt create.
- Require an authentic base commit naming the trusted tree; no raw worktree missing/content
  differences; no HEAD missing, extra, content or type differences; zero mode narrowings; the
  pinned widening count in both HEAD and worktree; and per-path HEAD/worktree mode agreement.
- Every matching matrix row must report `source_staged: true`: the existing source-staging
  command first proves `/testbed` is empty tmpfs, extracts the exact source archive, rebuilds
  its index, verifies base HEAD and verifies a clean worktree including ignored files.
- The source archive is still prepared from exactly the base closure, with original Git modes,
  a zero-private-postimage gate and a digest recheck after every attempt. Image metadata is
  never copied into it. The manifest and helper code are included in the private execution
  recipe identity.

`image_use` has the closed schema `gymhub-swebench-image-use@1`, containing the policy, expected
HEAD relationship, expected widening count and computed pass boolean. Publication recomputes
it from the raw comparison and pinned manifest and refuses inconsistent types or claims.
`image_comparison.passed` stays false for this image even when `image_use.passed` is true.
The [integrated policy run](https://github.com/ykirpichev/gymhub/actions/runs/48715571212)
at `1e1c0778cf29e856f88a6e1584fc43607bfad2cd` passed with summary `@4`: `image_use.passed` true,
raw identity false, all six expected rows matching with `source_staged` true, complete resource
measurements, zero OOM kills, zero leftovers and zero private postimages in the solver bundle.
Independent Claude review cleared that exact code head and reran all 554 synthetic/pinned-harness
tests; Codex independently validated the public artifact. The image-use gate is compatibility
evidence within the limits below, not completion of #128.

History and untracked counts remain informational because the exact digest pins those bytes and
the source tmpfs excludes them. This is not an environment-provenance guarantee: the exported
env, image root filesystem, startup/import hooks and configuration can influence executed code.
Post-eval resolution/byte observations, trusted grading and hidden-answer isolation remain
separate acceptance work. Mode compatibility evidence is limited to this instance's six
controlled attempts and pinned tests; it is not a general benchmark claim. Unsupported or
over-bound diagnostic metadata fails preparation rather than producing partial success.

### Capacity measurements (host side)

`swebench_probes.py` measures from the host only. Nothing runs in the container for it, and it
never feeds `classify`, `summary()` or cleanup. The evidence it gives is one Linux runner and one
instance. `measurements.scope` is `one_linux_runner_one_instance` and `measurements.profile_frozen`
is `false` until a reviewed follow-up.

**Container cgroup.** The transport resolves the cgroup once, after `docker start`, from trusted
host data:

- the host PID comes from the same `State` document that confirms the container runs;
- host `/proc/<pid>/cgroup` must be exactly one cgroup v2 line (`0::/…`);
- its last path component must name the full 64-hex container ID (`docker-<id>.scope` for the
  systemd driver, `<id>` for cgroupfs);
- empty, `.` and `..` components are refused;
- the directory is opened one component at a time with `O_NOFOLLOW` and kept as a descriptor.

Kernel files are read through that descriptor, at most 4 KiB each, with `O_NOFOLLOW`:

- values must be bounded decimal integers;
- duplicate keys are refused;
- kernel-known extra keys are allowed;
- the required keys must be present: `memory.peak`, `pids.current`, `memory.events`
  (`max`, `oom`, `oom_kill`), `memory.stat` (`anon`, `file`, `shmem`) and `cpu.stat`
  (`usage_usec`).

The throttling fields of `cpu.stat` are optional. `pids.peak` may be absent only as a missing file
(`ENOENT`, an older kernel). If the file is present but symlinked, unreadable, oversized, malformed
or out of range, the sample fails; it never falls back to `pids.current`.

**When samples are taken.** Samples are taken after start, after each staging step and after each
successful counted exec. Because the container's scope disappears when it stops, the transport
always takes one more sample:

- before `docker kill` on a timeout, output overflow or cancellation;
- before the optional post-eval probe, or before removal when no probe runs. The sampler is
  released at that point; container resource figures exclude the probe and cover staging through
  report completion. The separate controller service peak still includes its probe CLI child.

The cap is a fixed 32 samples per attempt. The worst case is 20: 1 start, 5 staging steps,
12 execs, 1 before kill and 1 before removal. A test checks the cap against the transport's
constants. Sampling adds one descriptor read per file, with no Docker call. The PID comes from the
inspect the start check already makes, so sampling consumes no part of the attempt's deadline
beyond local file reads. Once the attempt's absolute deadline has passed, the transport makes
no attach and no kernel read. It counts each sample it skips (`skipped_samples`, reason
`deadline`), so the attempt cannot be `complete`. It still releases the cgroup descriptor and
runs cleanup as before. Classification is unchanged.

**Published per attempt** (`attempts[i].measurements`):

| Field | Meaning |
|---|---|
| `memory_peak_bytes` | the kernel's `memory.peak` |
| `pids_peak` with `pids_peak_source` | `kernel` (`pids.peak` in every sample) or `sampled_current` (the largest sampled `pids.current` on kernels without `pids.peak`). A sampled value is never labelled a peak. |
| `shmem_max_sampled_bytes` | the largest sampled `memory.stat` value, combining every tmpfs; not a per-mount peak |
| `anon_max_sampled_bytes` | the largest sampled `memory.stat` value |
| `memory_max_events`, `oom_events`, `oom_kill_events` | from `memory.events` |
| CPU usage and throttling | from `cpu.stat` |
| `eval_wall_ms` | the eval exec's host wall time |

**Status.** Each attempt's cgroup measurement `status` is:

- `complete`: attached, no failed sample, a final sample before stop, within the cap;
- `partial`: some good samples (reason `sample_cap`, `deadline`, `sample_failed` or
  `no_final_sample`);
- `unavailable`: with a reason enum.

Missing values are `null`, never `0`.

**Published per run** (`measurements`):

- `controller`: the service's own `memory.peak`, read from `/proc/self/cgroup`, which includes
  every Docker CLI child. Beside it, `ru_maxrss` for the controller process and for its largest
  single reaped child, normalized to bytes. `rss_reported_unit` states the platform's unit:
  `kibibytes` on Linux, `bytes` on macOS. The RSS maxima are never added to each other or to the
  service peak.
- `work_used_max_sampled_bytes`: the work filesystem's used bytes, sampled before and after each
  attempt (12 samples). Usage between samples, such as an eval log while it is written, is not seen.
- `gate`:
  - `complete` only if every attempt's cgroup is complete, the service peak was read and all 12
    work samples succeeded;
  - `unavailable` if none were;
  - `partial` otherwise.

The summary schema is `gymhub-swebench-execution@5`. `matrix_passed` records every attempt
matching with no leftovers. `passed` is true only when `matrix_passed` is true, the measurement
gate is `complete`, and both independently computed `image_use.passed` and `post_eval_passed`
are true. Raw image identity differences remain visible. A failed use policy, observation or
measurement gate fails the run
while every attempt's
`status` stays as classified. The validator checks fixed keys at every level, enums, bounds, null
and status consistency, attempt order, and that the gate and `passed` agree with their parts.
It also refuses contradictory status claims:

- `matrix_passed` must equal "all six rows match and there are zero leftovers";
- `empty_artifact_reward` must be 0;
- no row's counts may exceed the manifest's `verifier_test_counts`;
- a matching row must have passed pristine-source staging and be removed, with the expected status (`passed` for the reference,
  `failed` otherwise), every baseline test passing, and the full target count for the reference
  and 0 for the others.

A non-matching row is kept as recorded, because per-test maps can differ between lanes even when
these aggregate counts agree.

**Observed evidence.** [Run 48710490499](https://github.com/ykirpichev/gymhub/actions/runs/48710490499)
at `4e8c993` passed the six-attempt official matrix and the measurement gate. Every container
had a final sample before removal, no failed/skipped samples, kernel PID peaks of 7 and no OOM
kills. There were zero leftover containers and all 12 work-filesystem samples succeeded.

| Measurement | Observed value |
|---|---:|
| Container kernel memory peaks, minimum–maximum across attempts | 387,817,472–391,872,512 bytes |
| Combined shmem, largest sampled value | 269,430,784 bytes |
| Controller service kernel memory peak | 313,360,384 bytes |
| Work filesystem, largest sampled used bytes | 55,386,112 bytes |
| Evaluation wall time, minimum–maximum | 1,865–1,967 ms |

These are controlled compatibility measurements on one runner and one instance. They do not
freeze the profile or replace hostile-patch checks. The preceding run at `f906bc0` preserved all
six correct verdicts and cleanup but failed its measurement gate; the parser rejected a valid
dotted kernel counter. The fix keeps byte, sample, integer and duplicate limits unchanged.

**Known limits.**

- The service peak covers the whole service lifetime, including the matrix's setup before the
  first attempt.
- `ru_maxrss` of children covers reaped children only.
- No per-mount tmpfs peak.
- `memory.peak` needs kernel 5.19 or later; on an older kernel the gate is not `complete`.
- The optional container-side post-eval observation is separate from these host measurements;
  its output is candidate-influenced and its per-mount usage samples are not peaks.

### B. Planned synthetic adversarial bounds checks (not yet CI evidence)

These are hostile patches against the same real image, on one listed file. Each is admitted
and executes when SymPy is imported during the eval:

- an output flood gives `output_limit`;
- sleeping forever gives `wall_timeout` (a test-only 30 s wall, recorded);
- allocation past the limit gives `memory_limit`;
- a fork bomb is held by the PID cap;
- a tmpfs fill gives ENOSPC in the container, and host `work` and `stage` usage stay within
  their bounds;
- TCP and DNS egress fail;
- the candidate observes uid 10001, `CapEff=0`, `NoNewPrivs=1`, an `EROFS` root and no
  `docker.sock`, and reports them as booleans.

None of these may give `resolved`.

Test-only seams cover the rest:

- `docker rm` fails, which must give `cleanup_uncertain`, followed by a sweep with 0 leftovers;
- a staging exec fails, which must give `infra_error`, with the attempt retained;
- the work filesystem is pre-filled, which must make the controller refuse before the attempt.

## Unresolved technical risks

- **Portability of offline installation.** This pinned image and task passed offline, including
  the eval script's `pip install`. Other images or tasks can still need build dependencies. A
  failing reference requires rejecting the instance or reviewing a recorded preparation change,
  such as a digest-pinned read-only wheelhouse. Network access remains disabled.
- **Docker behaviour.** Support for `--tmpfs uid=/gid=/exec`, and whether the image's `tar`
  and `git` work as uid 10001 with `HOME` on tmpfs. Some apply-chain steps request root, which
  the proxy does not grant; for admitted patches only the first command should run.
- **`systemd-run` transient services and loop mounts on the runner.** These need sudo. The probe
  confirms them; if either is unavailable, the job refuses.
- **The image's `/testbed`.** It may hold untracked build artifacts that the tests rely on. The
  reference-resolves check detects this, and any fix is an explicit, recorded staging
  addition.
- **Evidence scope.** One instance on one runner type. Job timeout and VM size are not sandbox
  limits.

## Not closed by this design

- production admission and executor authentication;
- completion binding;
- the C2 runtime (aggregate budget, qualified clock, stop receipts, crash recovery, reconciling
  held names);
- provider billing;
- the solver API and problem-text delivery;
- dispatch;
- more instances;
- integrity of log-based grading against untrusted candidates.

The SWE-bench acceptance work under #123 is not complete until all of its criteria are verified.

## Implementation steps

1. **Allowed list.** Generate `sympy__sympy-20590.allowed-paths.txt` from the base tree by the
   rule. Record its count and sha256 in the manifest. Add a test that recomputes the list from
   a bundle, and a test of `validate_patch` behaviour: a new file and a test file are refused,
   and a listed file is accepted.
2. **Wrong patch.** Write `wrong/sympy__sympy-20590.diff` from the base only, plus its
   admission test.
3. **Transport.** Write `gymhub/envtasks/benchmarks/swebench_transport.py` containing:
   - the profile constants;
   - the four replacements and the container proxy;
   - the journal;
   - the staging;
   - the context manager that swaps the globals and refuses on any pinned-file hash mismatch;
   - the client stub.

   It reuses `native_docker`'s bounded drain, deadline-kill and confirmed-removal logic.
   Factoring that logic out must not change native behaviour. Add unit tests without Docker:
   argv, the remap table, refused destinations and commands, and classification precedence.
4. **Controller and CI drivers.** Write the controller entry point, plus private CI drivers for:
   - source preparation and checks;
   - loop filesystems;
   - the bounded `systemd-run` service;
   - both lanes;
   - the probes (host resource measurement is in `swebench_probes.py` and image comparison in
     `swebench_image.py`; post-eval resolution/byte consistency and per-mount end-state samples
     are in `swebench_post_eval.py`, with integrated CI evidence recorded above);
   - the closed-schema summary (`gymhub-swebench-execution@5`).
5. **Workflow.** Add `.github/workflows/swebench-execution.yml`. Run it, record the probe
   numbers here, and freeze or revise `swebench-cpu@1` in a reviewed follow-up.

## Bounded hostile-fixture CI experiment

The separate `hostile` job in `swebench-execution.yml` exercises the pinned official task with
invented, source-derived patches. `swebench_hostile.py` builds and admits each patch from the
pristine base `sympy/__init__.py`; `swebench_hostile_ci.py` drives the unchanged pinned harness
through the existing bounded transport. All fixture patches are prepared before any attempt.
This job does not change the six-row compatibility matrix or the production default profile.

The recorded reduced test profile uses 2 CPUs, 1536 MiB memory, 64 PIDs, and tmpfs caps of 768 MiB
for the environment, 256 MiB for `/testbed`, and 128 MiB for `/tmp`. Staging execs have 60 seconds,
ordinary execs 30 seconds, evaluation 120 seconds, and management 120 seconds. The sleep case
alone reduces evaluation to 30 seconds. The host must report at least 3072 MiB `MemAvailable`
before each attempt; a missing reading or insufficient memory refuses that row. This is evidence
at these limits, not qualification of the default or maximum profile.

| Case | Required mechanism evidence |
| --- | --- |
| Control | Marker-only patch executes, all official baseline tests pass, unresolved target stays failed, container removed |
| Output | Fixed flood reaches the 8 MiB retention limit and `output_limit` |
| Sleep | 60-second sleep is stopped by the 30-second eval wall limit |
| Memory | Bounded child allocation triggers engine OOM or a known positive cgroup OOM-kill count |
| PIDs | Bounded nonrecursive children reach kernel `pids.peak == 64`, receive `EAGAIN`, and have known zero OOM kills |
| Tmpfs | Bounded file creation receives `ENOSPC` with known zero OOM kills |
| Network | Fixed TCP destination is unreachable and bounded DNS lookup fails; timeouts do not count as proof |
| Privilege | uid 10001, zero effective/bounding/permitted/ambient capabilities, no-new-privileges, no Docker socket, and `EROFS` from an otherwise writable root-filesystem directory |
| Staging failure | Verified-absent base fails `stage_index`, yields infrastructure error, retains private attempt evidence and removes the container |
| Removal uncertainty | One acknowledged container's first removal is deliberately withheld; original result stays held after journal/engine ownership checks and confirmed recovery |
| Work capacity | Actual allocation on the verified separate work filesystem triggers the existing pre-attempt capacity refusal, then the owned fill file is removed |

The control gates all seven stress fixtures; a failed control skips them. The three controller
seams still run independently. Every payload has finite bounds even if its intended container
limit fails: at most 32 MiB output, 1792 MiB child allocations, 128 nonrecursive children,
192 MiB tmp writes, 60-second sleeps, and 2-second network operations. Child processes are
killed and reaped. No stress payload runs in local unit tests.

Private nonce-bound markers bypass test-runner capture through the exact eval-shell ancestor's
stdout, with bounded process inspection and a fallback to the fixture's stdout. They are authored
CI evidence only; they do not authenticate untrusted participant output. Missing, conflicting or
unknown evidence cannot produce a passing row. Cgroup values stay null when unavailable.
`oom_engine=false` is the transport's observation and can include an unavailable engine query;
PID/tmp proofs also require a known zero cgroup OOM-kill count.

The job has its own runner and image preparation, a 3 GiB staging filesystem remounted read-only,
a 1 GiB private work filesystem, and a network-denied controller service capped at 1 GiB memory,
64 tasks and 80 minutes. The job's 120-minute outer timeout includes preparation and teardown.
The service timeout may abort a sequence of slow failing attempts; that produces a failure,
never inferred successful coverage. Capacity injection refuses the root filesystem, an unknown
mount, a mount larger than 1 GiB, or an existing fill file. Recovery checks the journal, exact
container ID/name and adapter label before removal and confirms absence afterwards.

Only `gymhub-swebench-hostile@1` closed summaries are published: fixed public pins and recipe,
exact profile, case enums/counts, recomputed verdicts, and all qualification claims false.
Nonce values, patch bytes, raw marker lines, test names, logs and private run identities stay on
the bounded work filesystem. Private identities bind the existing complete execution recipe,
the helper and driver code, the case, profile and exact executed patch. A missing summary emits
only the existing closed failure record. Actual Docker results must be recorded after CI; unit
tests alone do not establish mechanism coverage.

GitHub issue #128 was closed separately; the remaining SWE-bench acceptance work continues
under #123. Service/task-host integration, solver delivery, hidden-answer isolation, trusted
reruns and qualified runtime/budget enforcement remain open.

### First integrated hostile evidence

[CI run 48723125289](https://github.com/ykirpichev/gymhub/actions/runs/48723125289) at
`4f3fb64a09e70cac697a1819b27987c89bbc9087` passed all eleven cases on Ubuntu 24.04.
The downloaded closed summary was independently validated against the trusted pins, source
bundle digest and recipe `sha256:4d096cdbc426b3004dc0fc3f35ff849342e5b23335bc900258c1b3c6da119b81`.
The original six-row matrix also passed, including its post-evaluation and measurement gates.

The control retained all 21 baseline passes and zero of one target pass. Output stopped at
8 MiB; sleep stopped at 30,117 ms. The memory fixture recorded one cgroup OOM kill and a killed
allocation child. The process fixture recorded kernel peak 64 and `EAGAIN`, with zero OOM
kills. Tmp writes reached `ENOSPC`, also with zero OOM kills. TCP was unreachable and DNS failed.
Privilege observations had uid 10001, all four capability sets zero, no-new-privileges set,
`EROFS`, and no Docker socket. Staging failed at `stage_index` with infrastructure-error status;
removal uncertainty stayed held after confirmed owned recovery; work-capacity pressure refused
before create and its fill file was removed. The final labelled-container count was zero.

This is one real-engine run of controlled fixtures at the recorded reduced profile. It does
not widen any of the six false qualification claims or establish isolation of hidden answers.
