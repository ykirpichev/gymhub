# Gym Markdown

A whole gym in one Markdown file, `<id>.gym.md`. People and agents write it, and a compiler turns it into a gym package:
the public files learners see, the private answer keys, and the grader for Python exercises.

```
python -m gymhub.cli gym new my-gym.gym.md          start from a template
python -m gymhub.cli gym check my-gym.gym.md        compile and check: file:line: exercise: message  (--json for tools)
python -m gymhub.cli gym validate my-gym.gym.md     also run every Python test on this computer
python -m gymhub.cli gym push my-gym.gym.md --wait  upload a new version (or upload the file on the board's Gyms page)
python -m gymhub.cli gym export gyms/<id>           any existing gym as Gym Markdown: a good place to learn from
```

## The shape of a file

```markdown
---
id: sql-basics
title: SQL basics
---

One paragraph that describes the gym: who it is for and what they practise.

# Reading queries
One sentence about this track.

## What a JOIN returns
id: join_rows
difficulty: easy
minutes: 3
concepts: joins

The statement, in Markdown.

### Choices
- [x] The right answer
- [ ] A wrong one
```

- **Front matter** (between `---` lines) holds `key: value` lines: `id` (3-40 characters: lowercase letters, digits and `-`)
  and `title` are required. Optional: `description` (otherwise the paragraph after the front matter), `langs` (for code:
  `python`, `cpp`, `rust`, `rattle`, `cuda`, `pytorch`, `triton`; default `python`), `runtime` (`gymkit`, or `gpu_gym` for CUDA gyms),
  `gpu: true` when exercises need an NVIDIA GPU, `order` (a number; lists sort by it), `medals` (see Races below), and the learning path: `prerequisites` (gym ids to take
  first, comma-separated) and `next` (gym ids to take after this one). The board links them on the gym's page and
  lays every gym out as steps on the Gyms page; ids of gyms a board does not have are ignored.
- **Named levels.** Add `levels: Basics, Advanced, Expert` to the front matter to name the easy, medium and hard
  paths, in that order. The board remembers the selected level and keeps course navigation within it. Set
  `difficulty` on lessons too if they belong to a later level.
- **Runnable lesson programs.** `playground: sum_input` in the front matter names a C++ exercise whose solution is a
  whole program. Lessons then show **Run** and **Edit** below every `cpp` block with a `main`, and the board runs it
  with that exercise's grader. The exercise takes one string parameter, `text`: the standard input.
- **Sources:** lines `- [Title](https://...): note` between the front matter and the first heading list what the gym
  is based on and further reading. The board shows them on the gym's page. The note is optional.
- **`# Track`** starts a track. The paragraph under it is its one-sentence summary (240 characters at most).
- **`## Exercise title`** starts an exercise. Its fields come right under the heading, one `key: value` per line, then a
  blank line and the statement.
- **`### Section`** headings with the names below hold the parts of an exercise. In an exercise, `###` is for sections
  only: any other `###` heading is an error (a misspelt `### Explanations` would otherwise publish the explanation with
  the statement). Headings inside a statement use `####`; a lesson, which has no sections, may also use `###`. The
  statement may not use `#` or `##`.
