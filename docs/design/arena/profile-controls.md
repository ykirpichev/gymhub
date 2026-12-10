# Profile registration controls

`gymhub/envtasks/benchmarks/profile_controls.py` implements the [profile control](execution-authorization.md#profile-control-benchmark_profile_controlsprofile_id)
record of the execution-authorization proposal: `benchmark_profile_controls/{profile_id}`. It does not
complete [#131](https://github.com/ykirpichev/gymhub/issues/131). It adds no route, role, launch record,
permit, provider call, scheduler, revocation sweep, compaction or enablement.

```json
{"schema": 1, "kind": "benchmark_profile_control", "profile_id": "pp_…", "members": ["bj_…"],
 "closed": null | {"reason": "revoked" | "expired" | "retired", "at": 0, "operator_id": "…"}}
```

- `register(store, profile_id, job_id)` pre-reads the published profile strictly through
  `pricing_registry.read_profile` (the profile, two evidence records, two approvals; missing,
  tombstoned or inconsistent refuses). Then, in one transaction on the control: absent → create with
  `[job_id]`; closed or tombstone → `RegistrationClosed`, checked **before** a member replay; existing
  member → returned unchanged, also at capacity; 1024 members → `Conflict` (publish a new `epoch`);
  otherwise insert in sorted order.
- `close_registration(store, profile_id, reason, operator_id=, at=)` needs only a valid profile ID and
  trusted closure data. Absent → create closed with `[]` (closing before publication blocks every later
  registration); the first close wins and freezes `members`; later valid calls and a tombstone return
  the stored record unchanged. `operator_id` (opaque, ≤ 128 bytes, the same rule as approval
  principals) and `at` (non-bool integer, `0 ≤ at ≤ 2^53 − 1`) are trusted inputs: the authenticated
  principal or `board`, and the board's clock; never request fields. The module does not check which
  operator a reason requires.
- `read_control(store, profile_id)` returns `None` (no control yet), the validated control, or the
  permanent tombstone `{"schema": 1, "kind": "benchmark_profile_control_tombstone", "profile_id"}`.
- `control(value, profile_id)` is the strict validator used by all three: exact keys, schema 1, known
  kind, matching profile ID, at most 1024 sorted distinct `bj_` IDs, valid closure, no bools or floats
  where integers are required, ≤ 256 KiB. Corrupt or unknown stored data refuses without being
  overwritten. Inputs and returned values are independent copies.

Callbacks read only their own document and precomputed arguments, with no clock or other reads.
Idempotent outcomes (member replay, later close, tombstone) end the transaction without writing.

**Closing is registration closure only.** It proves that the closed record's `members` are every job
that can ever be registered under the profile, because `register` and `close_registration` are
transactions on the same document: a committed register is in the frozen list, and a register after the
close refuses. It does not revoke the profile, fence any launch record or stop anything already
authorized; the [revocation sweep](execution-authorization.md#profile-revocation-closure-barrier) over
the frozen list is a later slice. Membership is a safety input to the future `authorize`, not launch
authority. There is no delete, compact, reopen, reset or member removal: discarding membership safely
needs that sweep first.

`tests/test_benchmark_profile_controls.py` runs on SQLite and, in the Firestore emulator CI job, on
Firestore: replay and copy isolation, profile pre-read, exact capacity (1024th accepted, 1025th refused,
replays free), first close wins, close before publication, argument bounds, tombstones, corrupt records
left untouched, pure replayed callbacks, lost responses, and 16 rounds of concurrent register/close in
which the final list equals exactly the committed registrations.
