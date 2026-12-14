# Native GPU/CPU exercises as benchmark tasks (B3, first slice)

Implementation: `gymhub/envtasks/benchmarks/native.py`. Tests: `tests/test_benchmark_native.py`.
Exemplars: `tests/fixtures/benchmarks/native-exemplars.json`.

This slice is contracts only. It adds no route, executor or dispatch. Benchmark dispatch stays disabled
([worker compatibility](worker-compatibility.md)). Native practice is untouched: `runner/adapters.py`,
`runner/pooled.py`, `gpu_gym/` and `gymkit/` are unchanged, so grading, progress and medals are too.

## One exercise, one language, one task

`manifest(package, slug, lang, gyms_revision=, harness_revision=, image=, architecture=)` describes a code
exercise of a `gymkit` or `gpu_gym` gym as a `benchmark_task` (artifact kind `native_solution`, capability
`benchmark/native_solution@1`), validated by `contracts.task_manifest`. The fields are:

| Field | Value |
|---|---|
| `benchmark` | source `gymhub-gyms`, release `<gym>@<tests_hash>`, instance `<gym>/<slug>/<lang>`, the gymhub-gyms commit (gyms.lock), licence (content CC BY 4.0, code MIT), a URL to the exercise at that commit |
| `task_digest` | sha256 of the grader files only: the full form of `Package.tests_hash`. Reference solutions, the statement, hints, editorial and starters do not change it |
| `artifact` | the language's single solution file (`solution.py`, `triton_solution.py`, ...), at most 200,000 bytes (the board's limit) |
| `verifier` | harness `gymhub-<runtime>` at a gymhub commit, the worker image by digest, and a digest of the grading configuration (runtime, language, file, the gym's `requires`) |
| `environment` | the same image, amd64 or arm64, no network, wall/verify limits, 1 GPU for a GPU gym |

Language, image, architecture and both revisions are part of the identity, so a task ID names exactly
what grades it. Lessons and other non-code kinds, environment gyms (`harbor`), unknown languages,
unpinned images and short revisions are refused.

## Exemplars

| Exemplar | Kind | Image |
|---|---|---|
| `algo/bellman_ford/python` | CPU (gymkit) | `ghcr.io/ykirpichev/gymhub/worker@sha256:7e8a8e1d...` (the `cpu` tag when pinned) |
| `triton/add_rms_norm/triton` | GPU (gpu_gym, Triton) | `ghcr.io/ykirpichev/gymhub/worker@sha256:8c4826c3...` (the `cuda` tag when pinned) |

The historical manifests in `native-exemplars.json` keep their original task IDs. The current
`gyms.lock` points to a different content revision. Both grader digests are unchanged, but the
new revision and source URL give each task a different ID. CI rebuilds the CPU and Triton
manifests from the fetched pin, checks every field against the expected changes and compares
the IDs to `tests/fixtures/benchmarks/native-current.json`. This requires no GPU execution.

When changing the pin, use `python -m gymhub.envtasks.benchmarks.native` with the new
`--gyms-revision` and each example's existing harness revision, image and architecture.
Review any changes beyond provenance before updating the current IDs and expectations.

## Hardware and trusted reruns

A native time means something only next to the hardware that produced it. `hardware(capabilities)` keeps
an allowlisted record of the grading machine:
- its hardware class, the same grouping as `routing.hardware`: the first GPU's name, else `CPU <arch>`;
- the architecture;
- each GPU's name, compute capability and memory (at most 8).

Nothing else from the capabilities is copied: no UUIDs, wake URLs or tool lists.

`rerun_agrees(first, rerun)` is the rule a trusted rerun must meet before a native result can rank:

- the same passed/failed verdict;
- a timed result: both timed, on the same known hardware class, within 10% of the slower time;
- an untimed mode: the verdict alone.

A hardware class must be a canonical known value: a trimmed, printable, nonempty string of at most 128
characters that is not `unknown`. Anything else never matches, even itself. The class is coarse on
purpose: a GPU model, or only `CPU amd64` / `CPU arm64`. The same class is not proof of machine-level
performance equivalence (clocks, cooling, other load). That is why there is a tolerance, and why a
disagreement is reported rather than averaged away. The tolerance must be a finite number in [0, 0.5];
anything else is a configuration error, even when no times are compared.

## Native verifier harness (CPU functional profile, CI only)

Parts of steps 1 and 2 of the [isolation design](native-verifier-isolation.md) exist as code that
nothing in the board, runner or dispatcher calls. They do not meet every qualification and evidence
requirement of those steps (see the list of gaps below):

- `benchmarks/native_sandbox/wire.py`: the typed wire codec (version 1). One JSON message per
  direction with exact keys; duplicate keys, extra fields, wrong schema or case ID, trailing bytes,
  malformed UTF-8 and JSON numbers are errors. Integers are signed 64-bit canonical decimals, floats
  finite binary64 bits in hex (negative zero kept), and lists, tuples and string-keyed dicts are
  distinct. Bounds: 1 MiB per message, depth 32, 100,000 nodes, 10,000 elements per container,
  64 KiB per string. Decoding builds only exact built-in types.
- `benchmarks/native_sandbox/bridge.py`: the untrusted bridge in the candidate container. It reads
  the request from a read-only file. Before importing the solution, it keeps the container's stdout
  as the response channel on a duplicate descriptor and points fd 1 at stderr. The duplicate is
  close-on-exec, so programs the candidate executes do not get it, but forked children do. The
  bridge then calls `solve(*args)` and converts NumPy values, built-in subclasses and str-like
  dictionary keys to plain built-ins; keys that become equal are refused, not merged. The candidate
  can replace all of this, so the verifier trusts only its own parse and comparison.
- `benchmarks/native_verifier.py` (profile `native-cpu-functional@1`): qualification and grading.
  A task is refused before admission if it has a call hook, values the codec cannot carry, a case
  count outside 1 to 256, a nondeterministic case set or reference, a reference or comparator
  failure, or a reference value that fails its own comparator after the wire round trip. Each case
  sends a fresh request built from an independent copy. The pinned comparator then checks the
  parsed answer against independent copies of the expected value and the case. Any comparator
  exception is a failed case, except `KeyboardInterrupt`: in-process it cannot be told apart from
  an operator or signal interrupting the verifier, so it propagates and the attempt gets no
  outcome at all. Grading stops at the first failure with exact counts. An unchanged starter
  (`same_code`) fails without running. A runtime-reported OOM kill fails the case even if a
  complete answer arrived. A failure in the trusted parser or runtime is `infra_error`. `Budget`
  checks a local monotonic clock before each case (the full allowance plus the reserve must fit),
  after the invocation and after the comparison. Past the deadline the attempt is `infra_error`
  (`window_exhausted`), never `passed`, and a timeout reported after the deadline counts as
  trusted overhead rather than a verdict. This is an accounting guard, not a qualified deadline or
  stop evidence. Public evidence carries the status, reward, counts and a reason category, never
  inputs, expected values, exception text or candidate output. Diagnostics are kept private and
  bounded (64 KiB per case, 1 MiB per attempt).
- `benchmarks/native_docker.py`: one container per case, started from a candidate image built
  from three files (Dockerfile, codec, bridge; Python 3.12 slim and NumPy 2.2.6). The container
  runs as uid 65534 with `--network none`, all capabilities dropped, no-new-privileges, the
  engine's default seccomp profile (checked beforehand), a read-only root, the staged solution
  and the case's request mounted read-only, a 16 MiB noexec tmpfs, limits on PIDs, memory with no
  swap, CPUs, CPU seconds and open files, no log driver and `--pull never`. The adapter records
  the container name before anything can create it, then runs `docker create`. Only an
  acknowledged container ID counts as created: if `create` times out, fails or answers anything
  else, the daemon may still create the container later, so the case ends with
  `CleanupUncertain` and the name is held, even if a later inspect says no such container.
  `docker start -a` follows, with stdout and stderr drained concurrently and with bounds; the
  container is killed at the wall deadline or on response overflow. Whatever fails part way, the
  adapter reaps the attach client and its reader threads, removes the container by ID and
  confirms with `docker inspect` that it is gone. Without that confirmation it raises
  `CleanupUncertain` and returns no outcome. It never reads the candidate's exit code or resource
  counters.
- `native.profile_manifest`: an optional, versioned task identity. Its config is schema 2, built
  by `native.profile_grading_config`: mode, profile, isolation profile, `all-starts@1`, wire
  bounds, per-case allowance, candidate image, `case_set_digest` and case count.
  `environment.image` is the candidate image and `verifier.image` the verifier image; their
  content digests must differ, whatever the repository names. `native.profile_config(task,
  config)` accepts a configuration only if rebuilding it from its own fields and the task's
  budget gives exactly the same document. The task must also bind the same harness, revision,
  file, language, candidate image, source, artifact contract and zero GPUs; a matching digest
  alone is not enough. The schema-1 `manifest` and its exemplar task IDs are unchanged.
  `tests/fixtures/benchmarks/native-verifier-profile.json` pins a synthetic task and the
  case-set digest (10 cases) of `algo/bellman_ford/python` at `gyms.lock`.

The required `native-verifier-docker` CI job builds that image and fetches only the pinned gyms
for the trusted side. Its checkout keeps no credentials. Its correct candidate is made on the
runner from the source of the pinned grader's `reference` function alone (parsed, not executed,
and refused if it needs anything beyond its own names and builtins), so no answer is copied into
this repository. The job runs 29 tests: that derivation, and 28 against real Docker:

