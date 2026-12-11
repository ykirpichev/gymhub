# SWE-bench adapter boundary — B2

`benchmarks/swebench.py` implements patch admission and the official prediction and
report boundary. The separate CI controller now runs one pinned official task with bounded transport,
source-only solver-bundle preparation, compatibility observations and hostile-fixture evidence.
The adapter itself does not expose a solver API or enable product execution. Remaining
service/task-host integration and runtime acceptance continue under #123; #128 was closed separately.

## Upstream pin

The interface was checked against SWE-bench **v5.0.1**, commit
[`87ab1f6ced28f75ba73ca899dc759b019310944a`](https://github.com/SWE-bench/SWE-bench/tree/87ab1f6ced28f75ba73ca899dc759b019310944a).
The harness has an [MIT license](https://github.com/SWE-bench/SWE-bench/blob/87ab1f6ced28f75ba73ca899dc759b019310944a/LICENSE).
That does not establish the licenses of a future task corpus or target repositories;
those require separate source/license records before import. No corpus, reference
patch or private test content is included in this change.

The [official evaluation interface](https://www.swebench.com/SWE-bench/guides/evaluation/)
accepts prediction records containing an instance ID, model label and patch. Its
cache is keyed by run/instance rather than patch content. `run_identity` therefore
binds task identity, artifact digest, a unique verification-attempt ID and the
harness commit. A re-verification requires a new attempt ID, while delivery retries
reuse their original ID. The future host must authenticate that run/artifact
association; a report does not authenticate itself.

## Patch admission

The caller supplies a trusted, retained object database and the exact base commit
from the reviewed task manifest. Participant worktree contents and Git settings
are not used. Validation creates a temporary bare repository, reads source objects
through an alternate, and applies the patch to an isolated index. New objects live
only in that temporary repository. The caller's worktree, index, refs and object
files are unchanged. Global Git configuration and inherited Git environment
settings are excluded, and no task code, test, hook or filter is run.

The supported subset is UTF-8 textual patches, at most 1 MiB and 100 changed files
(or stricter task limits), with explicit literal allowed paths. Git itself parses
and checks patch application against the base. The resulting changes must be regular
files; symlinks, submodules, mode changes and new executables are rejected. Renames
are checked as deletion plus addition, so neither side can bypass the path allowlist.
Binary patches and ambiguous/escaping/Git-metadata paths are refused. An empty patch
produces an explicit failed/zero outcome without invoking the harness, which skips
empty predictions. Nonempty whitespace-only or no-change patches are refused.

Git may ignore extra input text that an upstream fallback patch tool would parse.
After checking the changed paths, validation regenerates a canonical diff from the
isolated index. Only this diff is hashed as `artifact_digest`, retained for the
receipt, and forwarded by `prepare_evaluation`; the original input digest is kept
separately as `submitted_digest`. The execution host must use those exact canonical
bytes. Forwarding the raw submission would invalidate the path checks.

The returned tree hash is diagnostic and refers to a disposable object database;
it is not a persisted workspace or an attestation. The accepted patch bytes and
base identity must be retained and revalidated by the execution host. Individual
Git subprocesses have a bounded timeout. This is not an OS CPU/memory/disk sandbox:
the trusted base corpus must be bounded, and the eventual host must enforce process
and workspace resource limits before any participant execution.

## Official result mapping

The parser checks the expected instance and strict boolean flags from the pinned
harness's `get_eval_report` output. It rejects malformed, duplicate-key, missing,
oversized and contradictory reports. Resolved/unresolved maps to binary reward
1/0 under `outcome`. The upstream infrastructure classification is returned only
as an advisory `infrastructure_hint`; it never automatically removes a failed
attempt from the denominator. A hint claiming infrastructure failure alongside a
resolved result is contradictory and is rejected. Null-patch reports cannot belong
to our string predictions and are also rejected. Missing or unusable reports raise
`InvalidReport`, requiring executor-side classification rather than an automatic
infrastructure exclusion. Upstream writes no report for some participant-caused
apply failures and timeouts; the executor must count those as failed attempts and
distinguish independently attested provider failures before writing results. Hidden test names and logs are not copied into the returned
outcome. The caller still authenticates the verifier, artifact and run identity.

## Evidence and next acceptance steps

Synthetic tests exercise pristine-base application despite a dirty source checkout,
source-state preservation, scope/metadata escape attempts, file modes, renames,
byte/file/time limits, inherited Git settings, malformed reports and cache identity.
These are adapter contract tests, not upstream benchmark parity.

The execution experiment records one selected source instance with dataset, repository and image
pins, prepares source-only solver inputs separately from private evaluation inputs, and runs
reference/starter/wrong-patch comparisons with the official harness. Remaining acceptance
includes solver delivery, service/task-host integration, hidden-answer isolation, trusted
reruns and qualified runtime/budget enforcement. No `gyms.lock` change or product benchmark
execution is enabled by this module.

## Pinned upstream grading comparison

`tests/test_benchmark_swebench_upstream.py` invokes the actual pinned upstream
`get_eval_report` and pytest log parser with invented test names and logs. The
`SWE-bench pinned grading` CI job checks out the exact harness revision, installs
it, requires a pristine checkout and verifies the imported modules came from it.
The source is pinned; dependencies resolve from its declared requirements.
A missing checkout is a CI failure; ordinary local runs without it skip this
separate integration suite. CI retains the JUnit case results for seven days.

The comparisons cover resolved and unresolved cases, regressions, skipped and
expected-failure tests, missing tests and output boundaries, inconsistent exit
status, apply failure, timeout, and environment versus ambiguous error hints.
The upstream result, patch flags and advisory reason, plus GymHub's binary outcome, are asserted; advisory hints
never remove a failed attempt. Reports with test details produce the same public
outcome without those details. Actual null-patch and foreign-instance reports are
refused.

These synthetic grading-interface checks alone do not establish benchmark scores or execution
parity. They do not execute patches, import a corpus, build images or call a provider. The
separate execution workflow supplies real controlled-task evidence described below; it does
not establish product runtime qualification or hidden-answer isolation.

The implemented CI experiment and its remaining runtime boundaries are documented in
[swe-bench-execution.md](swe-bench-execution.md), with public pins in
[`examples/swe-bench/source.json`](../../../examples/swe-bench/source.json).
It covers one pinned instance, `sympy__sympy-20590`, and a solver bundle prepared
from source only. The pinned `run_instance` orchestration and the official grading
code run unchanged; only the container transport is replaced, by reviewed bounded
hooks (official-harness execution with bounded transport). Real CI passed the six grading
rows, source/image policy, host measurements, post-evaluation observations and eleven bounded
hostile/seam cases. See the execution document for pinned run receipts and the exact evidence
scope; a passing controlled CI case is not trusted live participant scoring.
