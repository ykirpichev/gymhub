# GymHub

**Learn faster with practice that adapts to you.**

Build your own engineering curriculum in GymHub. [Create a study plan](http://localhost:8080/#/plans/new) from a goal, work through exercises, then come back to check what you can solve independently. You can also [choose topics and time manually](http://localhost:8080/#/plans/manual).

## Try a learning path

Suppose you know Python and want to understand FlashAttention. Open the [paper path](http://localhost:8080/guest#/papers/flash-attention) or start with [three tokens](http://localhost:8080/#/gym/flash-attention/attention_basics). Predict how a new key changes the answer, then [merge two tiles](http://localhost:8080/#/gym/flash-attention/version_map). These steps work without a GPU. When you’re ready, [implement the forward pass](http://localhost:8080/#/gym/flash-attention/forward) and compare your kernel with a dense baseline on a supported GPU.

- **Learn faster** with [short drills](http://localhost:8080/guest#/plans/map). Predict a result, run the code and change one line to see why it matters.
- **Remember longer** with [spaced review](docs/board.md#spaced-review). Revisit missed predictions in your mistake notebook or solve a coding problem again from scratch.
- **Stay current** by checking a dated PyTorch claim against your workload. On Home, choose AI engineering or GPU programming and opt into attention updates. You can also [schedule private checks](http://localhost:8080/guest#/plans/retention) a week and a month after your first broadcasting prediction. The [pilot guide](docs/design/study-recall-pilot.md) explains how to interpret the results.

See the [learning roadmap](https://github.com/ykirpichev/gymhub/issues/347) for planned curriculum improvements, feedback, paper reproduction and distributed systems labs.

## Ways to practice

- **[GymHub ML 100](http://localhost:8080/#/ml100)** takes you from NumPy to production inference in 100 graded exercises. Start with a [placement check](http://localhost:8080/#/ml100/check) or open any of the [ten modules](docs/board.md#gymhub-ml-100).
- **[Learn](http://localhost:8080/#/gyms)** brings courses, papers, exercises, labs and benchmarks together. Search by topic or choose a format.

Agent competitions are deprecated. The [legacy benchmark guide](docs/agent-benchmarks.md) remains available for existing users. GPU kernel benchmarks remain part of the learning path.

Run the board locally, host it for a group or use the command-line graders. The [board guide](docs/board.md) covers the learning experience and the [pilot guide](docs/design/stateful-tasks/pilot.md) covers workspace access.

**Preparing for an ML interview?** [Create a plan](http://localhost:8080/#/plans/new) on your local board. With the [AI planner](docs/agents.md#creating-a-private-study-plan) configured, describe your goal and choose **Generate plan**. Resume from [Plans](http://localhost:8080/#/plans). On macOS, double-click `Interview Prep.command` after setup. For graded submissions and a timed mock, use [ML interview prep](http://localhost:8080/#/prep).

![An exercise on the board: the statement on the left, the editor and a benchmark result on the right](docs/images/board-exercise.png)

**Try it locally** by opening [Stop the retry storm](gymhub/board/static/try.html) in a browser. The two-minute simulation runs without installing GymHub. On a running board, open `/static/try.html` to continue directly into Learn.

## What's inside

| Gym | Exercises | Needs |
| --- | --- | --- |
| [USAAIO Round 1 prep](http://localhost:8080/#/gym/usaaio-round-1) | Basics, Advanced and Expert with 15 illustrated lessons, 197 questions, 39 graded Python problems and 27 Colab activities. Four timed papers with adaptive study plans. [Practice guide and future rounds](docs/usaaio.md) | CPU, NumPy and PyTorch |
| [USAAIO Round 2 prep](http://localhost:8080/#/gym/usaaio-round-2) | 14 illustrated lessons, 184 questions, 32 contest-speed Python tasks and 15 challenge labs across seven tracks, from trustworthy experiments to Transformers and diffusion. Four timed papers with adaptive study plans. [Practice guide](docs/usaaio.md#round-2-practice-guide) | CPU grading and optional GPU Colab lab |
| [Distributed GPU programming](gymhub/curricula/distributed-gpu.gym.md) | Trace messages, then test your predictions in 35 quizzes, 16 browser simulations and 26 graded PyTorch exercises on two to four processes. Study tensor parallelism, expert routing, gradient overlap, mixed precision and sharded AdamW. Combine replicas with shards on a grid, split a model into pipeline stages and defend a layout for sixteen GPUs. Search for the best buckets, rank placement and activations to recompute, then split causal attention with a ring and an all-to-all. In the seven-part capstone, train a character language model, compare held-out loss, profile throughput and recover sharded AdamW after a worker failure. Carry your code forward and download a runnable torchrun project. The PyTorch course shares the process exercises. Try the optional [NCCL lab](gymhub/board/static/distributed_gpu.py) on GPUs. | CPU, optional NVIDIA GPUs |
| [CUDA kernels lab](docs/gpu-gym.md) (`gyms/gpu`) | 34 CUDA kernels beside the CUDA course, one track per course track: from vector add to tiled matmul, scans, sorting, FP16 Tensor Core and int8 kernels and flash attention, benchmarked against your GPU's bandwidth or FLOP/s | NVIDIA GPU |
| [Triton](docs/gpu-gym.md) (`gyms/triton`) | 24 Triton kernels, each raced against `torch.compile`, with a lesson opening each of its 5 tracks: elementwise, row kernels, `tl.dot` matmuls, flash attention, and fusions such as residual add + RMSNorm, cross-entropy and LayerNorm backward, a top-2 router and an int8-weight matmul | NVIDIA GPU |
| [FlashAttention](https://gymhub.dev/#/gym/flash-attention) | Trace an attention map, practice FA1–FA4, [write full kernels](docs/gpu-gym.md#flashattention-on-gymhub) and [merge sharded attention](docs/gpu-gym.md#merge-sharded-attention). | Browser and Python activities, plus 10 NVIDIA GPU exercises |
| LLM (`gyms/llm`) | 14 building blocks in PyTorch, with a lesson opening each of its 3 tracks: RMSNorm, SwiGLU, MoE, LoRA, RoPE, causal, grouped-query and paged attention, KV cache, sampling, beam search, speculative decoding, GRPO loss | NVIDIA GPU |
| [Rattle](https://gymhub.dev/gyms/rattle) | [90 runnable lessons](deploy/rattle/README.md#run-a-lesson-program) paired with 90 coding exercises. See what proofs add to tests, prove loops, lemmas and contracts in AnTT, use linear types as protocols and build a parallel log search tool. | [Native Rattle worker](deploy/rattle/README.md) on Linux x86-64 with AVX2 |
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