- the correct solution, the unchanged starter, a wrong answer and a wrong type;
- printing and child output, diagnostic and response floods, and garbage, forged and
  claimed-pass responses;
- representations judged by the native comparator on the original transformed value and by the
  isolated verifier, with the expected pair declared for each. Five agree. A list subclass whose
  `__iter__` shows different values than it stores passes natively and fails in isolation;
- unsupported representations (set, NaN, an integer over 64 bits, custom equality);
- argument mutation and state between cases;
- visibility: uid, capabilities, seccomp, no network, no gyms, gymhub, credentials or socket, and
  read-only mounts;
- the wall deadline and the CPU, memory, PID and tmpfs limits;
- confirmed removal of every container.

Raw pytest/JUnit output stays on the runner. The job publishes fixed counts only, requires
exactly 29 tests with no skips, and fails if any container is left over, even after cleaning it
up. Outside that job these tests skip without their prerequisites; with
`GYMHUB_NATIVE_VERIFIER_DOCKER=required` they fail instead.

What this harness does not establish:

- It is not a qualified runtime. The CPU, memory and wall limits apply per container. There is no
  aggregate crash-surviving budget for an attempt (C2), no authenticated stop receipt, no
  qualified clock, no crash recovery and no execution-ledger record of container names; the
  journal callback is in memory, so a held (`CleanupUncertain`) name is not yet reconciled by
  anything. A local `docker kill`/`rm` is not a physical-stop receipt, and the verifier's
  `Budget` is an accounting guard on a local clock.
