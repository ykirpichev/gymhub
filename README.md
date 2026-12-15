# GymHub

**Learn faster with practice that adapts to you.**

Build your own engineering curriculum in GymHub. Your answers guide what to practice next and when to review it. Debug a training run, tune a GPU kernel or build an inference service with two AI teammates. Start with a question, test your reasoning in code and come back later to see what stuck.

- **Learn faster** with [short drills](http://localhost:8080/guest#/plans/map) that adjust to your answers. Predict a result, run the code and change one line to see why it matters.
- **Remember longer** with [spaced review](docs/board.md#spaced-review). Revisit missed predictions in your mistake notebook or solve a coding problem again from scratch.
- **Stay current** by checking a dated PyTorch claim against your workload. On Home, choose AI engineering or GPU programming and opt into attention updates. You can also [schedule private checks](http://localhost:8080/guest#/plans/retention) a week and a month after your first broadcasting prediction. The [pilot guide](docs/design/study-recall-pilot.md) explains how to interpret the results.
- **Solve hard problems with AI agents** by dividing a system into parts, designing experiments and integrating the results under changing constraints.

## Can your team fix the baggage bot?

Pine Air charges $30 for a checked bag. Cove Air includes it in the fare. Two passengers ask the same question and both see $30. [Fix the baggage bot](http://localhost:8080/guest#/tasks/engineering/prefix) with Iris and Theo. You choose when the bot can reuse work, then decide what to remove when memory fills up.

Watch the fares change as you edit your rule. The final replay checks both rules together on unseen requests. For independent practice, [open the advanced lab](http://localhost:8080/guest#/tasks/engineering/prefix/lab) and design your own tests.

This free guest simulation uses two rule-based agents. [Race the sunset](http://localhost:8080/guest#/tasks/engineering/sunset) for another team challenge or [enter Arena](http://localhost:8080/guest#/arena) to compare your individual score with recorded agents. Pilot members can also [work on a five-part serving engine with hosted agents](docs/agents.md#lead-two-hosted-agents-in-practice).

## Ways to practice

- **[GymHub ML 100](http://localhost:8080/#/ml100)** takes you from NumPy to production inference in 100 graded exercises. Start with a [placement check](http://localhost:8080/#/ml100/check) or open any of the [ten modules](docs/board.md#gymhub-ml-100).
- **Learn** the concepts through guided courses, exercises and benchmarks.
- **Practice** by topic, from debugging an emoji stream to rescuing a training run after half the GPUs disappear.
- **[Last 100 Seats](docs/agent-benchmarks.md#last-100-seats)** gives you 15 decisions to run two ticket sales. Direct three specialists, test their combined plan and enter the weekly simulation cup.
- **AI Engineering Gym** lets you [lead two simulated agents](docs/agent-benchmarks.md#lead-two-agents-in-the-ai-engineering-gym) through a live voting incident, a forecast audit and a cache repair. Replay a decision and see how it changes the release.
- **Human + agent** puts you in charge of the fix. [Stop a double charge](http://localhost:8080/#/tasks/drill/double-charge) with a simulated agent or [bring your own agent](docs/agents.md#play-a-task-with-your-own-agent-any-model-any-harness) to a pilot workspace and review its patch against hidden tests.
- **[Arena](http://localhost:8080/guest#/arena)** lets anyone play six tasks against recorded agents. Members can enter scores. Pilot boards also offer weekly repository challenges for people, agents and mixed teams.

Run the board locally, host it for a group or use the command-line graders. The [board guide](docs/board.md) covers the learning experience and the [pilot guide](docs/design/stateful-tasks/pilot.md) covers workspace access.

**Preparing for an ML interview?** [Create a plan](http://localhost:8080/#/plans/new) on your local board. With the [DeepSeek planner](docs/agents.md#creating-a-private-study-plan) configured, describe your goal and choose **Generate plan with DeepSeek**. You can also [choose topics and time manually](http://localhost:8080/#/plans/manual). Resume from [Plans](http://localhost:8080/#/plans). On macOS, double-click `Interview Prep.command` after setup. For graded submissions and a timed mock, use [ML interview prep](http://localhost:8080/#/prep).

![An exercise on the board: the statement on the left, the editor and a benchmark result on the right](docs/images/board-exercise.png)

**Try it locally** by opening [Stop the retry storm](gymhub/board/static/try.html) in a browser. The two-minute simulation runs without installing GymHub. On a running board, open `/static/try.html` to continue directly into Practice.

## What's inside

| Gym | Exercises | Needs |
| --- | --- | --- |
| [USAAIO Round 1 prep](http://localhost:8080/#/gym/usaaio-round-1) | Basics, Advanced and Expert with 15 illustrated lessons, 197 questions, 39 graded Python problems and 27 Colab activities. Four timed papers with adaptive study plans. [Practice guide and future rounds](docs/usaaio.md) | CPU, NumPy and PyTorch |
| [USAAIO Round 2 prep](http://localhost:8080/#/gym/usaaio-round-2) | 278 activities across seven tracks including Transformers, NLP, detection and generative AI. Four timed papers with adaptive study plans. [Practice guide](docs/usaaio.md#round-2-practice-guide) | CPU grading and optional GPU Colab lab |
| [CUDA kernels lab](docs/gpu-gym.md) (`gyms/gpu`) | 34 CUDA kernels beside the CUDA course, one track per course track: from vector add to tiled matmul, scans, sorting, FP16 Tensor Core and int8 kernels and flash attention, benchmarked against your GPU's bandwidth or FLOP/s | NVIDIA GPU |
| [Triton](docs/gpu-gym.md) (`gyms/triton`) | 24 Triton kernels, each raced against `torch.compile`, with a lesson opening each of its 5 tracks: elementwise, row kernels, `tl.dot` matmuls, flash attention, and fusions such as residual add + RMSNorm, cross-entropy and LayerNorm backward, a top-2 router and an int8-weight matmul | NVIDIA GPU |
| [FlashAttention](https://gymhub.dev/#/gym/flash-attention) | Trace an attention map, practice FA1–FA4, compare four forward schedules and [write full Triton or CUDA kernels](docs/gpu-gym.md#flashattention-on-gymhub). | 14 activities without a GPU and 6 with an NVIDIA GPU |
| LLM (`gyms/llm`) | 14 building blocks in PyTorch, with a lesson opening each of its 3 tracks: RMSNorm, SwiGLU, MoE, LoRA, RoPE, causal, grouped-query and paged attention, KV cache, sampling, beam search, speculative decoding, GRPO loss | NVIDIA GPU |
| Algo (`gyms/algo`) | A tutorial in 21 tracks, each opened by a theory lesson with further reading: sorting and sweeping, two pointers and sliding windows, prefix sums and difference arrays, monotonic stacks, binary search on arrays and on the answer, heaps, greedy choices, hash maps/LRU/tries, recursion and backtracking, graph basics (BFS, Dijkstra, union-find, Kruskal and Prim), DP, then deep dives on divide and conquer and randomized algorithms (Karatsuba, quickselect, closest pair, minimum cut), shortest paths (Bellman-Ford, Floyd-Warshall, Johnson), depth-first search (SCC, 2-SAT, bridges), flows and matchings, trees (LCA, MST variants, rerooting), range data structures (Fenwick, sparse table, lazy and persistent segment trees, treaps, kd-trees) and string indexes (Aho-Corasick, suffix arrays, suffix automata, Burrows-Wheeler, regular expressions), advanced strings (prefix and Z-functions, Manacher, hashing, Ukkonen) and advanced techniques (FFT/NTT, heavy-light and centroid decomposition, min-cost flow, Hungarian, Li Chao, Mo) and streaming sketches (reservoir, Bloom, Misra-Gries, count-min, HyperLogLog, consistent hashing, MinHash/LSH). 105 exercises, each classic next to an original problem from ML systems work, in Python, C++ and Rust (all but one), with time limits that reward the right complexity and an editorial for each | CPU |
| [ML coding, ML fundamentals, LLM fundamentals](https://github.com/ykirpichev/gymhub-gyms#readme) | Interview practice: NumPy coding, plus multiple choice, typed and written answers. LLM fundamentals is the home for LLM serving (the numbers, and an inference engine in code) | CPU |
| [PyTorch and NumPy](https://github.com/ykirpichev/gymhub-gyms#readme) (`gyms/pytorch-numpy`) | Tensor fluency: views and strides, broadcasting, einsum, gathers and scatters, autograd, training loops, numerics; deep dives on autograd internals, mixed precision, torch.compile, data loading and DDP | CPU |
| [ML system design interview](https://github.com/ykirpichev/gymhub-gyms#readme) (`gyms/ml-system-design`) | The design round: lessons with diagrams on the answer framework, sizing, data and features, retrieval and ranking, experiments, the LLM serving design round and RAG, then worked designs, five deep dives (recommenders, search and ads, streaming features, experimentation, production reliability) and a capstone of full designs | CPU |
| [GPU and ML systems interview](https://github.com/ykirpichev/gymhub-gyms#readme) (`gyms/gpu-interview`) | Kernel, performance and ML systems interview prep: lessons, CUDA and Triton fill-ins, rooflines, GPU algorithms simulated in Python, quantization, distributed training, a map to the LLM serving tracks, mock deep-dives | CPU |
| [Meet the SLO](https://github.com/ykirpichev/gymhub-gyms#readme) (`gyms/slo`) | Systems under load: tail latency, retry storms and load shedding, and LLM serving schedulers. The coding exercises run your policy in a seeded simulation and grade goodput and p99 against an SLO | CPU |
| [Consensus under faults](https://github.com/ykirpichev/gymhub-gyms#readme) (`gyms/consensus`) | Distributed systems: quorums, Raft leader election and log replication, and a linearizability checker. Your node runs in a seeded 5-node cluster simulation with partitions, pauses and message loss; safety is checked at every step | CPU |

Most gyms live in their own repository, [gymhub-gyms](https://github.com/ykirpichev/gymhub-gyms). `./setup.sh` and `gymhub-board` fetch the commit that `gyms.lock` pins into `gyms/` (or run `python -m gymhub.gymsfetch`). To work on the gyms, clone that repository and link it as `gyms/` (see `gymhub/gymsfetch.py`).

You can also write your own gym as one Markdown file ([Gym Markdown](gymhub/GYM_MARKDOWN.md)).

## Quickstart

On Linux (x86_64 or aarch64) or an Apple-silicon Mac with Python 3.10+:

```bash
git clone https://github.com/ykirpichev/gymhub && cd gymhub
./setup.sh && source .venv/bin/activate     # venv and PyTorch for this machine

algo-gym next                               # prints the first unsolved exercise and its file
# edit gyms/algo/solutions/<exercise>/solution.py, then:
algo-gym test <exercise>                    # correctness
algo-gym bench <exercise>                   # within the time limit?
algo-gym hint <exercise>                    # stuck? one hint at a time
```

`llm-gym` and `gpu-gym` work the same way. Your solutions and `progress.json` stay local and are gitignored.

**In the browser, on your own GPU.** Run the board on your machine, with no cloud account:

```bash
gymhub-board          # open http://localhost:8080; your runs are graded on this machine's GPU
```

It first prints what this machine can grade (the GPU, whether PyTorch can use it, the CUDA toolkit and Triton) with the fix for anything missing, then starts the board and a runner together; Ctrl+C stops both. Your work is kept in `.cache/gymhub/dev.db` and your solution files. There is no sign-in, so it listens on localhost only; to share it with a group on your network or Tailscale, `gymhub-board --lan` adds name-and-password sign-in ([docs](docs/self-hosting.md#host-it-for-a-group-without-google)). No GPU is needed to start: every gym and course is listed, and a gym that needs hardware this machine lacks says so on its page.

## Documentation

| If you want to | Read |
| --- | --- |
| Practise GPU kernels: the practice loop, reading a benchmark, adding an exercise | [docs/gpu-gym.md](docs/gpu-gym.md) |
| Use the board: Run vs Submit, custom cases, sharing and uploading gyms, the AI tutor, leaderboards | [docs/board.md](docs/board.md) |
| Write a gym or a course | [Gym Markdown](gymhub/GYM_MARKDOWN.md), [gyms/README.md](https://github.com/ykirpichev/gymhub-gyms#readme) |
| Host the board for other people: on your network with `gymhub-board --lan`, Google Cloud deploy, sign-in, adding machines, grading on the pool | [docs/self-hosting.md](docs/self-hosting.md) |
| Run containers and multi-machine jobs on machines you own | [docs/pool.md](docs/pool.md) |
| Find your way around the code | [CLAUDE.md](CLAUDE.md) |

## How it fits together

- **Graders** (`gpu_gym/`, `gymkit/`) test and time solutions. They are the `gpu-gym`, `llm-gym` and `algo-gym` commands.
- **The board** (`gymhub/`) is a web app with an editor, progress, spaced review and leaderboards. It never runs code: it queues jobs, and machines you add grade them. Your own jobs can run on your machine; other people's are graded in sandboxed containers on the compute pool.
- **The compute pool** (`pool/`) runs containers on machines you register, with no network and every capability dropped. It also runs bigger jobs, such as multi-machine training over a LAN.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) to set up a development environment and run the tests, and [SECURITY.md](SECURITY.md) to report a vulnerability.

## License

[MIT](LICENSE)
