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
The [bounded verifier execution amendment](#amendment-bounded-verifier-execution-profile-native-cpu-functional2)
proposes the next step: profile `native-cpu-functional@2`, which moves the trusted side into
one-shot verifier containers. It is a proposal; nothing implements it yet.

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
error; it should make the profile unavailable for new admissions, which needs a future profile
registry that does not exist yet (until then, operator review). The first profile rejects custom invocation hooks that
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
retain cleanup holds and flag the profile for review (suspension needs the future registry). Never start a last case with a smaller allowance.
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
`infra_error` and flags the profile for review. Evidence carries the distinction as a public-safe reason enum. Cleanup uncertainty can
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

## Amendment: bounded verifier execution (profile native-cpu-functional@2)

Status: partially implemented as a CI harness, not runtime-qualified and not complete (see
[native.md, "Bounded native verifier harness"](native.md#bounded-native-verifier-harness-profile-native-cpu-functional2-ci-only)
for what exists, where each acceptance case is tested, and the gaps that remain). In
`native-cpu-functional@1` (the CI harness), the generator,
reference, parser and comparator run in the host process with no ceilings. Profile
`native-cpu-functional@2` runs all of them, offline qualification included, in one-shot verifier
containers, using two operations, `qualify` and `compare`. On the @2 path the host imports and
executes no task code and no response parser. The host only stages files, hashes, validates
verifier frames, builds requests, and runs the static unchanged-starter check (`same_code` on the
public starter text; nothing executes). Expected values never leave verifier containers. The @1
code, its configuration, `native-verifier-profile.json`, `native-exemplars.json` and their tests
stay unchanged. @2 gets new task identities, a new configuration and a new fixture, and its
digests cannot be compared with @1 digests.

### Per-attempt verifier session

After admission, the supervisor builds an immutable session. Nothing in the task, the artifact or
a container can override any part of it:

- **Images.** The candidate image ID and the verifier image ID are content digests, and they
  must differ. The role configurations are fixed by profile code: user, read-only root, network
  none, capabilities dropped, no-new-privileges, default seccomp, PID, memory (no swap), CPU and
  16 MiB tmpfs limits, no log driver, `--pull never`, and the exact read-only mount list for each
  operation. The verifier never receives the candidate solution, only one case's request file and
  raw response bytes.
- **Grader slice.** The supervisor stages a fresh private slice from the pinned store into a
  directory that it owns and that no container can write. The slice is mounted read-only, and
  only into verifier containers. Profile code fixes its file list; nothing is read from task data:
  - `gym.json`;
  - `problems/<slug>/problem.py`;
  - the files on a reviewed per-exercise dependency allowlist frozen in the configuration;
  - `role.json`;
  - `case_set.key`.

  The pinned Bellman-Ford exemplar imports only `random` and `gymkit.spec`, so its additional
  per-exercise dependency allowlist is empty. Installed `gymkit` is bound by the verifier image.

  The worker loads `problem.py` from that fixed path. It never follows a path named in `gym.json`
  or anywhere else, and refuses a `gym.json` that names one. The starter is not in the slice.
- **Slice ceilings.** At most 32 regular files and 1 MiB in total, with relative paths of at
  most 255 bytes and 4 components.
- **Slice digest.** `H("gymhub-native-slice@2" 0x00 || C({"files": [{"path", "sha256",
  "size"}…]}))`, sorted by path, covering `case_set.key` and `role.json`. `role.json` holds only
  fixed profile data: schema, profile, `params`, wire ceilings and operation ceilings. It never
  contains the root or the configuration digest, so the configuration can bind the slice digest
  without a cycle.
- **Check before every operation.** The supervisor walks the slice with `lstat`. It refuses
  symlinks, hard links, non-regular files, escaping paths, missing or extra entries and ceiling
  violations, and it re-hashes every file against the configuration.
- **Installed code.** The verifier image carries Python, `gymkit`, the codec, the worker and
  NumPy, and the configuration binds that image. A qualified image needs a base pinned by digest
  and dependencies installed with `--require-hashes`. The CI image is built locally from the
  `python:3.12-slim` tag, with NumPy pinned by version only. CI exercises the protocol; it does
  not qualify an image.

### Case-set key

The supervisor generates `K` (32 bytes from the OS CSPRNG) once, when it freezes a configuration
and before that configuration's first offline `qualify`.

- **Reuse.** Every registration recheck, attempt and confirmation for that configuration uses
  the same `K`, and requalification must reproduce the same root with it. `K` is never
  regenerated per attempt.
- **Rotation.** Changing `K` changes the slice digest, so it needs a new frozen configuration
  and a new task identity. No configuration is changed in place.
- **Containment.** `K` and the leaves never reach a candidate container, evidence or logs.

Why a key: an unkeyed digest over inputs and expected values, like @1's public
`case_set_digest`, lets anyone who knows the inputs test guesses for answers with a small domain.
This is a property of the @1 design, noted so @2 does not repeat it. It is not a report of any
disclosure. The CI fixture's `K` is a public test key, and the CI exemplar has no
confidentiality claim.

### Frozen case-set binding

`C(x)` is canonical JSON: UTF-8, keys sorted by code point, no insignificant whitespace. `T(v)` is
the @1 typed-tree encoding. `H` is SHA-256, and `dec(i)` is a canonical decimal string. Every
domain tag is ASCII followed by one `0x00` byte.

`params` is the problem's ordered list of parameter names: 1 to 64 distinct, non-empty, exact
`str` names matching ASCII `[A-Za-z_][A-Za-z0-9_]{0,63}`. It is frozen in the configuration and in
`role.json`. Each case must be an exact `dict` holding every name.

For the cases in generator order (`i = 0..n−1`, `1 ≤ n ≤ 256`):

```
args_i  = [case_i[name] for name in params]     # the reference is called as reference(*copy of args_i)
input_i = H("gymhub-native-input@2" 0x00 || C(T(case_i)))
leaf_i  = HMAC-SHA-256(K, "gymhub-native-leaf@2" 0x00 ||
                       C({"expected": T(expected_i), "index": dec(i), "input": input_i}))
root    = H("gymhub-native-case-set@2" 0x00 ||
            C({"cases": [{"input": input_i, "leaf": leaf_i}, ...], "count": dec(n),
               "params": params, "profile": "native-cpu-functional@2", "schema": "2"}))
```

- `case_i` is the whole case, including fields only the comparator reads.
- The configuration binds `root` as `case_set_digest`.
- The request for case `i` is exactly an @1 request: `{"args": [T(a) for a in args_i],
  "case_id": <32 hex>, "schema": "gymhub-native-request@1"}`. Its exact file bytes come from
  @1 `wire.encode_request` (including its compact field order and trailing newline); hashes and
  traffic counts use those bytes. Responses are @1 responses.

### Verifier frames

Every verifier frame is serialized as `C(x)`, one compact UTF-8 JSON object followed by EOF.
One trailing newline is allowed.
Keys are exact, and the shapes are fixed by the table below.

- **Refused input:** malformed UTF-8, a BOM, duplicate keys at any level, trailing bytes, any
  JSON number or JSON `null`; `true` and `false` are allowed only as the `v` of a typed
  `bool` node. The typed null is `{"t":"null"}` and has no `v`.
- **Scalars:** strings only. A `dec` field is a canonical decimal in its stated range, and hex
  fields are fixed-length lowercase.
- **Depth:** the outer structure is at most 4 container levels deep (result object, `cases` array,
  case-entry object, `args` array); the next node begins an embedded typed tree. Outer arrays
  have at most 256 entries; `params` and `args` have at most 64.
- **Embedded trees:** each typed tree is checked separately against @1 limits (depth 32,
  100,000 nodes, 10,000 items, 64 KiB strings) and decoded only into exact built-ins.
- **No base64.** The supervisor enforces the byte cap while reading, before it parses anything.

| Schema string | Cap | Exact shape |
|---|---:|---|
| `gymhub-native-qualify-control@2` | 1 KiB | `{schema, profile}` |
| `gymhub-native-qualify-result@2` | 16 MiB + 128 KiB | `{schema, status: "qualified", count, params, root, cases: [{args: [node…], input, leaf}…]}` or `{schema, status: "refused", reason}` |
| `gymhub-native-compare-control@2` | 64 KiB | `{schema, index, case_id, count, root, cases: [{input, leaf}…], request_sha256, response_sha256}` |
| `gymhub-native-compare-result@2` | 1 KiB | `{schema, index, control_sha256, status, reason}` |

Cap arithmetic:

- **Compare control.** At 256 cases the control stays under 40 KiB, at about 150 bytes per
  entry. A 16 KiB cap could not hold it.
- **Qualify result.** The argument trees are no larger than the requests, which the traffic rule
  keeps under 16 MiB. The remaining 128 KiB covers at most 256 fixed entries of under 200 bytes
  each and ASCII `params` of under 5 KiB.

Enums:

- **qualify `refused` reason:** `call_hook`, `case_shape`, `case_count`, `unsupported_value`,
  `nondeterministic`, `generator_fault`, `reference_fault`, `self_check_failed` or
  `traffic_limit`.
- **compare `status` and `reason`:**

  | Status | Reasons | Meaning |
  |---|---|---|
  | `passed` | `none` | |
  | `failed` | `no_response`, `malformed_response`, `mismatch`, `comparator_exception` | Candidate faults: the response is empty, fails @1 parsing, differs, or makes the comparator raise |
  | `infra_error` | `verifier_protocol`, `case_set_drift`, `reference_fault`, `parser_fault` | A control or request mismatch, drift, the generator or reference raising, or the trusted parser failing outside its defined errors |

A malformed candidate response is a `failed` case. A malformed or oversized verifier frame is the
supervisor's own `verifier_protocol`, an `infra_error`. These enums and the supervisor's own are
public-safe and are carried in evidence. No raw diagnostic text, case values, input hashes
or leaves are published. The public `case_set_digest` remains part of the execution binding.

### Operations

The worker runs as one container per operation. It writes its frame on a reserved descriptor
and points descriptors 1 and 2 at a diagnostics stream. Reference and grader output can contain
expected values, so the supervisor drains that stream with a bound, keeps only a byte count and
discards the content.

The static unchanged-starter check precedes the recheck: it returns `unchanged_starter`, as
in @1, without starting a verifier container. The admitted start remains counted.

**`qualify`** runs at offline qualification and again at the start of every attempt that passes
the unchanged-starter check, as a recheck. As in @1, the worker:

- runs the generator twice and, for every case, the reference twice, and requires identical
  results;
- refuses call hooks and unsupported values;
- checks that each reference value passes its own comparator after a wire round trip;
- applies the traffic rule below to the reference path.

The supervisor then checks the result frame. It requires `params` to equal the configuration's,
recomputes `root` from the frame's plain fields, and requires that root to equal
`case_set_digest`. It builds every request from the frame's `args`, with a fresh `case_id`. It constructs the
compare control only from this validated state and its frozen configuration, with no caller
overrides. The worker receives the frozen root separately as a supervisor-controlled invocation
argument; the control cannot select that binding. The supervisor accepts a compare frame only
if both `index` and `control_sha256` match the exact outstanding control bytes.

- **At registration:** `refused` means the task is not registered.
- **At a recheck:** `refused`, or a different root, is an `infra_error`. The reason is
  `reference_fault` when the refusal was `generator_fault` or `reference_fault`, and
  `case_set_drift` otherwise.

**`compare`** runs for case `i` only when the candidate exited within its limits with at most
1 MiB on its response channel. The supervisor decides `time_limit`, `memory_limit`,
`response_limit` and `attempt_limit` itself, from the runtime's report and byte counts, without
parsing anything. The container gets these read-only mounts: the slice, the control, the exact
request file and the raw response bytes. The worker checks, in this order:

1. It validates the control and requires its root to equal the separately bound frozen root.
   Before running task code, it recomputes that root from the control's own `cases`, `count`
   and frozen `params`. A shape or self-hash mismatch is `verifier_protocol`. It then reruns
   the generator: a changed count or any fresh `input_j` differing from `cases[j].input` is
   `case_set_drift`. A generator or reference exception is `reference_fault`.
2. It parses the request file. Its hash, its `case_id` and its argument nodes must equal the
   control and the nodes derived from the regenerated `case_i`; a mismatch is `verifier_protocol`.
3. It computes `expected_i`, recomputes `leaf_i`, and rebuilds `root` from the fresh inputs, the
   fresh `leaf_i` and the frozen `leaf_j` for `j ≠ i`. The result must equal the control's
   `root`; a fresh leaf/root mismatch is `case_set_drift`.
4. It checks the response hash, parses the response under @1 bounds, and runs the comparator on
   independent decoded copies of `expected_i` and `case_i`.

A failure in steps 1–3 is an `infra_error` with the category above. A wrong response hash is
`verifier_protocol`. A hostile or inconsistent control or request never yields a verdict.

What a `compare` proves: every input, and `expected_i`, matches the frozen set. It does not
re-execute the reference for the other cases; their leaves are trusted as frozen.

- A changed reference with the same inputs changes `leaf_i`, which gives `case_set_drift`.
- A changed generator fails step 1.
- The recheck at the start of each attempt reruns the whole set, so drift in cases after a first
  failure is still caught there.

### Traffic, memory and storage

- **Candidate traffic:** requests plus responses, at most 16 MiB per attempt, each request and
  response at most 1 MiB.
- **Dispatch rule:** case `i` starts only if the traffic used so far, plus `len(request_i)`,
  plus a full 1 MiB response still fits.
- **Qualification check:** the same rule is applied to the correct path. For every `i`,
  `Σ_{j<i}(len(request_j) + len(reference_response_j)) + len(request_i) + 1 MiB ≤ 16 MiB`;
  otherwise the reason is `traffic_limit`. @1 already bounds the total of requests and reference
  responses in `_case_set`. This adds the per-case reservation, so the canonical reference response path fits all reservations. Other semantically correct
  encodings can consume more bytes and hit the declared traffic limit. No response can
  overshoot the allowance.
- **Stress tests:** the @1 codec stress tests, including 256-case sets, stay. @2 tests use small
  cases to reach the 256-case control bound and large ones to reach `traffic_limit`.
- **Verifier traffic** is counted separately: one qualify control and result, and `n` compare
  controls and results. Mounting a request or response file into `compare` does not count as
  candidate traffic again.
- **Memory:** containers run one at a time. The peak is the larger of the candidate and verifier
  limits plus a supervisor reserve, and it must fit `memory_mb`.
- **Storage:** the caps sum to 66.375 MiB:

  | Item | Cap |
  |---|---:|
  | Slice | 1 MiB |
  | Qualify result | 16.125 MiB |
  | Requests and responses | 16 MiB |
  | 256 compare controls and results | 16.25 MiB |
  | Retained candidate diagnostics | 1 MiB |
  | One tmpfs at a time | 16 MiB |

  That sum plus a stated supervisor reserve must fit `storage_mb`. Verifier diagnostics retain
  zero bytes.

### Budget and deadlines

| Symbol | Wall allowance |
|---|---|
| `Q` | One `qualify`: two generator runs, `2n` reference calls, `2n` self-comparisons and encoding |
| `G` | One `compare`: one generator run, one reference call, parsing, and the comparator on any in-bounds response |
| `A` | The candidate's full per-case allowance, bridge startup included |
| `S` | One container's create, start, stop, remove and inspect |
| `R` | Per-attempt staging, transport, draining and final cleanup |

Registration refuses the configuration unless `verify_sec ≥ Q + n·(A + G) + (2n + 1)·S + R`.

Before every operation, the remaining absolute window must cover that operation's full allowance
plus everything still needed to finish all remaining cases and clean up. Before case `i`, that is
`(n − i)·(A + G + 2S) + R`. Otherwise the attempt ends as `window_exhausted`. No operation starts
with a reduced allowance.

Accounting alone does not bound time:

- Every management step needs its own hard deadline inside `S` or `R`: each runtime call, staging
  copy, drain, removal and inspect.
- If a step overruns its deadline, the attempt is an `infra_error`, and any container whose
  removal cannot be confirmed is held.
- A comparator that exceeds `G` on a candidate value is also an `infra_error`, and the start is
  kept. `G` must therefore be sized for the worst in-bounds value.

These deadlines bound a running supervisor only. They do not give C2's crash survival, a
qualified clock or stop receipts.

### Classification, signals and cancellation

- **Before admission:** an offline refusal registers nothing and creates no start.
- **After admission:** every trusted-operation failure is an `infra_error` and keeps its start
  under `all-starts@1`. The supervisor's own reasons are:
  - `verifier_unavailable`: an image is missing, create or start failed, a slice check failed,
    the worker hit a limit, or no frame arrived;
  - `verifier_protocol`: a frame is oversized or malformed, or has the wrong `index` or
    `control_sha256`;
  - `window_exhausted`.

  These come on top of the worker's infra reasons above. A future profile registry should then
  make the profile unavailable for new admissions; until one exists, an operator reviews it.
- **Cleanup uncertainty** outranks any verdict. As in @1, the result is held from publication
  and settlement until the uncertainty is resolved.
- **Signals.** The worker handles SIGINT and SIGTERM by exiting at once without a frame, and it
  never raises `KeyboardInterrupt` for them. Consequences:
  - a `KeyboardInterrupt` raised by the comparator is `comparator_exception`, a failed case;
  - one raised by the generator or the reference is `reference_fault`;
  - a worker killed by a signal the supervisor did not send gives `verifier_unavailable`.
- **Supervisor cancellation.** The supervisor records the cancellation first. It then discards
  any late frame, and kills, removes and confirms the removal of every container in the session.
  Cancellation produces no outcome, but the admitted start is not erased: it stays in the
  `all-starts@1` denominator through the existing unfinished-start path.

### Real-Docker CI acceptance for @2

The CI job keeps @1's rules:

- an exact test count with zero skips;
- counts-only public output and private JUnit;
- a leftover-container check that fails the job even after cleanup;
- no credentials in the checkout.

In addition, a canary placed in expected values and in reference prints must be absent from every
published log. The cases are:

- **Correct and incorrect submissions:** correct, starter, wrong answer, wrong type, and the @1
  representation parity set. The starter uses static `unchanged_starter` with no verifier
  container; the others go through `compare`. Verdicts must match @1 on the same submissions,
  and the @1 tests and fixtures still pass unchanged.
- **Qualification:** determinism, a recheck equal to the @2 fixture root, and every `refused`
  reason, with `traffic_limit` tested at its boundary.
- **Hostile control:** edited or swapped leaves or inputs, a wrong index, count or root, a
  request with edited arguments or `case_id`, and wrong hashes. Each gives `infra_error` with
  `verifier_protocol` exactly, never a verdict. The in-range wrong-index fixture uses distinct
  arguments so the request mismatch is observable.
- **Drift:**
  - Production staging refuses a changed slice byte before any container starts
    (`verifier_unavailable`).
  - The `case_set_drift` cases use a test-only seam that skips only the slice re-hash. One swaps
    in a reference that changes one expected value with the same inputs; the other changes the
    generator.
  - The tests do not claim that production staging lets changed files reach the worker.
- **Slice:** a symlink, a hard link, an extra file, an escaping path, a `gym.json` that names a
  path, and each ceiling overflow are refused before any container starts.
- **Bounds:**
  - a 256-case control under 64 KiB is accepted, and one byte over is refused;
  - the qualify result cap is tested at its boundary;
  - frames with a JSON number, a stray boolean or null, a duplicate key, trailing bytes, too
    much outer depth or too much typed-tree depth are refused.
- **Trusted code misbehaving in the verifier container:**
  - real looping and real allocating versions of the generator, the reference and the
    comparator;
  - a worker child process that outlives the worker;
  - a reference output flood.

  Each ends as specified: `infra_error`, the frame intact or absent, diagnostics discarded, and
  every container removed.
- **Signals:**
  - a comparator `KeyboardInterrupt` fails the case;
  - an unrequested SIGTERM gives `infra_error`;
  - supervisor cancellation in the middle of `compare` gives no outcome, discards the late frame
    and removes every container.
- **Budget:**
  - an impossible configuration is refused before launch;
  - exhaustion before `compare` gives `window_exhausted`;
  - a management step past its deadline gives `infra_error` with a hold.
- **Candidate isolation:** the candidate sees no slice, no `K`, no leaves and no expected values.

### Gates this amendment does not close

None of the following is closed by this amendment, even once it is implemented:

- C2: the aggregate crash-surviving budget, qualified clock and deadlines, stop receipts, crash
  recovery, and execution-ledger reconciliation of held names;
- the profile registry that would make a profile unavailable;
- executor authentication and trust enrollment;
- the evidence writer and completion delivery;
- the confirmation purpose and `native.confirmed_standings`;
- enforcement of `all-starts@1` at edition, admission and ranking;
- digest-pinned images and hash-pinned dependencies;
- private storage for `K`;
- CPU timing, and GPU correctness and timing;
- owner-approved live scoring of both exemplars.

Dispatch stays closed.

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
