# USAAIO practice

After [setup](../README.md#quickstart), run `.venv/bin/gymhub-board` from the repository root. Open [Round 1 prep](http://localhost:8080/#/gym/usaaio-round-1) and choose **Start Basics**. The first launch validates the course on CPU, which may take a few seconds. If the board is already running from before this course was added, restart it once.

## Find your starting point

Choose **Find my starting point** on the [course page](http://localhost:8080/#/gym/usaaio-round-1) to try 14 optional, untimed questions. There are two per topic. These are separate from the 245 course activities, so you can still take the Advanced mock with fresh questions. Use **Skip** if you are unsure. You can edit your choices on the review screen before finishing.

Pick a 10-, 20- or 30-minute practice session from the results. The recommendations prioritize missed topics and update when you reopen your results after completing a suggested activity. You can always choose a different topic. Two questions give a starting point, so treat a perfect score as an invitation to try something harder.

The board checks your answers without recording a submission. Your latest checkmarks stay in this browser for your account. Leaving before you finish discards your answers. **Clear saved result** removes the checkmarks. Missed questions have separate entries in the [mistake notebook](http://localhost:8080/#/plans/mistakes), where you can retry or remove them. Skipped questions stay unassessed.

## Choose a level

Each track opens with a worked example. Use **Contents** to move between topics. Submit answers to record progress and use **Unsolved only** to find the next exercise. The board tracks 230 exercises and 15 lesson read marks separately. All three levels cover all seven topics. Choose **Surprise me** for a random unsolved exercise matching your filters.

| Level | What to try |
| --- | --- |
| Basics | Work through 15 illustrated lessons, 47 short questions, two coding drills and six Colab tasks. |
| Advanced | Choose from 86 questions, eight coding problems and 11 Colab tasks. The mock uses a fixed subset. |
| Expert | Tackle 55 multi-step questions, five implementation challenges and ten Colab investigations. Try to break your solution with a counterexample. |

| Topic | Basics | Advanced | Expert |
| --- | ---: | ---: | ---: |
| Colab Markdown | 9 | 12 | 9 |
| Math | 11 | 17 | 10 |
| Basic coding | 11 | 14 | 10 |
| Machine learning | 11 | 17 | 10 |
| PyTorch | 9 | 15 | 10 |
| Deep learning | 9 | 15 | 10 |
| CNNs | 10 | 15 | 11 |
| **Total** | **70** | **105** | **70** |

The final two Expert activities in each topic are a transfer exercise and a cross-topic finale. **Surprise me** saves the transfer exercise for later. **Readiness & daily drill** tracks up to 500 recent exercise outcomes in this browser, highlights a fresh challenge after a correction and offers a weekly check. Badges require two different successful exercises without recorded help. Daily streaks are optional. Weeks begin Monday at 00:00 UTC.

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

The original practice set follows the seven topics in the [2027 outline](https://www.usaaio.org/usa-na-aio/2027). Choose **Timed mock** to run the fixed first set. The timer starts after you read the instructions and continues on reload. Use one tab and the same browser profile. Your local attempt includes Python drafts. Use **Clear attempt and start over** after reviewing the report on a shared device. Check the unanswered count before locking each section. The break between sections is untimed.

After both sections close, select **Grade frozen answers and submit code**. Use **Refresh or retry grading** to check pending CPU jobs. Coding is scored by tasks passed. The board uses its standard job limits and saves runs separately from your current code. If you prefer untimed practice, select **Advanced**. The board grades individual exercises and lets you retry them.

1. **60 minutes.** Use the first section to attempt the 20 Choice and Answer questions. Record your answers before checking them. Use three digits for numeric entries, including leading zeros. Score the first pass out of 150 with 7.5 points per correct answer, 1.5 per blank and zero per error.
2. **75 minutes.** Start the coding section and try the eight exercises below on CPU. The time budgets are practice suggestions. Work in the board editor or paste each starter into a fresh Colab cell and return your function to GymHub for grading.

| Minutes | Coding exercise |
| ---: | --- |
| 7 | [Update a line](http://localhost:8080/#/gym/usaaio-round-1/line_step) |
| 6 | [Center only the observed entries](http://localhost:8080/#/gym/usaaio-round-1/center_mask) |
| 8 | [Scale a held-out batch](http://localhost:8080/#/gym/usaaio-round-1/standardize) |
| 12 | [Classify by nearest neighbors](http://localhost:8080/#/gym/usaaio-round-1/nearest_vote) |
| 8 | [Score the true class](http://localhost:8080/#/gym/usaaio-round-1/true_class_probability) |
| 10 | [Differentiate a batch loss](http://localhost:8080/#/gym/usaaio-round-1/batch_autograd) |
| 12 | [Backpropagate through a hidden layer](http://localhost:8080/#/gym/usaaio-round-1/manual_backprop) |
| 12 | [Convolve, activate and pool](http://localhost:8080/#/gym/usaaio-round-1/pooled_filter) |

Compare your solutions with the demands of the [2026 Round 1 paper](https://www.usaaio.org/attachments/past-problems/2026/usaaio-2026-round-1-problems.pdf). For more depth, see the [full syllabus](https://www.usaaio.org/usa-na-aio/syllabus) and [official practice problems](https://contest.usaaio.org/practice).

## Add another round

The [official 2027 outline](https://www.usaaio.org/usa-na-aio/2027) lists the [full syllabus](https://www.usaaio.org/usa-na-aio/syllabus) for Round 2 and allows GPU problems. Check the current task instructions and the available grading machines before choosing timings or hardware. The second course in the tests is a small CPU fixture.

Use one [Gym Markdown](../gymhub/GYM_MARKDOWN.md) file per round. The [Round 1 source](../gymhub/curricula/usaaio-round-1.gym.md) includes answer keys, tests and worked solutions. Share the board link with students.

1. Add `gymhub/curricula/usaaio-round-2.gym.md` with a matching `id: usaaio-round-2`, a new title and `prerequisites: usaaio-round-1`. Use `levels: Basics, Advanced, Expert` to label the easy, medium and hard exercises. Choose the hardware requirement for that round. Link forward with `next: usaaio-round-2` in Round 1 when ready.
2. Start each topic with a single `#` heading and each exercise with `##`. Keep published exercise IDs stable to preserve progress. Put optional student notebooks in `gymhub/board/static/` and link them with `/static/filename.ipynb`.
3. To offer an optional diagnostic, register a version and ordered topic list in [diagnostics.py](../gymhub/board/diagnostics.py). Link each topic to a lesson, drill and challenge from that round. Keep keys on the server, use stable question IDs and increment the version when the questions change.
4. For a timed set, add a separate entry to [mocks.FORMS](../gymhub/board/mocks.py). Supply a positive version, two disjoint ordered lists of activity IDs, the two time budgets in minutes, points for correct and blank responses and the course GPU flag. Wrong entries earn zero. Use single-choice or three-digit text answers followed by Python tasks with starters. Verify the worker dependencies and GPU capacity before enabling a GPU set. Increment the mock version for scoring, timing or task changes.
5. Call [assessments.validate](../gymhub/board/assessments.py) with the compiled package in a course test. See [the independent course fixture](../tests/test_diagnostics.py). Topic order follows the manifest. Each topic needs a question for the weekly check. Exercise progress and review identities include the gym ID. The browser partitions attempts by account and course, and versions diagnostic and mock results separately. Round 1 experiments and sharing require separate support for a new course.
6. Run the checks below with the new filename, then restart the local board. The default course seeder and deployment packer discover the files automatically. A custom `--gyms` directory stays independent. If the same ID later ships in the pinned gyms repository, that copy takes precedence.

```sh
.venv/bin/python -m gymhub.cli gym check gymhub/curricula/usaaio-round-1.gym.md
.venv/bin/python -m gymhub.cli gym validate gymhub/curricula/usaaio-round-1.gym.md
.venv/bin/python -m pytest -q tests/test_usaaio.py tests/test_diagnostics.py
```