- The CI image ID is local and immutable, but its base image is the `python:3.12-slim` tag, so a
  rebuild is not reproducible. Production manifests still require digest-pinned images, and the
  NumPy install is pinned by version, not by hash.
- The combined wire-traffic guard refuses a request before dispatch if it would exceed the
  attempt limit, and checks responses after each bounded invocation. A response can cross the
  remaining attempt allowance by at most one message before the attempt fails. Strict aggregate
  transport enforcement is still part of runtime qualification.
- The trusted verifier runs on the CI host, not in a verifier image. The reference, the parser and
  the comparator run in that process with no resource or time ceilings of their own.
- Representation differences from practice grading: only exact built-ins, NumPy values and
  built-in subclasses cross the boundary, converted by their stored contents. Sets, custom
  objects, tensors, non-finite floats and integers outside 64 bits fail the case, as no response.
  The CI job declares and checks the specific differences it covers; there is no general parity
  claim.
- No evidence writer, completion delivery, confirmation run, timing or GPU profile exists. No
  edition, admission or ranking path accepts this profile or enforces its `all-starts@1`
  denominator; the configuration only records it. Nothing is published as a trusted result, and
  benchmark dispatch stays disabled.
  When confirmation is built, its costs belong in an immutable confirmation and cost ledger,
  never as a change to the initial result revision. The whole-edition confirmation gate is a
  pilot-only trade-off that accepts denial-of-service risk.

## Bounded native verifier harness (profile native-cpu-functional@2, CI only)

