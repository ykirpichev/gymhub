# Native verifier isolation — proposed execution design

Part of [B3 #129](https://github.com/ykirpichev/gymhub/issues/129) and [C5
#134](https://github.com/ykirpichev/gymhub/issues/134), coordinated in
[#123](https://github.com/ykirpichev/gymhub/issues/123). This design precedes trusted result
integration. It enables no executor, route, capability or provider workload. Parts of steps 1
and 2 of the implementation order below exist as a CI harness. That harness is not a qualified
runtime and does not meet every bound those steps require: the trusted parser, comparator and
reference still have no process, time or resource ceilings on the host, and the runtime gates
(aggregate budget, deadlines, stop receipts, crash recovery, evidence) remain open. Its scope
and remaining gaps are listed in [native.md](native.md#native-verifier-harness-cpu-functional-profile-ci-only).

The B3 acceptance remains one native CPU and one CUDA/Triton exemplar scored through Arena,
unchanged native regression behavior, hardware metadata and a trusted rerun. This proposal does not
replace those requirements with parser tests or a local demonstration.

## Decision and compatibility boundary

The Arena verifier owns the verdict outside the submitted program's execution boundary. The
submitted program returns candidate output data only. Its exit code, printed text, progress files,
claimed hardware and claimed elapsed time cannot authorize a trusted Arena result.

Implement a separate verifier used by the future `benchmark/native_solution@1` executor. Preserve
`gymkit`, `gpu_gym`, native practice, existing runner actions, progress and medals. Reuse the pinned
problem's trusted reference and comparator in the verifier, without importing the submitted module
there. Do not add another scoring ledger or a mapper that treats arbitrary native final payloads as
trusted completion evidence.

The first profile requires `all-starts@1`: qualification, edition freezing, admission and the native
ranking gate must reject `exclude-infra@1` or any other denominator policy for it. All admitted starts,
including trusted-component failures, remain counted. A later exclusion policy needs separate review;
a candidate-influenced parser/transport fault cannot remove its start under this profile.

The first profile covers functional verification of `algo/bellman_ford/python` at the existing
`gyms.lock` revision. Its API uses `n`, `edges`, `source` and returns JSON-compatible values
including nulls. It also has a separate performance case and a Python timing limit: functional
verification is not parity with its `bench` mode. Freeze an explicit grading mode and
isolation-profile version into the verifier configuration digest and task identity before admission.
Existing frozen task IDs must not silently acquire a different mode. Regenerate reviewed native
fixtures when that binding is implemented; this requires no gym-content pin change.

Initially support Python `solve(*args)` with the bounded value types and normalization below. Refuse
tasks with custom module-call hooks, tensors or unsupported value types at qualification, before
admission. They are not failed participant attempts. This limited first profile does not cover
compiled languages, GPU tasks or all native gyms; those remain implementation work under B3.

## Trusted components and data flow

| Component | Receives | May assert |
|---|---|---|
| Board admission/completion | Frozen task/policy, accepted artifact receipt, authenticated executor evidence | The existing admission, result revision and publication state |
| Qualified executor supervisor | Bound grant, approved images/profile, scoped artifact, private grader bundle | Execution identity, observed resource state, evidence binding and cleanup state |
| Verifier process | Private reference/comparator/cases and bounded candidate responses | Functional verdict from its own comparisons |
| Candidate sandbox | Exact submitted file, fixed invocation bridge, one case's inputs | Candidate output bytes only; no authoritative verdict or timing |

The supervisor, verifier and pinned task code belong to the trusted computing base, including their
libraries, kernel, container runtime and operator configuration. Only reviewed problem/reference/
comparator code from the pinned gym revision, matched by `task_digest`, is eligible for this
profile; user-uploaded gym versions are not. The verifier has no board, provider or evidence-signing
credentials. It hands its bounded verdict to the supervisor, which authenticates the execution
binding and submits it. Their identities and approved versions must be provisioned and
authenticated; a worker's advertised capability or a digest is not trust enrollment. The candidate
gets no reference solution, expected answers, grader source, other cases, board or provider
credentials, receipt-signing material, runtime socket or host workspace. Case inputs are necessarily
visible to the candidate when invoked; this does not promise secrecy of executed inputs.

The supervisor stages the accepted artifact into a fresh immutable per-job location, validates its
size/type/path and digest against the receipt, then uses those exact bytes for every case. The
candidate cannot replace the staged file or any trusted module. No artifact-provided archive paths,
image, entry point, mount, environment or shell command choose the execution configuration. Bind the
minimal candidate image separately from the private verifier image: `environment.image` names the
candidate image and `verifier.image` the verifier image. Do not mount or reuse an image containing
private grader material as the candidate environment. The current one-image `native.manifest` helper
must be extended explicitly, with new task identities and reviewed fixtures.

For each case, the verifier retains the original comparator inputs and computes the expected value
from a separate deep copy of those bounded ordinary values. A fresh candidate sandbox receives a
copy of the encoded arguments. After one bounded response and observed termination, the verifier
decodes ordinary data and runs the pinned trusted comparator. Candidate mutation never changes the
reference inputs. A custom comparator may run in the verifier because it is reviewed task code;
every exception it raises while comparing a well-formed candidate value counts as a failed case,
regardless of exception class. A reference exception is instead a trusted-component infrastructure
error and suspends profile qualification; the first profile rejects custom invocation hooks that
require loading the submitted module in that process.

A container per case provides no cross-case state-persistence guarantee. Declare that semantic rule
in the profile; stateful tasks are unsupported. Verify the selected problem's functional contract
and parity on the specified compatibility fixtures, without claiming equivalence for every program
the practice grader accepts. Qualification must reproduce the ordered case set from the pinned
generator and frozen seed/configuration. Retain its canonical input/reference bindings privately and
bind their `case_set_digest` into the verifier configuration and every execution's evidence. Both
runs in a confirmation pair must use that exact case set. Do not regenerate new cases per rerun or
omit cases that do not fit. Retention follows the approved policy. Never publish hidden cases,
expected values, comparator exceptions or raw candidate output as public result fields.

## Bounded data protocol

Use a versioned request `{schema, case_id, args}` and response `{schema, case_id, value}` with exact
keys. `case_id` is a supervisor-generated opaque per-invocation label, not authentication. It must
match the outstanding invocation. The transport is one UTF-8 JSON message per direction, followed by
EOF; a trailing newline is allowed. Reject duplicate keys, extra messages or trailing non-whitespace
bytes, wrong labels/versions, truncation and malformed UTF-8. Before loading the candidate, the
bridge reserves a dedicated response channel and redirects candidate stdout/stderr to diagnostics,
including OS-level writes. The bridge runs inside the sandbox and is untrusted: a candidate can
influence or replace its response, so the parent only trusts its own comparison. The channel is
transport, not authentication. Ordinary debug printing must not contaminate that channel.

Continuously drain diagnostics with bounded buffers, retaining at most the limits below; discard
excess bytes and record truncation. Disable unbounded runtime log persistence. Printing or
truncation alone never decides a verdict. Diagnostic activity still consumes the fixed
CPU/wall/resource allowance, so a nonterminating output flood can hit those limits. Bound supervisor
drain overhead and terminate the sandbox on resource/deadline violation; do not stop draining and
deadlock the candidate.

All argument and response values use an explicit typed tree. Nodes have an exact type tag and only
the fields for that tag: null, boolean, signed 64-bit integer, finite float, string, list, tuple, or
string-keyed dictionary. Integers use canonical decimal strings, preserving the entire signed 64-bit
range including values above 2**53. Floats use canonical 16-digit lowercase hexadecimal encodings of
IEEE-754 binary64 bits in network byte order; reject NaN/infinity encodings and preserve negative
zero. No decimal float round-trip or JSON-number coercion decides equality. Lists/tuples contain
child nodes; dictionaries contain ordered key/value pairs and reject repeated keys. Encode every
value through this tree so a participant dictionary cannot masquerade as a special object. Preserve
tuple/list distinctions. Do not use pickle, Python object constructors, import names, file paths,
tensor deserializers or executable decoder hooks.

Normalize supported candidate outputs inside the untrusted bridge: NumPy scalars via ordinary scalar
values, NumPy arrays via nested values, and built-in scalar/container subclasses to their ordinary
values, recursively under the same limits. Pin NumPy in the candidate image and test these forms
against native `default_compare` for the selected problem. Conversion can execute candidate code and
therefore stays inside its sandbox and resource allowance. The parent reconstructs only ordinary
values. General custom equality objects, arbitrary iterables, tensors and out-of-range/nonfinite
values remain unsupported by this profile; document and test these representation differences from
practice instead of claiming universal native-output parity.

Initial profile ceilings, frozen with the profile and tightened by any smaller task limit:

| Bound | Maximum |
|---|---:|
| Candidate solution | Existing manifest limit, at most 200,000 bytes |
| Functional cases | 256 |
| Encoded request or response per case | 1 MiB each |
| Encoded requests plus responses per attempt | 16 MiB |
| Typed-tree depth / total nodes per message | 32 / 100,000 |
| Elements in any list, tuple or dictionary | 10,000 |
| UTF-8 bytes in one string or dictionary key | 64 KiB |
| Retained candidate diagnostics | 64 KiB per case, 1 MiB per attempt |

Reject unsupported or oversized trusted inputs during profile qualification; do not silently
truncate or omit cases. Candidate response-channel outputs that exceed bounds fail verification;
diagnostic output is truncated as described above. Bound bytes while reading, before parsing;
validate tree depth/node counts and scalar types before constructing comparison values. The parser
and comparator themselves run with resource and time ceilings. The ceilings above are proposed
compatibility limits, not measured performance guarantees; the pinned exemplar must pass
qualification at them before the profile is registered.

## Isolation, resource control and failure classification

The initial implementation target is a Linux container boundary on an operator-controlled host. Use
a pinned minimal image, a non-root candidate user, all Linux capabilities dropped, no network, no
host PID/IPC namespace, a read-only root and submission mount, bounded writable temporary storage,
and an approved seccomp/host security profile. Do not mount the runtime socket or pass privileged
container options. Refuse qualification if the required isolation features are unavailable. Docker
documents both the limits of container isolation and that resource constraints must be configured
explicitly; configuration alone is not proof of a qualified executor.
[Security](https://docs.docker.com/engine/security/), [resource
constraints](https://docs.docker.com/engine/containers/resource_constraints/).

The profile must enforce CPU, memory including swap policy, process count, disk/temp usage and
output ceilings. Cover the verifier, reference computation, supervisor overhead and all candidate
children within the admitted attempt's aggregate resource budget, not one fresh budget per case. The
qualified runtime must enforce the aggregate even if the supervisor crashes. A per-container memory
setting alone does not establish that aggregate guarantee.

Bind all allocations to the task manifest's `environment.limits.verify_sec` and resources (`cpus`,
`memory_mb`, `storage_mb`, and zero GPUs for this profile). Qualification freezes per-case candidate
CPU and wall allowances, parser/comparator limits, and a separate trusted-overhead reserve for
reference computation, startup, transport and cleanup. The sum of all candidate wall allowances plus
the overhead reserve must fit `verify_sec`; the 256-case and 30-second ceilings are not independent
allowances that may exceed that sum. Memory/storage allocation must also fit the aggregate manifest
budget. Reject a profile that cannot fit all required cases before admission.

Candidate CPU time is measured by the qualified runtime, with a wall backstop at most 30 seconds per
case. Include bridge startup/import and conversion in the candidate allowance. Keep those allowances
fixed for the profile, not shortened by previous verifier variance. Before starting a case, the
remaining absolute window must fit its full allowance plus the required remaining overhead; if
trusted overhead has exhausted the reserve, stop with a trusted-component infrastructure error,
retain cleanup holds and suspend qualification. Never start a last case with a smaller allowance.
Every operation still fits the absolute deadline; no reserve permits running beyond it.

A candidate exceeding its frozen CPU/wall allowance fails, including a wall timeout under ordinary
contention. Independently recorded executor-health failure may instead support `infra_error`; an
unproven claim of host contention cannot obtain that classification. Qualification must characterize
host load and overhead for reproducibility. For runtime use, C2's qualified clock/executor and
stop-receipt requirements apply; a local timeout or successful kill command is not an authoritative
physical-stop receipt.

On timeout, output overflow, cancellation or error, stop the entire candidate sandbox, including its
descendants. Record its identity before creation can occur, retain enough state to recover after a
crash, and reconcile uncertain creation/termination through the existing execution ledger. No next
case or result publication may conceal an unresolved child. Resource settlement and cleanup evidence
remain separate from functional verdict; a correct answer does not release budget by itself.

The functional verifier stops at the first failed case, matching native functional grading. Evidence
records planned, attempted and passed counts, the first failed case's opaque index/reason category,
and unexecuted-case count. A passed outcome requires every planned case. An unchanged starter is a
failed attempt, using the same `gymkit.gym.same_code` normalization as native grading; validate
its pinned starter identity without executing it unnecessarily. Do not publish private inputs, expected values or exception text.

| Observation | Existing completion outcome / treatment |
|---|---|
| All required cases pass with valid complete responses | `passed`, reward `{numerator: 1, denominator: 1}` |
| Starter, mismatch, any comparator exception, malformed/extra response, unsupported candidate value, exit without a response, or candidate limit violation | `failed`, reward `{numerator: 0, denominator: 1}` |
| Independently observed provider/runtime failure, trusted reference exception or trusted parser implementation failure | `infra_error`, reward null; keep the start in the required `all-starts@1` denominator |
| No accepted artifact | Existing unfinished/no-submission journal path; do not call completion with an `unfinished` delivery |
| Uncertain resource ownership or termination | Ledger/cleanup hold, not an outcome enum; block publication/settlement pending reconciliation |

Before admission, unavailable qualification produces no attempt or completion outcome. After
admission, candidate-provided error labels cannot establish infrastructure failure. A well-formed
wrong-typed response that raises in the comparator is a failed case; it is not a reference failure.
Malformed response parsing is a failed case; a fault in trusted parser implementation is
`infra_error` and suspends qualification. Record that distinction privately. Cleanup uncertainty can
coexist with any observed verdict and blocks publication rather than being mapped to a new result
status. No diagnostic label silently removes a start from the denominator.

## CPU timing and GPU work remain explicit requirements

This first functional profile returns no performance time. A supervisor-observed case wall duration
includes startup and serialization and must not be substituted for native kernel/function timing or
compared against an existing native `bench` threshold.

For CPU benchmark mode, first specify the measured interval, warmup/repetition policy, input
lifetime, measurement authority, overhead treatment, threshold compatibility and machine-class/load
controls. Bind that policy to a distinct verifier configuration. Do not silently relax a native
speed gate or use functional success as timed success. An operator-run repeat is additional
evidence, not a repair for an undefined measurement policy.

GPU correctness additionally needs an isolated candidate execution context and bounded, validated
output-buffer transfer to the verifier. No shared writable verifier state, candidate-selected device
handles or unrestricted tensor/object deserialization may cross the boundary. GPU access, driver
isolation, output shape/dtype/size, synchronization and aggregate GPU-memory limits require separate
qualification. The pinned Triton exemplar remains a required end-to-end acceptance run.

GPU timing requires its own reviewed authority and measurement definition. Candidate-reported CUDA
events or a repeated declared time are not promoted to trusted timing. Until a qualifying design and
reference evidence exist, timed ranking is unavailable; functional GPU correctness must not imply
validated timing. Preserve native practice timings as practice behavior.

## Evidence and existing completion integration

Only the authenticated executor produces the completion delivery. Bind its bounded private evidence
to the grant/lease, deployment, task/version, policy, verifier configuration, accepted artifact
digest, approved image/profile and execution identity. Include the mode, verifier-computed verdict,
case coverage, observed resource/cleanup status and qualified hardware record. Omit candidate claims
from authoritative fields. A hardware-class label from `native.hardware` is formatting, not
attestation; its source must be the approved destination registration and verified execution
binding.

Use the existing completion delivery's `evidence_digest` and result-journal publication, not a
second outcome schema. Before `completion.accept` or its schema-2 equivalent, the runtime must
authenticate and validate retained evidence bytes and every grant/artifact binding. Hash matching
alone cannot do that. These internal completion helpers are not an authorization endpoint. Their
trusted-worker label must never be reached by copying an arbitrary runner final payload.

A retained evidence document and its storage/access/retention contract are an implementation task
paired with this producer, not a public standalone sidecar of client assertions. Record timing only
for a qualified timed profile, with its measurement class; otherwise time is null/unavailable. Do
not confuse the completion evidence digest with participation evidence or infer human-only work.

### Confirmation model: non-superseding audit execution

Choose a non-superseding confirmation run. It produces evidence and a proposed immutable
`benchmark_native_confirmation` record bound to the initial result revision ID, both evidence
digests, both grants/execution identities and the artifact/task/verifier/mode/case-set bindings. It
contains confirmation state, not a second score or attempt. The trusted supervisor computes
agreement using `native.rerun_agrees` on validated evidence projections; it never accepts a
caller-supplied agreement boolean. Identical deliveries are idempotent; conflicting records refuse.

Freeze exactly one confirmation grant per initial result revision. Delivery retries resume it;
failures do not silently allocate another run until a versioned retry/amendment policy is reviewed.
The confirmation requires a fresh grant and fresh candidate sandboxes under the approved trusted
worker class, with distinct execution identity. A different physical destination is not required for
this first functional profile: retain both destination identities and label a same-destination
repeat honestly. This is a fresh authorized execution, not statistical or hardware independence.
Timed profiles must define their destination/load policy separately before qualification.

The operator funds confirmation through a separately approved verification reserve, bound to the
original revision and the `native_confirmation` purpose. It is not a new entrant admission and cannot
reuse or reopen an expired entrant hold. Reserve its maximum cost atomically before the grant,
against the operator's capped budget; no reserve means no launch and no confirmation. Attribute its
actual usage/cost to the original attempt's verification cost, retaining funding provenance separately.
Freeze confirmation queue allowance Q and verification allowance V in the policy. For immutable
initial revision time t, `start_by = t + Q` and `expires_at = start_by + V`; V must fit the qualified
profile's full verification budget. These are absolute deadlines under C2, not relative container TTLs.
If the result becomes available too late to start, record confirmation unavailable; no retry or
replayed request extends either deadline. The versioned purpose must implement this separate hold,
settlement and clock policy before it can be enabled.

A named integration gate, proposed `native.confirmed_standings`, must validate the confirmation
record and both authenticated evidence bindings before delegating native ranking to
`ranking.standings`. Confirmation is required for every current graded (`passed` or `failed`) native
revision; agreement confirms either outcome. Current `infra_error` revisions and unfinished starts do not require
confirmation and retain the existing `ranking.standings` counts under `all-starts@1`. If a required
confirmation is missing, invalid, unfinished, infrastructure-failed or disagreeing, withhold the
whole edition's trusted standings, including mixed native/non-native editions. Do not filter out
native cells or attempts or publish a favorable subset. Keep all admitted starts and raw result
histories available in explicitly unconfirmed diagnostics. Disagreement remains in immutable evidence; no averaging, replacement of
the initial verdict or operator boolean override can manufacture confirmation. A changed result
revision invalidates its old confirmation binding and must follow an explicit policy before another
grant is allowed.

Neither existing completion schema implements this audit purpose. Extend the existing grant/lease,
ledger, cleanup and evidence lifecycle with a versioned `native_confirmation` purpose and
`native-confirmation@1` policy before runtime integration. That purpose must never invoke result
revision publication. This is distinct from schema-1 `reverification`, which supersedes a result,
and cannot use schema-2's currently forbidden replacement/reverification path. Ordinary result
revision semantics remain unchanged. Registration and ranking must reject a native confirmation
policy until the executor, evidence writer and ranking gate all support it; dispatch stays closed.

## Implementation order and required evidence

1. Review this design, then implement proposed `benchmarks/native_verifier.py` (bounded codec,
   qualification and parent comparison) and the sandbox invocation bridge with one concrete
   CPU-profile contract. Add a versioned `native_grading` configuration carrying mode, isolation
   profile, both image bindings and case-set digest; update `native.manifest` accordingly. Pin all
   task/mode/profile identities and qualify the selected problem's entire functional case set. Pure codec tests alone do not satisfy isolation.
2. Implement the isolated invocation adapter and a required `native-verifier-docker` CI job using
   the actual pinned CPU exemplar. Run the reference, unchanged starter, incorrect and adversarial
   candidate cases.
   Check parity on declared native functional fixtures, printing and diagnostic truncation, supported
   NumPy/scalar output normalization, wrong-type comparator exceptions, unsupported representations,
   deterministic cases, retained input isolation, no grader/credential visibility, strict response
   handling, child-process cleanup and measured enforcement of each bound.
   Keep the application dispatcher closed; this controlled CI harness is not runtime qualification.
3. Qualify the executor, aggregate budget, absolute deadlines, crash recovery, clock and receipts
   under C2; implement the authenticated evidence writer feeding initial outcomes to
   `completion.accept` / `completion_v2.accept`, plus the versioned non-publishing confirmation
   purpose and `native.confirmed_standings` gate. Test denial before artifact access or work creation. Preserve native regression suites and generic queue fences.
4. Specify and implement qualified CPU timing and GPU correctness/timing profiles as applicable,
   including hardware provenance and rerun policy. Reproduce independent reference cases, including
   disagreement and invalid/missing evidence; fixture agreement is not actual rerun evidence.
5. With owner-approved live configuration/spend, score the pinned CPU and Triton exemplars through
   an Arena edition, perform the trusted reruns, and retain cleanup/cost and outcome evidence.
   Only then assess B3 completion against its full acceptance criteria.

No live workload, new spend, gym pin change, trusted-worker registration or benchmark enablement is
authorized by this proposal. Any implementation limitation must remain visible in the task profile
and release gates; it must not be replaced with an easier scoring definition to pass tests.
