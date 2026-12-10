# Scripted Modal staging checks

`agent_e2e.py` and `team_e2e.py` drive the platform with scripted reference fixes.
They check a platform workflow; they do not measure agent or human ability.
Their existing workflows require Modal credentials and incur provider usage.
The Arena staging runs in gymhub#125 still need an approved run configuration.

The workflows keep both raw process streams and the raw JSON report under
`RUNNER_TEMP`. They publish only `public_summary.py` output, with a 1 MiB input
limit, fixed scenario/status labels, bounded counts and numeric timings. Raw
reports can contain terminal/reference text, internal identifiers and detailed
errors; they are not workflow logs, summaries or uploaded artifacts. An invalid,
missing or oversized report, nonzero runner exit, failed assertion or unexpected
verdict fails the public gate. Diagnostics remain on the disposable runner only.

`cost.estimated_usd` comes from the board's usage estimate. It is not a provider
invoice, and `actual_provider_usd` remains null. `provider_cleanup=not_verified`
is deliberate: the scripts' host-local live map cannot prove a provider-wide
inventory is empty, including resources created by an interrupted request.

This reporting change does not bound the scripts' polling loops or stop all
in-flight host operations. Bounded runtime, an isolated run namespace, independent
provider inventory/cleanup confirmation, failure/revocation scenarios and actual
provider cost evidence remain necessary before claiming A1 staging acceptance.
No new workflow trigger, schedule or cloud run is added by this report boundary.
