# Study efficiency in GymHub

Track the first two priorities in [GitHub issue #262](https://github.com/ykirpichev/gymhub/issues/262). The [implementation plan and evidence review](study-recall-pilot.md) extends the original experiment to 30 days, adds a deeper transfer check and proposes a way to keep ML material current. The updated plan counts elapsed days from the initial session.

**Start by bringing yesterday’s successful work back into today’s plan.** Ask the learner to solve a short problem from memory before showing yesterday’s notes. Give feedback, then check a new application several days later. Pay for those minutes by replacing some same-day repetition.

The goal is to **solve more unfamiliar problems independently a week later for the same study time**. This proposal covers private study plans, adaptive practice and ML interview prep. The ranking weighs research strength, how often the gap can arise, and how much existing software and content we can reuse. It is a product judgment. No GymHub learning gains have been measured.

## Missing pieces in priority order

| Rank | What’s missing | First change to try | Relative effort |
| --- | --- | --- | --- |
| 1 | Review of successful work inside the daily plan | Open with one or two due questions, including one previously answered correctly. Count review against the daily budget. | Medium |
| 2 | Evidence of independent learning | Separate completion, corrected practice and delayed success on a new problem. Replace the current “Mastered” claim with what was observed. | Medium |
| 3 | A useful next step after a wrong answer | Offer a relevant hint, then a fresh attempt that tests the same reasoning. | Small for one topic |
| 4 | Reliable selection of the next exercise | Map exercises to skills explicitly so that a missed question leads to relevant practice. | Small for one course, larger across courses |
| 5 | A path from an example to independent work | Show a complete solution, leave one step for the learner, then ask them to solve a fresh problem unaided. | Medium |
| 6 | Practice choosing between similar methods | Mix a few related problems without naming the method in advance. | Medium |

Build the first two together for one skill. Hand-pick the items for that trial. Do the mapping work in rank 4 before expanding automated recommendations across courses.

### 1. Make spaced recall part of the session

The [Home review queue](../../gymhub/reviews.py) covers solved code exercises. The [mistake notebook](../../gymhub/board/static/plans.js) schedules missed checks and predictions. A correct first check creates no notebook review. The manual planner groups topics and avoids reusing exercises. The [AI planner](../../gymhub/board/planner.py) requests interleaved recall, but the [session view](../../gymhub/board/static/prep.js) starts with the next unfinished step.

Reserve a few minutes for due work before new material. Prefer an overdue miss, then sample a previous success. Hide the old attempt until the learner answers or asks for help. Allow skipping, carry unfinished reviews forward and leave graded code reviews separate. If nothing is due, start the planned work immediately.

[Latimier et al. (2021)](https://doi.org/10.1007/s10648-020-09572-8) found a substantial advantage for spacing retrieval over doing it all at once, with no clear overall winner between expanding and equal intervals. [Rawson and Dunlosky (2011)](https://pubmed.ncbi.nlm.nih.gov/21707204/) found that relearning conceptual material in later sessions improved retention at relatively little extra practice cost. Start with the existing intervals. Test how much review fits before tuning the schedule.

### 2. Distinguish practice from retention and transfer

In a local simulation of the [skill map](../../gymhub/board/static/study-practice.js), five distinct broadcasting drills in one sitting earned “Mastered.” One was initially wrong, corrected immediately and still scheduled for tomorrow. A notebook self-rating can also count as a correct result.

Keep the five marks as recent practice. Preserve the first response separately from retries. Record whether the learner saw a hint, explanation, tutor response or output before answering. Label self-ratings separately. Show “Solved independently after 7 days” only when the evidence supports it. A new set of numbers checks the same procedure. A debugging problem checks whether the learner can recognize when to use it.

[Soderstrom and Bjork (2015)](https://pubmed.ncbi.nlm.nih.gov/25910388/) explain why smooth practice can be misleading. [Pan and Rickard (2018)](https://pubmed.ncbi.nlm.nih.gov/29733621/) found that practice testing helped learners apply knowledge to new tasks on average across 122 experiments, with substantial variation by task. A [randomized Python study with 52 developers](https://www.anthropic.com/research/AI-assistance-coding-skills) also found lower immediate quiz scores with AI assistance. It did not test long-term retention or GymHub’s tutor. Keep help available during learning and measure independent performance separately.

### 3. Turn a miss into a correction

[Generated drills](../../gymhub/board/static/study-practice.js) already explain their answers. For typed and choice questions, the [course grader](../../gymhub/kinds.py) often gives only a retry message on a miss. The private plan shows authored hints separately. In the local PyTorch and NumPy course, **49 of 50** automatically checked non-code exercises have a hint file and **50 of 50** have an explanation.

Offer the first hint beside the error. For a broadcasting mistake, ask “Which dimensions line up when you start from the right?” Let the learner revise, explain the rule after success or an allowed reveal, then offer a different example. Preserve answer-key restrictions. Track whether the next independent attempt succeeds.

[Van der Kleij et al. (2015)](https://journals.sagepub.com/doi/10.3102/0034654314564881) found larger average learning effects for explanatory feedback than for correctness alone across 40 computer-based studies. The exact hint sequence is a design choice to test.

### 4. Use the skill each exercise actually teaches

The [Home catalog](../../gymhub/board/app.py) omits concept tags. The [classifier](../../gymhub/board/static/plans.js) recognizes 33 of 79 non-lesson exercises by slug or title in the local course. All 79 have concept tags. Some lie outside the nine supported skills, and a match can still be misleading.

For example, `perfect_mse` tests broadcasting but gets no match. Both `backward_twice` and `grad_accumulation` route to accumulation, although the first asks why a computation graph cannot be reused. Give each pilot exercise a reviewed primary skill and a stable ID across plan steps. Keep unsupported skills unclassified. Verify both examples before widening coverage.

### 5. Remove guidance gradually

The board has lessons, runnable examples, fill-ins and a scratchpad. Plans can still jump straight from reading to an open coding problem. For unfamiliar skills, label the steps of one worked solution, ask the learner to complete a missing operation, then remove the scaffold. Let experienced learners try the independent problem first.

In [Margulieux et al. (2020)](https://digitalcommons.unomaha.edu/compscifacpub/77/), introductory programming students given examples organized by subgoal did better on quizzes and fewer failed or withdrew. Average exam gains were inconclusive. [Atkinson et al. (2003)](https://doi.org/10.1037/0022-0663.95.4.774) studied gradually removing worked steps. Check transfer separately before rolling this out broadly.

### 6. Mix problems when the choice of method matters

After learners can handle each operation separately, give them two matrices with one vector per row. Alternate between asking for a dot product for each matching pair of rows and a matrix of scores for every possible pair. Hide the skill title until feedback. Check whether learners choose correctly on unseen examples.

[Brunmair and Richter (2019)](https://pubmed.ncbi.nlm.nih.gov/31556629/) found a small benefit for mathematical tasks and stronger effects when categories were similar. Results varied by material. Keep coherent introductions and avoid shuffling unrelated lessons.

## Original experiment sketch — broadcasting

| When | Learner task | What it tells us |
| --- | --- | --- |
| Day 1 | Study an example, then solve `broadcast_shape_answer`. Record the first response and any help. | Can they predict a shape today? |
| Day 2 | Before showing notes, predict the result shape for `(3, 1) + (4,)`. Explain which axes expand. Include learners who were correct on day 1. | Can they recall the rule after a delay? |
| Day 7 | Give a previously unseen bug. A `(4, 4)` table needs a different offset per row. Adding a `(4,)` vector runs but produces incorrect values. Ask for a diagnosis, a fix and a test. | Can they apply the rule without a topic label or a hint? |

For the final check, award a pass if the learner identifies that the vector aligns with columns, corrects the operation with `table + offset[:, None]` or an equivalent fix, and supplies a test that fails before the fix and passes afterward. For example, a zero table and four distinct offsets should produce constant rows with different values across rows. Keep the solution and test criteria hidden until the attempt.

**Compare equal study budgets.** Randomly assign learners to same-day practice or the same amount of practice split across days 1 and 2. Keep examples, feedback, total minutes and day-7 assessment identical across groups. Record baseline familiarity. Report the fraction solving the day-7 task unaided on the first try, actual active study minutes, and follow-up completion by group. Report missing follow-ups separately. For a small pilot, use results to identify friction and estimate uncertainty.

The dates and question count are starting choices. [Yang et al. (2021)](https://pubmed.ncbi.nlm.nih.gov/33683913/) found an average benefit of classroom quizzing across 222 studies. [Murray et al. (2025)](https://doi.org/10.1007/s10648-025-10035-1) found a clearer benefit for spacing in mathematics than for testing versus restudy. That uncertainty is why the pilot measures independent debugging under a fixed time budget.

*Audit scope, 12 December 2026.* Counts come from the local `gyms/pytorch-numpy/problems` snapshot, which differs from `gyms.lock`. The 50 checks cover answer, choice, order, match and fill. Classification counts use only catalog titles and slugs. A live check can also supply prompt text. These are content and code observations, not learner telemetry.
