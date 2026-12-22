# Changelog

All notable changes to Human Gym are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/). Until 1.0, minor versions may include breaking changes to the job, store and package formats; they will be called out under **Changed**.

## [Unreleased]

### Added

- The [Python course](https://gymhub.dev/gyms/python/py_first) has the shape of the Rust and C++ courses: a short program you can run comes before every lab, and the quizzes are gone. Four new chapters cover types and pattern matching, files and binary formats, SQL with `sqlite3`, and performance and memory. 19 new labs include rolling back transactions, loading JSON into typed dataclasses, recovering a write-ahead log, batching requests to a model server and storing a time series in 24 bytes per point. The project is now a build tool in three parts: order targets, skip unchanged ones by content key and run the rest in parallel. 16 chapters, 57 coding labs, 70 lessons. Lab ids are kept, so progress carries over.
- The [C++ course](https://gymhub.dev/gyms/cpp/cpp_program) now starts from the first program: compiling, types, control flow, functions, headers, strings, pointers, classes and operators come before the standard containers and algorithms. Later chapters cover smart pointers, virtual functions, `std::variant` and `std::function`, templates and custom iterators, files and `chrono`, exceptions, threads, atomics and a lock-free ring buffer, bit manipulation, `constexpr`, testing and performance. It follows the Rust course's shape: every lab comes right after a short lesson that teaches its technique (characters, validation, splitting, hash maps, heaps, lists, binary search, prefix sums, erase-remove, sweeps, comparators, nth_element, move-only containers, `from_chars`, generic algorithms, sliding windows, condition variables, order matching), and there are no quizzes. Four more chapters cover data structures (graphs and BFS, union-find, Fenwick trees), advanced algorithms (Dijkstra, topological sort, dynamic programming, binary search on the answer), modern concurrency (futures, a thread pool, stop tokens, latches, barriers and semaphores, a coroutine generator) and what C++14, C++17 and C++20 added (fold expressions, `if constexpr`, `operator<=>`). 21 chapters, 59 coding labs, 69 lessons; 61 of them are complete programs that compile warning-free under the sanitizers. Lab ids are kept, so progress carries over; the nine retired quizzes are gone. Functional test inputs stay small enough for every grader to validate the course within its 60 s limit.
- The [Rust course](https://gymhub.dev/gyms/rust/rust_program) now has 22 chapters, 56 runnable programs and 31 coding exercises. Learners can reproduce compiler diagnostics and test a Cargo library through its public API. New chapters cover custom iterators, const generics, macros, binary I/O, processes, networking, channels, atomics and futures. The final project searches files or standard input and tests how the program handles I/O failures.

- **[Train a token classifier](https://gymhub.dev/gyms/pytorch-numpy/token_project)** on uneven batches, recover the next update from a checkpoint and compare gather with a dense one-hot mask. Five new PyTorch coding exercises and two debugging questions connect the project to earlier lessons.
- **[NumPy and PyTorch idioms](https://gymhub.dev/gyms/pytorch-numpy/idioms_lesson)** starts with one histogram per row. Try 30 examples and the classifier lab in a downloadable notebook, solve six exercises and search the Quick refresher.

- Visitors can preview AI Coach, context agents and agentic study plans through a worked NumPy example on the homepage. No sign-in or model request is needed for the examples.

- **Paper reading** now offers Skim, Understand and Master modes across the library. Follow citations into the original PDF, explore interactive examples, and compare findings with their limitations. The reading companion includes guided explanations and optional AI questions for eligible accounts. Highlights, notes, saved papers and reading history stay in the current browser.
- **FlashAttention:** the first lesson now streams “The cat slept” one key at a time in a worked table (m, z, a and the rescale when a larger score arrives), and the *Stream one query row* widget explains m, z and a, says after each *Next tile* what the tile did (including the rescale factor) and gives clearer prompts and feedback.
- **[FlashAttention](https://gymhub.dev/#/gym/flash-attention)** now combines Python practice and the Triton and CUDA labs in a single course. Step through the attention map, compare FA1–FA4 benchmarks and implement forward and backward passes. Existing links, progress, drafts and timings carry over.

- **Team tasks:** Connect makes open models easy to find. The program picker offers OpenCode, the open-source GymHub reference agent and any MCP client (your own harness). OpenCode gets a fragment to merge into `opencode.jsonc`. The reference agent gets a model-backend choice (Anthropic, OpenAI, or an OpenAI-compatible endpoint such as a local server), validated fields and an exact, shell-quoted `python -m gymhub_agent --model` command, with no model-provider key in it; model settings stay in tab memory and the board does not contact the endpoint. "Play with your agents" includes OpenCode, and the task and Teams pages say that declared models are labels. Copy reports when the clipboard is unavailable instead of claiming success.
- **Arena:** opt-in admin Arena standings preview with edition/policy selection, explicit private rosters, per-task coverage, unfinished starts, and trust/cost evidence labels.
- **Team tasks:** completed sessions offer an on-demand, keyboard-accessible coordination replay for roster members. It shows a redacted view of retained events and explicitly reports incomplete history; it does not reconstruct the full attempt or measure ability.
- **Task practice:** when a task supports practice and belongs to the open weekly challenge, choose practice or challenge before starting with your roster or agents. The weekly default is unchanged; practice results stay outside the weekly leaderboard and competing requires a fresh challenge attempt.
- **Board:** courses read like a tutorial: every exercise and lesson page has Previous and Next along the gym's path (also `[` and `]`), its place in the course, and a Contents drawer (`t`) listing each track and exercise with its status, for jumping around or reading as a reference. Questions and lessons repeat Previous and Next under the content.
- **Gym Markdown:** interactive widgets in lessons, statements, hints and editorials: a ```` ```widget ```` block names one of eleven board-drawn widgets (thread indexing, divergence, occupancy, coalescing, bank conflicts, reduction, tiling, roofline, streams, number formats, FP4 block scaling) and sets its starting values. `gym check` rejects unknown names.
- **Courses:** the CUDA course (`cuda` in gymhub-gyms), from the first kernel to Hopper and Blackwell and the library stack, is part of the pinned gyms.
- **Board:** sign-in without Google for a group: `gymhub-board --lan` (or `GYMHUB_AUTH=local`) gives people a name and a password kept by the board, with accounts created only from invite links, password reset links from the Admin page, and the board listening on a LAN or Tailscale address. docs/self-hosting.md, "Host it for a group, without Google", also covers `ssh -L` and Tailscale for a headless GPU box.
- **Pool:** Docker is the default way to run both halves of the pool: images for the pool server and agent (`pool`) and the board's dispatcher (`dispatcher`), compose files for the controller and for workers (CPU, x86/DGX Spark GPUs, Jetson), and `install.sh` now runs the agent in its own container (`--host-agent` keeps the systemd unit). See docs/pool.md, "Docker".
- **Board:** *Try in browser* runs a Python exercise's example cases on the code in the editor in the browser itself (Pyodide), with no runner and nothing recorded; Submit still grades. Workers publish the examples (inputs and expected outputs, never graders) with the gym.
- **Moderation:** members' gyms need an admin's approval before they go public (on by default; *Access settings* turns it off), and anyone can report a gym. Admins hide, remove or dismiss reported gyms from the Admin page.
- **Board:** a landing page for signed-out visitors under the sign-in card: the board's public gyms with exercise counts, how it works, and a link to the source.

### Changed

- **C++ course:** 12 new labs, each after a new runnable lesson. Six hand you a short program with one real defect (an out-of-bounds write, a dangling reference after `push_back`, a use after move, a missing virtual destructor, a dangling `string_view`, a data race) and the report that finds it. The others copy overlapping tiles with strides, hash a network flow, find a pattern in linear time, write a vector with inline storage, read the last lines of a 16 GB log, and apply settings all or nothing. 71 labs and 81 lessons in total.
- **C++ course:** the five labs that start threads are now graded under ThreadSanitizer, so a data race fails with the two conflicting lines instead of passing by luck. Bench compares your time with the course solution on the same machine, in the C++ and Rust courses. A timeout says which case was still running.
- Public course and activity links accept a trailing slash. The PyTorch and NumPy outline links directly to the idioms index and notebook. Sliding windows now checks shared storage, custom log-sum-exp tests the backward method directly, and packed sums accepts and returns tensors.

- **Paper library** now shows eight compact rows per page. Search by title or arXiv ID, filter by topic and reading progress, sort by title or reading time, and turn on summaries when needed. Going back from a paper restores the list. The library no longer displays prediction or quick practice panels.
- The main navigation now shows Home, Plans, Learn and Papers in that order.
- Home uses more space on wide screens, with Study tools beside the current lesson and review cards filling the row below.

- **Learn** now groups courses, exercises, labs and guided practice in one searchable catalog. Existing Practice bookmarks open Learn, and individual activity links still work.

- **Pool database:** migration 5 adds transition records and recovery counters for the internal, disabled execution ledger. Stop older ledger-writing processes before upgrading; mixed old/new ledger writers are unsupported. See [the execution contract](docs/design/arena/pool-execution-contract.md).
- **Team summaries:** notes and badges describe recorded activity without inferring ability, total contribution, rework or staffing needs.
- **Compute:** machines are private by default, an admin's machines and pool bridge too: they run only their owner's jobs until shared. *Share the pool…* on the Compute page (or *Share…* next to a machine) shares with people by email or with everyone. Other people's jobs wait with a note saying why. Boards where members ran code on the admin's pool need the admin to share it once.

## [0.1.0] - unreleased

The first public release.

### Added

- **Gyms:** GPU kernel exercises in CUDA, PyTorch and Triton (`gpu-gym`), with tests, benchmarks and editor autocomplete; algorithm, LLM, ML coding and ML fundamentals gyms on the shared `gymkit` grader runtime (Python and C++).
- **Gym Markdown:** a whole gym in one `.gym.md` file, written by people or agents, compiled into a package with a public/private split; `gymhub.cli gym new`, `check`, `validate` and `export`.
- **Board:** a web board to browse gyms, edit and submit solutions, see progress and benchmarks; works on phones; private gyms and sharing; gym upload with validation on a worker before publishing. Runs locally on SQLite or on Cloud Run with Firestore, with IAP, in-app Google sign-in, or no auth for local use.
- **Runner:** `gymhub-runner` leases jobs from the board through a worker-token API; a dispatch-only mode sends every job to the compute pool; one-command worker installer with Docker, the NVIDIA container toolkit and a system service.
- **Compute pool:** `pool` server and agents that run jobs in Docker on machines you register: fair-share scheduling by GPU-hours, model-fit and network-cost placement, content-addressed artifact cache, gangs (torchrun, Ray), refs, queues, actors and rounds, island networking, trust checks with replicated tasks, schema migrations on SQLite or Postgres, Prometheus `/metrics`, and agent self-update (opt-in).
- **Security:** other users' code is graded only on the pool, in self-contained grader images with no network, a read-only root filesystem and every capability dropped. See [SECURITY.md](SECURITY.md).
- CONTRIBUTING.md, SECURITY.md and this changelog.

[Unreleased]: https://github.com/ykirpichev/human-gym/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/ykirpichev/human-gym/releases/tag/v0.1.0
