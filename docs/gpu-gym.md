# GPU kernels: the CUDA kernels lab and the Triton gym

Practice GPU kernels on your own GPU, with no website and no submission limit. Two gyms share the `gpu-gym` runner:

- the **CUDA kernels lab** (`gyms/gpu`), which sits beside the CUDA course: each of its tracks has the name of a course track, so you read the lesson there and write the kernels here, in CUDA;
- the **Triton gym** (`gyms/triton`), the same kind of kernels in Triton plus fusions, each benchmarked against `torch.compile`.

Each exercise is a `solve` function. A PyTorch reference checks the result, a benchmark tells you how close you are to the hardware's limit, and your progress is saved.

The exercises have the same shape as [LeetGPU](https://leetgpu.com) (fill in `solve`, write outputs in place), but they are an original set. Nothing here contacts LeetGPU.

## Setup (once)

```bash
./setup.sh                    # venv, PyTorch for this machine, rich, clangd
source .venv/bin/activate
gpu-gym test playground             # a solved example, checks the CUDA toolchain
```

`setup.sh` runs on Linux (x86_64 and aarch64) and on Apple-silicon Macs. With an NVIDIA driver it installs the PyTorch CUDA build that matches the driver (Triton included); without one it installs the CPU build, so the algorithm and LLM gyms work and the GPU exercises need a machine with an NVIDIA GPU and the CUDA toolkit. `./setup.sh --dry-run` shows what it would install, and `./setup.sh --help` lists the overrides (`PYTHON`, `TORCH_INDEX`, `SKIP_CLANGD`).

Open **this folder** in VS Code or Cursor, accept the clangd extension, and CUDA and Python autocomplete will work.

## The practice loop

```bash
gpu-gym next                  # print the first exercise you haven't solved
gpu-gym watch vector_add      # re-runs the tests every time you save
# edit gyms/gpu/solutions/vector_add/solution.cu in your editor ...
gpu-gym hint vector_add       # stuck? reveals one hint at a time
gpu-gym bench vector_add      # once it passes: how fast is it?
gpu-gym progress              # what you've solved, best times
```

Commands work on the CUDA kernels lab. For the Triton gym, set `GPU_GYM_ROOT=gyms/triton` (its solutions are `triton_solution.py`); the default `--lang` is the gym's own language.

In the editor, open a file in `gyms/gpu/solutions/<exercise>/` and press **Ctrl+Shift+B** to test that exercise. Use **Terminal → Run Task** to watch, bench, or get a hint.

## Reading an exercise

`gpu-gym show <exercise>` prints `gyms/gpu/problems/<exercise>/PROBLEM.md`. You can also open that file in the editor's Markdown preview. Every statement has the same sections:

- **Task**: what goes in, what comes out, in a few sentences.
- **Arguments**: name, type, shape, and role of each `solve` argument.
- **Formula** and a small worked **Example**.
- **How to think about it**: where the parallelism is, and why the naive version is slow.
- **Tests**: generated from `problem.py`. It lists the exact test shapes, the tolerance, the benchmark input, and the fastest time this GPU's memory bandwidth allows.

## Reading a benchmark

```
vector_add  [cuda]  pass  6/6
  time    0.8537 ms median   min 0.8505  max 0.8555  15 runs on A[16777216], ...
  memory  235.8 GB/s = 98% of this GPU's copy peak (241 GB/s)   192.0 MiB moved
  torch   0.8839 ms   1.04x faster than PyTorch
  best    new best! 0.9120 -> 0.8537 ms
```

- **memory** is for memory-bound kernels (most of the easy and medium ones). The ceiling is a measured device-to-device copy, so above about 80% there is little left to gain.
- **compute** (TFLOP/s) is shown for matmul-like problems, where arithmetic is the limit.
- **torch** times the baseline on the same inputs: the PyTorch reference in the CUDA kernels lab, and the same computation compiled by `torch.compile` in the Triton gym. Beating it on simple kernels is realistic. On matmul it is a hard target.

Each timed run uses fresh inputs and flushes L2 first. Compilation is not timed.

### Speed targets

A few exercises start from a kernel that is already correct but slow, and ask you to make it fast: `profile_row_sums`, beside the CUDA course's hands-on profiling track, is the first. Their `problem.py` sets `speed_gate` (for example `2.0`), and then `test` checks speed as well as correctness: after every case passes, it times your solution and the baseline on the benchmark input in the same run (medians of 7 runs, L2 flushed before each) and passes only when your time is at most `speed_gate` times the baseline's. Both run on your GPU, so the target means the same on any card. The starter of such an exercise is never "not started": `bench` and `bench --profile` time and profile it as it is, and only `test` decides whether it is solved.

### Break it

A "break it" exercise shows a subtly wrong kernel and asks for an input that makes it fail; the Triton gym's `softmax_break_it` is the first. Its `problem.py` sets `buggy` (the wrong kernel) and leaves `performance_case` as `None`. Your file defines `make_case()` instead of `solve`, returning one input as `{parameter: value}`. `test` runs the buggy kernel and the reference on it and passes when their outputs differ; a crash or an input the reference rejects does not count. `functional_cases` are the tests the buggy kernel already passes, listed in the statement. `run` shows both outputs.

### Medals, bosses and ladders (board)

On the board, a gym whose `gym.json` sets `medals` gives a bronze medal for a solved exercise and silver or gold for its speed against the baseline in a `bench` (`gymhub/medals.py`). A track's `boss` is its finale: solving it earns the track's badge and counts the whole track as done. An exercise's `ladder` in `problem.json` cuts its lesson into rungs with speed targets, revealed as the learner reaches them.

## Progress

Each `test` and `bench` run is recorded in `gyms/gpu/progress.json` (plain JSON, gitignored like `solutions/`, so your work stays local). It holds pass/fail per language, attempts, first-solved date, best time, a short benchmark history, and how many hints you've seen.

```bash
gpu-gym list                          # every exercise with ✓ / ✗ / · per language
gpu-gym progress                      # totals, best times, recent runs
GPU_GYM_ROOT=gyms/triton gpu-gym next   # next Triton exercise not yet solved
gpu-gym progress --reset matmul --force
```

To redo an exercise from scratch: `gpu-gym reset <exercise> --force` (restores the blank starter).

## Exercises

`gpu-gym list` shows them in the suggested order:

| Track (the CUDA course track of the same name comes first) | Exercises |
| --- | --- |
| Your first kernels | `playground`, `vector_add`, `relu`, `saxpy`, `reverse` |
| How the GPU runs your threads | `gelu`, `embedding`, `swiglu` |
| The memory hierarchy | `conv1d`, `rope`, `nchw_to_nhwc` |
| Shared memory and tiling | `transpose`, `conv2d`, `matmul` |
| Parallel patterns | `reduction`, `histogram`, `matvec`, `prefix_sum`, `compact` |
| Performance and profiling | `row_softmax`, `layer_norm`, `rms_norm`, `cross_entropy`, `profile_row_sums` |
| Tensor Cores and modern GPUs | `gemm_fp16`, `int8_matvec`, `linear_fp16` |
| Deep dive: warp-level programming | `spmv_csr` |
| Deep dive: scan, sort and select at scale | `top_k`, `sort`, `merge_sorted`, `sort_pairs` |
| Deep dive: GEMM, from tiles to Tensor Cores | `moe_matmul` |
| Capstone projects: softmax, LayerNorm, FlashAttention | `attention`, `causal_attention`, `attention_fp16` |

The hardest ones (`nchw_to_nhwc`, `compact`, `merge_sorted`, `sort_pairs`, `linear_fp16`, `attention_fp16`) have bronze, silver and gold speed targets in their statements.

The Triton gym (`gyms/triton`) has five tracks:

| Track | Exercises |
| --- | --- |
| First Triton programs | `vector_add`, `relu`, `saxpy`, `transpose`, `conv1d`, `reduction`, `embedding` |
| Row kernels | `row_softmax`, `rms_norm`, `swiglu`, `rope`, `cross_entropy` |
| Matmul with tl.dot | `matmul`, `gemm_fp16`, `int8_matvec`, `linear_fp16`, `moe_matmul` |
| Attention | `causal_attention`, `attention_fp16` |
| Beat torch.compile: fusions it does not make | `add_rms_norm`, `cross_entropy_backward`, `layer_norm_backward`, `moe_router`, `w8a16_matmul` |

`playground` is a solved vector add for checking the setup and is not counted.

For further reading, each gym page lists its sources (`sources` in `gym.json`): for the lab NVIDIA's CUDA Samples, CUTLASS and CUB, GPU Puzzles, and the GPU MODE lectures and reference kernels; for the Triton gym the Triton tutorials, Triton Puzzles and Liger Kernel. The exercises here are original.

Tensors are contiguous and on the GPU, float32 unless the exercise says otherwise: the low-precision track passes FP16 (`__half`) and int8 (`int8_t`) tensors, and its statements give each argument's type. `solve` writes its output arguments and returns nothing. Before your code runs, outputs are filled with NaN (integer outputs with the type's largest value), so an element you forget to write shows up as a failure. In CUDA the tensor arguments are device pointers and `solve` must be `extern "C"`.

In your own exercise, give a tensor another type with `Param("A", "tensor", dtype="float16")` (`float32`, `float16`, `bfloat16`, `int8`, `uint8` or `int32`), and build its cases with the `dtype=` argument of the helpers in `gpu_gym/inputs.py`.

## Add your own exercise

```bash
gpu-gym new my_kernel --title "My kernel"
```

This creates `gyms/gpu/problems/my_kernel/` with `PROBLEM.md`, `HINTS.md`, `problem.py` (reference, test cases, benchmark case, bytes moved, optional flops) and `starter/`. It starts as a working vector add, so you can change one piece at a time. If you change a CUDA signature, run `gpu-gym compile-db` so autocomplete picks it up.

## Layout

```
gyms/gpu/problems/<name>/PROBLEM.md      statement
gyms/gpu/problems/<name>/HINTS.md        progressive hints
gyms/gpu/problems/<name>/problem.py      reference + cases (the checker)
gyms/gpu/problems/<name>/starter/        blank solutions
gyms/gpu/solutions/<name>/               your code
gyms/gpu/progress.json                   your history
gpu_gym/                                 the runner
```
