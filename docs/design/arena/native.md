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

## Not done here (next B3 slices)

- Establish the [isolated verifier and trustworthy evidence producer](native-verifier-isolation.md)
  before mapping native output into trusted Arena completion. The first CPU profile is functional;
  the exemplar's separate performance benchmark needs a distinct reviewed measurement policy.
- Turning a native grading job's output into a benchmark result record (`results.py`) with this
  hardware record, and the native executor behind `benchmark/native_solution@1`. Both stay behind the
  disabled dispatch gate.
- Scoring both exemplars through an edition end to end on staging (needs the executor and Yury's OK
  for any GPU spend; the Modal T4 fallback costs about $0.003 per run).
- Running the trusted rerun: which worker class is trusted, and how a disagreement is shown.
