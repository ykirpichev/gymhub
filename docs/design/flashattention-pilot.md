# FlashAttention pilot

[Phase 1 proposal](https://github.com/ykirpichev/gymhub/issues/347) · [reader](https://github.com/ykirpichev/gymhub/issues/354)

## Invitation draft

Can you combine two correct attention results and still get the wrong answer?

We’re looking for 15–20 engineers who know Python and have seen attention before.
Start with [a short guided read of FlashAttention](https://gymhub.dev/guest#/papers/flash-attention/quick).
We’ve budgeted 20 minutes for the first read. Move one score and see when averaging breaks.
Check your prediction against the paper, then try two follow-up exercises.
You can read and explore for free without an account or a GPU. Graded work requires sign-in.
The GPU exercise needs an available runner.

Tell us where you got stuck. Signed-in learners can use **Feedback → Report a problem** for private feedback.
If you opt into the learning study, we’ll ask you to come back in a week for one unfamiliar question.

## Before inviting anyone

- Confirm the deployed build includes the short reader, both exercises, private reporting and the optional pilot. Check that an ordinary member can see the two packages and submit a CPU solution.
- Validate the Triton reference on a CUDA host with Triton installed. Run
  `python -m pytest -q -rs tests/test_flash_kernels.py -k shard_merge` and verify the CUDA test ran. Record the GPU type and runner availability. Offer the browser trace and CPU solution if the GPU queue is unavailable.
- In **Admin → Access settings**, check open enrollment, manual approval and whether members can run exercises. Subtract admitted accounts from the total limit and today's sign-ups from the daily limit. Zero means unlimited. Use the smaller remainder. If capacity is short, arrange targeted invites or have the operator approve a specific increase. Keep existing cost limits.
- Agree on consent, follow-up dates, private file handling, retention and a study cutoff. Start with five observers, address blockers and then expand to 15–20.

## Walkthrough for a facilitator

1. **Read and predict.** Time the first meaningful interaction. Compare equal masses, unequal sizes and a late maximum. Ask why both numerator and denominator must change units. Close the paper before recall. Record whether the first prediction was correct, missed or revealed. A skipped step is still available on return. Signed-in learners can use **Feedback → Report a problem** to flag a specific paper step. Check the step and revision in the preview before sending.
2. **Implement on CPU.** Open [Merge attention across devices](https://gymhub.dev/#/gym/flash-attention/shard_merge). Ask for a counterexample to averaging normalized outputs. Try uneven partitions and an empty worker. Use **Feedback → Report a problem** for difficulties or grader problems. Check the same receipt after a maintainer responds.
3. **Implement on one GPU.** Open [Merge shard summaries](https://gymhub.dev/#/gym/flash-attention/shard_merge_triton). Have the learner relate a nonempty worker's stored log-sum-exp to its maximum and mass. Test a late maximum and a fully masked row. Record availability separately from correctness. Shards are simulated on one device.

For the optional [comparison](https://gymhub.dev/#/papers/flash-attention/pilot), enroll **before** the shared walkthrough to avoid priming the diagnostic. Keep any added practice consistent across groups. Use the [measurement protocol](study-recall-pilot.md) and collect enrollment, first-visit and follow-up exports privately. Do not post them on GitHub.

At follow-up, open the bookmarked pilot first. Its recall question is due seven days after the device question, even if the learner never submitted code. Home also offers a separate [streaming merge check](../board.md#from-the-flashattention-paper-to-python) seven days after the first CPU pass. Record its first graded result and any retries separately. A later coding pass cannot fill in a missing pilot observation.

Review time to first activity, time to first independent pass, help, transfer accuracy, seven-day recall and missing outcomes separately. For each corrected report, ask the reporter to [check the new version and confirm the fix](../board.md#checking-a-private-resolution). Count a correction as verified only while its receipt is verified. The board-wide inbox summary includes people outside the walkthrough, so collect the pilot counts separately. Record the package revision and hardware for exercise reruns. Report how many people tried each step and how many had a working GPU. Small voluntary samples can identify friction. They cannot establish a general speedup.

## Prepare the review

Copy [the blank observation sheet](../../examples/flash_walkthrough.csv) to a private directory outside the repository. Use one row per consenting walkthrough participant, including people who skip the optional comparison. Leave unknown observations blank. Enter zero only when you observed zero.

| Column | What to enter |
| --- | --- |
| `participant` | A unique local code for this sheet. Omit names, emails, report text and browser enrollment IDs. |
| `first_activity_seconds` | Whole seconds from opening the reader to the first meaningful action, such as changing a score or committing a prediction. Use the same definition for everyone. |
| `cpu`, `gpu` | Record each stage as `passed`, `attempted` (tried without a recorded pass) or `skipped`. Use `unavailable` for GPU access failures. |
| `voluntary_return` | Agree on an observation window in advance. Record `yes` for an unprompted return outside assigned checks, `no` for a confirmed absence after that window or `pending` while waiting. An assigned seven-day visit alone tells us nothing about voluntary return. |
| `corrected_reports`, `verified_reports` | Enter both counts together. Count each corrected report once and include it in the verified subset only after the reporter confirms the fix. |
| `rerun` | For one agreed exercise per participant, record `reproduced`, `different` or `inconclusive`. Keep package revision and hardware in private notes. Leave blank if nobody reran it. |

Run the following command from the repository root with private paths. Omit the JSON files for a walkthrough alone, or omit `--walkthrough` to review only the randomized comparison.

```sh
python examples/compare_flash_pilot.py --markdown \
  --walkthrough /private/study/walkthrough.csv /private/study/exports/*.json
```

The two sections can cover different people. The report never joins their records. Remove `--markdown` for aggregate JSON. Review the output privately because even aggregate counts in small groups can reveal individual outcomes.