- Every code block (```` ``` ```` or `~~~`) must be closed; an open one is an error at the line that opens it.
- Exercises appear in the order they are written. A file is at most 2 MB.

### Exercise fields

| field | meaning |
|---|---|
| `id` | lowercase letters, digits and `_`, starting with a letter. Default: made from the title. Keep it stable: progress is stored under it. |
| `difficulty` | `easy`, `medium` or `hard`. Required, except for lessons. |
| `summary` | one line, shown in lists |
| `minutes` | rough time to solve, 1 to 240 |
| `concepts` | up to 8 short tags, comma-separated |
| `kind` | rarely needed: the sections decide the kind (below) |
| `warmup: true` | a worked example: listed, not counted |

Text everywhere is Markdown with math (`$…$`, `$$…$$`) and callouts (`> [!NOTE]`, `> [!TIP]`, `> [!WARNING]`).

## Kinds

The sections an exercise has decide its kind.

| kind | sections | learners… |
|---|---|---|
| lesson | none | read it and mark it read; not counted in "solved" |
| choice | `### Choices` | pick one answer, or several |
| answer | `### Answer` | type a word, phrase or number |
| order | `### Order` | put items in order |
| match | `### Match` | pair each prompt with an option |
| fill | `### Blanks` | fill blanks in a sentence or in code |
| essay | `### Rubric` | write a paragraph, graded against the rubric |
| checklist | `### Checklist` | tick off steps; self-reported |
| code | `### Starter` and `### Tests` (or a grader in `### Files`) | write code a machine runs |

Any kind may add `### Hints` (a list; each item is revealed one at a time). Choice, answer, order, match and fill may add
`### Explanation`, shown once the answer is right; a learner who got it wrong may also choose **Show the answer**, which
shows the right answer and the explanation (the board records that they did). An essay's `### Explanation` is its model
answer, shown once the learner has submitted.
A code exercise may add `### Editorial`: the worked solution, with the approach, its complexity and the usual
pitfalls. Learners see it after their first submission, or earlier if they choose to open it. Use `####` headings
inside it (`#` to `###` start a new gym part).

Statements, lessons, hints and editorials can hold diagrams. A ```` ```mermaid ```` block is drawn with
[Mermaid](https://mermaid.js.org) (flowcharts, sequence diagrams). Inline `<svg>` is shown as written; keep it on
consecutive lines (a blank line ends it) and give shapes the classes below so they follow the light and dark themes:
`d-box` (outlined box), `d-fill` (soft fill), `d-a`, `d-b`, `d-c` (three accent fills), `d-line` (line or arrow;
add `marker-end="url(#d-arrow)"` for an arrowhead), `d-text`, `d-muted` (text). Wrap it in
`<figure class="diagram">` and add a `<figcaption>`.

Statements, lessons, hints and editorials can also hold **interactive widgets**: a ```` ```widget ```` block whose first
line names a widget the board draws and sets its starting values as `key=value` words. Learners move sliders and pickers
and the picture and numbers update. The widgets are part of the board (`gymhub/board/static/widgets.js`), so a gym
never ships a script; `gym check` rejects an unknown name.

````markdown
```widget
occupancy arch=h100 threads=256 regs=64 smem=48
```
````

| widget | shows | starting values |
|---|---|---|
| `fused-path` | Exact and rounded products through two multiply-add paths | |
| `clock-window` | Clock skew, setup and hold margins with optional buffering | |
| `mos-section` | A planar nMOS channel and electron flow at different gate and drain voltages | |
| `logic-lab` | A counter with feedback or a CMOS switch network | `mode=counter\|nand` |
| `mini-float` | Edit two 8-bit operands and follow rounding | |
| `rv-core` | Step through the register and memory effects of a RISC-V sum loop | `step=2` |
| `rv-fields` | Encode a signed BNE displacement and check target alignment | `offset=-12` |
| `cache-machine` | Step through a persistent RISC-V pipeline and cache | `scene=sum` |
| `cache-cell` | SRAM cell read | — |
| `cache-charge` | DRAM charge sharing | — |
| `cache-ways` | Compare replacement policies | — |
| `cache-ahead` | Prefetch lead time | — |
| `cache-window` | Miss concurrency | — |
| `cache-share` | MSI coherence | — |
| `cache-pages` | VIPT indexing | — |
| `cache-lanes` | GPU bank map | — |
| `cache-walk` | Follow readings between CPU registers and RAM | `step=0` |
| `cache-cost` | Compare direct and cached read time | `count=3 setup=5` |
| `cache-map` | Split a byte address into cache fields | `addr=92` |
| `cache-trace` | Step through a write-back cache | `case=conflict step=2` |
| `cache-stride` | Compare matrix layouts at fixed capacity | `stride=4 ways=1` |
| `cache-dram` | Schedule an open DRAM row | `grouped=0 pre=3` |
| `cache-bus` | Clock a dirty miss under backpressure | `dirty=1 gap=1 cycle=3` |
| `rv-pipeline` | Compare two schedules on a five-stage CPU | `cycle=4 scheduled=0` |
| `mul-pipeline` | Clock transactions through a stalled multiplier | `mode=global\|elastic` |
| `cmos-inverter` | Switch paths and the output voltage after an input step | `input=0\|1` (new input), `r` (kΩ), `c` (fF) |
| `counter-trace` | Editable enable and reset sequences for a two-bit event counter | `mode=saturate\|wrap` |
| `quantum` | Step through real-amplitude circuits and sample 100 independent measurements | `mode=shots\|gates\|bell\|search`, `step` (initial step, starting at 0) |
| `quantum` | Explore phase estimation with adjustable precision or a two-level energy spectrum | `mode=phase\|spectrum` |
| `quantum` | Compare site and energy measurements on two molecular models | `mode=sites` |
| `quantum` | Test a Bell fidelity certificate against sample size and readout bias | `mode=certificate` |
| `thread-index` | blocks, threads and the element each thread takes; grid-stride loops | `blocks`, `threads`, `n`, `mode=single\|stride` |
| `divergence` | lanes of a warp taking both sides of a branch, SIMT efficiency | `cond=even\|half\|warp\|data\|tail`, `then`, `else` |
| `occupancy` | resident warps per SM and the resource that limits them | `arch=a100\|orin\|rtx4090\|h100\|b200`, `threads`, `regs`, `smem` (KB) |
| `coalescing` | the 32-byte sectors one warp's load touches | `bytes`, `stride`, `offset` |
| `bank-conflicts` | shared-memory banks hit by one warp, conflict degree | `stride`, `offset` |
| `reduction` | a tree sum in shared memory, step by step | `n`, `mode=interleaved\|sequential`, `warp` |
| `tiling` | a tiled matrix multiply walking along K; traffic and intensity | `n` (log₂), `tile`, `bytes` |
| `roofline` | attainable FLOP/s for a kernel on a GPU and number format | `gpu=a100\|rtx4090\|h100\|h200\|b200`, `precision`, `kernel`, `n` |
| `streams` | copy/compute overlap on a stream timeline | `chunks`, `engines`, `h2d`, `kernel`, `d2h` |
| `formats` | a value stored in FP32, TF32, BF16, FP16, FP8 and FP4 | `value` |
| `distributed-gpu` | Compare two-worker collectives, select ranks, trace a ring all-reduce or follow an expert route | `mode=counts\|mesh\|groups\|ring\|route` |
| `flash-attention` | Explore online softmax, score gradients, score memory or FA4 conditional rescaling | `mode=forward\|backward\|memory\|rescale` |
| `block-scale` | FP4 quantization with per-tensor, MXFP4 and NVFP4 scales | `outlier`, `scheme=tensor\|mxfp4\|nvfp4` |

A list item (a hint, choice, step...) runs over several lines when the lines after it are indented to its text: 2
spaces under `- `, 3 under `1. `. Indent further for an indented code block or a nested list inside the item.

### choice

```markdown
### Choices
- [ ] O(1)
- [x] O(log n)
- [ ] O(n)
```

Mark every right choice `[x]`. With several, learners pick all that apply. `multiple: true` asks for "all that apply" with
a single right choice.

### answer

```markdown
### Answer
- 0.25 ± 0.01
```

Each list item is an accepted answer. Numbers match as numbers: `42` exactly, `0.25 ± 0.01` within an absolute
tolerance, `3.2 ± 1%` within a relative one. Text matches ignoring case and extra spaces; list each spelling you accept
(`- Paris`, `- Paris, France`). Fields: `placeholder: e.g. 0.25`, `case_sensitive: true`, `match: text` (numbers that
must match as text).

### order

```markdown
### Order
1. Resolve the host name with DNS
2. Open a TCP connection
3. Send the HTTP request
```

Write the items in the right order, at least three. The compiler shuffles them for learners.

### match

```markdown
### Match
| Operation | Cost |
|---|---|
| Hash table lookup | $O(1)$ on average |
| Binary search | $O(\log n)$ |
|  | $O(n^2)$ |
```

One row per prompt, with its option. A row with an empty prompt adds an option that matches nothing. Several prompts may
share an option. Write `\|` for a `|` inside a cell. The compiler shuffles the options.

### fill

```markdown
### Blanks
After 2, 4 and 9 the mean is [[5 ± 0.001]]; the next update divides by [[n + 1 | n+1]].
```

Each `[[…]]` is a blank holding its accepted answers, separated by `|`, written like `### Answer`. A blank cannot sit
inside `$math$`: put it in the sentence around the formula. For blanks in code, make the section one fenced code block:

````markdown
### Blanks
```python
total = [[0]]
for x in xs:
    total [[+=]] x
```
````

### essay

```markdown
## Why caches help
difficulty: medium
words: 30-250
pass_score: 0.75

In a short paragraph, explain why a CPU cache makes programs faster.

### Rubric
1. Says main memory is much slower than the cache.
2. Mentions locality.

### Explanation
Main memory takes a hundred or more cycles to answer, a cache a few. Programs reuse data they touched recently
(temporal locality) and data next to it (spatial locality), so most loads hit the cache.
```

Claude grades against the rubric when the board has an API key; otherwise learners compare their answer with it and
mark it themselves. The `### Explanation` (optional) is a model answer, shown after submitting. `words: 150-400` (or `150-`, `-400`) bounds the length; `pass_score` is 0 to 1 (default 0.7).

### checklist

```markdown
### Checklist
- Read the hints for an exercise you solved
- Benchmark a solution and improve it once
```

### lesson

No sections: the statement is the reading. `difficulty` is optional.

### code (Python, with tests)

````markdown
## Two sum
id: two_sum
difficulty: easy

Return the indices of the two numbers in `nums` that add up to `target`.

### Starter
```python
def solve(nums, target):
    pass
```

### Solution
```python
def solve(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        if target - x in seen:
            return [seen[target - x], i]
        seen[x] = i
```

### Tests
```python
solve([2, 7, 11, 15], 9) == [0, 1]  # example
solve([3, 3], 6) == [0, 1]          # duplicates
solve([1, 5, 9, 14], 23)            # no == : the solution computes the expected value
```
````

- The starter defines `solve(...)`. Its parameters are the inputs of every test (or set `params: nums, target`).
- One test per line: `solve(args) == expected  # name`. Arguments are literals: numbers, strings, lists, dicts, tuples,
  `True`, `False`, `None`; no names or expressions such as `list(range(10))`.
  A long call may run over several lines (up to 200 lines or 64 KB per test). Without `== expected`, the reference solution gives the expected value, so
  that test needs a `### Solution`.
- Learners see the statement, hints and starter, never the tests or the solution. A machine checks before publishing
  that the starter fails and the solution passes. Results compare with a small tolerance for floats.

### code (any grader)

For C++, CUDA, custom checks or data files, write the grader as files:

````markdown
### Starter
```python
def solve(nums): ...
```
```cpp
long long solve(const std::vector<int>& nums) { return 0; }
```

### Solution
```python
def solve(nums): return sum(nums)
```

### Files
```python file=problem.py
from gymkit.spec import Problem
...
```
```cpp file=cpp/harness.cpp
...
```
````

C++ and Rust exercises also need a harness that reads the JSON arguments and calls the solution: `cpp/harness.cpp`
(`#include "gym_io.hpp"` and `#include "solution.cpp"`, see `gymkit/cpp/gym_io.hpp`) or `rust/harness.rs`
(`mod gym_io;` and `include!("solution.rs");`, see `gymkit/rust/gym_io.rs`). `cpp/reference.cpp` and
`rust/reference.rs` are the reference solutions in those languages. Copy one from `gyms/algo`. When `problem.py` has
a `performance_case`, a `cpp` or `rust` block in `### Solution` becomes that reference, so Bench shows how a learner's
time compares with it on the same machine.

C++ tests run under AddressSanitizer and UBSan. For an exercise about threads, put the line
`// gymkit: sanitize=thread` in `cpp/harness.cpp`: tests then run under ThreadSanitizer, and a data race fails them.
It slows threads down about tenfold, so keep the functional cases small. `std::atomic_thread_fence` is not understood.
In any other C++ harness, the line `// gymkit: check=leaks` fails a solution that leaves memory unfreed at exit. The harness and
the reference must free everything too.

A C++ or Rust exercise can also name typical mistakes. `mistakes.json` in `### Files` maps the fingerprint of a wrong
solution's answers to a short description, and the grader adds the description to a failed submission with exactly these
answers (`gymkit/mistakes.py`). For the C++ course, `tests/cpp_mistakes.py` writes the file from the wrong solutions in its tests.

The [Rattle labs](curricula/rattle.gym.md) use `langs: rattle` and `rattle` fences for `solution.rt`.
Supply a single `#[total] pub fn solve(...) -> u8` with byte arguments, optionally borrowing
the first with `&mut`. Keep the same signature, optional `requires` and single `ensures` in the
starter and solution. Use flat clauses and `//` comments. The [native worker](../deploy/rattle/README.md)
generates a Rattle driver and checks the proof before running the binary. Proof files can follow the program
in the same fence, each below a line `//@ specs/Lib.antt`, `//@ proofs/Invariants.antt` or
`//@ proofs/Lib.antt`. Starter and solution need the same lines and the same specs.

A lab can have several source files. Declare each with `mod name;` above `solve`, followed by any `use` lines, and put
it below a line `//@ src/name.rt`. The learner may change the bodies and contracts in it. Begin a file with `// Given`,
also the first one, to fix it. The contract of `solve` is always fixed. `//@ specs/Allows.antt` limits the system calls
of each module, needs `pub mod Allows` in `specs/Lib.antt`, and is fixed too. A module can hold functions, types,
traits and imports, with the attributes `total`, `derive`, `derive_where`, `keyed_by` and `never_panics`, and `unconfined` in a lab without a contract.
 In `problem.py`, reject
inputs outside the precondition with `ValueError`. For a mutable argument, return
`[receipt, final_byte]` from the Python reference.

To let the learner write the contract, use `ensures { ⊤ }` and no `requires` in the starter. The solution then has the
contract that you expect, and any other one passes too if the body keeps it and a caller can prove the reference's
answer of every case from it alone. Only the cases show that a contract says too little, so include each boundary.
Such a lab returns `u8` or `Vec<u8>`, and its learner may also change `specs/Lib.antt`. A solution's body can hold helper functions, types, `mod name { }`, `use`, lifetimes and
character literals. Strings, quoted braces, `--`, `{-`, block comments, macros of its own, `extern` and `mod name;` are
refused, since the grader has to find the same braces as the compiler.

A fenced block in `### Starter` or `### Solution` goes to that language's file (the fence names the language; the gym's
`langs:` must include it). `file=<path>` in a fence's info string puts it at that path instead: under `starter/` or
`solution/` in those sections, under the exercise's directory in `### Files`. `problem.py` defines the grader; see
`gymkit/spec.py` and `python -m gymhub.cli gym export gyms/ml-coding` for examples.

