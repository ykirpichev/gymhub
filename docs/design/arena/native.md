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

The tests check that both are valid tasks, and that they regenerate exactly from `gyms/` while `gyms.lock`
still pins the commit they name. After a lock bump the test skips and asks for regeneration
(`python -m gymhub.envtasks.benchmarks.native gyms/<gym> <slug> <lang> --gyms-revision ... --harness-revision ... --image ... --architecture ...`).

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

## Not done here (next B3 slices)

- Turn the verifier harness into the [trustworthy evidence producer](native-verifier-isolation.md)
  under a qualified runtime before mapping native output into trusted Arena completion. The
  exemplar's separate performance benchmark needs a distinct reviewed measurement policy.
  The next step is proposed, not implemented, in the
  [bounded verifier execution amendment](native-verifier-isolation.md#amendment-bounded-verifier-execution-profile-native-cpu-functional2)
  (profile `native-cpu-functional@2`). It moves the generator, reference, parser and comparator
  into verifier containers (qualification included) and leaves the @1 harness and its fixtures unchanged.
- Turning a native grading job's output into a benchmark result record (`results.py`) with this
  hardware record, and the native executor behind `benchmark/native_solution@1`. Both stay behind the
  disabled dispatch gate.
- Scoring both exemplars through an edition end to end on staging (needs the executor and Yury's OK
  for any GPU spend; the Modal T4 fallback costs about $0.003 per run).
- Running the trusted rerun: which worker class is trusted, and how a disagreement is shown.
