# SWE-bench adapter boundary — B2

`benchmarks/swebench.py` implements patch admission and the official prediction and
report boundary. It does not yet run a verifier, import a task corpus or expose a
solver API. B2 stays open until a selected licensed subset has official harness
parity evidence and bounded isolated execution.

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
is accepted for a baseline run. A nonempty patch with no changes is refused.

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
1/0; an explicit upstream infrastructure-failure classification maps to
`infra_error` with unknown reward, independently of the upstream resolved flag.
Missing or unusable reports raise an infrastructure exception, never a fabricated
failed/zero result. Hidden test names and logs are not copied into the returned
outcome. The caller still authenticates the verifier, artifact and run identity.

## Evidence and next acceptance steps

Synthetic tests exercise pristine-base application despite a dirty source checkout,
source-state preservation, scope/metadata escape attempts, file modes, renames,
byte/file/time limits, inherited Git settings, malformed reports and cache identity.
These are adapter contract tests, not upstream benchmark parity.

Remaining B2 acceptance: select and record licensed source instances, pin dataset
and target repository revisions and verifier images, construct separate public
solver/private verifier bundles, run reference/starter/wrong-patch comparisons with
the official harness, and connect the existing task host with hard resource,
network and teardown limits. No `gyms.lock` change or benchmark execution is enabled
by this module.