### Races: medals, bosses and ladders (`gpu_gym` gyms)

A benchmarked exercise is a race against the grader's baseline (torch.compile for Triton) on the learner's own GPU:
ratio = baseline time / your time. Bronze is solved, silver and gold are ratios.

- `medals: silver 0.67, gold 1` in the front matter turns medals on for the gym; the same field on a code exercise
  overrides them there.
- `boss: <exercise id>` on the line right under a `# Track` heading names the track's capstone (a code exercise of that
  track). Solving it earns the track's badge, and the gym page offers it to learners who already know the material.
- `### Ladder` on a code exercise cuts its lesson into 2 to 6 rungs. Each list item starts with the rung's target ratio and
  title; the lines under it are the rung's lesson, shown once the learner reaches the rung before. Targets rise.

````markdown
# Row kernels
boss: cross_entropy

Softmax, RMSNorm and friends.

## Softmax in one pass
difficulty: medium
medals: silver 0.85, gold 1.1

### Ladder
1. 0.7x: One program per row
   Load the row once and keep it in registers.
2. 1.0x: How many warps?
   Try `num_warps` 4, 8 and 16.
````

## Ids

Choices, items, prompts, options and blanks get ids automatically. To keep an id stable across edits (saved answers refer
to it), end the text with `{#id}`: `- [x] Paris {#paris}`, `[[5 ± 0.1 {#mean}]]`.

## Checking

`gym check` reports every problem it finds as `file:line: exercise: message`; `--json` gives
`{"ok", "gym", "exercises": [{"id", "kind", "line"}], "errors": [{"line", "exercise", "message"}]}`. Nothing runs during
a check. `gym validate` also runs each code exercise's tests on this computer, and the board runs the same checks on a
machine before a version goes live.
