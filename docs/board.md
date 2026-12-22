# Using the board

**What would you like to learn or practice?** On [Home](http://localhost:8080/), enter a goal such as “I want to understand NumPy broadcasting” and choose **Find practice**. GymHub matches your words to available lessons, exercises, drills and labs in your browser. You can narrow the results by duration.

If you’re signed in and have a plan saved in this browser, Home shows your next step and progress. It prioritizes the plan you last opened and resumes an unfinished step where you left off. Once you finish a plan, Home suggests another unfinished plan if you have one. Otherwise, you can review your work or choose **Explore another goal**. You can switch plans anytime under **My plans**.

GymHub combines [active recall and spaced repetition](https://doi.org/10.1007/s10648-020-09572-8). For example, you can try a broadcasting drill on the [knowledge map](http://localhost:8080/guest#/plans/map), predict the shape of an array before running the code, then revisit missed predictions in the [mistake notebook](http://localhost:8080/guest#/plans/mistakes) a few days later.

To explore recent developments, open [Plans](http://localhost:8080/guest#/plans) and expand **Stay current**. You can test your reasoning about FlashAttention-4 against a worked example and read the linked PyTorch announcement. These links open guest practice on a local board. Signed-in learners can use the same tools under **Plans**.

The board includes an editor and progress tracking. For graded code submissions, machines you add pick up jobs and run the tests (see [Self-hosting](self-hosting.md)).

## Finding your next activity

Open a course from **Learn** and choose **Start** or **Continue**. The outline opens the chapter containing your next activity. Select a chapter title to expand or collapse it. **Filter** shows only matching activities and expands their chapters. If you see **Filter · On**, open it and choose **Clear filters** to return to the full outline.

In a lesson, use **Contents** for chapter summaries. Choose **Mark as read** to record progress, then follow the named **Next** link at the bottom. The last lesson links back to the course if there are no more activities.

## Giving feedback

When signed in, choose **Feedback** in the header, in the account menu on a phone, or in the IDE status bar.

- **Comment on content** suggests a change that may become a public GitHub issue. To quote a passage, select it before opening **Feedback** and choose **Comment on selection**. Review the quote before sending.
- **Report a problem** opens private reports. On supported activities you can preview a new report before sending it to board admins. Choose **My reports** to check for replies.

### Checking a private resolution

Once an admin replies, open **Feedback → Report a problem → My reports**. Choose **Open reported activity** for a paper or exercise. For a local plan, open the reported step in the browser that holds the plan. Review the activity, then reopen **My reports** there. The receipt compares the revision you are viewing with the one you reported.

Choose **Confirm fix** if the reply or change resolved the problem. This records your confirmation and the revision you checked. It has no effect on grades. If the problem persists or returns later, expand **Still having trouble?**, add an optional note and choose **Reopen privately**. The same receipt returns to the admin inbox. A stale reply or confirmation requires reloading the receipt.

Admins can expand **Recent report outcomes** in the inbox. It covers the 100 most recently submitted reports across the board. The reopen rate counts distinct reports reopened at least once among those resolved at least once. Time to first confirmation runs from submission to the learner’s first confirmation, even if the report reopens later. The current verified count excludes reopened reports until the learner confirms another resolution.

## From the FlashAttention paper to Python

Start with the [20-minute reader](http://localhost:8080/guest#/papers/flash-attention/quick). After the last step, choose **Code the merge in your browser**. You can run the examples without an account. When they pass, sign in to run the hidden tests and choose **Keep my work**. Your reading position, completed steps, first predictions and notebook move to your account in this browser. On a shared device, choose **Leave separate** to leave guest work untouched.

In [Merge attention across devices](http://localhost:8080/#/gym/flash-attention/shard_merge), repair the Python starter and choose **Submit** for grading. The paper link above the problem takes you back to the step you were reading. You can preview the exercise as a guest. Only a graded pass schedules the follow-up.

Seven days after the first pass, open **Start without hints** on Home or in the exercise. Implement a streaming merge from a different summary format. The check uses a separate scratch copy and keeps hints and Coach closed until you pass. You can reload in the same tab. The board remembers whether your first graded submission passed, even if you retry. Your original code and regular review dates stay intact. This check is separate from the optional learning pilot.

## Quick refresher

All 26 built-in gyms have a topic reference for every practice exercise and lesson. Choose **⋯ → Quick refresher** in a code lab or **Quick refresher** after a lesson. You can also press **Alt+Shift+R** (Option+Shift+R on Mac). On desktop you can keep editing with the reference open. **Escape** returns you to your work. Looking up a concept leaves your draft and hint count unchanged.

Every Algo gym practice problem and lesson opens a relevant card. Choose **All topics** to browse by lesson, or search for “fewest steps”, “prefix sum” or “Fenwick tree” and press Enter. Many cards let you expand pseudocode or switch a short example between Python, C++ and Rust. **This exercise** brings back the opening card. When choosing an algorithm is part of the problem, **Show suggested method** lets you decide when to see it.

**ML Coding** opens a topic card for every exercise and lesson. Coding problems include a short Python example. Search for an operation like `np.logaddexp` or a topic like “LoRA”. Select **NumPy & PyTorch** for the full function sheet, then **← ML Coding** to return to the same card or search.

**ML Fundamentals** covers every track, from learning paradigms through experiments and the breadth round. Cards use a separate example so you can check the idea against your own work. On questions that test recall, open **Review the method** when you want more detail.

**NumPy & PyTorch** opens on the current concept across all 11 tracks. Use the paired function table for syntax and shapes. For example, **Sliding windows** links to an interactive NumPy lab. You can also reach this sheet from ML Coding, LLM Coding, LLM Fundamentals, ML System Design, Distributed GPU and both USAAIO rounds.

**Other courses** use the same book and search. In CUDA, try “bank conflicts”. In Consensus, try “quorum”. In a chip design exercise, look up “slack”. A card shows the idea, a small example, a common mistake and a lesson link when the track has one.

**Repository and team practice** puts the book near the task title or beside **Task** in a live workspace. The book is outside the terminal. Keyboard shortcuts work when the board has focus.

Independent checks and timed mocks keep the reference closed.

## GymHub ML 100

Open [ML 100](http://localhost:8080/#/ml100) from **Learn** or **Plans**. The path combines 46 coding problems and 54 short checks from four CPU courses. Allow about 18 hours for a first pass, based on the exercises’ time estimates. Each module has an optional lesson and ten graded exercises.

| Exercises | Module | What you’ll practice |
| --- | --- | --- |
| 01–10 | Arrays & vectorization | Find a broadcasting bug and compute pairwise distances. |
| 11–20 | Data & evaluation | Prevent leakage and measure classifier performance. |
| 21–30 | Classical models | Train regression models and select a tree split. |
| 31–40 | Gradients & autograd | Implement reverse-mode differentiation and check gradients. |
| 41–50 | Training neural nets | Train a two-layer classifier and check its loss. |
| 51–60 | Reliable experiments | Quantify uncertainty and control false discoveries across multiple tests. |
| 61–70 | Efficient training | Batch variable-length inputs and estimate communication costs. |
| 71–80 | Transformers | Assemble a GPT forward pass. |
| 81–90 | Retrieval & ranking | Fuse ranked lists and evaluate approximate search. |
| 91–100 | Production inference | Batch requests and estimate serving capacity for peak traffic. |

The optional [placement check](http://localhost:8080/#/ml100/check) asks one question per module. Missed topics come first in recommendations. You can retake it or choose any module. Placement answers and your resume point stay in this browser under your account.

**Submit** records progress on the original exercise. Prior solves count, and you can resume an unfinished exercise from Home. Lessons and placement questions give no credit toward the 100. If a course is unavailable, its exercises retain their numbers and wait until the course returns.

For a private schedule, choose **Study privately**, pick a daily target and preview the plan. It includes available unsolved exercises in the selected module. A task longer than the target gets its own day. Checking off a private task leaves your graded progress unchanged.

### Weekly ML engineering challenge

Open the [weekly challenge](http://localhost:8080/#/ml100/weekly) for two short checks and a Python exercise about one engineering problem. A new case opens every Monday at 00:00 UTC. The ten cases rotate through the ML 100 modules. Finish all three tasks to unlock a debrief with a way to test your solution.

Your score is private. A passing submission counts for the week you submitted it, even if grading finishes later. You can submit from the original course or ML 100. Previous weeks’ solves still count toward the curriculum. Questions open blank in the challenge, and the Python editor uses your regular workspace.

**Copy challenge link** shares a dated link. Each learner sees their own results. After the deadline you can still use that link to practice or review the debrief without changing the week's score.

### Community solutions

Open **Community solutions** on a Python exercise. Once you pass its current tests, you can read up to six recent approaches from other learners. Sharing is optional. Review the exact code from your latest passing submission, add a short explanation and choose **Publish solution**. Check both for personal details first. The board leaves out your profile, email and grader output.

Each exercise has one shared solution per learner. New submissions never replace it automatically. Use **Stop sharing** on the exercise or [manage your shared solutions](http://localhost:8080/#/ml100/shared) even if the course is no longer available. If the tests change, earlier solutions disappear from the feed.

**Report this approach** hides that version for you, even if an admin later dismisses the report. Choose a reason and select **Send report**. Reports stay separate from your draft explanation. Each learner can report a version once.

Admins can open [Reported solutions](http://localhost:8080/#/ml100/reports) from **Admin**. Choose **Review solution** to see the reported code and explanation while they are still shared. **Dismiss reports** leaves the post available to other learners. **Hide solution** removes the reported version from the feed and keeps the author's grade and submission intact. A report never applies to a replacement. If the author withdraws or replaces the post or the course becomes private, the old code is unavailable for review.

### Adaptive review and your skill profile

The day after you solve your first graded exercise in a module, open [ML 100](http://localhost:8080/#/ml100) and choose **Start review**. You’ll get up to two short questions a day. Modules with a missed check come first, followed by topics with due mistakes in your notebook, then topics missed during placement. Within each group, the oldest due date comes first.

Each module has four recall questions. A correct answer schedules the next one after 3, 7 or 14 days. A miss gives you an explanation, a related exercise and another try tomorrow. You can leave a question unanswered and return later. Expanding **Skill profile** shows graded solves, successful recall checks and the next review for each module. Recall history stays in this browser for your account. Graded exercise progress and the separate code review schedule stay unchanged.

## Practice without signing up

Choose **Practice as a guest** on the welcome page or open [guest practice](http://localhost:8080/guest). Try a scripted incident, practice a skill on the knowledge map, or open the Python scratchpad. You can also create a manual study plan, import study cards and review missed predictions.

[Browse all courses](http://localhost:8080/gyms) to find open courses and previews. On GymHub, FlashAttention (including its kernel lab) and PyTorch and NumPy are open to guests. CUDA and other preview courses offer their first lesson and first two exercises where available. Algo gym offers separate previews for [Algorithms](http://localhost:8080/gyms/algo/sweep_lesson) and [Advanced Algorithms](http://localhost:8080/gyms/algo/dc_lesson). Each activity has a shareable address such as `/gyms/flash-attention/attention_basics`. For members-only activities, guests see a summary and can sign in to continue. [Paper guides](http://localhost:8080/papers) stay public. Both libraries work without JavaScript.

Self-hosted boards can set `GYMHUB_OPEN_COURSES` to a space-separated list of course IDs. An empty list enables previews for all eligible courses. Leaving the variable unset keeps all published public repository courses open. This setting never publishes private courses or community uploads.

Guests use the same **Learn** search, course outlines, contents drawer, quizzes and code editor as members. Mark a lesson as read, tick off checklist items or edit a draft in any starter language. Community uploads stay behind sign-in. An empty course list still leaves the adaptive drills and scratchpad available.

**Check answer** sends the current answer to GymHub for a one-time check against the published answer key. This works for short answers, multiple choice, ordering, matching and fill-in questions. The board returns feedback without creating a job, saving a submission or calling an AI model. Written answers stay in the browser until you choose to submit work from an account.

**Run examples** runs Python in a sandbox in your browser. The first run downloads Python and NumPy. Passing examples gives you a local checkmark. Sign in for full grading, GPU or hosted compute, agents, AI tutoring, generated plans and team competitions.

When you sign in, check the account shown before choosing **Keep my work**. GymHub moves guest plans, notes, code drafts, written answers, checklists, paper bookmarks and practice history into that account in this browser. You can choose **Leave separate** and return later through **Keep guest work…** in the account menu. Anyone using the same browser profile can see guest data. Only move work that belongs to you.

The transfer does not sync across devices, submit answers or award grades. Find ungraded exercise history on Home. Existing member drafts take priority. Conflicting drafts remain in guest mode. Older shared drafts without an owner stay untouched and do not load into member editors. **Clear guest data** removes only the remaining guest records on this device.

## Where to start

Choose **Create a study plan** on Home to carry your goal into the planner. You can also choose [**+ Create plan**](http://localhost:8080/#/plans/new) on Learn or Plans. With the [AI planner](agents.md#creating-a-private-study-plan) enabled, describe what you want to learn and what you already know. Choose **Generate plan** and keep the tab open. GymHub saves a valid plan in this browser. Reopen it from [Plans](http://localhost:8080/#/plans) in the same browser profile.

For example, enter “I know Python and want to implement online softmax”, set **Study days** to 3 and **Minutes per day** to 20. The planner checks for exactly three study days with at most 20 estimated minutes of activities each. The time limit applies to estimates, so you can keep working as long as you like. Leave either field blank to let the planner decide.

For a local plan without inference charges, [choose topics manually](http://localhost:8080/#/plans/manual). Enter comma-separated topics, days and minutes per day. GymHub previews matching CPU exercises as you type and flags shorter schedules if the catalog runs out of matches. Choose **Create & open plan** to start. You can also import a plan from an external chat on the Plans page.

**Check an answer.** On a private plan step, enter a short answer or complete a choice, ordering, matching or fill-in exercise. Choose **Check answer** or press Enter in the answer field. GymHub checks your response against the course key and shows feedback. You can edit and retry. The board applies its usual retry limits but does not save a graded submission or change your course progress. A correct answer completes the step.

**Submit code from a plan.** On a Python coding step, **Submit** next to **Run** grades your code like the course editor does. A pass completes the step and is recorded in the course. For other languages the step links to the course editor. An exercise you solve in its course after making the plan completes its step too.

**Python scratchpad.** On a private plan step or Python lesson, choose **Run example** to execute a snippet in the current session and keep your draft. Choose **Copy to scratchpad** to append the code and select it for editing. Choose **Run** or press Ctrl+Enter (⌘Enter on Mac) to run the selection or the entire draft. Each expression displays its value. NumPy is available as `np`. **Try NumPy strides** inserts an editable example. Change the dtype or slice and compare the results.

**Run on** defaults to **Browser** each time you open a step. The first run downloads Python and NumPy. No personal worker is needed. Variables last until you leave the step, reload, switch runtimes, stop a run or choose **Reset session**. Runs stop after 20 seconds of execution. On browsers with WebGPU and WebAssembly JSPI, `import torch` loads the experimental [torch-pyodide](https://pypi.org/project/torch-pyodide/) implementation. It supports a subset of PyTorch and can differ from native PyTorch.

On a gym step or lesson, signed-in learners with permission to run code can choose **Modal · CPU** for CPU gyms. Admins can also choose a Modal GPU for GPU gyms. Each run sends the selection or full draft through the board to a fresh sandbox without network access. The board temporarily stores the job and output, clears the code on completion and charges the usual cloud allowance. Scratch runs leave your saved solution and course progress unchanged. Debug, Predict and variable inspection use the browser.

The board needs `GYMHUB_GPU_FALLBACK=1` and, for CPU, `GYMHUB_PYTHON_FALLBACK=1`. Deploy the Modal task host with its grader image and wake link and let it send a heartbeat advertising `python_scratch`. Older grading hosts cannot accept scratchpad code. Browser execution works independently.

**Predict.** Choose **Predict** beside a Python example or in the scratchpad to make a guess before running the code. Compare the full output, including each displayed expression, or choose Shape, Strides or Dtype. Use a variable name like `a`, a NumPy transpose like `a.T`, or leave the variable blank for the last displayed array or tensor. **Run & check** runs the code shown once and explains the comparison locally. Predictions never submit a course answer or contact the tutor.

**Mistake notebook.** Open [Mistake notebook](http://localhost:8080/#/plans/mistakes) from Plans or the scratchpad. A missed checked answer or prediction creates a local review for tomorrow. Retry when due to advance through intervals of 1, 3, 7 and 14 days. Early correct attempts keep the review date. A miss restarts the schedule. Open **My attempt & feedback** to review from memory. **Remembered** advances a due item and **Review tomorrow** restarts it. Review records stay in this browser for your account. Prediction snippets over 4,000 characters are excerpted. Removing a plan removes its associated entries.

**Adaptive practice.** Open [PyTorch and NumPy](http://localhost:8080/#/gym/pytorch-numpy) or the [knowledge map](http://localhost:8080/#/plans/map). Choose **NumPy**, **PyTorch** or **Mixed** to set your recommendation focus for this browser. You can still choose any skill or level. **Practice similar** opens a related drill after a missed check on a supported topic.

Select an array cell, build a shape from the input dimensions or trace a gradient. Type or build your prediction, optionally choose **Confident** or **Unsure**, then choose **Check answer**. After a miss, use the hint to revise your prediction or open **Show solution**. These examples work without Python or WebGPU. **Experiment in Python** opens the prefilled scratchpad below the drill. **Try another** changes the example. The notebook reopens the exact exercise.

After a correct prediction, open **Try the PyTorch version** or **Work it out with NumPy**. Choose the missing operation and compare the results on the same inputs. For example, NumPy gives strides in bytes and PyTorch gives them in elements. The training exercises use NumPy to reconstruct the arithmetic behind a gradient or batch size. **Copy to scratchpad** appends the completed code to your draft. These extra questions leave your score unchanged.

The map combines recognized NumPy, PyTorch and ML Coding solves with local practice. Each skill shows the latest marks on up to five distinct exercises. Two correct answers raise practice to level 2 and four to level 3. A miss returns practice to level 1. After a correction, try a new example to see whether the idea carries over.

Open **First-check history** on a skill to see dated checks, corrections and any confidence ratings. The first valid check locks in your rating. The map also records whether you opened a drill hint or saw scratchpad output before checking. This context cannot establish whether you solved a problem independently. The skill history stores up to 100 local records, with no answer text, code or scratchpad output. The mistake notebook stores missed attempts separately.

Recommendations prioritize confident misses, other misses and corrections, then skills due for recall and correct answers marked **Unsure**. A first check starts a one-day gap. Correct first attempts on new examples when due extend the gap to 3, 7 and then 14 days. A first-attempt miss or a due answer with a recorded hint or an **Unsure** rating resets it to one day. Early successes and retries leave the date in place. Confidence does not change the grade or skill level.

**Debugging practice.** Open [Debug code](http://localhost:8080/#/plans/debug) for six guided cases. Predict a program’s output, explain the cause, pick a one-line fix and choose an input that catches the bug. You can resume a case after a break. The overview shows which steps you got right on the first try without a case hint and suggests what to work on next.

Finish a case to compare the original and patched results on four inputs. The comparison uses precomputed values checked against native NumPy and PyTorch. To edit the code, copy it into the scratchpad. Each case counts as one practice exercise on the map. **Replay case** lets you start over while preserving the original results. Case progress stays in this browser, separately for guests and each signed-in account.

**Daily recall in private plans.** When a skill in your plan is due, open the review link on Home or [My study plans](http://localhost:8080/#/plans). You can also open a day directly. The review offers one or two fresh predictions, prioritizing a previous miss and a past success. Each takes about two minutes. Choose **Hint** for help, or check your prediction and then choose **Practice with visuals** to explore the same example. Reloading resumes a pending review. **Skip for today** hides it for that plan until tomorrow and keeps the skill due.

Reviews use up to 15% of your daily budget. For example, a 30-minute plan with 26 minutes of activities has room for two predictions. When time is tight, GymHub suggests a specific activity to leave for later or links to the knowledge map. All activities stay on your list. Older and imported plans use the session length as the budget. Reviews remain available after the plan ends, and they never mark steps complete or submit graded work.

**First tries.** If you miss a question and then fix it, you see both the original miss and the correction. The same catalog question in two plans counts once. Earlier results without a known first attempt still count toward the practice level. First tries can include help. Choosing **Remembered** in the notebook only advances the review schedule.

For example, correct a missed [broadcasting prediction](http://localhost:8080/guest#/plans/practice/broadcast). **Check a weighted loss** opens an ML example generated in your browser. Predict how many values the code creates, then use the scratchpad to fix the shape. Returning through the notebook reopens the same example.

After correcting an [autograd prediction](http://localhost:8080/guest#/plans/practice/autograd), choose **Try a detached target**. Compare the gradients you would get with and without a connection through the target. Decide which path PyTorch follows before checking.

The browser keeps up to 100 skill records per account, separately from guest practice. These records contain exercise and plan fingerprints, skill, results, counts and dates. The mistake notebook stores missed answers separately. Removing a plan clears its contributions to the skill history. Other plans and graded course results remain available.

**PyTorch computation graph.** Expand the graph below Output. Use **Debug demo** or run your own tracked tensor operations. Choose a backward pass and select a tensor to compare its value and gradient before and after the pass. The browser torch preview captures up to 24 tensors and the first four calls to Tensor.backward() per run. Larger values show their shape. The built-in example also works without WebGPU.

**API explorer.** Search for a function above the editor. Try `np.reshape`, `np.einsum` or `torch.gather` and select a result cell to trace its inputs. Run, copy or predict the example. For other names, try **Look up in Python** to read public documentation from the browser runtime. Lookup does not run the text you type.

**Debug.** Select **Debug** beside an example or in the scratchpad. The highlight marks the next line to execute. **Step** runs one line, **Back** shows an earlier snapshot, and **Continue** finishes execution. Going back leaves the live session unchanged. Browsers without synchronous WebAssembly suspension show recorded steps after execution. The debugger captures up to 160 line stops, 24 simple variables and 12 arrays or tensors per stop. A pause times out after ten minutes. **Stop** clears the session.

**Variables.** After a run, select a NumPy array or torch tensor to inspect its shape, dtype, strides, contiguity and sharing with other variables. NumPy strides count bytes. Torch strides count elements. The browser preview packs tensors into flat buffers and may copy native views. For gradients with more than 64 elements the inspector shows their shape. It lists up to 128 variables and uses `_` for an unnamed array result.

**Visualize arrays & gradients.** Open this panel below Output. Choose **Playground** to change the dimensions, dtype, slice and transpose axes of a sample array. Try `::2, ::-1` with shape `(5, 7)` and dtype `float64`. Copy the generated code to the scratchpad or predict its result. Choose **Layout** or **Show layout** in Variables for your own numeric NumPy arrays. Layout shows a sample of up to 8 × 8 cells from the first plane. Point to a value, tap it or focus it with the keyboard to follow its byte offset through a transpose or slice. Broadcast combines a column and a row. Gradients lets you adjust two weights and accumulate derivatives for a sum of squares. Both demos include editable examples.

**Ask about a selection.** With [DeepSeek configured](agents.md#creating-a-private-study-plan), highlight text or code in a lesson, exercise or practice task and choose **Ask about selection**. For a table, button or diagram, choose **Select area** in the header and tap a label or drag across visible text. Check the preview, then choose **Clarify**, **Elaborate** or **Show example**, or type your own question. Use **Send** for the first question and **Follow up** to continue the topic. Each sent question starts paid inference. The tutor receives the previewed text, your question and up to four recent exchanges on the current branch. It cannot see unlabeled graphics or the contents of an embedded workspace.

**Compare topics.** Each new selection opens a separate tutor window with its own draft and follow-ups. Choose **New selection** to pick another passage while the other windows are out of the way. **Ask about line**, **Ask about code** and **Explain error** also open new windows. **Copy code** copies a code block with its indentation.

Drag a window by its title bar and resize it from any edge or corner, using a mouse or touch. Click a window to bring it forward. On a phone, use **History** to switch between windows. The arrow button moves a window to the other side.

For keyboard control, focus the striped corner. Use the arrow keys to resize and Shift plus the arrow keys to move. Double-click the striped corner or press Enter to reset the size.

**Explore another explanation.** Choose **Branch from here** below an earlier answer to open a separate window and try a different follow-up. Open **History** in any window or use the tutor button in the board header to find open tutors and search saved branches. Choose a question to return to its answer or choose the selection itself to start again with no previous exchanges.

Minimizing keeps a draft or a pending reply. Closing a window cancels its pending reply and discards its draft. Completed exchanges stay in this browser tab for this account and gym, including after a reload. **Clear history** removes saved branches and closes their windows.

**Study chat.** For a question about the whole reading, expand **Ask about this step** or **Ask about this editorial**. Sending includes the reading, any open explanation and up to four prior exchanges. The editor and output stay private by default. Opening either chat leaves locked editorials closed.

**Mark complete** records a self-check, and **Undo completion** reopens a step. Plans, scratchpads and checkmarks are saved in browser storage for this board and account. Anyone sharing the browser profile and account can see them. Clearing site data removes them. The original link recreates a plan without its notes or progress.

For an ML coding interview, search for “ML interview” on Home or choose **ML interview prep** on Learn. The [seven-day plan](http://localhost:8080/#/prep/week) starts with regression and covers classification, backpropagation, transformers, CUDA memory access and FlashAttention. The [three-day plan](http://localhost:8080/#/prep/short) focuses on coding essentials, attention and a mock. Both finish with a 45-minute training-loop problem. Start the optional clock inside the editor. It never submits your code for you.

Choose a day to jump ahead. **Mark as read** finishes a lesson and **Submit** records a graded attempt. Both plans use the same exercise progress. Reopen `/#/prep` to resume at the first unfinished session in your chosen plan. On the FlashAttention day, expand **Trace FlashAttention one tile at a time** to compare the running result to dense attention. Try masking future keys. The CUDA exercises use kernel fill-ins and CPU simulations. For hardware runs, open the CUDA kernels lab with an NVIDIA runner.

- **Learn** lets you search courses, exercises, paper paths and the NumPy lab together. Filter by topic, format or course progress. Choose **All workspaces** for repository and team tasks when available.
- **Guided practice** in Learn connects lessons to exercises in three paths covering retry storms, tail latency and LLM serving. Boards with workspace access also show repository and team tasks. The paths use available content, so a private board can show fewer steps. Follow **Next in path** to move across gyms. Ordinary course navigation stays within a gym.

  **Continue where you left off** on Home or Learn opens the last unfinished step on this browser. After completing it, the link moves to the next unfinished step, including any you skipped. The browser remembers the location separately for each signed-in account. The board counts lessons marked read, solved exercises and trusted passes on the current repository or team task version in Practice. Only human participants on the roster receive credit. Opening a step does not earn credit.
- **Learn → Scenarios** (boards and members with task access) has four scenarios for leading and reviewing agent work: a production incident, an ML pipeline, a startup CTO split and a code review. Each starts with one decision made from fixed evidence. The board checks it, keeps your first choice as the result and only then shows why each option is right or wrong, with a debrief. Each continues in a repository or team task graded by its hidden tests. Decisions never start a workspace or call a model. Filter by category and difficulty; **Continue** opens the first scenario whose task you haven't passed (`gymhub/envtasks/scenarios.py`).
- **Way of working with agents** (team tasks with agent seats): the human lead picks **Coach** (agents explain and hint, never change the code), **Pair programmer** (agents propose edits; a person approves every agent change), **Autonomous** (agents work delegated cards within the attempt's limits) or **Team lead** (two or more agent seats you route work between). The board enforces it for every agent path: MCP tools and the REST team routes. The picker shows what agents may do and the effect on cost and review. Giving agents more permissions asks you to confirm, and changing the mode never starts an agent or a model call. In every mode only a person submits. With no mode chosen, roles work as before (`gymhub/envtasks/practice_modes.py`).
- **Compute** is in the account menu and the runner status link.

### Human + agent

On boards with [hosted OpenCode](agents.md#hosted-opencode-in-browser-vs-code), you can direct a running agent beside VS Code in a team workspace.

[Bring your own agent](agents.md#working-together) to share a single workspace or direct a team through chat.

Team results distinguish the whole task verdict from the checks that passed. **Compare attempts** appears when an earlier scored attempt matches the version, grading tier and mode. The comparison prefers a different roster type. Elapsed time includes idle time, and unknown costs stay unknown.

See the [solo and agent-assisted pilot](practice-pilot.md) for a small group trial.

### Review your practice

On a repository task, **Show hint** reveals one published hint at a time. After a failure, try the suggested experiment against the public contract. Team results identify individual checks where available. These suggestions do not expose hidden tests.

**What it achieved and what it cost** appears under the verdict after Submit (`GET /api/env/sessions/{id}/outcome`, `gymhub/envtasks/outcome.py`). It shows verified checks per part, wall time, and each kind of spend with its state: settled, pending, estimate, declared or unknown. Unknown spend is never counted as zero, and the total says "at least" while anything is pending or unknown. On team tasks it shows who proposed and who reviewed each change and how many requests were sent back, plus one concrete decision and its outcome when the records show one. It compares with your most recent earlier attempt only when that attempt has the same task version, grading tier, scope (practice, or the same competition) and budget, and a different roster type. Otherwise it says why there is no comparison. Each session counts once. Counts are context, never a skill grade. No chat, ask text or code is included.

Choose **Compare code** to load a private diff of supported solution files. Both submissions must belong to you, with no other humans or agents sponsored by someone else. Only small text files are shown. Results remain available if saved files have expired.

**Learn → My engineering skills** shows completed exercises and suggests what to try next. Passing an exercise unlocks a downloadable achievement card. Each PNG is made locally from a skill label and pass count. It omits your name, board, code and private course titles.

See the [solo and agent-assisted pilot](practice-pilot.md) for a small group trial.

## Gyms and their command-line tools

| Gym | CLI | Exercises |
| --- | --- | --- |
| CUDA kernels lab | `gpu-gym` | `gyms/gpu`: CUDA kernels beside the CUDA course ([GPU kernels](gpu-gym.md)) |
| Triton gym | `GPU_GYM_ROOT=gyms/triton gpu-gym` | `gyms/triton`: Triton kernels raced against `torch.compile` |
| LLM gym | `llm-gym` | `gyms/llm`: RMSNorm, RoPE, attention, KV cache, BPE, sampling, ... in PyTorch |
| Algo gym | `algo-gym` | `gyms/algo`: intervals, stacks, heaps, tries, LRU, union-find, graphs and DP in Python (the first nine also in C++), with time limits |

## Run, submit and test cases

**Run a lesson's program.** In the C++ course, **Run** below a whole program compiles it on the board's machine and shows its output, or the error. **Edit** lets you change it first, for example for a practice step. **Reset** brings back the original. A run records nothing. Some C++23 and C++26 programs need a newer compiler than the machine has; run those on your computer.

**Run vs Submit.** *Run* (Ctrl+Enter) tries the code in the editor on every test case and prints, for each one, the inputs, your output, the expected output, and whatever your code printed. It keeps going after a failure and records nothing: the code goes to a scratch copy, not your solution file, and the job is not listed in history. *Submit* (Ctrl+Shift+Enter) saves the file, runs the full tests, and records progress. On the command line: `gpu-gym run <exercise> [--file path]`, `llm-gym run ...`, `algo-gym run ... --lang cpp`.

**Cloud Python grading.** On boards with [cloud grading](design/gpu-fallback.md), keep **Run on** set to **Auto**. When your own worker is unavailable, **Run** and **Submit** can use an isolated cloud CPU for published Python exercises. GPU courses still use a GPU. You can pick **Cloud CPU (Modal)** explicitly. Check **Compute** for the remaining daily allowance.

**Known mistakes.** If a failed C++ submission gives exactly the answers of a typical wrong solution, the output ends with its description, for example "this result matches a known mistake: an even division leaves an empty last page". A different bug gets no such line. An independent check never shows it.

**Try examples in browser.** On supported Python exercises, choose **⋯ → Try examples in browser** to run the built-in examples with [Pyodide](https://pyodide.org) and NumPy. This also works on phones and requires no online runner. Nothing is recorded, there are no time limits (a run that takes over 20 seconds is stopped), and an exercise that checks answers its own way may accept an answer that differs there. *Submit* grades. The first try downloads Python into the browser (about 10 MB, then cached). The examples are the same inputs and expected outputs Run shows; the board never sends a grader to the browser. A machine that has the grader builds them when it publishes or validates the gym (`gymkit/examples.py`), keeping only cases the reference solution passes there, so exercises whose grader drives the solution its own way (a class, say), PyTorch exercises and C++ have none.

**Custom cases.** **⋯ → Custom cases** (or the IDE's CASES tab) holds your own test cases for Run, prefilled from the problem's example. One JSON object per case, every argument by name; tensors are `{"tensor": [[1, 2], [3, 4]]}`, `{"randn": [64, 128], "seed": 1}`, `{"randint": [16], "low": 0, "high": 10}`, `{"zeros": [4]}`, `{"empty": [32]}` and so on (full format in `gymkit/cases.py`). The reference computes the expected output. Tick *Only my cases* to skip the built-in ones. On the command line: `gpu-gym run vector_add --cases my_cases.json --only-custom` (same flags for `llm-gym` and `algo-gym`).

**Browser IDE (optional).** Exercises open in a simple editor page by default. *IDE view* switches to a VS Code-style workspace (remembered per browser; *Simple view* switches back): explorer with every exercise and its files, problem and hints beside the code, tabs, output panel, status bar, Ctrl+P quick open, and completions for CUDA, C++, PyTorch, Triton and Python. Nothing to install. Locally, VS Code / Cursor work too: Ctrl+Shift+B submits the open exercise file in any gym; *Run Task → gym: run this file* is the debug run.

**Editor layout.** On desktop, drag a divider or focus it and use the arrow keys to resize panes. Double-click the divider or press Enter to reset it. In the full editor, open **⋯** to toggle the problem and output panes or view past submissions under **Runs**. The IDE has its own pane controls. Choose **Focus editor** or press **Cmd+Option+Enter** on Mac or **Ctrl+Alt+Enter** on Windows and Linux to maximize the editor. Run and Submit reveal the results. Use the same shortcut or **Exit focus** to restore your previous layout.

**Vim keys.** Choose **⋯ → Vim keybindings** to start in Normal mode. Press `i` to insert text and Escape to return to Normal mode. Use `:w` to save where Save is available. The browser remembers your pane sizes and Vim preference.

The web editor and your local files are the same files. Submitting from the board writes `solutions/...` first (the previous version is backed up under `.cache/gymhub/backups/`). Edits saved locally show up on the board within a few seconds.

## Gyms

### Adding a gym

Every gym is a **package** (`gymhub/packages.py` describes the format):

```
gyms/<id>/gym.json                  manifest: title, runtime (gymkit | gpu_gym), requires, langs, tracks
gyms/<id>/problems/<slug>/
  problem.json  PROBLEM.md  HINTS.md  starter/<file per language>     public: shown on the board
  problem.py  cpp/harness.cpp  cpp/reference.cpp  rust/harness.rs  rust/reference.rs  ...   grader: only machines get it
```

A gymkit gym grades Python, C++ (`solution.cpp`, built with g++) and Rust (`solution.rs`, built with rustc, standard library only). A compiled language needs a harness per exercise that converts the JSON arguments and calls the solution: `#include "solution.cpp"` with `gymkit/cpp/gym_io.hpp`, or `mod gym_io; include!("solution.rs");` with `gymkit/rust/gym_io.rs`. Its `reference.cpp` / `reference.rs` is checked when the gym is validated and is what `bench` compares against.

Copy an exercise from `gyms/llm` or `gyms/algo`, list it in a track, then check the package with `python -m gymhub.packages validate gyms/<id>`. The runner publishes valid gyms on start. The GPU gyms are `gyms/gpu` (the CUDA kernels lab) and `gyms/triton`. Each gym's `solutions/` and `progress.json` are yours and gitignored: a fresh clone copies every `starter/` into `solutions/` on first run.

The easiest way to write a gym is one [Gym Markdown](../gymhub/GYM_MARKDOWN.md) file (`python -m gymhub.cli gym new my-gym.gym.md`). [`gyms/README.md`](../gyms/README.md) describes the bundled courses and every exercise kind.

### Uploading a gym (no repo access needed)

A gym does not have to live in this repo. Anyone allowed to run code can upload one at the bottom of the board's **Learn** page, and each upload becomes a new **version**:

1. Start from `examples/gyms/hello`. Give the gym its own `id` in `gym.json`, and add a reference solution for each exercise in `problems/<slug>/solution/<file>`. Machines use it to prove the exercise can be solved; learners never see it.
2. Pack the gym with `python -m gymhub.packages pack path/to/gym`, which checks it first, then upload the `.tar.gz` on the Admin page.
3. The board checks the manifest and every `problem.json`. It never runs the gym's code itself.
4. A machine then validates the version on the compute pool:
   - every grader loads;
   - every **starter fails** its tests;
   - every **reference solution passes** them.
5. If every check passes, the version is published, and learners see only that version. If any check fails, the version is kept with its report and never reaches learners.

Jobs in an uploaded gym use the version that was live when they were submitted. Everyone's code and progress stay on the board, including the owner's.

When a new version changes an exercise's tests, everyone who solved it on older tests sees **tests changed since you solved** until they submit again. A change to the statement or hints alone does not trigger this.

Bundles are stored in the project's `gs://<project>-gym-bundles` bucket, which `deploy/gcp.sh deploy` creates. For now, uploaded gyms use the gymkit runtime (Python and C++ graders).

### Sharing gyms

Each gym has a visibility, set by its owner in the gym's **Manage** panel:

| visibility | who sees it |
|---|---|
| private | the owner and the gym's editors (new uploads start here) |
| shared | also the people it is shared with, by email or through its join link |
| unlisted | anyone on the board who has the link; it is not listed in Explore |
| public | everyone on the board; it is listed in **Explore**, with tags and a "needs NVIDIA GPU" badge |

Roles:
- **Owners** change these settings. Admins can act as the owner of any gym.
- **Editors** can upload new versions and see the gym's stats.
- **Learners** practise.

Gyms published from a machine's local files are public unless an admin changes that.

### Review and reports

**Review before public.** By default an admin approves members' gyms before they go public: choosing *Public* in **Manage** sends a request, listed under **Gyms waiting to go public** on the Admin page, and the gym keeps its current visibility until an admin approves. Admins' own gyms go public straight away. An admin can turn review off in **Access settings** on the Admin page; a board keeps whatever it last saved there. New versions of a gym that is already public are not reviewed again.

**Reports.** Anyone who can open a gym (other than its owner) can **Report** it from the gym's page: a reason (spam, offensive, harmful code, copyright, personal information, broken, something else) and optional details. One report per person and gym; reporting again replaces it. Only admins see reports, with the reporter's email, under **Reported gyms** on the Admin page, most reported first. For each gym an admin can:
- **Hide:** the gym becomes private and stays there. Its owner and editors still see it, with the admin's note. They cannot share it again; asking for *Public* goes to the admins, even with review off. An admin who approves that request, or makes the gym shared, unlisted or public themselves, lifts the hold.
- **Remove:** delete it for everyone, as if its owner had (learners keep their progress). Gyms published from a machine's local files can only be hidden.
- **Dismiss:** close the reports and leave the gym as it is.

The owner can **allow forks**. A fork copies the live version into a new private gym owned by the person forking it, who gets the graders and hidden tests too. The fork is validated again before it is published.

Owners and editors see **Progress** per exercise. It shows aggregate counts only, never names:
- how many people started and solved it;
- the solve rate;
- the average number of tries for those who solved it, and for those still stuck;
- the number of hints used.

### Writing a gym without files

- **In the browser:** on the Learn page, choose **Write a gym in the browser**. Each exercise is defined by:
  - a statement and optional hints;
  - the parameters of `solve(...)`;
  - a starter and an optional reference solution;
  - tests, where each cell is a JSON value: inputs, and the expected output (blank means "compute it with the reference").

  **Publish a version** turns the draft into a normal package, validated like any upload. For an editor-made gym, **Edit in the browser** in its Manage panel opens the draft again. The editor makes Python gyms; for C++ or custom graders, upload a package instead.
- **From a terminal:**
  1. Create an API token under "Publish from a terminal or CI" on the Learn page.
  2. Run `GYMHUB_BOARD=https://<board> GYMHUB_TOKEN=gp_… python -m gymhub.cli gym push path/to/gym --wait`.

  To run the machine's checks on your own computer first, use `python -m gymhub.cli gym validate path/to/gym`. Tokens can only upload versions and read their status.
- **From GitHub:**
  - **Public repository:** in the gym's Manage panel, connect the repository, the folder that holds `gym.json`, and a ref such as `refs/heads/main` or `refs/tags/v*`. Then add the webhook shown there. Each matching push publishes a version, recorded with its commit.
  - **Private repository:** run `gymhub.cli gym push --wait` in GitHub Actions, with the token stored as a secret.

The repository's own courses (the gyms marked `"publish": "upload"` at the commit `gyms.lock` pins) need none of this on a board deployed with `deploy/gcp.sh`: the deploy packs them into the image, and the board uploads each one whose files changed when it starts. A machine validates the upload as usual, then it goes live; a new course starts public. The board leaves a course alone when its gym was deleted, is connected to GitHub or was edited in the browser, or is owned by someone who is not a board admin. `GYMHUB_SEED_COURSES=0` turns this off.

Tokens and webhooks need the board in in-app sign-in mode (`AUTH_MODE=app`), because IAP blocks every request that doesn't come from a browser.

### Exercises that are not code

An exercise's `problem.json` can set `"kind"` to `answer`, `choice`, `essay` or `checklist` instead of `code`. The board grades these kinds itself, so no machine is needed. The private answer key lives in `answer.json` next to the statement; learners never receive it.

| kind | public (`problem.json`) | private (`answer.json`) |
|---|---|---|
| answer | `placeholder` | `{"answers": ["Paris"], "match": "text" or "number", "tolerance": 1e-6}` |
| choice | `choices: [{"id", "text"}]`, `multiple` | `{"correct": ["b"], "explanation": "…"}` |
| essay | `min_words`, `max_words` | `{"rubric": "…", "pass_score": 0.7}` |
| checklist | `items: ["…"]` | none; learners tick items off themselves |

How essays are graded depends on whether the board has an Anthropic API key:
- **With a key:** Claude (`claude-sonnet-5-6`, or `GYMHUB_ESSAY_MODEL`) grades essays against the rubric and gives per-criterion feedback. To set this up, run `deploy/gcp.sh anthropic-key`, then `deploy/gcp.sh deploy`.
- **Without a key:** after submitting, learners see the rubric and mark the essay done themselves.

`examples/gyms/mixed` has one exercise of every kind.

### Exercise coach

In a code lab, open **Help** beside **Problem**. Reveal one hint at a time, open **Coach**, or choose **Editorial** when available. In the IDE, open **Coach** from the side panel. You can practice with self-check questions even without an AI provider. Asking for help never removes a previous achievement.

With AI enabled, describe your approach or ask about a concept. **Review my approach** looks at your current draft. **Interview me** asks a question about your implementation. Explain your reasoning and choose **Check my reasoning** for feedback. **Explain my last failure** uses your own failed submission for the current language. Conversation drafts stay separate by exercise and language while the editor is open.

The coach can suggest code changes, explain tradeoffs and give a test case, even after a solution passes. Select code and choose **Simplify** in the selection tutor to ask for a focused rewrite. Review and copy any example you want to use. The coach cannot edit, run or submit your work. Hints and interview feedback stay focused on reasoning.

AI actions send the problem, draft, question and previous reply to the selected provider. Failure explanations include submission output. The exercise tutor also uses authored hints and the failed submission’s code for explanations. Grader files stay private.

### Model access

Sign in to use AI. Guests can still read lessons and use the browser exercises.

- **Members** can use Claude Haiku, GPT Luna, Qwen4 and DeepSeek Flash when configured. A member can use the study chat in every course they can open. Hosted agents offer DeepSeek Flash to eligible members.
- **Admins** can use every configured model. New, custom and automatically discovered models start as admin-only.

The server checks the account on each request. When a board default is restricted, members get an available low-cost tutor or the included DeepSeek study chat. If no eligible tutor is configured, authored hints remain available.

Each member has a monthly AI budget, `GYMHUB_TUTOR_MONTHLY_USD`, which defaults to $2. Paid tutor and study chat requests count toward it. The included DeepSeek study chat has a daily limit instead ([details](agents.md#creating-a-private-study-plan)). Admins have no individual limit. Owners can turn off the tutor for a gym in its Manage panel.

### Monthly AI cap

The monthly board cap includes paid tutoring, study chat, plan generation and essay grading, including admin requests. It defaults to $20 (`GYMHUB_AI_MONTHLY_USD`), and admins can change it, or set 0 for no cap, under **AI spend** on the Admin page, which also shows this month's spend. Once the cap is reached, the tutor, members' study chat and members' plan generation pause until the 1st (UTC) and essays are self-marked against the rubric. Requests already running still finish, so the total can pass the cap by a few cents. The cap is the board's own count, so keep a budget alert on the Anthropic account as well.

### Profiling a kernel (bench --profile)

`gpu-gym bench <exercise> --profile` runs one extra call of your solution under Nsight Compute. On the board, tick **profile** next to Bench to do the same.

Only the kernels inside your solution call are measured. For the slowest ones it shows:
- duration, launch shape and registers per thread;
- achieved occupancy;
- how busy the SMs and memory are;
- L2 bandwidth;
- the main warp stall reason, with advice;
- a verdict: memory-, compute- or latency-bound.

GPU performance counters are root-only by default. To allow profiling on a machine, run once:

```
echo 'options nvidia NVreg_RestrictProfilingToAdminUsers=0' | sudo tee /etc/modprobe.d/nvidia-profiling.conf
sudo update-initramfs -u && sudo reboot
```

### Spaced review

**Completed** means your submission passed the grader. Use the hints, editorial and coach freely in practice. Home lists key exercises for review after 1, 7 and 30 days, including those solved from a terminal. Up to two exercises of each track come back: its boss, then the hardest and latest ones you have solved. An exercise whose review you have started stays in the list. If you solve a new exercise with the same concept once a review is due, it counts as that review. Any solved exercise can still be opened for an independent check.

**Independent** means you passed a separate check. Choose **Start independent check** in Coach or after a pass. You can also start here without first submitting in practice. The check opens the starter in a scratch editor without coach, hints, editorial or submission history. Run as often as you need. Submit checks a scratch copy and preserves your practice draft and saved solution. Reloading the same tab can resume the current attempt. Use **Copy attempt** before returning to practice if you want to keep the scratch code. A fresh check begins with the starter.

**Mastered** means you passed a second check at least 24 hours after your independent pass. Open it from Home, the gym overview or Coach. GymHub chooses another coding problem from the same track with a shared language, preferring similar difficulty. If there is no match, solve the original from scratch again. The next reviews are due after 7 and then 30 days. Practicing early keeps the scheduled date. Performance medals remain separate.

After you pass either check, choose **Chat with Coach** in the result banner to discuss the code in your scratch editor. Opening Coach sends no message. If you have study chat access, **Ask about this problem** lets you discuss the statement without sharing your code. You can also highlight code and choose **Ask about selection**. Your review credit and saved solution stay intact.

These levels track practice in GymHub. They cannot verify authorship or exclude outside help.

### Leaderboards

A gym's owner can turn on **Leaderboards** in its Manage panel. Each exercise then ranks every person's best bench median, separately per language and per GPU.

Only benchmarks run on **trusted** machines count:
- a direct-mode runner, which holds the project's credentials;
- a machine owned by the gym's owner;
- a machine owned by an admin.

Results from members' own machines never appear, because they could report anything.

### Notifications

Under **Notifications** on the Compute page, you can let the board notify you in the browser in two cases:
- when a job you started finishes while the board is in a background tab;
- when one of your machines goes offline.

Each setting is stored with your account, and the browser asks for permission once. Email digests aren't available, because the project has no mail service.

### Practising from your own editor

These commands keep VS Code, Cursor or any editor in sync with the board:

```
python -m gymhub.cli login --board https://<board> --token gp_…   # token: Learn page, "Publish from a terminal or CI"
python -m gymhub.cli pull algo                                     # ./algo/<exercise>/solution.py, PROBLEM.md
python -m gymhub.cli watch algo                                    # every save is pushed to the board
python -m gymhub.cli run algo/dijkstra/solution.py                 # every case with output, nothing recorded
python -m gymhub.cli submit algo/dijkstra/solution.py              # full tests, progress recorded
```

What you save locally shows up on the board, and code saved on the board comes back with the next `pull`. A pull never overwrites edits you haven't pushed unless you add `--force`.

Tokens work only for these exercise and job endpoints and for publishing gyms; settings, sharing and admin stay browser-only. Like the other token features, this needs the board in `AUTH_MODE=app`.
