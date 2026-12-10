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

Board startup polling stops after 30 seconds; workspace/session readiness after
300 seconds; verdict polling after 600 seconds. A late response is refused and no
new poll starts after the deadline. These are cooperative limits: a synchronous
HTTP request already in progress retains its 60-second socket timeout, which is
not a hard wall-clock timeout against a trickling response. HTTP bodies are capped
at 4 MiB. Terminal connections have a 180-second operation deadline, 60-second
marker waits, 64 KiB messages and a 4 MiB total receive allowance (including control
messages). Timeout or output exhaustion fails the check. Team actors use one
60-second join allowance; unfinished actors prevent submission, and their next
HTTP call is refused after the stop signal. They are daemon threads.

These bounds do not stop in-flight host/provider operations or establish a hard
end-to-end script deadline. A hard runner boundary, an isolated run namespace, independent
provider inventory/cleanup confirmation, failure/revocation scenarios and actual
provider cost evidence remain necessary before claiming A1 staging acceptance.
No new workflow trigger, schedule or cloud run is added by this report boundary.
