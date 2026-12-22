# USAAIO practice

Jump to the [Round 2 guide](#round-2-practice-guide) or start with Round 1 below.

After [setup](../README.md#quickstart), run `.venv/bin/gymhub-board` from the repository root. Open [Round 1 prep](http://localhost:8080/#/gym/usaaio-round-1) and choose **Start Basics**. The first launch validates the course on CPU, which may take a few seconds. If the board is already running from before this course was added, restart it once.

## Find your starting point

Choose **Find my starting point** on the [course page](http://localhost:8080/#/gym/usaaio-round-1) to try 14 optional, untimed questions. There are two per topic. These are separate from the course activities, so you can still take the Advanced mock with fresh questions. Use **Skip** if you are unsure. You can edit your choices on the review screen before finishing.

Pick a 10-, 20- or 30-minute practice session from the results. The recommendations prioritize missed topics and update when you reopen your results after completing a suggested activity. You can always choose a different topic. Two questions give a starting point, so treat a perfect score as an invitation to try something harder.

The board checks your answers without recording a submission. Your latest checkmarks stay in this browser for your account. Leaving before you finish discards your answers. **Clear saved result** removes the checkmarks. Missed questions have separate entries in the [mistake notebook](http://localhost:8080/#/plans/mistakes), where you can retry or remove them. Skipped questions stay unassessed.

## Choose a level

Each track opens with a worked example. Use **Contents** to move between topics. Submit answers to record progress and use **Unsolved only** to find the next exercise. The course has 194 exercises and 25 lessons, whose read marks are counted separately. All three levels cover all seven topics. In normal practice, `7` and `007` both count. Only the timed papers ask for three digits. Choose **Surprise me** for a random unsolved exercise matching your filters.

| Level | What to try |
| --- | --- |
| Basics | Work through 16 illustrated lessons, 17 warm-up questions, four coding drills and one Colab task. |
| Advanced | Choose from 84 contest-speed questions and 32 coding problems. Nine lessons teach the ideas they need, such as how variances add up, where gradients stop and how AUC counts pairs. Each one sits right before the first task that uses it. The four mocks use separate subsets. |
| Expert | Tackle 37 multi-step questions, 17 challenge labs and two Colab projects. Design, break or repair something, then try to break your own solution. |

| Topic | Basics | Advanced | Expert |
| --- | ---: | ---: | ---: |
| Colab Markdown | 4 | 4 | 2 |
| Math | 6 | 21 | 8 |
| Basic coding | 6 | 19 | 7 |
| Machine learning | 7 | 27 | 8 |
| PyTorch | 5 | 17 | 9 |
| Deep learning | 4 | 20 | 9 |
| CNNs | 6 | 17 | 13 |
| **Total** | **38** | **125** | **56** |

### Boss labs

Six topics end with a boss lab. Solving it earns the topic badge and counts the whole topic as done, so if you already know the material, choose **Try the boss** and skip ahead.

| Topic | Boss lab |
| --- | --- |
| Math | [Find the smallest nudge that fools a classifier](http://localhost:8080/#/gym/usaaio-round-1/nudge_classifier) |
| Basic coding | [Compute a softmax gradient without a loop](http://localhost:8080/#/gym/usaaio-round-1/no_loop_gradient) |
| Machine learning | [Win a contest with nearest neighbors](http://localhost:8080/#/gym/usaaio-round-1/knn_contest) |
| PyTorch | [Build your own autograd](http://localhost:8080/#/gym/usaaio-round-1/tiny_autograd) |
| Deep learning | [Train a network with only NumPy](http://localhost:8080/#/gym/usaaio-round-1/moons_from_scratch) |
| CNNs | [Recognize a shape where you never saw it](http://localhost:8080/#/gym/usaaio-round-1/shifted_shapes) |

**Readiness & daily drill**, under **More practice tools**, tracks up to 500 recent exercise outcomes in this browser and offers a weekly check. Its badges require two different successful exercises without recorded help. Daily streaks are optional. Weeks begin Monday at 00:00 UTC.

On the production board, learners with DeepSeek access can use **Ask about this lesson**, **Ask about this problem** or **Ask about selection**. Try asking for a small hint or an example with different numbers. The model can make mistakes. Check its reasoning against the worked examples.

**First session** · Try the Colab lesson, answer its two questions, then write a solution cell. Allow about 15 minutes. In later sessions, draw the diagram from memory and try the question before opening **Check your reasoning**. The optional **Go deeper** sections show how to derive a formula or check it in Python.

**If you get stuck**, revisit [slopes and gradients](http://localhost:8080/#/gym/usaaio-round-1/loss_slope) before autograd, [array shapes](http://localhost:8080/#/gym/usaaio-round-1/coding_lesson) before tensor indexing, or [the backward pass](http://localhost:8080/#/gym/usaaio-round-1/backward_paths) before implementing backpropagation. Run optional examples that import pandas, seaborn, matplotlib or scikit-learn in Colab. The board graders only need NumPy and CPU PyTorch.

| Track | First lesson | Practice |
| --- | --- | --- |
| Colab Markdown | [Explain a prediction](http://localhost:8080/#/gym/usaaio-round-1/start_here) | Format equations and verify a calculation in a code cell |
| Math | [How a model combines features](http://localhost:8080/#/gym/usaaio-round-1/math_lesson) | Eigenvalues, conditional probability, concentration and gradient descent |
| Basic coding | [From records to arrays](http://localhost:8080/#/gym/usaaio-round-1/coding_lesson) | Python, NumPy, pandas and plotting |
| Machine learning | [How to trust a prediction](http://localhost:8080/#/gym/usaaio-round-1/ml_lesson) | Validation, F1, k-means, PCA and nearest neighbors |
| PyTorch | [Shapes before syntax](http://localhost:8080/#/gym/usaaio-round-1/torch_lesson) | Batch indexing, probabilities and autograd |
| Deep learning | [Follow the active paths](http://localhost:8080/#/gym/usaaio-round-1/network_lesson) | Parameter counts, dropout and manual backpropagation |
| CNNs | [What a filter sees](http://localhost:8080/#/gym/usaaio-round-1/cnn_lesson) | Strides, receptive fields, pooling and classification |

For the final project, [download the notebook](http://localhost:8080/static/usaaio-round-1.ipynb) and upload it in [Colab](https://colab.research.google.com/). It generates all images locally and runs on CPU. The [notebook source](../gymhub/board/static/usaaio-round-1.ipynb) is also in this repository. Colab work stays in your notebook. Record completion with the checklist on the board.

## Experiment and ask for help

Open [Interactive experiments](https://gymhub.dev/#/gym/usaaio-round-1/diagnostic/labs). Predict how a larger learning rate changes loss, which values pass through ReLU or what a filter sees at the edge of an image. Check your prediction, change one setting and explain the difference.

During practice, **Guiding question**, **Smaller example** and **One hint** prepare editable messages. **Preview my code** copies the open editor into your message when available. You can also paste just the relevant lines. Read the message and remove personal information or keys before sending. **Stop reply** interrupts the response and restores your draft. It cannot recall text already sent. The timed mock leaves these tools out.

## Share a progress snapshot

Sharing starts off. Both people need their own signed-in accounts and access to Round 1. A parent or other viewer can open [Share progress](https://gymhub.dev/#/gym/usaaio-round-1/diagnostic/share), expand **I’m the viewer** and generate a code. Pass it privately to the learner within 30 minutes.

The learner opens the same page, reviews the summary, enters the code and checks the viewer’s name. **Create private link** shares that fixed snapshot with the selected account. Pass the link privately. GymHub sends no email. Each new link replaces the previous one and expires after seven days. **Revoke link** blocks further reads. Copies already saved by a viewer remain outside the board’s control.

The snapshot contains the number of active days in the past week, counts by topic and up to five recent mock results. It uses this browser’s recent graded attempts, which may include assisted work and incomplete mocks. Messages, source code, notebook entries and individual responses stay out of the summary.

## Try a timed pass

The original practice set follows the seven topics in the [2027 outline](https://www.usaaio.org/usa-na-aio/2027). Choose **Timed mock papers** and pick A, B, C or D. Paper A keeps the original set and any saved attempt. Papers B, C and D were renewed with harder questions, so an unfinished attempt on an older version starts over. Each paper has its own clock and drafts. Switching papers leaves a running clock active. The timer starts after you read the instructions and continues on reload. Use one tab and the same browser profile. Your local attempt includes Python drafts. Use **Clear attempt and start over** after reviewing the report on a shared device. Check the unanswered count before locking each section. The break between sections is untimed.

Use **Flag for review** when you want to revisit a task. **Next flagged** and **Next unanswered** wrap around within the section. Open **Review section** to jump to any task. The pace estimate divides the remaining time by the number of unanswered tasks. For example, with 12 minutes left and four unanswered questions, you have about three minutes each. Leave extra time for flags. An exclamation mark means you need to fix the three-digit format.

After both sections close, select **Grade frozen answers and submit code**. Use **Refresh or retry grading** to check pending CPU jobs. Coding is scored by tasks passed. The board uses its standard job limits and saves runs separately from your current code. If you prefer untimed practice, select **Advanced**. The board grades individual exercises and lets you retry them.

1. **60 minutes.** Use the first section to attempt the 20 Choice and Answer questions. Record your answers before checking them. Use three digits for numeric entries, including leading zeros, as in the real contest. Score the first pass out of 150 with 7.5 points per correct answer, 1.5 per blank and zero per error.
2. **75 minutes.** Start the coding section and try eight exercises on CPU. The table below covers Paper A. The time budgets are practice suggestions. Work in the board editor or paste each starter into a fresh Colab cell and return your function to GymHub for grading.

| Minutes | Coding exercise |
| ---: | --- |
| 7 | [Update a line](http://localhost:8080/#/gym/usaaio-round-1/line_step) |
| 6 | [Shrink an image with holes](http://localhost:8080/#/gym/usaaio-round-1/masked_blocks) |
| 8 | [Scale data that does not fit in memory](http://localhost:8080/#/gym/usaaio-round-1/pool_statistics) |
| 12 | [Classify by nearest neighbors](http://localhost:8080/#/gym/usaaio-round-1/nearest_vote) |
| 8 | [Which temperature fits best?](http://localhost:8080/#/gym/usaaio-round-1/pick_temperature) |
| 10 | [Differentiate a batch loss](http://localhost:8080/#/gym/usaaio-round-1/batch_autograd) |
| 12 | [Backpropagate through a hidden layer](http://localhost:8080/#/gym/usaaio-round-1/manual_backprop) |
| 12 | [Convolve, activate and pool](http://localhost:8080/#/gym/usaaio-round-1/pooled_filter) |

Compare your solutions with the demands of the [2026 Round 1 paper](https://www.usaaio.org/attachments/past-problems/2026/usaaio-2026-round-1-problems.pdf). For more depth, see the [full syllabus](https://www.usaaio.org/usa-na-aio/syllabus) and [official practice problems](https://contest.usaaio.org/practice).

## Study from your mock results

Each round has four full papers. The 112 tasks in a round appear once each across the four papers. They also appear in regular practice. These are GymHub practice papers, and difficulty varies.

In a graded report, use **Show** to filter by outcome or flag. Select **Retry** for a missed or blank question. Try it from scratch before opening **Your timed answer**. A correct retry shows the explanation and updates the study plan without changing your timed score. For coding tasks, expand **Your frozen code** on the original device or open the activity title to test a new solution.

1. Grade a paper and choose **Study from these results**. You can also open **My mock study plan** from [Round 1](https://gymhub.dev/#/gym/usaaio-round-1/diagnostic/plan) or [Round 2](https://gymhub.dev/#/gym/usaaio-round-2/diagnostic/plan).
2. Choose 15, 30, 45 or 60 minutes. The plan uses your latest three graded mocks, with more weight on recent results and coding errors. It suggests lessons and retries for mistakes before skipped tasks. Pending code stays out until you refresh grading on that paper.
3. Open an activity, practice and return to the plan. For example, if you missed an attention mask, review the lesson, try the mask again without hints or tutor help, then see what moved up. Strong topics get fresh challenges. Extra practice avoids questions reserved for other papers.
4. Try another paper. A newer grade on the same task replaces the older evidence. **Clear attempt and start over** resets that paper’s drafts and report. The plan retains up to 12 summaries per account and round in this browser, without answer text or source code. To remove them, open **Data in this browser** and choose **Clear mock history**. This turns off sync here and leaves any account copy, drafts, reports, course progress and the mistake notebook intact.

### Try a ten-minute quiz

Open the [Round 1 quiz](https://gymhub.dev/#/gym/usaaio-round-1/diagnostic/quiz) or [Round 2 quiz](https://gymhub.dev/#/gym/usaaio-round-2/diagnostic/quiz). The suggested topic comes from your most recent study plan. You can choose any topic or **Mixed topics**. Each quiz draws three questions from outside the four timed papers. If a topic has fewer than three available questions, the quiz fills the remaining spots from other topics.

Choose **Start quiz** when you are ready. The timer keeps running if you leave. You can edit answers until you finish or time runs out. Select **Grade quiz** to see your results. Follow the suggested activity to review a mistake, or choose **New quiz** to rotate questions. Your current quiz stays in this browser. Graded responses count toward practice review and leave full mock scores unchanged.

### Choose the next step

Open **My mock study plan** to see one suggested action. If a paper is still running, return to it first. If both sections are locked, grade them. For pending code, refresh grading on the original device.

The plan checks unresolved tasks from the latest three graded mocks. A new result for a task replaces an older one. An independent correction removes that mistake from the plan.

| What the plan finds, in priority order | What to try |
| --- | --- |
| A coding error, two errors in one topic or three errors overall | Retry a task from the highlighted topic. Explain the error before you run your code or submit the answer. |
| At least four skipped tasks | Try one skipped task with the suggested time limit. |
| A smaller gap | Work through a quick warm-up before another paper. |
| No remaining mistakes or skips | Try an unused paper. If you have tried them all, revisit the paper you took least recently. |

These are practice guidelines. You can always choose a paper yourself. They do not estimate a competition cutoff.

### Read your progress chart

**Mock progress** shows up to 12 attempts from oldest to newest. Use **Show** to switch between question points, coding passes and the seven topics. Select a bar with a tap or with Tab and Enter. The chart compares that attempt with the one before it. A ↻ marks a paper already seen in this history. A striped bar means some results are still pending.

Topic scores count correct tasks out of all tasks in that topic, including blanks. For example, going from 2 out of 4 to 3 out of 5 raises your score from 50% to 60%, a gain of 10 percentage points. Compare the task counts too. One extra correct answer can make a big difference in a small topic. Independent retries update the plan while the chart keeps the timed result.

### Continue on another device

Sync is optional. Open **My mock study plan** on the device where you graded the paper. Under **Continue on another device**, choose **Turn on sync**. Sign in with the same account on the other device, open the same round’s plan and turn on sync there too. Each round has its own setting.

The plan merges results when you open it or choose **Sync now**. After grading, retrying a question or refreshing a pending code score, reopen the plan on that device first. Then open it on the other device. Each account copy holds up to 12 graded summaries and the latest relevant retry outcomes. The plan uses those outcomes to update your recommendations. To resume a running paper or refresh a pending job, use the original browser. Plan sync excludes your answers, code, chat, timers and drafts.

**Turn off here** stops sync in one browser. **Manage saved results → Delete account copy** removes this round’s synced data and stops other browsers from syncing automatically. Local copies remain on each device. If you also want those removed, use **Data in this browser → Clear mock history** on each device before turning sync back on. Account export includes synced results, and deleting the account removes them.

## Round 2 practice guide

Start with [Round 2](https://gymhub.dev/#/gym/usaaio-round-2) after you can work with arrays, trace a gradient and train a small classifier in [Round 1](https://gymhub.dev/#/gym/usaaio-round-1). Start the [14-question diagnostic](https://gymhub.dev/#/gym/usaaio-round-2/diagnostic/start) without hints. Choose a 10-, 20- or 30-minute session. On a later day, retry mistakes and visit [Readiness](https://gymhub.dev/#/gym/usaaio-round-2/diagnostic/readiness) for a fresh exercise and the weekly check.

The 256 activities include 25 illustrated lessons, 184 questions, 32 contest-speed Python tasks and 15 challenge labs. The diagnostic is separate. For a fresh score, take Paper A before browsing Advanced. Papers B, C and D were renewed with questions that need several steps, so an unfinished attempt on an older version starts over. Paper D also draws three questions from Expert.

| Start here | Basics | Advanced | Expert | What to practice |
| --- | ---: | ---: | ---: | --- |
| [Responsible experiments](https://gymhub.dev/#/gym/usaaio-round-2/audit) | 4 | 22 | 12 | Repair a leaking evaluation, choose a threshold and unmask a redacted table. |
| [Math and machine learning](https://gymhub.dev/#/gym/usaaio-round-2/ridge) | 4 | 21 | 13 | Work with kernels, posteriors and constraints, and separate two mixed signals. |
| [PyTorch and optimization](https://gymhub.dev/#/gym/usaaio-round-2/backward) | 4 | 20 | 10 | Rebuild batch normalization and AdamW, and trace gradients through shared weights. |
| [Transformers and graphs](https://gymhub.dev/#/gym/usaaio-round-2/attention) | 4 | 24 | 14 | Write masks, heads and graph layers, then make attention linear. |
| [Language models](https://gymhub.dev/#/gym/usaaio-round-2/tokens) | 5 | 20 | 10 | Train a tokenizer, decode with a beam and fit a low-rank adapter. |
| [Vision and detection](https://gymhub.dev/#/gym/usaaio-round-2/boxes) | 4 | 19 | 11 | Score a detector, find the source of a force field and classify shapes from few labels. |
| [Generative AI](https://gymhub.dev/#/gym/usaaio-round-2/latent) | 3 | 21 | 11 | Derive the reverse step of diffusion and train a small model. |
| **Total** | **28** | **147** | **81** | |

### Labs modeled on the real contest

The 2026 Round 2 had two days of open problems. You can read the [Day 1](https://www.usaaio.org/attachments/past-problems/2026/usaaio-2026-round-2-day-1-problems.pdf) and [Day 2](https://www.usaaio.org/attachments/past-problems/2026/usaaio-2026-round-2-day-2-problems.pdf) problems and the [design notes](https://www.usaaio.org/attachments/past-problems/2026/usaaio-2026-round-2-design-and-rationale.pdf). Several labs train the same skills on data sets that a CPU can handle in under a minute:

| 2026 problem | Labs and questions |
| --- | --- |
| Linear attention with relative positions | [Causal attention in linear time](https://gymhub.dev/#/gym/usaaio-round-2/fast_linear_attention), [Backpropagate through attention](https://gymhub.dev/#/gym/usaaio-round-2/attention_backward), [Replace the exponential](https://gymhub.dev/#/gym/usaaio-round-2/taylor_features) |
| Source of a central force field | [Find the hidden source of a force field](https://gymhub.dev/#/gym/usaaio-round-2/central_field) |
| Derive and design a diffusion model | [Derive the step back](https://gymhub.dev/#/gym/usaaio-round-2/posterior_derivation), [One reverse step by formula](https://gymhub.dev/#/gym/usaaio-round-2/ddpm_posterior), [Design a noise predictor](https://gymhub.dev/#/gym/usaaio-round-2/design_denoiser), [Train a diffusion model in a minute](https://gymhub.dev/#/gym/usaaio-round-2/tiny_diffusion) |
| Classify shapes with few labels | [Three shapes, thirty labels](https://gymhub.dev/#/gym/usaaio-round-2/few_labels) |
| Mixture of function families | [Untangle two curves](https://gymhub.dev/#/gym/usaaio-round-2/tangled_curves) |

Every topic ends with a boss lab. Solving it earns the topic badge.

| Topic | Boss lab |
| --- | --- |
| Responsible experiments | [The study that found nothing](https://gymhub.dev/#/gym/usaaio-round-2/honest_cv) |
| Math and machine learning | [Untangle two curves](https://gymhub.dev/#/gym/usaaio-round-2/tangled_curves) |
| PyTorch and optimization | [One honest training step](https://gymhub.dev/#/gym/usaaio-round-2/adam_by_hand) |
| Transformers and graphs | [The transformer that cannot read order](https://gymhub.dev/#/gym/usaaio-round-2/order_matters) |
| Language models | [The best low-rank adapter](https://gymhub.dev/#/gym/usaaio-round-2/lora_fit) |
| Vision and detection | [Three shapes, thirty labels](https://gymhub.dev/#/gym/usaaio-round-2/few_labels) |
| Generative AI | [Train a diffusion model in a minute](https://gymhub.dev/#/gym/usaaio-round-2/tiny_diffusion) |

### Try an experiment

In [Interactive experiments](https://gymhub.dev/#/gym/usaaio-round-2/diagnostic/labs), predict an output before changing the attention mask, moving a box or changing a noise estimate. Follow the coding link to implement the same calculation. For a longer lab, [download the notebook](https://gymhub.dev/static/usaaio-round-2.ipynb) and open it in [Colab](https://colab.research.google.com/). First run all cells on CPU. If a GPU is available, change the runtime and compare row sums, gradients and numerical differences.

### Try the timed mock

The [official 2027 outline](https://www.usaaio.org/usa-na-aio/2027) covers the [full syllabus](https://www.usaaio.org/usa-na-aio/syllabus) in Round 2. Some official tasks can require a GPU. Each of the four [practice papers](https://gymhub.dev/#/gym/usaaio-round-2/diagnostic/mock) uses 20 questions in 60 minutes, an untimed break and eight CPU coding exercises in 75 minutes. The board awards 7.5 points per correct question, 1.5 per blank and zero per wrong answer. The number of programs and the count of passing solutions are practice choices. The timer runs in your browser and does not proctor you.

Use [plan sync](#continue-on-another-device) to study across devices. Use the same browser profile for mock drafts and scheduled review. The two rounds have separate results. During untimed practice, eligible members can ask DeepSeek for hints and preview code before sending. [Progress sharing](https://gymhub.dev/#/gym/usaaio-round-2/diagnostic/share) starts off. Use a viewer code from the same round. A link expires in seven days, and replacing or revoking it leaves the other round’s link intact.


## Add another round

Check the current task instructions and the available grading machines before choosing timings or hardware. Use one [Gym Markdown](../gymhub/GYM_MARKDOWN.md) file per round. The [Round 1 source](../gymhub/curricula/usaaio-round-1.gym.md) and [Round 2 source](../gymhub/curricula/usaaio-round-2.gym.md) include answer keys, tests and worked solutions. Share the board link with students.

1. Pick a new course ID, give the Markdown file the same stem and list the previous course under `prerequisites`. The board adds a forward link automatically. Use `levels: Basics, Advanced, Expert` for the easy, medium and hard filters.
2. Start each topic with a single `#` heading and each exercise with `##`. Keep published exercise IDs stable to preserve progress. Put optional student notebooks in `gymhub/board/static/` and link them with `/static/filename.ipynb`.
3. To offer an optional diagnostic, register a version and ordered topic list in [diagnostics.py](../gymhub/board/diagnostics.py). Link each topic to a lesson, drill and challenge from that round. Keep keys on the server, use stable question IDs and increment the version when the questions change.
4. For a timed set, add a separate entry to [mocks.FORMS](../gymhub/board/mocks.py). Supply a positive version, two disjoint ordered lists of activity IDs, the two time budgets in minutes, points for correct and blank responses and the course GPU flag. Wrong entries earn zero. Use single-choice or three-digit text answers followed by Python tasks with starters. Verify the worker dependencies and GPU capacity before enabling a GPU set. Keep Paper A in `FORMS`. For additional papers, use lower-case letters in `mocks.VARIANTS`. Give each paper a unique version and a disjoint task list within the course. Assign a new version for scoring, timing or task changes.
5. Call [assessments.validate](../gymhub/board/assessments.py) with the compiled package in a course test. See [the independent course fixture](../tests/test_diagnostics.py). Topic order follows the manifest. Each topic needs a question for the weekly check. Exercise progress and review identities include the gym ID. The browser partitions attempts by account and course, and versions diagnostic and mock results separately. Enable labs and sharing only for supported courses. The current sharing schema expects seven topics, 20 questions and eight coding tasks.
6. Run the checks below with the new filename, then restart the local board. The default course seeder and deployment packer discover the files automatically. A custom `--gyms` directory stays independent. If the same ID later ships in the pinned gyms repository, that copy takes precedence.

```sh
.venv/bin/python -m gymhub.cli gym check gymhub/curricula/usaaio-round-1.gym.md
.venv/bin/python -m gymhub.cli gym validate gymhub/curricula/usaaio-round-1.gym.md
.venv/bin/python -m pytest -q tests/test_usaaio.py tests/test_usaaio_round2.py tests/test_diagnostics.py
```
