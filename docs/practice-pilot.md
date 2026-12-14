# Practice pilot for solo and agent-assisted engineering

This is a proposed 24-person trial. Nobody has been invited. The two questions are whether engineers choose to return and what they learn by reviewing an agent's work.

## Before the first session

Use the [pilot controls](design/stateful-tasks/pilot.md) on a board with browser workspaces. Confirm that each task opens in Practice, the verifier is available, and participants can use a single agent with their own model access. Agree on workspace and inference limits and who pays before launching anything. Keep the same time allowance and model setup for each group. Record outages and changes to availability.

Recruit 24 engineers who opt in. Explain which attempt records and optional responses will be used. Keep the assignment list, account IDs and interview notes outside the repository. Exclude staff test accounts. Save the board's current task version IDs from the `version` fields of the signed-in `GET /api/env/tasks` response before starting.

## Week one

Start with the two-minute retry simulation. For the paired exercise, use two different 30-minute repository tasks, **Review the batching PR** (A, `terminal/review_batching_pr`) and **Stop the retry storm** (B, `terminal/retry_storm`). Both require reading a contract, changing Python and checking edge cases. Randomly assign six people to each row, balancing experience where practical.

| Group | First session | Second session |
| --- | --- | --- |
| 1 | A solo | B with one agent |
| 2 | B solo | A with one agent |
| 3 | A with one agent | B solo |
| 4 | B with one agent | A solo |

Choose **Practice** in the attempt picker when a task also belongs to the weekly Arena. Use **Start in the browser** for solo and **Human + agent** with **Patch for my review** for assisted runs. The participant starts and submits both sessions. Encourage them to inspect the change and explain a test that could disprove it. Ask for an optional reflection after each submission.

### Invitation draft

> Would you try two engineering exercises in GymHub this week? They take about 30 minutes each. You'll work alone on one and review a coding agent's work on the other. We'll use your attempt records and optional feedback to improve the exercises. You can skip the feedback or stop at any time. We'll confirm the setup and any costs with you before you begin.

## Follow-up and reporting

Leave the catalog available without reminders for 14 days after each person's first start. After that window, interview volunteers using the [interview guide](design/stateful-tasks/interviews.md). Ask for the specific decision they would change, when they last paid for similar practice and who would cover future costs.

Keep a private JSON definition with the actual UTC start, both pinned version IDs and every enrolled account ID. For example, a two-person dry run could use this shape.

```json
{
  "start": "2027-01-04T17:00:00Z",
  "versions": ["replace-with-version-A", "replace-with-version-B"],
  "uids": ["replace-with-first-id", "replace-with-second-id"]
}
```

Use the pilot board's explicit `GYMHUB_STORE` and matching `GYMHUB_STORE_PREFIX`. The command reads existing board records and prints aggregate counts. It sends no invitations and starts no workspaces.

```bash
python -m gymhub.envtasks.practice_report /path/to/private-pilot.json
```

- **Started** counts people who initiated an eligible browser practice session on either version in the first seven days. Report this over all enrolled people. The first start per roster type counts, even if provisioning failed. Check the count with both rosters on distinct versions against the intended assignments.
- **Submitted and passed** use submissions made by the starter and passes from trusted graders. Report each over starts for that roster. Agent contact means the board recorded a tool call. The roster alone says nothing about effort or contribution.
- **Returned** counts people who initiated another eligible browser practice session on any task from day 7 inclusive to day 14 exclusive after their first start. Divide by people with a complete observation window. Report pending follow-up separately. Check for interruptions and reminders before interpreting the count as voluntary return.
- **Reflections and payment interest** count each starter once, taking their latest nonblank payment answer on eligible submissions. Read reflections in the admin panel under Practice. An answer about a hypothetical subscription is only a statement of interest.

Use the results to decide what to test next. If participants stall at setup, fix onboarding first. If they finish but don't return, use interviews to choose a more compelling second challenge. If they return and name a concrete workflow they would pay for, test that offer separately. These small groups cannot establish that an agent caused an improvement.