A first implementation of the
[bounded verifier execution amendment](native-verifier-isolation.md#amendment-bounded-verifier-execution-profile-native-cpu-functional2).
It is a CI harness: not runtime-qualified, and the amendment is not complete. The @1 harness, its
API, its configuration and its fixtures are unchanged.

- `benchmarks/native_sandbox/frames.py`: the @2 frames (`qualify`/`compare` controls and results,
  the role file), canonical bytes only, with byte, depth and shape bounds; the keyed case-set
  binding (input digests, HMAC leaves, root) and the slice digest.
- `benchmarks/native_sandbox/worker.py`: the verifier container's entry point. It reserves the
  frame descriptor and sends stdout to stderr before importing task code; SIGINT/SIGTERM end it
  with exit 70 and no frame, while a `KeyboardInterrupt` raised by task code is an ordinary
  exception. `qualify` runs the whole case set twice; `compare` checks the separately passed root
  and index, the control's own root, fresh inputs, the exact request and the response hash, then
  parses and compares.
- `benchmarks/native_slice.py`: the private grader slice (key, role file, `gym.json`,
  `problem.py`, reviewed dependency files). Sources are read with per-component `O_NOFOLLOW` (the
  gym directory's last component included), must be singly linked, and have byte bounds. The
  mounted `grader/` tree (0555/0444) sits inside a private 0700 `slice-<id>/` directory whatever
  the caller's workdir mode. It is re-checked by descriptor before every operation: no symlinks,
  hard links, extra entries, mode or content changes. A failed snapshot removes everything it
  created. Removal (`remove_tree`) never follows a link: it unlinks links, makes directories
  writable only through descriptors opened with `O_NOFOLLOW`, is bounded in entries and depth, and
  leaves what it cannot remove for the caller to retain.
- `benchmarks/native_bounded.py`: the supervisor. `qualify_offline`, `Frozen.from_config` and
  `Attempt.run` / `Attempt.cancel`. The host imports no task module, reference or parser; it
  stages files, validates frames, builds requests and forwards raw response bytes.
  - `Frozen` checks every invariant itself, whether built directly or by `from_config`. That
    includes two distinct image content IDs, and budget fits for time, memory, storage and CPUs.
    `from_config` rebuilds the configuration with `native.bounded_grading_config` and refuses any
    difference. Role caps are read-only once validated.
  - Each attempt or qualification owns one private 0700 directory, created first. Everything it
    writes goes inside, and the directory is removed at the end or retained as a whole.
  - The engine preflight (seccomp present and not unconfined, images present by ID) runs at the
    real entry points before any container. In an attempt it may use only the slack before the
    recheck's full allowance, at most S. In offline qualification it is bounded by S.
  - Outcome precedence after the final cleanup: a held container (CleanupUncertain), then owned
    files that could not be removed (CleanupIncomplete), then cancellation (no outcome), then a
    verdict finished after the window (`window_exhausted`), then the verdict.
- `benchmarks/native_docker.py`: the shared container lifecycle (`_Lifecycle`) used unchanged by
  the @1 candidate sandbox and by the new `VerifierContainer`. The verifier role fixes mounts per
  operation, image, user, entry point, frame cap per operation and tmpfs; diagnostics are drained
  and only counted; a cancel flag stops a container.
  - With S set, one absolute operation deadline (wall + S) covers every management call.
  - The worker starts only if its full wall allowance plus half of S still fits, so a slow create
    refuses the start rather than overrunning.
  - A cleanup call after the deadline gets 1 ms and so holds the name.
  - `build-verifier` builds the separate verifier image (worker, codec, `gymkit` grader modules
    and pinned NumPy).
- `native.bounded_grading_config`, `bounded_profile_manifest`, `bounded_profile_config`: the
  schema-3 configuration binding images, allowances, role caps, case count, root, slice digest,
  params, dependencies, starter hash and budget (including the task's `cpus`; no role's CPU quota
  may exceed it). A forged self-consistent unsupported configuration is refused by the rebuild.
- Fixture `tests/fixtures/benchmarks/native-verifier-bounded-profile.json`: the synthetic task's
  configuration and ID, and the pinned exemplar's slice digest and case-set root under the
  public CI test key `sha256("gymhub-native-ci-test-key@2")`. That key is public: the exemplar
  binding is reproducible and claims no confidentiality.
  - The exemplar values were computed at development time by the trusted worker in a separate
    local Python process, not in Docker. That is not evidence for the @2 execution path.
  - The CI job recomputes them inside a real verifier container, and only that qualifies the path.

Where the acceptance cases are tested: frames, binding, slice, worker classification (hostile
control, drift through the test seam, refusals, traffic boundary), budget, cancellation, cleanup
holds, the verifier container's lifecycle (fake engine) and configuration tampering in
`tests/test_native_frames.py` and `tests/test_native_bounded.py`, where the worker runs in-process on
synthetic benign tasks as a stand-in, not as container evidence. Real containers, in
`tests/test_native_bounded_docker.py` (CI job `native-bounded-verifier-docker`, exact count, zero
skips, counts-only output, leftover check):
- the exemplar: its root and slice digest; correct, starter, wrong answer and wrong type;
- representation parity: all six of @1's declared representations, with @1's isolated verdicts (the
  five valid forms pass, the documented iter-override difference fails);
- isolation: the candidate cannot see the slice or the key, and the verifier sees only its fixed
  mounts;
- print and flood discard, with a canary inside the expected values;
- looping and allocating generator and reference, both offline (a refusal) and after admission
  inside `compare` (infra, from a stable fixture that branches on the worker's operation);
- looping and allocating comparator;
- a task-code frame overrun (infra);
- hostile controls in a real `compare`: an edited or swapped leaf, a wrong root or index argument,
  an edited request and a wrong response hash all give `verifier_protocol`, while the untouched
  inputs give a verdict;
- reference drift with the same inputs, via a test-only slice swap: `case_set_drift`;
- descendants;
- SIGTERM against a raised `KeyboardInterrupt`;
- cancellation in a candidate and in a `compare`.

The SIGTERM and cancellations are sent only after the test fixture writes a harmless marker in its
own container's `/tmp`, immediately before it sleeps. The test sees the marker through bounded
`docker exec` polling. A readiness timeout or failed action fails the test, and still cancels
the attempt so nothing hangs.

Gaps, stated rather than claimed:

- Everything the amendment lists under "Gates this amendment does not close" stays open: no C2
  budget or clock, no stop receipts, ledger, crash recovery, profile registry, evidence writer,
  admission integration or `all-starts@1` enforcement. Local deadlines bound a running supervisor
  only; they cannot interrupt an uninterruptible kernel or filesystem operation or survive a
  supervisor crash. Retained paths on a cleanup hold are not a durable recovery record.
- The key is passed in by the caller; there is no private key storage. CI uses the public key.
- The `gym.json` check is a denylist of path-like keys plus `runtime == "gymkit"`, applied by the
  worker inside the verifier container (it ends without a frame: `verifier_unavailable`), not by
  the host before any container starts as the amendment's slice case asks.
- Wall time and deadlines come from the host's monotonic clock; peak memory and storage are
  checked against stated caps and reserves, not measured.
- An observed verifier OOM with a complete frame is tested with the in-process stand-in only; in
  Docker the allocating cases end without a frame.
- Slow creates, expired management deadlines and refused preflights are tested against a fake
  engine and a simulated clock, not a real engine.
- Half of S is reserved for cleanup after the worker starts. That is a local rule, not a measured
  bound on how long the engine takes to remove a container.
- The preflight may use only the attempt's slack before the recheck. A binding whose `verify_sec`
  equals the minimum total leaves it no time, so the attempt ends as infrastructure.
- The checks are not atomic against a concurrent attacker running as the same host user. Removal
  and re-checks use descriptors and `O_NOFOLLOW`, but the gym source and the workdir must still be
  trusted, host-local paths.
- No route, runner, pool or dispatcher calls this; the trusted result writer stays disabled.

## CI integration: @2 verdicts through the schema-1 Arena chain

`tests/native_completion_support.py` is test code, not a runner, writer or dispatcher. Nothing in
`gymhub/` imports it. It composes the existing board helpers in a private SQLite store it creates:

- `editions.publish_task`, plus a schema-1 `save_draft`/`freeze` for one edition holding one @2 task
  (`bounded_profile_manifest`);
- `admission.reserve`/`bind`/`materialize`;
- `persistence.receive`, which stores only the artifact digest;
- a zero `budgets.hold` placeholder;
- `completion.create`/`start`, with one grant and one lease covering `verify_sec` and no renewal;
- the real `native_bounded.Attempt`;
- `completion.accept`/`publish`, which carry the outcome and the evidence digest;
- `persistence.read`, `results.replay` and `ranking.standings`.

Before `Attempt` is built, the harness refuses (no container) when any of these differ from the
job's binding:

- the job state and current grant/lease authority, the task or start, or the verifier digest;
- the configuration (`bounded_profile_config`);
- the local image content IDs (`Frozen.from_config`);
- the window;
- the artifact (size and digest against the receipt);
- the starter.

An attempt that ends without a verdict (cancellation, `CleanupUncertain`, `CleanupIncomplete` or
anything unexpected) is never accepted. Its job is cancelled into cleanup, and the start stays
unfinished in the `all-starts@1` denominator.

Where it is tested:

- `tests/test_native_completion.py` uses the in-process stand-in on the pinned synthetic task. It
  covers:
  - every refusal;
  - cancellation and both cleanup failures;
  - an `infra_error` verdict, which is published as infra and never as a pass;
  - duplicate accept/publish, with no second revision;
  - evidence-file bounds;
  - a capable generic worker still leasing nothing.
- `tests/test_native_completion_docker.py` uses real containers in CI job
  `native-bounded-verifier-docker` (exact count 40 + 4, zero skips). It qualifies the exemplar
  against the pinned digests and binds it to the job's image IDs and actual CI checkout revision. It then checks:
  - the reference passes;
  - the unchanged starter and a wrong answer fail;
  - an admitted, unsubmitted start stays unfinished;
  - retries of the passing delivery replay without a container or a revision;
  - an explicit reverification runs the identical submission in fresh containers under another
    hold, grant and lease, then appends revision two to the same journal. Both deliveries can
    replay while the denominator remains one. The private CI evidence links the parent revision,
    its original evidence digest, the new verdict and the CI host CPU architecture. The comparison
    uses the untimed functional rule in `native.rerun_agrees`. In-process tests also simulate
    disagreement, cancelling the check before acceptance and preserving the original journal;
  - replay and standings come from the persisted journals, with costs unknown;
  - mismatches start no container, and every container is confirmed removed.

What this is not:

- Board time is the real clock in whole seconds. The attempt's window is `verify_sec` on the host's
  monotonic clock. Neither is C2: there is no absolute deadline, stop receipt, charged preparation,
  upstream billing or provider contract.
- Every gate listed above stays closed: schema-2 freeze, dispatch, the trusted writer, and a
  qualified executor. No runtime executor design is implied or approved here.
- Records say `trusted_worker` because the CI test process stands in for one. Both runs use
  the same CI runner. This checks repeatability only. Independent worker qualification, GPU
  timing and a live policy for disputes remain open.
- Evidence is kept as bounded private files (mode 0600, ≤ 4 KiB, named by digest) in the test's
  temp tree. That is not an evidence or key storage product. Diagnostics are discarded.

## Not done here (next B3 slices)

- Turn the verifier harness into the [trustworthy evidence producer](native-verifier-isolation.md)
  under a qualified runtime before mapping native output into trusted Arena completion. The
  exemplar's separate performance benchmark needs a distinct reviewed measurement policy.
  The @2 CI harness above is the first step and closes none of the amendment's open gates.
- Turning a native grading job's output into a benchmark result record (`results.py`) with this
  hardware record, and the native executor behind `benchmark/native_solution@1`. Both stay behind the
  disabled dispatch gate.
- Scoring both exemplars through an edition end to end on staging (needs the executor and Yury's OK
  for any GPU spend; the Modal T4 fallback costs about $0.003 per run).
- Running the trusted rerun: which worker class is trusted, and how a disagreement is shown.

## Triton output comparison on CPU

The internal `native_tensors` helper covers the seven functional shapes of the
pinned `triton/add_rms_norm` problem. For each case the trusted verifier owns
the inputs, dimensions and reference implementation. The candidate supplies
only bytes. The frame starts with ASCII `RMS1`, then two little-endian uint32
dimensions and exactly two contiguous row-major little-endian float32 arrays,
H followed by Y. The caller must cap the read at `frame_size(rows, cols)` and
reject trailing data. The largest frame is 1,048,588 bytes. The parser checks
length and agrees with the trusted dimensions before constructing tensors.

The verifier computes fresh expected outputs in CPU memory and compares both
using the native tolerance check. Wrong shape, extra bytes and nonfinite
outputs fail. The verdict carries no tensor values. Tests use CPU-generated
fixtures from the pinned problem, including mismatches at the last element
of either output. This checks the output interface only. Isolated GPU execution,
synchronization, device resource limits, independent reruns and timing remain
unqualified. There is no dispatch route or published score.

### Checking a complete tensor capture

`native_tensors.matches_suite` accepts the trusted seven functional cases and
a blocking reader over a completed binary capture. Supply exactly one RMS1
frame per case in the pinned order. The verifier derives each read limit
from the trusted shape, handles short reads and compares both outputs before
reading the next case. It probes at most one byte beyond the expected total.
An early end, extra data or a wrong output fails the comparison. Invalid
trusted dimensions and I/O errors instead stop verification without a score.

The caller must bound capture storage and execution time independently.
This internal helper does no GPU dispatch, grading publication or timing.
The tests build captures from the pinned reference on CPU. Qualification and
an independent GPU rerun remain pending.
