# Quick refresher for every GymHub exercise

**Course improvement proposal** · [Sample cards](#three-examples-for-algo-gym) · [All 105 Algo assignments](quick-refresher-algo.md) · [Plan by gym](#plan-by-gym) · [Implementation](#implementation-plan) · [Pilot and acceptance](#delivery-and-acceptance)

> **Implementation** · All 26 built-in gyms have Quick refresher assignments for 1,658 practice activities and 342 lessons, including 26 environment tasks in practice mode. The 23 gyms beyond Algo, ML Coding and ML Fundamentals use 622 topic cards, with tensor examples integrated into the paired sheet. See [how to open it](../board.md#quick-refresher), [catalog checks](../../tests/ui/check_catalog_refresher.cjs), [ML checks](../../tests/ui/check_ml_refresher.cjs) and [Algo and tensor checks](../../tests/ui/check_quick_refresher.cjs). The proposal below preserves the original audit. Learner outcome measurements remain future work.

**Give every practice problem the same book button. Change what opens according to the skill being practiced.** In a tensor exercise, show paired function calls and shapes. In Algo, show how an algorithm works, when to use it and where it breaks. In a systems question, show a small diagram, units or a decision rule. Keep the learner’s work visible and make returning to it effortless.

Start with the existing NumPy and PyTorch sheet and **21 Algo problems across three tracks**. Include one non-code track in the pilot to test whether a reference can help without answering a question. Expand the button to every practice surface with a useful basic reference, then track subject coverage separately. A button on every page is only the first milestone.

## What a learner should experience

| Moment | What happens |
| --- | --- |
| Starting a track | The first lesson briefly points out the book button. The course outline offers the same topic index for review. There is no prerequisite reading or automatic popup. |
| Stuck while solving | Click **Quick refresher** beside the exercise title or editor controls, or press **Alt+Shift+R** (Option+Shift+R on Mac). The first view shows one relevant rule, a tiny example and up to two related topics. |
| Can't remember the name | Search the course by intent, such as “fewest steps”, “starts with”, “substring”, “keep dimensions” or “bytes per token”. Match aliases as well as function names. Offer an explicit search across subjects if needed. |
| Need more depth | Expand a short template, change language, or open the relevant lesson or lab in a new tab. Never replace a draft with sample code. |
| Back to solving | Escape or Close returns to the originating control. Keep code, selection, scroll position, output and unsent answers. Reopening on the same exercise restores the previous search. Moving to a different problem resets it. |
| After an attempt | Offer an optional “Review this concept” link in feedback. A subsequent problem can ask the learner to apply the same rule on new data. Keep this optional and separate from scoring. |

On desktop, reuse the panel over the problem pane so the editor remains interactive. On narrow screens, reuse the modal with a visible close action and a named book icon. On questions without an editor, keep the prompt visible where space allows. Use one shared control even when a problem appears in a study plan, a guest course and its home gym.

**Design target** — in a familiar topic, get the learner back to the problem within 15 seconds. Keep the initial view to one screen, with no required scrolling to reach the rule or example. Long explanations, animation controls and full implementations belong in a lesson or lab.

## What the current courses need

The [current control](../../gymhub/board/static/workspace.js) accepts a gym ID and enables the same [tensor reference](../../gymhub/board/static/tensor-refresher.js) for `pytorch-numpy` and `ml-coding`. It already has keyboard access, search, on-demand loading and a responsive dialog. Some browser labs call it directly. The missing input is the active exercise and what it is meant to teach.

| Local catalog finding | Consequence for the design |
| --- | --- |
| 25 gym IDs, 216 tracks counted within gyms, 282 lessons and 1,590 other activities | Organize reusable cards by concept and provide a default topic for each of the 211 tracks with practice. |
| 553 coding problems, 1,015 questions and 22 environment tasks | A common editor toolbar alone would miss about two thirds of the inventory. Include question and workspace headers. |
| 140 non-lesson activities in the two currently enabled gym IDs, about 8.8% of the inventory | This is potential reach by gym ID. Actual button visibility and usefulness require separate checks. Even within ML coding, a tensor API table cannot explain model evaluation or optimization. |
| 310 non-lesson activities lack `concepts`, including 204 coding problems | Use reviewed assignments plus track defaults. Every course needs useful behavior with zero tags. |
| Only 16 of 105 Algo problems have tags. All 105 have a public **Teaches** line in the source. | Use these notes to prepare assignments offline. An author decides what is safe to recommend before a first attempt. |
| Round 1 and Round 2 together have 527 activities outside lessons | Build reusable math, tensor and evaluation cards once. Verify mock and placement behavior before expanding here. |

These are counts of local source items, including drafts and benchmark material. They do not measure usage, popularity, publication status or eligibility for help. [Audit method](#audit-method)

## Three examples for Algo gym

Use the same structure for every algorithm. Give a recognition cue, the rule that stays true, a tiny trace and a common mistake. Make pseudocode and cost easy to scan. Use independent examples with different data from the task. The examples below show what a learner would see after choosing a topic.

### Breadth-first search · Fewest equal-cost steps

**Use it** when every edge counts as one step. A first-in, first-out queue visits vertices in layers. Mark a vertex discovered when it enters the queue.

```text
    B           distance 0     1      2
  ↗   ↘         vertices A    B, C    D
A       D
  ↘   ↗
    C
```

Both B and C lead to D. The first visit gives D distance 2. The second leaves its distance unchanged.

```text
distance[start] = 0
queue = [start]
while queue has items:
    u = remove front
    for each undiscovered neighbor v of u:
        distance[v] = distance[u] + 1
        append v to queue
```

**Cost** per traversal with adjacency lists is O(V + E) time and O(V) extra space. **Watch for** unequal costs. For nonnegative weights, compare Dijkstra’s algorithm.

**Language switch** · Python `deque.popleft()` · C++ `queue.front()` then `queue.pop()` · Rust `VecDeque::pop_front()`. Open **Graph basics** for a full trace.

### Trie · Words sharing a prefix

**Use it** for repeated prefix lookups over a dictionary. Each edge consumes one character. A marker records the end of a stored word.

```text
Stored words     car, cat, at
Paths            root ┬ c ─ a ┬ r ✓
                      │       └ t ✓
                      └ a ─ t ✓
```

Walking `ca` succeeds. The prefix matches two words, but `ca` is not itself stored. Adding `ca` would set a marker on the existing node.

**Template** · Start at the root → follow one child per character → check the end marker only for exact lookup. To list matches, explore below the prefix.

**Cost** · With constant-time child lookup, checking a prefix of length m takes O(m). Listing matches costs additional traversal and output time. **Compare** a sorted list and binary search for a static dictionary. Open **Hash maps, caches and tries**.

### Suffix trie · Substrings of one short text

**Use it** when the query can begin anywhere in the text. Insert every suffix into a trie. Each substring is a prefix of at least one suffix.

```text
Text      aba
Start 0   aba   ← begins with a
Start 1    ba
Start 2     a   ← begins with a
```

The path `a` is shared by two starts. Only one suffix ends there. A terminal marker alone cannot tell you how often a pattern occurs. The path `ba` exists even though `aba` does not start with `ba`.

**Template** · For each starting position, walk to the end from the root, sharing existing edges. For a query, walk its characters once.

**Cost** · The plain trie takes O(n²) construction time and up to O(n²) space, assuming constant-time child lookup. Checking a length-m pattern takes O(m). **Compare** a suffix array for larger texts. Open **String indexes** for the full construction.

### How to select the opening card

| Exercise | Show first | Keep one action away |
| --- | --- | --- |
| `grid_shortest_path` | Graph traversal if method selection is being tested. In a guided BFS lesson, open the BFS card. | Queue operations and equal versus unequal edge costs |
| `fewest_hops` | Greedy choices and reachable ranges | Compare a compact frontier with explicit BFS layers |
| `course_schedule` | Directed dependencies | Topological order and cycle detection |
| `prefix_suggestions` | Compare dictionary prefix lookups | Trie and sorted range lookup |
| `prefix_cache` | Least recently used eviction with a token budget | Recency updates and capacity accounting |
| `prompt_suffix_trie` | Suffix trie, already named in the task | Compare prefix versus substring, then open the lesson |
| `suffix_array_lcp` | Suffix order and common prefixes | Prefix doubling and Kasai’s algorithm |
| `dag_path_count` | Dependencies and counting on a DAG | Topological DP, even though the enclosing track teaches DFS |

The [assignment guide](quick-refresher-algo.md) covers every problem. Allow multiple valid approaches. A manually selected card can be specific even when the opening view needs to stay neutral. In Algo, 104 problems offer Python, C++ and Rust. `sweep_configs` offers Python only. Start with language-independent pseudocode and show the active language’s container operations where reviewed.

## How the format changes by subject

**Tensor functions** · Keep the familiar two-column layout, search and results. Jump to the relevant section without taking away the full sheet. For a float array or tensor of shape `(2, 3)`, the following examples are independent.

| Intent | NumPy | PyTorch | Result shape |
| --- | --- | --- | --- |
| Insert the middle axis | `x[:, None, :]` | `x[:, None, :]` or `x.unsqueeze(1)` | `(2, 1, 3)` |
| Sum across both axes | `x.sum(axis=(0, 1))` | `x.sum(dim=(0, 1))` | `()` |
| Keep reduced axes | `x.mean(axis=(0, 1), keepdims=True)` | `x.mean(dim=(0, 1), keepdim=True)` | `(1, 1)` |

Keep the [short sliding-window example](../../examples/tensor-refresher.html#sliding-windows) and the link to the [interactive NumPy lab](../../examples/numpy-windows.html). Apply the same split to graph traversals, trie construction and GPU tile scheduling. A single static step belongs in the sheet. A stepper belongs in the lab.

**Systems and GPU** · Show a diagram, units and one limiting case. For a contiguous one-dimensional CUDA launch, block 2 with 8 threads and thread index 3 gives global index `2 × 8 + 3 = 19`. Ask whether that index falls inside the data. Keep hardware-dependent limits out of universal formulas.

**Math and model evaluation** · Define symbols and show one independent calculation. For example, with 3 true positives, 1 false positive and 2 false negatives, precision is `3/4` and recall is `3/5`. Highlight which denominator changed. If identifying denominators is the question, start with a labeled confusion matrix and keep formulas behind an explicit lookup.

**Design and debugging** · Show a decision checklist and a tiny example of evidence. A latency card might separate throughput, median latency and tail latency, then ask which percentile the objective constrains. Leave the architecture, root cause and patch to the learner.

## Plan by gym

Each row gives the first topics to author and an example of how one real exercise could use them. **Items** counts all non-lesson activities. **Code** and **Untagged** are subsets and can overlap. Environment tasks appear in the final group.

The same reference should travel with an exercise wherever it appears. For example, a distributed exercise opened from PyTorch should keep its collective communication reference, with tensor operations one search away.

### Pilot and existing reference

| Gym | Items | Code | Untagged | First topics | Example placement |
| --- | ---: | ---: | ---: | --- | --- |
| `pytorch-numpy` | 68 | 29 | 0 | Axes, broadcasting, views, reductions and indexing | `pairwise_sq_dists` · Show how inserting an axis changes a tiny shape. Link to the NumPy lab. |
| `ml-coding` | 72 | 59 | 41 | Stable reductions, losses, metrics and optimizer steps | `softmax_cross_entropy` · Pair an operation with its numerical pitfall. Keep tensor syntax searchable. |
| `algo` | 105 | 105 | 89 | Graph traversal, prefix indexes, caches, then all 21 tracks | `grid_shortest_path` · Show a layer trace and queue operations. Support pseudocode and the selected language. |

### Machine learning and competition practice

| Gym | Items | Code | Untagged | First topics | Example placement |
| --- | ---: | ---: | ---: | --- | --- |
| `ml-fundamentals` | 92 | 9 | 42 | Losses, calibration, splits and uncertainty | `ece_score` · Show a labeled reliability bin with units and sample count. |
| `llm-fundamentals` | 108 | 20 | 42 | Parameter counts, cache sizes, attention and decoding | `kv_capacity` · Use a dimensions table separating heads, tokens, layers and bytes. |
| `llm` | 14 | 14 | 14 | Normalization, projections, masking and sampling | `rms_norm` · Show a toy reduction with named axes and the role of epsilon. |
| `ml-system-design` | 89 | 27 | 0 | Leakage, retrieval metrics, sizing and monitoring | `point_in_time_join` · Show a timeline with event time and availability time. |
| `usaaio-round-1` | 263 | 39 | 0 | Linear algebra, probability, array syntax and Colab basics | `project_onto` · Pair a geometric sketch with vector shapes for untimed practice. |
| `usaaio-round-2` | 264 | 32 | 0 | Experiment design, evaluation, gradients and modeling | `group_split` · Show why group identity matters on an unrelated dataset. Link to a practice lab. |

### GPU programming and attention

| Gym | Items | Code | Untagged | First topics | Example placement |
| --- | ---: | ---: | ---: | --- | --- |
| `gpu` | 36 | 36 | 36 | Launch geometry, bounds, memory access and reductions | `vector_add` · Show one block of indices and a partial final block. |
| `cuda` | 167 | 51 | 0 | Reuse launch cards, add 2D grids, warps and shared memory | `pixel_of_thread` · Map one thread to row and column. Offer a worked trace after the question. |
| `triton` | 25 | 25 | 24 | Program IDs, block offsets, masks and row reductions | `row_softmax` · Compare a logical row with a padded block. |
| `gpu-interview` | 50 | 12 | 0 | Warps, resource limits, bandwidth and rooflines | `occupancy_calculator` · Compare two limiting resources with units and assumptions. |
| `distributed-gpu` | 58 | 32 | 0 | Ranks, collective shapes, gradient weighting and communication | `weighted_gradient` · Compare equal and unequal local batch sizes with two workers. |
| `flash-attention` | 10 | 4 | 0 | Online normalization, tiling and dependencies | `normalized_row` · Show what changes in the running statistics after one tile. |
| `flash-kernels` | 9 | 9 | 0 | Reuse attention math, add layouts, precision and synchronization | `forward` · Show a tile shape contract and link to the conceptual course. |

### Systems, hardware and quantum computing

| Gym | Items | Code | Untagged | First topics | Example placement |
| --- | ---: | ---: | ---: | --- | --- |
| `slo` | 11 | 4 | 0 | Percentiles, arrival rate, retries and overload | `retry_amplification` · Distinguish requests from attempts using a two-stage trace. |
| `consensus` | 13 | 4 | 0 | Terms, quorums, log order and commit rules | `quorum_size` · Draw overlapping voter sets of a different size from the prompt. |
| `chip-design` | 20 | 9 | 0 | Charge, timing paths, setup and hold | `worst_slack` · Label arrival and required time on a small waveform. |
| `computer-architecture` | 20 | 11 | 0 | Instruction fields, hazards, forwarding and cycle counts | `stall_unit` · Use a two-instruction dependency timeline. |
| `digital-design` | 20 | 10 | 0 | Bit width, signedness, rounding and ready/valid signals | `round_even` · Compare two halfway values on a short number line. |
| `quantum-computing` | 54 | 12 | 0 | Basis order, measurement, reduced states and error correction | `reduced_qubit` · Label the kept and discarded subsystems in a two-qubit example. |

### Repository and team workspaces

| Gym | Items | Code | Untagged | First topics | Example placement |
| --- | ---: | ---: | ---: | --- | --- |
| `terminal` | 12 | 0 | 12 | Reading diffs, narrowing a regression and reproducing failures | `bisect_regression` · Show how to record a baseline and interpret exit status. Never execute a command. |
| `terminal-bench` | 3 | 0 | 3 | Environment orientation and evidence collection in practice copies | `tb_distribution_search` · Keep graded sessions closed to help. Offer a post-run glossary where allowed. |
| `teams` | 7 | 0 | 7 | Task ownership, interface contracts, handoffs and verification | `inference_slo` · Give a handoff checklist for the draft workflow. Keep private team evidence separate. |

## Rules for practice and assessment

**A reference explains a reusable idea. A hint connects that idea to the current task.** Keep “Quick refresher”, “Get a hint”, coaching and the editorial distinct. Opening the reference must never spend a hint, change the grade, run code or submit an answer. Where a study plan records unaided attempts, separately mark reference exposure before the first submitted answer as in-app assistance.

| Situation | Opening behavior | Guardrail |
| --- | --- | --- |
| Guided code, lesson, untimed lab or practice drill | Open the named concept with its example and language controls. | Use different data, names and outputs from the task. No paste-into-editor action. |
| Choosing an algorithm is the skill | Show a broad topic with alternatives of equal prominence. Allow search or **Show suggested method**. | Keep the recommendation out of the button title, initial search, highlighted result and accessible labels until requested. |
| Numerical answer, choice or fill-in | Offer units, notation, syntax or a separate worked example. | If the formula or keyword is the answer, start one level broader. Never reproduce options, blanks or target values. |
| Matching, ordering or checklist | Show definitions and an unrelated small example. | Do not recreate the requested pairs, sequence or checklist. |
| Essay, design or code review practice | Offer a reasoning framework and an example trade-off. | Exclude model answers, rubric details and task-specific findings. |
| Environment or team practice | Place the book beside the task brief, outside terminal input. Include safe workflow basics and course-approved tools. | No automatic command execution or access to hidden tests, other users’ work or live terminal contents. Respect terminal shortcuts. |
| Graded review, closed-book placement, independent check, timed mock or restricted benchmark | Suppress the button, shortcut and task recommendations while restricted. Restore allowed links in post-attempt review. | Apply the activity’s policy before loading content. Keep permitted open-book modes explicit. This governs the in-app UI only. |
| Guest, custom, private or imported course | Use the same practice rules with only references available to that learner. | Never infer private content from a matching slug or share searches across accounts. |

For weekly challenges, peer sessions and competition courses, use the rules of the **current attempt**. A timed mock and an ordinary lesson can reference the same content. If the assessment policy is unknown, withhold suggestions until resolved. Do not change ordinary practice because a task is also used in a mock.

### Fallbacks that still help

- **No exercise assignment** — open the reviewed track overview and provide search. Show “Course basics” when only a course reference is available.
- **No course library yet** — offer language basics such as sorting, map operations and queue syntax for known runtimes. For numerical questions offer a units and notation guide. For design and essay prompts offer an assumptions, evidence and trade-offs checklist. For repositories offer a reproduce, inspect and verify checklist. Use the label “General reference” so the limitation is clear.
- **No matching search results** — offer aliases, a clear-search action and the course index. Searching another subject is explicit. A global library should only index material the user can access.
- **Unavailable topic, lab or network** — preserve a small local basic reference, omit unavailable links, allow retry and always allow Close. Exercise editing, running and submission remain usable.

## Implementation plan

### 1. Extract the existing control

Keep the [workspace dialog](../../gymhub/board/static/workspace.js), keyboard handling and responsive placement. Introduce a shared `quickRefresherButton(context)` and one controller for opening, closing, focus and search. Keep the tensor component as the first content provider so the [standalone sheet](../../examples/tensor-refresher.html) and its anchors continue to work. Migrate the existing implicit tensor defaults to explicit contexts before retiring the old helper.

A context needs the active course identity and version when known, canonical exercise slug or study step, track, kind, selected language, surface, attempt mode and permitted help. Resolve it at opening time. The course shown in a breadcrumb may differ from the course that owns the problem.

| Integration point | Required behavior |
| --- | --- |
| [Problem view](../../gymhub/board/static/app.js) and [IDE](../../gymhub/board/static/ide.js) | Share a single button per view. Follow the active editor model during file and language changes. A preview of another prompt must never silently change the reference for the active file. |
| [Questions and lessons](../../gymhub/board/static/question.js) and [guest courses](../../gymhub/board/static/guest.js) | Attach to the exercise header and preserve partial form state, including drag order and selected options. |
| [Plans](../../gymhub/board/static/plans.js), [practice](../../gymhub/board/static/study-practice.js), [debugging](../../gymhub/board/static/study-cases.js) and [NumPy lab](../../gymhub/board/static/numpy-lab.js) | Pass the full step key or reviewed local topic ID. Preserve explicit lab links, replay behavior and independent checks. |
| [Cross-course navigation](../../gymhub/board/static/coursenav.js), [ML100](../../gymhub/board/static/ml100.js) and [prep](../../gymhub/board/static/prep.js) | Resolve canonical items once. Preserve the learner’s existing navigation path and attempt rules. |
| [Environment tasks](../../gymhub/board/static/envtasks.js), [browser drills](../../gymhub/board/static/agent-drills.js) and [round labs](../../gymhub/board/static/round-labs.js) | Inventory solve screens outside the standard renderer. Give each an owner, context adapter and an explicit practice or assessment policy. |
| [Placement](../../gymhub/board/static/diagnostic.js), [mocks](../../gymhub/board/static/mock.js) and [graded reviews](../../gymhub/reviews.py) | Preserve existing restrictions. Close a previously open drawer on mode change and ignore pending loads from the old view. |

### 2. Separate reusable content from exercise assignments

Use a small versioned registry of first-party assignments plus lazy-loaded subject files. Keep an algorithm in one place and let multiple tasks point to it. This example illustrates the proposed assignment format.

```json
{
  "exercise": "algo/grid_shortest_path",
  "overview": "graphs.traversal",
  "suggested": "graphs.bfs",
  "reveal": "on-request",
  "related": ["graphs.edge-costs", "containers.queue"],
  "lesson": "algo/graphs_lesson"
}
```

Each reusable card has a stable ID, title, search aliases, one-sentence rule, independent example, expected result or trace, pitfall, optional complexity and language variants. Lessons and labs use validated destination IDs. Render escaped text and code through controlled templates. Keep diagrams accessible with an equivalent text trace.

1. Check the active mode. In restricted contexts, return before loading a library or registering a shortcut.
2. For known source versions, read the explicit exercise assignment. A stable study step can also point to a card directly. Keep the broad overview separate from any suggestion that identifies the answer.
3. Otherwise try a reviewed track default, an unambiguous author-approved concept mapping, then the gym basics and the general fallback. Prefer explicit assignments to text matching. For unknown versions, fall back to safe content until reviewed.
4. Choose the language variant, or show language-neutral pseudocode. Reset on task change and ignore late responses using the active context ID. Avoid reopening after navigation.
5. Load only the selected subject on first use. Keep the current subject in memory for repeat opens. Avoid indexing every gym on the exercise load path.

The first-party pilot can use an explicit static map with no new exercise API. [Public metadata](../../gymhub/kinds.py) supports `concepts` and [Gym Markdown](../../gymhub/gymmd.py) already handles these tags. The [board’s list fields](../../gymhub/board/app.py) omit them. Use the loaded problem where possible. Avoid downloading every exercise to classify it, guessing by keyword or treating a test hash as a content version.

For uploaded courses, start with reviewed public topics and general fallbacks. Later allow authors to select approved IDs in the editor and course source. Add validation, import/export round trips and a preview for each practice mode before enabling custom assignments. Keep private references behind the course’s existing access checks. No exercise text, answers or learner code needs to be sent to a model.

### 3. Improve the courses as part of authoring

- **At track level**, identify the three to five concepts learners repeatedly look up. Write one overview, link each card to its lesson and add a comparison where two methods are easily confused. Give prerequisites a short link instead of repeating entire lessons.
- **At task level**, record the intended skill, whether recognizing the method is assessed, the opening topic and any optional deeper card. Check tags against the public prompt. Exclude grading material from authoring inputs.
- **At lesson level**, teach through one small trace before a full exercise. Follow a guided example with a changed context. For Algo, compare prefix lookup over many words with substring lookup in one text. For tensors, predict a shape before running the expression in the lab.
- **At review time**, offer a fresh, optional task after the learner closes the reference. Record assisted practice separately where the course already tracks it. Align later checks with the [study efficiency proposal](study-efficiency.md) and [recall pilot](study-recall-pilot.md).
- **On each course update**, validate references against the current catalog. List missing IDs, renamed lessons, unavailable links, unsupported variants and unreviewed fallbacks. Require a subject reviewer to check examples, complexity assumptions and accidental spoilers. A new course can launch with basic help and a visible coverage backlog.

## Delivery and acceptance

### First pilot · 32 activities

| Track | Items | What it tests |
| --- | ---: | --- |
| PyTorch and NumPy · Broadcasting and einsum | 5 | Preserve existing syntax search, paired examples and shape results across code and questions. |
| Algo · Graph basics | 9 | Compare named and undisclosed methods, queue syntax and weighted edges. |
| Algo · Hash maps, caches and tries | 5 | Separate cache policy from prefix matching. Show alternative data structures. |
| Algo · String indexes | 7 | Make an advanced topic useful in one screen and link out for construction details. |
| ML fundamentals · Evaluation and model selection | 6 | Test numerical, choice and fill-in prompts for accidental answer disclosure. |

### First six screens to review

Review these six cases before commissioning more cards. Retain current tensor access in ML coding throughout the pilot.

| Problem | First thing the learner sees | What the reviewer should check |
| --- | --- | --- |
| `pairwise_sq_dists` | “Insert an axis” with the same small shape in both libraries | Searching for “unsqueeze” also finds the indexing form. The card leaves the distance calculation to the learner. |
| `grid_shortest_path` | “BFS” in guided practice, “Graph traversal” in method-selection practice | The public summary already names BFS. Check the exercise list, title and preview as well as the drawer before treating this as an unaided method-selection question. |
| `prefix_cache` | “LRU with a capacity budget” | Changing from an entry count to a token limit is clear. The card contains no implementation of the cache class. |
| `prefix_suggestions` | “Prefix lookup” with trie and sorted-list alternatives | Both methods are discoverable. The example explains a prefix without returning a ranked list for the task. |
| `prompt_suffix_trie` | “Suffix trie” and the three suffixes of `aba` | A learner can distinguish occurrences from word endings. The full construction is one link away. |
| `precision_recall_calc` | “Read a confusion matrix” with labeled axes | Search reveals a separate example with different counts. The learner still computes F1 and keeps any partially entered answer. |

### Rollout sequence

| Sequence | Owner | Work and exit condition |
| --- | --- | --- |
| 1 · Inventory | Product and course leads | Classify solve surfaces and attempt policies. Approve the six opening states and the safe fallback for every activity kind. |
| 2 · Shared control | Frontend and QA | Migrate tensor pages, add the first six cases behind a feature flag and pass existing tensor behavior checks. |
| 3 · Pilot content | Algo, ML and tensor authors with a second reviewer | Review all 32 assignments, including the mode and deeper link. Test one changed example per concept and observe learners using it. |
| 4 · Universal practice access | Frontend and course owners | Enable the shared control and useful basic content across eligible solve screens. Audit desktop, mobile, guest, shared labs and private courses. Publish counts of specific, broad and general references. |
| 5 · Subject coverage | Curriculum and domain leads | Algo, ML Coding and ML Fundamentals coverage is complete locally. Extend shared ML and math cards to competition practice, GPU concepts to related labs, then specialist libraries and environment tasks. Prioritize observed gaps within each group. |

**Planning estimate** · Allow roughly 5–8 engineering days for the first shared control and pilot integrations, 4–7 author/reviewer days for the 32 activities and 2–3 QA days. These are provisional person-day estimates assuming reuse of the existing tensor UI and no new backend. Re-estimate the full rollout after measuring how many tasks reuse one reviewed card and how many solve screens need custom handling.

### Verification before expanding

| Check | Pass condition |
| --- | --- |
| Interaction | A single click or shortcut opens the correct content. Escape restores focus. No draft, cursor, scroll, selected answer, drag order, test output or timer is reset. |
| Context | Navigate from BFS to a trie, switch languages, rapidly switch tasks on a slow connection and open a shared lab through two parent courses. No stale panel, duplicate control or wrong-language snippet appears. |
| Accessibility | Keyboard navigation, named controls, readable contrast, 200% zoom, screen-reader labels and a narrow phone layout work. Focus stays inside a modal and can leave a desktop drawer. |
| Assessment | Verify button, keyboard and previously open drawer in each restricted mode. No suggested method leaks through titles, result ordering, screen-reader text or prefilled queries. Hint, grading and progress behavior remains unchanged. |
| Content | Every pilot item has a reviewed opening state. Run applicable snippets against their stated expected results. Check shape examples in both libraries and walk through graph and trie traces manually. |
| Resilience | Simulate a missing card, stale version, failed import, absent lesson and unavailable private course. A usable fallback and Close remain available. No private content is shown. |
| Performance | No subject library is required to render or solve the problem. Proposed targets are under one second on first open and under 200 ms on warm opens at the 95th percentile on the agreed test devices. |

The [tensor UI test](../../tests/ui/check_tensor_refresher.cjs) checks the switch to Algo at `merge_intervals`. The [shared UI test](../../tests/ui/check_quick_refresher.cjs) checks every Algo route, the disabled rollout flag and an independent check. Keep the standalone tensor example and sliding-window deep link under regression coverage.

### How to tell whether this helps

1. **Measure access and relevance separately.** For all eligible practice items, report the fraction with a working entry point, then the fraction with reviewed subject help. Break the second metric into specific card, deliberately broad topic and fallback. Require 100% working access by the end of stage 4 and zero unreviewed fallbacks in the pilot.
2. **Observe actual lookups.** Give 5–8 learners a mix of tensor, Algo and metric questions. Ask them to locate a rule, explain it briefly and resume editing. Measure from requesting help to identifying the correct rule. Proposed pilot thresholds are a median within 15 seconds and at least 80% successful lookups within 30 seconds. Record where searches fail. This is a usability trial.
3. **Check learning separately.** Compare a fresh problem later with and without prior reference access, using comparable task families and the same practice time. Track first independent success, hints and active minutes separately. A faster assisted pass alone cannot establish retention.
4. **Collect minimal data.** Start with observed sessions. If instrumentation is enabled, use coarse topic IDs, surface, resolution level, timing and before/after submission status. Avoid raw search text, code, answer content and private course names. Closing a panel is not proof that a lookup succeeded.

Pause expansion on any reproducible lost work, restricted-mode exposure or task-specific solution leak. Disable the affected subject or integration with a flag, preserve the existing tensor sheet and keep unaffected practice usable.

## Audit method

This report describes the local working tree based on `6d11563` with local changes, plus the external course checkout pinned by [gyms.lock](../../gyms.lock) at `2b80eee8f892e05b852e28912ae4e4329d724ac8`. Recount after a course sync.

1. Enumerate [packages](../../gymhub/packages.py) with `discover(include_uploads=True, include_env=True)`. Include the 16 local packages. From [courses](../../gymhub/courses.py), build the nine `MarkdownCourse` sources in temporary directories using `gymmd.build`.
2. For each package, enumerate `slugs()`, read public kind, track, concepts and starter languages, and count each `(gym ID, slug)` once. Count tracks within a gym. Separate lessons from the other kinds. Treat empty or missing concepts as untagged.
3. Reconcile 1,872 items against 282 lessons, 553 code, 513 answer, 212 choice, 100 checklist, 53 match, 53 essay, 52 fill, 32 order and 22 environment tasks. Compare Algo assignments with the local `gyms/algo/problems/<slug>/PROBLEM.md` teaching notes.
4. Exclude duplicate links through other courses, dynamic browser-only drills, generated plans and any private content absent from this checkout. Inventory those user interfaces independently before universal rollout.

## Maintaining the references

The [shared control](../../gymhub/board/static/workspace.js) uses a gym ID and exercise slug. Each course library loads on first use.

- [Algo](../../gymhub/board/static/refresher-algo.js) keeps assignments beside the corresponding lesson. Each assignment gives the opening card first and an optional method to reveal second.
- [ML Coding](../../gymhub/board/static/refresher-ml-coding.js) uses the exercise slug as its card ID. Each coding card includes a small standalone Python example. NumPy examples assume `import numpy as np`. The function sheet loads when requested and the learner can switch back without losing context.
- [ML Fundamentals](../../gymhub/board/static/refresher-ml-fundamentals.js) uses the same convention for its core and [advanced tracks](../../gymhub/board/static/refresher-ml-theory.js). Its [evaluation cards](../../gymhub/board/static/refresher-metrics.js) share opening diagrams and optional methods. For recall prompts, place revealing formulas or comparisons in the collapsed review. Check worked examples against the prompt for accidental answer matches.
- Other course libraries use [course](../../gymhub/board/static/refresher-course.js) and the filename `refresher-<gym>.js`. Group cards by track, list the relevant public slugs under `exercises`, and supply a `lesson` slug when one exists. Each card needs a title, a rule, a small independent example in `trace` and a pitfall. Courses load on demand from the allowlist in the shared control.
- [Tensor assignments](../../gymhub/board/static/refresher-pytorch-numpy.js) use the same cards. The optional `goal` names a row in the [paired table](../../gymhub/board/static/tensor-refresher.js). Omit it for concepts such as compiler guards that need an example instead of a paired function.
- [Workspace practice](../../gymhub/board/static/envtasks.js) uses the selected attempt mode before a session starts and the active session’s mode afterwards. Keep the control outside terminal frames and hidden task dialogs.

The catalog browser check matches every assignment to the board’s published track, verifies lesson targets, opens one sample page per course and visits all repository tasks. Set `GYMHUB_REFRESHER_ALL=1` to open every page in those 23 gyms during the check. The existing Algo and ML checks cover the other three gyms.

Run `python -m pytest tests/test_ui.py -k refresher` with the board’s Playwright prerequisites. The pilot is on by default. To check the previous behavior locally, set `localStorage.setItem("gymhub:refresher-pilot", "off")` in the board tab and reload. Remove that key and reload to restore the pilot. This switch only changes the current browser.
