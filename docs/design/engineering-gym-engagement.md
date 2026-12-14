# Engineering Gym engagement review and delivery plan

12 December 2026 · Public practice path and local simulation review

## Scope

I followed the guest catalog, recorded handoff, rover mission and three code reviews through their results and reload paths. I also checked the signed-in practice entry point. These findings come from a product walkthrough and deterministic runs. They do not measure how often people return. The proposed [practice pilot](../practice-pilot.md) is still the right place to test that.

## Priorities

| Priority | Evidence before this change | Intervention | Acceptance test |
| --- | --- | --- | --- |
| 1. Give agents a role in resolving conflicts | On maps 1–250 the unattended rovers shared a non-base destination in the same round on 151 maps. On 59 maps they planned a move without enough power left for both trips home. The lead saw a warning and two independent controls. | Let the rovers negotiate using the current observations. Compare a sampling plan with a conservative plan. Keep the lead in control. | Challenge a proposed route, preview a counteroffer, revert it without spending power, adopt a plan, and see the actual outcome and decision in the log. Never use future readings in the proposals. |
| 2. Make the reviewer choose evidence | On the first contracts of 250 seeds per mission, every preset probe identified whether a patch matched the contract. That is 1,000 voting, 1,500 forecast and 1,500 cache checks. Users could always push the same button. | Add a test design mode to all three review missions. Keep the preset path for the first rehearsal. | Make an incorrect patch pass on an everyday input. Find an input that disproves it, send the patch back, replay that example and verify the release on independent fixtures. Preserve existing saved trials. |
| 3. Carry decisions into the next session | The engineering link always started with the recording. Individual missions saved work under separate keys, with no overview of the next skill or last unresolved decision. | Offer a browser-local practice path with a recommended exercise, evidence from the last decision and resume links across all five missions. | Leave in the middle of a mission, resume after reload, get feedback tied to the result, and start the next relevant skill. Separate guided work from independent passes. |

The order prioritizes decisions that change the outcome, followed by reasons to come back. These are free simulations. Hosted permissions, live model rollout and ranked scoring remain separate. No conversation, source code, or usage telemetry needs to leave the browser for the practice path.

## Follow-up evaluation

Ask pilot participants to explain why they accepted a counteroffer, construct a failing example without a hint, then choose their next practice task. Observe whether they can recover on a new case and whether they return voluntarily. Completion counts alone cannot establish either outcome.

## Implementation and checks

- [Rover team](https://gymhub.dev/guest#/tasks/engineering/sunset) compares one-round proposals generated from visible readings, charge and current roads. Use the map preview or keep the original. **Run round** commits the choice. The decision log shows the selected proposal alongside the actual moves. An offline check replayed 1,953 alternatives across the first 250 unattended maps and matched the predicted pickups and destinations. There is no guarantee that the next storm will leave the return path open.
- [Test design](https://gymhub.dev/guest#/tasks/engineering/buzzer) is available for voting, forecasting and cache review. A failure stays attached to its revision. To complete the exercise the learner must replay a failing input on a new revision under the same requirement. The four extra turns cover experimentation in free human practice. The original model call limits stay unchanged. Tests exercised 100 cases per mission, the signed-in HTTP scorer and recovery of a saved trial.
- **Training path** under the mission tabs saves a summary of each mission, identifies unfinished work and suggests a next skill. The path distinguishes observation, preset work, guided retries and independent passes. A previously earned check persists when retrying. The learner can clear guest data from Guest practice. Local state is unranked and can be edited or deleted in the browser.

Reproduce the browser checks with the [guest verification commands](../agent-benchmarks.md#verify-a-deployed-board). The relevant regression suite includes `tests/test_team_missions.py`, `tests/test_agent_bench.py` and the mission browser checks in `tests/test_ui.py`. No paid agent run is part of these checks.
