# Can GymHub teach a skill in less time and keep it useful a month later?

[GitHub issue #262](https://github.com/ykirpichev/gymhub/issues/262) · [Original priority list](study-efficiency.md) · Proposed pilot, 12 December 2026

**Start with a problem the learner might already know.** If they solve it and explain the key decision, offer to move on and bring the skill back later. If they struggle, teach just the missing step and have them try again. Spend the saved minutes on applying the principle in a different setting.

For the first release, use NumPy broadcasting in private plans. It has short, checkable questions and real bugs that produce plausible output. Measure recall of the rule, independent application and minutes spent separately. An engineer can remember the rule and still miss the bug.

## A 30-minute session

| Minutes | Learner experience | Where time is saved |
| --- | --- | --- |
| 0–4 | Answer one or two due questions with notes closed. Include a past success when available. | Replace repeated warm-ups with targeted recall. |
| 4–7 | Predict the outcome of a new example and give one reason. | If correct for the right reason, skip the walkthrough. If unsure, ask for a hint. |
| 7–14 | Study one worked example and complete its missing step, or go straight to a harder case. | Give support at the first point of confusion. |
| 14–26 | Debug an unfamiliar case. Write a test that would fail under the wrong explanation. | One task practices diagnosis, implementation and validation together. |
| 26–30 | Compare the prediction with the result, correct the rule in one sentence and see the next review date. | Stop repeating the same pattern once the learner can use it. |

These times are trial defaults. On a check day, the unseen task goes **first**, replacing part of the session so review cannot give away the method. A learner can always request help or skip. Keep assistance available during practice.

## What changes the design

| Question | What the research found | Decision for GymHub |
| --- | --- | --- |
| Can we cut repetition? | In one [math procedure study](https://digitalcommons.usf.edu/psy_facpub/1770/), nine same-session problems gave no detectable advantage over three at one or four weeks. A [randomized mastery-threshold study](https://jedm.educationaldatamining.org/index.php/JEDM/article/view/900) found stricter practice criteria reduced forgetting, with a shrinking advantage over time. | Offer a shorter route for demonstrated competence. Keep extra practice for shaky skills. Test the time savings before making skipping automatic. |
| Will spacing work for programming? | In a [200-student programming experiment](https://doi.org/10.1177/18344909211008264), encouraging practice every three days instead of weekly improved exam results with the same question count. Practice was multiple choice. A [mathematics meta-analysis](https://doi.org/10.1007/s10648-025-10035-1) found clearer evidence for spacing than for quizzing versus restudy. | Redistribute practice first. Check independent debugging directly. Neither result establishes a universal coding schedule. |
| How long should reviews continue? | [Cepeda et al.](https://pubmed.ncbi.nlm.nih.gov/19076480/) found the useful interval between study sessions depended on the desired retention horizon for facts. [Rawson and Dunlosky](https://pubmed.ncbi.nlm.nih.gov/21707204/) found later relearning valuable for conceptual material over one to four months. They measured practice trials, not minutes. | Keep brief reviews available after the final plan day. Show actual delays. Offer a later maintenance check for long-term goals. |
| Does faster practice mean faster learning? | An [89-student programming study](https://doi.org/10.1145/3587103.3594182) found optional code-ordering help improved practice efficiency, with no statistically significant post-test difference. | Use a partial example to unblock a stuck learner. A later unaided task decides whether the shortcut helped them learn. |
| How much explanation helps? | [Bisra et al.](https://eric.ed.gov/?id=EJ1186664) found a positive average effect of self-explanation prompts across 64 reports. A [worked-example review in math](https://eric.ed.gov/?id=EJ1364058) found weaker example effects when prompts were added. [Comparison research](https://doi.org/10.1177/0963721420969365) supports contrasting confusable strategies. | Ask one question at the decision point, such as “When would both versions run but disagree?” Avoid a written explanation after every step. |
| Is personalization worth building now? | In a [time-matched language course](https://pubmed.ncbi.nlm.nih.gov/24444515/), personalized review improved retention over uniform spacing. Evidence for applying those specific gains to ML coding is uncertain. | Begin with simple rules. Compare adaptive scheduling with the fixed schedule only after enough repeated observations exist. |

## Implementation sequence

### 1. Preserve what happened on the first attempt

Start in [plans.js](../../gymhub/board/static/plans.js) and [study-practice.js](../../gymhub/board/static/study-practice.js). These are part of the local study UI under development. Confirm they are present on the implementation branch. Use explicit skill and exercise-family IDs for the pilot. A different random seed or plan URL does not make an item a new application.

- Store a bounded local history per account, separate from guest data. Record the plan, skill, item version, family, exposure, first valid result, help before submission, retry result, timestamp and active seconds. Exclude raw code, answers and chat from this new history.
- Record opening a check before rendering its prompt. Resume the same pending attempt across reloads. Once submitted, freeze the first result. Invalid input and infrastructure failures do not count as errors. Preserve old scores as practice with unknown assistance.
- Capture hint, editorial, tutor, prediction output and relevant scratchpad use before commitment. If evidence is incomplete, say so. A browser cannot verify outside help. Display “First try without in-app help” and keep any learner-reported assistance separate.
- Keep the five recent marks. Replace “Mastered” with “5 of 5 recent exercises correct” and show dated evidence separately. In the notebook, use “Review cycle complete” for finished self-reviews. Remove plan-specific records on deletion. Storage failure must leave practice usable.

### 2. Put recall inside the daily budget

Add a deterministic selector to the [session view](../../gymhub/board/static/prep.js). Store the manual daily budget with the saved plan. For older or imported plans, use the displayed session minutes unless a specific budget exists. Keep the imported plan format unchanged.

- Schedule the first successful check for tomorrow. Reuse the notebook’s **1, 3, 7 and 14 day gaps** between successful due reviews. A miss returns tomorrow. Assisted success earns practice credit and another check tomorrow. Early retries never advance the date. A skip leaves the item due without nagging again that session.
- Reserve up to 15% of the session, capped at five minutes and two questions. Fit whole questions. Prefer one overdue miss and one due success. Merge duplicate notebook and plan entries for the same item. If time is short, show one that fits or offer review later. No due items means no extra screen.
- Use spare minutes first, then defer optional repetition. If no room remains, offer a swap with a named step or defer review. Never silently remove required work. Preserve next-step navigation and completed-plan access. Keep [graded code reviews](../../gymhub/reviews.py) and timed mocks unchanged.

For a learner who succeeds each time and returns on time, the review gaps put ordinary recall on elapsed days **1, 4, 11 and 25**. The **7- and 30-day checks** use different tasks and a separate clock. Report the last gap as five days if the learner practiced on day 25. To measure a full month without practice, run a separate follow-up 30 days after the last exposure.

### 3. Test understanding after the learner leaves the lesson

Count elapsed days from initial study. Reserve the check families from normal drills. Deliver each check once when eligible. If both are overdue, show one fresh check and record the missed window. A late visit cannot earn two delayed passes. If the learner has seen a case, use a reserve case or mark the result as practice.

| Delay | Prompt for the learner | Evidence |
| --- | --- | --- |
| Initial | Predict the result shape for two differently ranked arrays. Explain which axes expand. | Baseline skill and the first missing step. |
| Next day | Predict a new shape from memory, then change one dimension to make addition fail. | Recall and a boundary condition. |
| 7 days | A table needs one offset per row. Adding a vector runs, yet the values are wrong. Diagnose, fix and test it. | Recognizing the rule without a skill label. |
| 30 days | A batch of attention scores has shape `(B,H,Q,K)`. A valid-key mask has shape `(B,K)`. The code runs when `B == Q`, but some queries see padding. Find the cause and propose a regression test. | Transfer to an unfamiliar setting. Define each axis and the meaning of a valid key so attention trivia does not decide the result. |
| 90 days, optional | Try a different application without a refresher first. | Whether longer maintenance is worth its time cost. |

**Scoring.** Ask for a prediction, the causal reason, a working correction and a test that distinguishes the original from the fix. Score each independently. Require all four on the first unassisted submission for a full pass. For the pilot, use checkable choices for the reason and test, plus a checked prediction and correction. Report this as structured problem solving. Score a free-written solution separately with the same rubric before claiming independent code writing. A self-rating never upgrades either result.

**Fixture design for reviewers.** On the week-one case, test a square zero table with distinct offsets. Correct results have constant rows. In the month-one case, right alignment pairs the mask's batch axis with the query axis. Compare `np.where(mask, scores, -np.inf)` with `np.where(mask[:, None, None, :], scores, -np.inf)`. Use different masks per batch, first with `(2,3,2,4)`, then `(2,3,5,4)`. The original silently selects masks by query on the first shape and fails on the second. Use fresh equivalent items for real checks. Keep answers out of learner-facing prompts.

**Verification before rollout.** Extend [private plan tests](../../tests/ui/check_private_plans.cjs) with a controlled clock and [guest tests](../../tests/ui/check_guest.cjs) for isolation. Cover duplicate routes, double submissions, time-zone changes, old data, deleted plans, missing content, help before an answer, a skipped day and a return after 30 days. Run [review regressions](../../tests/test_reviews.py) and check keyboard access and mobile layouts.

### 4. Measure learning first, then test a shorter session

1. **Spacing experiment.** Randomize learners within baseline familiarity groups. Give both arms the same tasks, feedback, minutes and calendar of visits. Exchange the order of a target exercise and an unrelated exercise so the target repeats on the initial day in one arm and the next day in the other. Hold later practice constant. Override normal adaptive review for the pilot skill during the comparison. Use identical check timing and parallel forms across arms.
2. **Outcomes.** Compare the 30-day unaided first-pass rate, the 7-day rate, individual rubric scores, active minutes and help use. Report people assigned, checked and missing per arm, with uncertainty. Pause timing when hidden or explicitly paused, flag long inactivity and report assessment minutes separately. Track time since the last exposure. The week-one check itself teaches, so the month-one result reflects learning with that check.
3. **Speed experiment.** If retention looks promising, compare a shorter diagnostic-first route with the full route under the same spacing schedule. For example, try 24 versus 30 minutes. Before collecting results, select an acceptable loss in delayed performance and size the trial accordingly. Expand only if the shorter route saves measured time and the confidence interval rules out that loss. A small pilot tests usability and informs sample size.

Keep pilot summaries local by default. Use an opt-in aggregate export for a study. No participants have been enrolled.

## Keep up with changing ML practice

Once a week, substitute one optional ten-minute update for familiar practice. Skip it if nothing relevant changed. Keep foundational reviews available. The cadence is a design proposal.

1. **Select.** A course maintainer checks official release notes, primary papers and reproducible benchmarks for a change that affects a learner’s goal. Record the source date, software version, hardware or workload assumptions and last verification date. Distinguish experiments from released behavior.
2. **Teach the change.** Spend two minutes recalling the stable principle, three comparing old and new approaches, and five choosing a test that could disprove a claim. Revisit the decision in a different case the following week.
3. **Maintain.** Link the update to an existing exercise and the board’s [course sources](../../gymhub/board/static/app.js). Review on a relevant release or after 30 days. Hide stale recommendations pending review. Keep old evidence tied to the version assessed. Publish reviewed course content through the [existing catalog workflow](../../README.md).

**Example update for the FlashAttention track.** In March 2026, [PyTorch described a FlashAttention-4 backend for FlexAttention](https://pytorch.org/blog/flexattention-flashattention-4-fast-and-flexible/). The [authors’ paper](https://arxiv.org/abs/2603.05451) explains why faster matrix hardware can expose other bottlenecks. Ask which masking and numerical properties must stay correct, which operation might now limit speed, and what comparison would settle it. Hold shapes, mask, precision and hardware fixed. Check output agreement before timing. A CPU-only learner can reason from published measurements. Verify compatibility before recommending an installation.

## Prototype protocol for issue [#262](https://github.com/ykirpichev/gymhub/issues/262)

Start at [Delayed checks](http://localhost:8080/guest#/plans/retention). After the first recorded broadcasting prediction, choose whether to schedule local follow-ups. During the first 24 hours, an additional unchecked option offers a spacing comparison. It draws an independent random bit per enrollment. This prototype has no central roster, stratification, identity verification or protection against clearing browser storage. Keep it exploratory. Before recruiting, establish consent, allocation and retention of study records, an analysis cut-off and a sample-size plan.

The first two 24-hour windows each allow two minutes of practice. Both groups receive the same broadcasting item and slicing item, hints and explanations, in opposite order. These are requested budgets. Report overruns and missing visits. The timer counts visible work, caps idle gaps at one minute and excludes explicit pauses. It cannot observe outside study. The initial first check, practice after enrollment and follow-up times are separate. A skipped or abandoned item can leave unmeasured time. A learner who returns can see each due task before opening notes.

From day 7 until day 30, check a sensor calibration. From day 30, check a video mask. Score one point each for the numeric prediction, explanation, correction and distinguishing test. Only a fresh four-point submission without recorded or reported help counts as independent success. A previously opened task stays practice on return. Hints are keyboard accessible. Skipping, pausing, self-ratings and graded code reviews cannot award a pass. Day 30 remains available when overdue. For the comparison, flag an unsubmitted day-30 check as missing from day 37 and retain the actual delay on late submissions. Neither exercise establishes general coding ability.

**Offline analysis.** The optional download includes relative times and outcomes. The board sends nothing. With consent, use one final file per participant at the same cut-off and run `python examples/compare_recall.py exports/*.json`. Inspect both denominators, the assignment mix, missingness, help, baseline accuracy, active time and overruns. Compare day 30 first and day 7 second. The return flag counts an additional broadcasting check after 24 hours outside the two assigned visits. It cannot establish intent. Independently count people who never return an export. Exports alone cannot estimate attrition or voluntary returns across all invitees. Keep skips, assistance and missing results separate. No effect on learning or time savings has been measured.

**Technology update review.** The optional three-minute exercise uses the [PyTorch announcement](https://pytorch.org/blog/flexattention-flashattention-4-fast-and-flexible/) for its supported hardware and the limits of the comparison. The fixture in `daily.js` is reviewed against the primary source and checked with `tests/ui/check_daily.cjs`. It uses local topic preferences. There is no crawler or scheduled ingestion. A review expires after 30 days. To withdraw a lesson, remove its version from the release manifest or mark it retracted. Increase the version after revising and checking an answer key. Preserve prior scores separately from current recommendations.

## FlashAttention comparison for [#353](https://github.com/ykirpichev/gymhub/issues/353)

Open the [pilot directly](https://gymhub.dev/#/papers/flash-attention/pilot) before reading the paper.
Bookmark `#/papers/flash-attention/pilot` for the delayed check so the learner sees the question before any review.
After enrollment, the FlashAttention paper also links back to the saved pilot in the same browser and account.
Enrollment is optional. Each browser profile keeps one local run per signed-in account, separate from guest
progress. People sharing a browser profile can inspect local storage. Use separate profiles for a study.

1. Ask the learner to predict how an increase in the maximum changes the previous softmax mass, then choose a reason.
2. Each enrollment gets a random assignment. Both groups have the same three-minute maximum. The reading group gets the written explanation and a worked example. The guided group also gets diagnostic feedback and a targeted practice question with different numbers. A correct unaided diagnosis lets either group skip the walkthrough. Record actual study time separately because learners can finish early.
3. Test a fresh tile update, then ask how to merge results from devices reporting log-sum-exp. Require both the prediction and the reason. Withhold solutions until both answers are committed. Reopening the page preserves previous attempts and hint use. A practice retry never counts as an independent pass.
4. Return seven days after the device question for an unseen streaming-mass calculation. Record the actual delay. Accept attempts outside the window as practice and report them separately.

### Collect and compare

Obtain consent and agree on a cutoff and retention period before recruiting. Use **Download results** immediately after enrollment, again after the first visit, and after follow-up. Collect only volunteered files via a private channel. The random ID links snapshots without an account name. Exports contain outcomes, timing and assistance flags. No prompts, typed answers, code, or chats are exported. Keep the initial snapshots so participants who stop early still count. People who never export are invisible to this analysis.

```sh
python examples/compare_flash_pilot.py /path/to/consented-exports/*.json
```

The report keeps the most complete snapshot per ID. It rejects changes to completed answers, recorded study time or the decision to skip a retry after study ended. Each arm has its own results.

- **First independent pass** measures median active seconds from enrollment through the first correct unaided application or transfer attempt. Show the observed and unobserved counts beside it. The study clock excludes hidden time and caps long idle intervals. Study allowance uses wall time, including time away from the page.
- **Transfer and seven-day recall** report correct independent responses divided by independent responses, with null for no observations. Report assisted outcomes, out-of-window attempts and missing observations separately. The recall window is [168, 192) hours from the end of the first visit.
- **Missing recall** includes two groups. `missing_before_scheduling` counts people whose exports lack a device answer, so no return date is recorded. `missing_after_scheduling` counts people with a device answer and no delayed answer in their exports. A missing export can reflect an upcoming check or an unshared result. Use the agreed cutoff and follow-up records before interpreting absences.
- **Example with synthetic data** — Three guided enrollments yield one correct unaided transfer, one unaided miss and one missing transfer. Accuracy is 1/2. One correct day-seven return, one late return and one absence yield recall of 1/1, with only one of three learners measured on time. The example is covered by `tests/test_flash_pilot.py`.

Review baseline differences, assistance, participation and time together. An independent response means no recorded hint and no self-reported outside help. The browser cannot verify external assistance, enforce a single enrollment across devices or establish prior exposure. Small cohorts, selective return and a single structured item per outcome limit interpretation. Faster successful attempts alone cannot establish better retention or independent kernel-writing ability.
