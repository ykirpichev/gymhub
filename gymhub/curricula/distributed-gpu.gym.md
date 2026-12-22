---
id: distributed-gpu
title: Distributed GPU programming
publish: upload
langs: python
gpu: false
order: 6.1
prerequisites: gpu-interview, cuda, pytorch-numpy, llm-fundamentals
---

Start with two workers counting correct predictions. Study how they share results, practice in Python, then build distributed training and ring attention in PyTorch. Model communication costs, scaling and GPU memory, then train a small character language model, generate text and restart on a different number of ranks. No GPU needed.

- [NVIDIA NCCL collective operations](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/usage/collectives.html): See which elements each rank sends and receives.
- [PyTorch distributed communication](https://docs.pytorch.org/docs/2.9/distributed.html): Look up the in-place collective operations and process group lifecycle.
- [PyTorch torchrun](https://docs.pytorch.org/docs/2.9/elastic/run.html): Launch one process per device and read its rank.
- [Megatron-LM](https://arxiv.org/abs/1909.08053): Follow a matrix multiply split across GPUs.
- [GPipe](https://arxiv.org/abs/1811.06965): Read about microbatches and pipeline stages.
- [Megatron-LM on GPU clusters](https://arxiv.org/abs/2104.04473): See tensor, pipeline and data parallelism combined in one job.
- [PyTorch DeviceMesh](https://docs.pytorch.org/tutorials/recipes/distributed_device_mesh.html): Build named process groups for a grid of ranks.
- [Ring Attention](https://arxiv.org/abs/2310.01889): Compare the capstone with blockwise attention across devices.
- [DeepSpeed Ulysses](https://arxiv.org/abs/2309.14509): Compare a ring with an all-to-all between sequence and head splits.
- [Training deep nets with sublinear memory cost](https://arxiv.org/abs/1604.06174): Read the original case for recomputing activations.
- [FlashAttention](https://arxiv.org/abs/2205.14135): Study tiling and recomputation in attention.
- [PyTorch cross-entropy](https://docs.pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html): Check smoothing and ignored labels against the dense loss.
- [PyTorch AdamW](https://docs.pytorch.org/docs/stable/generated/torch.optim.AdamW.html): Compare moment updates and weight decay with the dense optimizer.

# Intro · One job, two GPUs
Follow eight images through two workers. You can start here without writing code.

## Why do GPUs need to talk?
id: dist_intro
minutes: 3
summary: Work out what two workers need to share to report one accuracy.
concepts: distributed programming, local data, global result

Compute classification accuracy for eight images using two GPUs. Each GPU can evaluate four images in parallel with the other GPU. How should you combine the two local results?

Each GPU has a **worker**, a running copy of your program. The workers use the same model, but each sees only its own images. When they finish, each can report its own score.

| Worker | Correct | Checked | Local accuracy |
|---|---|---|---|
| A | 3 | 4 | 75% |
| B | 1 | 4 | 25% |

**What should the model report for all eight images?** Before reading on, decide what A needs to know from B. Does it need the images themselves?

#### From two scores to one

Worker A already knows that it got 3 out of 4 right. If B sends its two counts, A can add them up. The model got **4 out of 8 right, or 50%**. Both workers can get this result by sharing just two numbers each, even if each worker processes a million images.

That choice comes up throughout distributed programming. **What does each worker know? What result does it need? What can it send to get there?**

#### What you need

Basic Python is enough for the chapters before PyTorch. From there on, you should be comfortable with tensors, matrix products and gradients. The attention chapter and the capstone also assume that you have seen a transformer before.

You do not need a GPU or CUDA for any graded exercise. The labs run real processes on a CPU. [CUDA](#/gym/cuda) becomes useful when you want to tune the work inside each GPU.

#### How each part works

Most topics follow the same three steps. **Study** a small example that you can check by hand. **Predict** the answer in a short quiz. Then **build** it in code. Early labs show you all the workers at once in plain Python. Later labs run your function in separate processes, and each one sees only its own data.

#### Plan your time

| Chapters | You will be able to | Time |
|---|---|---|
| Introduction to model parallelism | Decide what workers must exchange, in plain Python | 2¼ h |
| PyTorch and training | Write collectives, replicas and sharded layers in real processes | 4½ h |
| Loss, optimizer and combined layouts | Shard a loss and AdamW, train in mixed precision, then combine grids and pipelines | 5¼ h |
| Performance | Search for the best buckets, placement and activations to keep | 3¾ h |
| Attention | Split one long sequence with a ring or an all-to-all | 3¾ h |
| Checkpoint and capstone | Choose a layout, then build, train and restart a transformer | 6½ h |
| Production and hardware lab | Time, debug and run your code with NCCL and PyTorch's own APIs | 1¼ h |

The whole course takes about 27 hours. Few people need all of it at once, so pick a route.

- **Understand the ideas.** Take the first row, then read [Which layout solves your problem?](#/gym/distributed-gpu/dist_choose_study)
- **Train models at work.** Take the first three rows, then [the checkpoint](#/gym/distributed-gpu/dist_choose_study) and [the production chapter](#/gym/distributed-gpu/dist_nccl_study).
- **Build it all yourself.** Go in order and finish with the [seven-milestone capstone](#/gym/distributed-gpu/dist_transformer_study). You train a small transformer on several workers, generate text and recover from a lost worker.

Use **Mark as read** to save your place and **Next** to follow the example into the study section.

# Study · Ranks and collectives
Try three ways to exchange the same two counts, then choose which workers belong in a group.

## What does each worker receive?
id: dist_collectives
minutes: 5
summary: Compare all-reduce, all-gather and reduce-scatter on the same pair of inputs.
concepts: rank, world size, collective, all-reduce, all-gather, reduce-scatter

Give the workers numbers so the program can address them. That number is a **rank**. A is rank 0 and B is rank 1. There are two workers in the group, so its **world size** is 2.

Each worker stores a pair `[correct, checked]`. Rank 0 has `[3, 4]` and rank 1 has `[1, 4]`. We want both workers to finish with `[4, 8]`.

#### Pick the result you want

A **collective** is an operation that the workers in a group perform together. In a **SUM all-reduce**, the workers add corresponding entries and every worker receives the totals. The first entries give `3 + 1 = 4` correct predictions. The second give `4 + 4 = 8` images.

Try the other two operations below. Each starts from the same local counts. **Which one lets you recover the original score of each worker?**

```widget
distributed-gpu mode=counts
```

- **All-gather** keeps both pairs in rank order. You can still see which worker got one answer right.
- **Reduce-scatter** adds the pairs, then divides the result between workers. Here rank 0 gets the total correct and rank 1 gets the total checked. Neither knows the accuracy yet.

**Check your understanding.** Suppose you apply all-gather to those reduce-scatter outputs. What does each rank receive? Put `[4]` and `[8]` together in rank order and you recover `[4, 8]` on both ranks, the same result as the SUM all-reduce.

#### Why the order matters

Both workers must agree on what happens next. If rank 0 starts an all-reduce while rank 1 has already exited, rank 0 can wait for a partner that never arrives. Even a worker with zero images should join this sum with `[0, 0]`.

So far the two workers have done the same job. Next you will decide who should talk when different workers hold different parts of a model.

## Which ranks need to talk?
id: rank_basics
minutes: 5
summary: Pick the right group for a layer calculation or a gradient update.
concepts: rank, device mesh, replica, shard, data parallelism, tensor parallelism

Suppose a model has grown too large for one GPU. Split its weights into two pieces called **shards**. One worker holds shard 0, another holds shard 1. Together they form one complete copy of the model, called a **replica**.

Now give a second pair of workers a copy of the same weights. The first pair processes batch A and the second processes batch B. Each batch is a different set of examples.

#### Read across a row

Select rank 0 in the diagram. Follow the horizontal line to rank 1. They hold different pieces of the model and work on the **same batch**. If each computes part of a layer's output, they can add the parts together. The row is a **tensor parallel group**.

```widget
distributed-gpu mode=mesh
```

#### Read down a column

A gradient tells us how a change in a weight would affect the loss. To update a weight, combine gradients for that **same weight** across batches. Rank 0 and rank 2 both hold shard 0. They form a **data parallel group**. Averaging all four ranks together would mix gradients for different weights.

**Try rank 3.** Predict its two partners before selecting it. Rank 2 helps compute the output for batch B. Rank 1 holds the other copy of shard 1 and helps update it.

## Quiz · Who should rank 1 talk to?
id: dist_groups_quiz
difficulty: easy
minutes: 1
summary: Pick two partners and predict the result of a SUM all-reduce.
concepts: tensor parallelism, data parallelism, all-reduce

Each row processes a batch. Each column holds copies of one weight shard. Start at **rank 1** and enter one number per blank.

| Batch | Shard 0 | Shard 1 |
|---|---|---|
| A | Rank 0 | Rank 1 |
| B | Rank 2 | Rank 3 |

### Blanks
Rank 1 combines partial outputs for batch A with rank [[0]].

It averages gradients for shard 1 with rank [[3]].

If the two partial outputs for batch A are 7 and 5, a SUM all-reduce gives each worker in that row [[12]].

### Hints
- Follow the row for a shared batch and the column for a shared weight. Each answer names the other worker.

### Explanation
Rank 0 processes the rest of batch A's layer with rank 1. Rank 3 holds the same weights as rank 1 on batch B. The two partial outputs contribute to a single result, so both ranks in row A receive `7 + 5 = 12`.

# Practice · Map the workers
Use Python lists to build groups and find a missing or mismatched call. You can see all ranks at once.

## Build the data and tensor parallel groups
id: rank_groups
difficulty: easy
minutes: 8
summary: Find both groups for one process on a rectangular device mesh.
concepts: rank, device mesh, data parallelism, tensor parallelism

Write `solve(replicas, width, rank)`. There are `replicas` rows of `width` GPUs. Number them from zero across each row, then down. All inputs are valid and both dimensions are positive.

Return `[tensor_group, data_group]` for this rank. The tensor group is its whole row. The data group is its whole column. Include the rank itself in each list and sort by increasing rank.

For `solve(2, 3, 4)`, the rows are `[0, 1, 2]` and `[3, 4, 5]`. The answer is `[[3, 4, 5], [1, 4]]`.

```widget
distributed-gpu mode=groups
```

### Starter
```python
def solve(replicas, width, rank):
    # Locate the replica and the shard within it.
    return [[], []]
```

### Solution
```python
def solve(replicas, width, rank):
    row, col = divmod(rank, width)
    start = row * width
    return [list(range(start, start + width)),
            list(range(col, replicas * width, width))]
```

### Tests
```python
solve(2, 3, 4) == [[3, 4, 5], [1, 4]]  # middle shard on the second replica
solve(3, 2, 0) == [[0, 1], [0, 2, 4]]  # first rank
solve(3, 2, 5) == [[4, 5], [1, 3, 5]]  # last rank
solve(1, 4, 2) == [[0, 1, 2, 3], [2]]  # one replica
solve(4, 1, 3) == [[3], [0, 1, 2, 3]]  # pure data parallelism
solve(1, 1, 0) == [[0], [0]]  # one GPU
```

### Hints
- How many complete rows come before this rank?
- Use `divmod(rank, width)`. Members of a column differ by `width`.

### Editorial
Divide by the row width. The quotient tells you which batch the process sees and the remainder selects its weight shard. A row starts at `rank - rank % width`. A column starts at `rank % width`. Walk the row in steps of one and the column in steps of `width`.

Time and output space are O(replicas + width). Building the full mesh would touch every GPU. As a check, the two returned groups intersect at exactly one rank.

## Find the first broken collective
id: collective_mismatch
difficulty: easy
minutes: 10
summary: Catch mismatched calls, shapes and early exits in a group trace.
concepts: deadlock, collective ordering, debugging

Training stops just before logging the loss. Every rank printed “ready”. Did they all enter the same collective?

Each entry in `traces` is one rank's ordered list of calls for the **same group**. A call is `[operation, element_count, dtype]`. In this exercise every field must match at a given step. A rank that exits while others have more work also breaks the schedule.

Return the first zero-based step with a disagreement, or `-1` when all traces match. There is at least one rank. Empty traces are allowed.

`solve([[["sum", 8, "f32"]], [["sum", 8, "f32"], ["max", 1, "f32"]]])` returns `1`. Rank 0 never joined the second call.

### Starter
```python
def solve(traces):
    # Compare one step across the whole group.
    return -1
```

### Solution
```python
from itertools import zip_longest

def solve(traces):
    for step, calls in enumerate(zip_longest(*traces)):
        if any(call != calls[0] for call in calls):
            return step
    return -1
```

### Tests
```python
solve([[["sum", 8, "f32"]], [["sum", 8, "f32"], ["max", 1, "f32"]]]) == 1  # rank zero exits
solve([[["sum", 4, "f16"]], [["sum", 4, "f16"]], [["max", 4, "f16"]]]) == 0  # wrong operation
solve([[["max", 1, "f32"], ["sum", 4, "f32"]], [["max", 1, "f32"], ["sum", 8, "f32"]]]) == 1  # wrong count
solve([[["sum", 2, "f32"]], [["sum", 2, "i32"]]]) == 0  # dtype
solve([[["sum", 2, "f32"]], []]) == 0  # skipped backward
solve([[["max", 1, "f32"]], [["max", 1, "f32"]]]) == -1  # matched
solve([[["sum", 1, "f32"]], [["max", 1, "f32"]], [["sum", 1, "f32"]]]) == 0  # only the middle rank disagrees
solve([[["max", 1, "f32"], ["sum", 2, "f32"], ["sum", 1, "i32"]], [["max", 1, "f32"], ["sum", 3, "f32"], ["max", 1, "i32"]]]) == 1  # first of two mismatches
solve([[["max", 1, "f32"], ["sum", 8, "f32"], ["sum", 3, "f32"]], [["max", 1, "f32"], ["sum", 8, "f32"]]]) == 2  # late exit
solve([[], [], []]) == -1  # no work
solve([[["sum", 3, "f16"]]]) == -1  # single rank
```

### Hints
- Ordinary `zip` stops when the shortest trace ends. Which bug would that hide?
- `itertools.zip_longest` uses `None` to mark a missing call. A real descriptor is always a list.

### Editorial
Read across ranks at each step. Compare every descriptor with the first, treating a missing entry as a distinct value. Even when rank 0 has stopped, at least one entry remains at each step the iterator yields. Stop at the first difference. The scan costs O(ranks × longest trace) time and O(ranks) temporary space.

**Interview follow-up.** Could matching traces still be wrong? Yes. Two buckets with identical shapes and types could arrive in opposite semantic order. Record bucket IDs as well if you need to catch that swap.

# Data parallelism · Split the batch
Work out how much each example contributes before you write a gradient update.

## When is an average of averages wrong?
id: gradient_study
minutes: 4
summary: Turn the image counts into a rule for combining uneven batches.
concepts: weighted mean, gradient averaging, data parallelism

Return to the image classifier. This time rank 0 gets its only image right. Rank 1 gets one of three right. Predict the accuracy of the model on the full batch.

| Rank | Correct | Checked | Local accuracy |
|---|---|---|---|
| 0 | 1 | 1 | 100% |
| 1 | 1 | 3 | 33⅓% |

Taking the average of the percentages gives about 67%. Counting images gives **2 out of 4, or 50%**. The first method gave the single image on rank 0 as much influence as all three images on rank 1.

#### Use the same idea during training

Imagine the program has already computed a mean gradient for one weight on each worker. A gradient is a number here, so you can check the update by hand.

| Rank | Local mean gradient | Examples | Gradient sum |
|---|---|---|---|
| 0 | 6 | 1 | 6 |
| 1 | 2 | 3 | 6 |

Recover each local sum by multiplying the mean by its count. Add the two sums and divide by the total count. The answer is `(6 + 6) / (1 + 3) = 3`. With multiple weights, do the same arithmetic for each entry and share the count across all entries.

**Before coding**, decide what an idle worker should send. A zero sum and a zero count leave the answer unchanged. Skipping the exchange would leave the other workers waiting.

## Quiz · How much should each batch count?
id: gradient_quiz
difficulty: easy
minutes: 2
summary: Recover a gradient sum and a global mean when one worker is idle.
concepts: weighted mean, idle ranks, gradient averaging

Rank 0 processes two examples with mean gradient 9. Rank 1 processes four examples with mean gradient 3. Rank 2 has no examples. Each worker sends a pair `[gradient sum, example count]`.

### Blanks
Rank 1 sends a gradient sum of [[12]].

Rank 2 contributes [[0]] to the example count.

After the SUM all-reduce and division, each rank gets a mean gradient of [[5]].

### Hints
- Reconstruct each local sum before adding. Divide by the total number of examples.

### Explanation
The three messages are `[18, 2]`, `[12, 4]` and `[0, 0]`. Together they give `[30, 6]`, so the mean is 5. Averaging the two active workers' means would give 6 and put too much weight on the smaller batch. Counting the idle rank as a third mean of zero would give 4. The idle rank still joins the collective with a zero count so that its peers can finish.

## Average gradients when batch sizes differ
id: weighted_gradient
difficulty: medium
minutes: 12
summary: Pack the gradient sum and example count into one all-reduce.
concepts: data parallelism, gradient averaging, all-reduce, uneven batches

One GPU processes one example with gradient `[8, 0]`. Another processes three examples whose mean gradient is `[0, 4]`. Averaging the two means gives `[4, 2]`. The correct mean across **examples** is `[2, 3]`.

Write `solve(means, counts)`. Each rank has a mean gradient vector of the same positive width and a nonnegative integer example count. An idle rank's vector is a placeholder. At least one example exists globally.

Use one SUM all-reduce. Each rank packs a single vector containing its **gradient sums followed by its count**. Return `[messages, global_mean]`, with one packed message per rank in order and one copy of the common answer.

```python
solve([[8, 0], [0, 4]], [1, 3])
# [[[8, 0, 1], [0, 12, 3]], [2, 3]]
```

### Starter
```python
def solve(means, counts):
    messages = []
    for mean, n in zip(means, counts):
        # Pack this rank's contribution, including idle ranks.
        pass
    # Sum matching positions, then normalize.
    return [messages, []]
```

### Solution
```python
def solve(means, counts):
    messages = [[x * n for x in mean] + [n] for mean, n in zip(means, counts)]
    totals = [sum(column) for column in zip(*messages)]
    return [messages, [x / totals[-1] for x in totals[:-1]]]
```

### Tests
```python
solve([[8, 0], [0, 4]], [1, 3]) == [[[8, 0, 1], [0, 12, 3]], [2, 3]]  # unequal counts
solve([[99, 99], [-3, 2], [3, -5]], [0, 2, 1]) == [[[0, 0, 0], [-6, 4, 2], [3, -5, 1]], [-1, -0.3333333333333333]]  # idle rank
solve([[1], [2], [3]], [2, 2, 2]) == [[[2, 2], [4, 2], [6, 2]], [2]]  # equal counts
solve([[0.25, -1, 2]], [4]) == [[[1, -4, 8, 4]], [0.25, -1, 2]]  # one rank
solve([[1.5], [-2], [5], [0]], [3, 2, 7, 0]) == [[[4.5, 3], [-4, 2], [35, 7], [0, 0]], [2.9583333333333335]]  # fractional local mean
```

### Hints
- Undo the local division by multiplying each mean by the number of examples that produced it.
- After the SUM, the final element is the denominator shared by every component.

### Editorial
Let rank r have count n and mean g. Its contribution is `[n * g, n]` with the vector flattened. Addition combines both sufficient statistics. Each worker divides the first D entries by the final count. The simulation costs O(PD) for P ranks and width D. A real rank needs a buffer of D + 1 elements.

An idle worker still calls the collective with zeros. If the local mean could be NaN from an empty batch, construct zeros directly. Multiplying NaN by zero would contaminate the sum. This exercise uses finite placeholders.


## Update only the weights you own
id: sharded_sgd
difficulty: medium
minutes: 18
summary: Reduce-scatter gradients, update local shards and all-gather the result.
concepts: reduce-scatter, all-gather, sharded optimizer, padding

Implement a sharded SGD step. `weights` contains L > 0 parameters. Each of P ≥ 1 ranks provides a full length-L gradient vector in `grads`. The local batches have equal sizes. Use learning rate `lr` and no momentum.

1. Right-pad the weights and each gradient with zeros to a multiple of P. Split each padded vector into P equal contiguous chunks.
2. Reduce-scatter with SUM. Rank r receives the sum of chunk r across all gradients.
3. Each rank updates only its own weight chunk using `weight - lr * summed_gradient / P`.
4. All-gather updated chunks in rank order and trim to L elements.

Return `[summed_chunks, updated_chunks, model]`. Keep padding in both chunk lists. Return one copy of the assembled model.

```python
solve([10, 20, 30], [[1, 2, 3], [3, 2, 1]], 0.5)
# [[[4, 4], [4, 0]], [[9, 19], [29, 0]], [9, 19, 29]]
```

### Starter
```python
def solve(weights, grads, lr):
    p = len(grads)
    summed, updated = [], []
    for rank in range(p):
        # Which global indices belong to this rank?
        pass
    return [summed, updated, []]
```

### Solution
```python
def solve(weights, grads, lr):
    p, length = len(grads), len(weights)
    width = (length + p - 1) // p
    padding = [0] * (width * p - length)
    sums = [sum(column) for column in zip(*grads)] + padding
    padded = weights + padding
    summed, updated = [], []
    for start in range(0, len(padded), width):
        chunk = sums[start:start + width]
        summed.append(chunk)
        updated.append([padded[start + i] - lr * g / p for i, g in enumerate(chunk)])
    model = [x for shard in updated for x in shard]
    return [summed, updated, model[:length]]
```

### Tests
```python
solve([10, 20, 30], [[1, 2, 3], [3, 2, 1]], 0.5) == [[[4, 4], [4, 0]], [[9, 19], [29, 0]], [9, 19, 29]]  # partial last chunk
solve([4], [[1], [2], [-6]], 1) == [[[-3], [0], [0]], [[5], [0], [0]], [5]]  # more ranks than parameters
solve([1, 5], [[-2, 3]], 0.25) == [[[-2, 3]], [[1.5, 4.25]], [1.5, 4.25]]  # single owner
solve([3, 1, 2, 4], [[1, -2, 3, 1], [2, 3, -3, -4]], 0) == [[[3, 1], [0, -3]], [[3, 1], [2, 4]], [3, 1, 2, 4]]  # check ownership even at zero learning rate
solve([1, 3, 5, 7, 9], [[1, 2, 3, 4, 5], [2, 8, -1, 0, 0], [-2, 0, -5, -2, 3]], 0.1) == [[[1, 10], [-3, 2], [8, 0]], [[0.9666666666666667, 2.6666666666666665], [5.1, 6.933333333333334], [8.733333333333333, 0.0]], [0.9666666666666667, 2.6666666666666665, 5.1, 6.933333333333334, 8.733333333333333]]  # three owners
```

### Hints
- The width is the ceiling of L divided by P. Padding each gradient with zeros and padding the sum with zeros give the same result.
- Keep the raw sums for the first output. Divide by P exactly once during the update.

### Editorial
Index i belongs to rank `i // width` at local offset `i % width`. First sum over the input ranks for each i. Slice this result into equal chunks. Pair each with the matching slice of weights. The final all-gather concatenates the updates and discards only the global tail.

The simulation does O(PL + P) work. A real optimizer can keep just one chunk of persistent state per rank. If the next layer needs full weights, it can gather them just before use. The gathered buffer still contributes to peak memory.

# Model parallelism · Split a layer
Follow a token through a split calculation, a shared probability distribution and a choice of expert.

## What changes when workers share a calculation?
id: model_study
minutes: 5
summary: Choose between adding partial answers, sharing a scale and routing a token.
concepts: tensor parallelism, partial products, softmax, expert parallelism

In data parallel training, each worker could evaluate a complete model on its own examples. Now two workers have **one example** and different parts of the model. What information is missing from each worker?

#### Add partial products

A layer computes `2 × 3 + 4 × 5 + 1`. The last term is a bias. Rank 0 computes 6 and rank 1 computes 20. A SUM all-reduce gives both workers 26, then each adds the bias to get 27. What happens if both add the bias before the sum? The answer becomes 28 because the bias was counted twice.

#### Share a scale

A classifier assigns a score to every possible next word. Each worker holds only some words. Softmax turns scores into probabilities by dividing each exponential by the sum of **all** exponentials. Suppose rank 0 has exponential weights `[1, 2]` and rank 1 has `[3]`. The denominator is 6. The probabilities on rank 0 add up to one half, and the single probability on rank 1 is also one half.

For large scores, subtract a shared maximum before exponentiating. Subtracting the same number everywhere scales every exponential by the same factor, which cancels in the ratio.

#### Send a token to its expert

An expert is a specialized layer that runs on a particular worker. If a token needs expert 1, send it to that worker. Remember its original position so the result can go back into the sequence.

**Trace token 2.** Where does it start, which expert processes it and where should the result go?

```widget
distributed-gpu mode=route
```

## Quiz · What needs to travel?
id: model_quiz
difficulty: easy
minutes: 2
summary: Match three model layouts to the messages their workers need.
concepts: tensor parallelism, softmax, expert routing

Each distributed layer passes its one-worker test and fails on two workers. Match each failure to a fix that keeps the model split. Two options are unused.

### Match
| Situation | Exchange |
|---|---|
| A linear layer overshoots the reference by exactly one copy of the bias. | Sum the partial products, then add the bias once. |
| Combining the two vocabulary slices gives probabilities that sum to 2. | Find a shared maximum, then sum the shifted exponentials across workers. |
| The right experts process every token, but results return in expert order. | Send the token to its expert and keep its original position for the return trip. |
| | Add the bias on each worker, then sum all the outputs. |
| | Divide each locally normalized probability by the worker count. |

### Hints
- Ask which values are unique to a worker and which values are already present on every worker.

### Explanation
Adding the shared bias before reduction would count it twice. Dividing local probabilities by two makes their total 1 but forces each shard to get half the mass. For unnormalized shard totals of 1 and 9, the correct shares are 10% and 90%. Softmax needs one scale and denominator across the full vocabulary. Expert routing moves individual tokens and preserves enough information to put each result back in its original slot.

## Multiply a row-sharded weight matrix
id: row_parallel
difficulty: medium
minutes: 16
summary: Compute partial matrix products, sum them and apply a shared bias.
concepts: tensor parallelism, row parallel linear, all-reduce

Compute one token's output `y = x @ W + bias`. Each rank owns a contiguous slice of x in `xs[r]` and the matching **rows** of W in `ws[r]`. Shard lengths can differ. Each row has the same number of columns as `bias`. All dimensions are positive.

Return `[partials, y]`. Each partial is one rank's product before communication. Sum the partial vectors with an all-reduce and add the replicated bias exactly once to each copy of the result. Report one copy.

```python
solve([[2], [3, 1]], [[[1, 4]], [[2, 0], [1, -1]]], [5, -2])
# [[[2, 8], [7, -1]], [14, 5]]
```

Rank 0 contributes `2 * [1, 4]`. Rank 1 contributes `3 * [2, 0] + 1 * [1, -1]`, using vector arithmetic. Both contribute to both outputs.

### Starter
```python
def solve(xs, ws, bias):
    partials = []
    for x, w in zip(xs, ws):
        # Compute this rank's contribution to every output.
        pass
    return [partials, []]
```

### Solution
```python
def solve(xs, ws, bias):
    partials = []
    for x, w in zip(xs, ws):
        partials.append([sum(a * b for a, b in zip(x, col)) for col in zip(*w)])
    return [partials, [b + sum(col) for b, col in zip(bias, zip(*partials))]]
```

### Tests
```python
solve([[2], [3, 1]], [[[1, 4]], [[2, 0], [1, -1]]], [5, -2]) == [[[2, 8], [7, -1]], [14, 5]]  # unequal shards
solve([[0], [0]], [[[1]], [[-5]]], [7]) == [[[0], [0]], [7]]  # bias once
solve([[2, 3]], [[[1, -1, 1], [4, 0, 2]]], [0, 1, 0]) == [[[14, -2, 8]], [14, -1, 8]]  # single rectangular matrix
solve([[1], [-2], [3]], [[[4]], [[5]], [[2]]], [-1]) == [[[4], [-10], [6]], [-1]]  # cancellation
solve([[1.5, -1], [0.25]], [[[1, 2, 3], [2, -2, 0]], [[4, 2, 1]]], [1, -1, 0]) == [[[-0.5, 5.0, 4.5], [1.0, 0.5, 0.25]], [1.5, 4.5, 4.75]]  # fractional inputs
```

### Hints
- For output j, multiply each local input by the element in column j of its row, then sum.
- The partials already have the full output width. What happens to bias if you include it in each partial?

### Editorial
Partitioning the summation index splits every dot product into shorter dot products. Add the results elementwise. Including the bias in each local product would produce P copies of it. As a quick test, zero all inputs and check that y equals the bias.

With K input features and D outputs, the simulation takes O(KD) work and stores PD partial values. The all-reduce buffer has D elements per rank regardless of K.


## Normalize logits across a sharded vocabulary
id: vocab_softmax
difficulty: hard
minutes: 20
summary: Compute one global softmax using two scalar reductions.
concepts: vocabulary parallelism, softmax, numerical stability, all-reduce

One token has a score for every word. Ranks hold disjoint slices of those scores, one nonempty list of finite logits per rank. A local softmax on each GPU would give every shard total probability one. We want **one** unit of probability shared across the entire vocabulary.

Write `solve(shards)`. Model just two scalar all-reduces, MAX followed by SUM. Keep logits on their original ranks. This simulation grades the numerical results. The [multi-process version](#/gym/distributed-gpu/dist_softmax) also checks the size and order of the reductions. Return `[peak, masses, probabilities]`.

- `peak` is the largest logit across all ranks.
- `masses[r]` is the local sum of `exp(score - peak)` on rank r.
- `probabilities[r]` contains the final probabilities for that shard, in input order.

For `[[0, 0], [0]]` the peak is 0 and the masses are `[2, 1]`. All three probabilities should be 1/3. Adding 1000 to every score must leave them unchanged.

### Starter
```python
from math import exp

def solve(shards):
    # First reduction: agree on a safe exponent shift.
    # Second reduction: agree on a denominator.
    return [0, [], []]
```

### Solution
```python
from math import exp

def solve(shards):
    peak = max(max(shard) for shard in shards)
    weights = [[exp(x - peak) for x in shard] for shard in shards]
    masses = [sum(row) for row in weights]
    total = sum(masses)
    return [peak, masses, [[w / total for w in row] for row in weights]]
```

### Tests
```python
solve([[0, 0], [0]]) == [0, [2, 1], [[0.3333333333, 0.3333333333], [0.3333333333]]]  # unequal widths
solve([[1000], [1000, -1000]]) == [1000, [1, 1], [[0.5], [0.5, 0]]]  # tied peaks and underflow
solve([[-1001, -1002], [-1000]]) == [-1000, [0.5032147244, 1], [[0.2447284711, 0.0900305732], [0.6652409558]]]  # last shard wins
solve([[42]]) == [42, [1], [[1]]]  # one word
solve([[3, -1], [4, 2, -2], [1]]) == [4, [0.3746173881705278, 1.137814035413279, 0.049787068367863944], [[0.23548526858868032, 0.004313063143086847], [0.6401153264744073, 0.08663018901251072, 0.0015866872588159338], [0.03186946552249886]]]  # three ranks
solve([[1003, 999], [1004, 1002, 998], [1001]]) == [1004, [0.3746173881705278, 1.137814035413279, 0.049787068367863944], [[0.23548526858868032, 0.004313063143086847], [0.6401153264744073, 0.08663018901251072, 0.0015866872588159338], [0.03186946552249886]]]  # translated logits
```

### Hints
- Each rank can summarize its largest score with one number. Which reduction finds the largest of these?
- Use that shared maximum on every rank. Add the masses before dividing any weight.

### Editorial
The MAX ensures each exponent is nonpositive and at least one exponential is 1. The SUM combines masses expressed in the same units. Each rank then divides by the common denominator. Using a different shift on each rank would lose the relative scale between shards.

Each worker does O(local vocabulary size) arithmetic. Only two scalars per token enter collectives. The second reduction depends on the result of the first. For multiple tokens, reduce a vector of row maxima and a vector of row sums.


## Route tokens to experts and back
id: expert_exchange
difficulty: hard
minutes: 22
summary: Plan a variable-size all-to-all exchange and restore the original token order.
concepts: mixture of experts, expert parallelism, all-to-all, routing

A mixture-of-experts layer assigns each token to one expert. Expert d lives on rank d. For this exercise the expert multiplies its input by `scales[d]`. The challenge is delivering tokens and returning results to the right positions.

Write `solve(tokens, routes, scales)`. The three outer lists have the same positive length P. Rank r has a list of scalar tokens and an equally long list of destination ranks. Ranks can send to themselves, send nothing or receive nothing.

Return `[counts, inboxes, outputs]`.

1. `counts[r][d]` counts tokens sent from r to d, including local deliveries.
2. `inboxes[d]` lists records `[source_rank, source_position, value]` in increasing source rank, then original position. Both indices start at zero.
3. `outputs[r]` contains the processed values back in **original token order**.

```python
solve([[2, 3], [4]], [[1, 0], [1]], [10, -1])
# counts    = [[1, 1], [0, 1]]
# inboxes   = [[[0, 1, 3]], [[0, 0, 2], [1, 0, 4]]]
# outputs   = [[-2, 30], [-4]]
```

Token 2 leaves rank 0, goes to expert 1 and comes back as −2. It still belongs at position 0 on rank 0.

```widget
distributed-gpu mode=route
```

### Starter
```python
def solve(tokens, routes, scales):
    p = len(scales)
    counts = [[0] * p for _ in range(p)]
    inboxes = [[] for _ in range(p)]
    outputs = [[None] * len(row) for row in tokens]
    # Dispatch records, process each inbox, then send results back.
    return [counts, inboxes, outputs]
```

### Solution
```python
def solve(tokens, routes, scales):
    p = len(scales)
    counts = [[0] * p for _ in range(p)]
    inboxes = [[] for _ in range(p)]
    outputs = [[None] * len(row) for row in tokens]
    for src, row in enumerate(tokens):
        for pos, value in enumerate(row):
            dst = routes[src][pos]
            counts[src][dst] += 1
            inboxes[dst].append([src, pos, value])
    for dst, records in enumerate(inboxes):
        for src, pos, value in records:
            outputs[src][pos] = scales[dst] * value
    return [counts, inboxes, outputs]
```

### Tests
```python
solve([[2, 3], [4]], [[1, 0], [1]], [10, -1]) == [[[1, 1], [0, 1]], [[[0, 1, 3]], [[0, 0, 2], [1, 0, 4]]], [[-2, 30], [-4]]]  # round trip
solve([[], [5, 5]], [[], [0, 0]], [2, 3]) == [[[0, 0], [2, 0]], [[[1, 0, 5], [1, 1, 5]], []], [[], [10, 10]]]  # idle sender and repeated values
solve([[7, -3]], [[0, 0]], [-2]) == [[[2]], [[[0, 0, 7], [0, 1, -3]]], [[-14, 6]]]  # local only
solve([[], []], [[], []], [1, 1]) == [[[0, 0], [0, 0]], [[], []], [[], []]]  # no tokens
solve([[2, 2, 2], [-1], [3, 5]], [[2, 0, 1], [2], [0, 2]], [1, 0, 0.5]) == [[[1, 1, 1], [0, 0, 1], [1, 0, 1]], [[[0, 1, 2], [2, 0, 3]], [[0, 2, 2]], [[0, 0, 2], [1, 0, -1], [2, 1, 5]]], [[1.0, 2, 0], [-0.5], [3, 2.5]]]  # same value different routes
```

### Hints
- Traverse sources and positions in the order the inboxes require. Append to the selected destination as you go.
- Returning by value fails for duplicates. Save both source indices with every token.

### Editorial
The rows of the count matrix describe sends. Its columns describe receives. Column d must sum to the length of inbox d. A sender can group tokens by destination, exchange counts to size receive buffers, then exchange payloads. Keep an inverse permutation for the return trip. The two source indices here make that permutation explicit.

The simulation costs O(P² + T) time and space for P ranks and T tokens. A heavily skewed router can put all T tokens on one rank. The longest inbox then determines how much expert work the slowest rank must do.

# PyTorch · Run one process per rank
Revisit the same computations with only the local input visible, then implement a collective from messages.

## From Python lists to a running process group
id: process_basics
minutes: 6
summary: Translate a two-worker sum into PyTorch and read a communication trace.
concepts: torch.distributed, Gloo, process groups

A simulation can show you every worker at once. In a real group, the same Python function runs in separate processes. Each process has its own memory. A variable called `counts` on rank 0 is a different tensor from `counts` on rank 1.

#### One program, two views

Recall the image classifier. In a simulation, Python can add the two pairs directly.

```python
counts = [[3, 4], [1, 4]]
totals = [sum(column) for column in zip(*counts)]
print(totals)
```

Now imagine the grader calls this function on rank 0 with `[3, 4]` and on rank 1 with `[1, 4]`. Each call receives just one tensor. Before reading the result, predict what `totals` contains after the collective.

```text
import torch.distributed as dist

def accuracy(counts):
    totals = counts.clone()
    dist.all_reduce(totals, op=dist.ReduceOp.SUM)
    return totals[0] / totals[1]
```

Both calls end with `[4, 8]` in `totals` and return 0.5. The synchronous collective changes the tensor **in place**. Assigning the return value of `all_reduce` to `totals` would lose the tensor.

#### How the exercises run

- The grader starts the process group, runs your `solve` on two ranks and then three, and closes the group. Use `dist.get_rank()` and `dist.get_world_size()` when you need the rank or group size.
- The workers communicate with Gloo on CPUs. Floating point inputs use float32. Four later labs offer an optional **Run** on two cloud GPUs with NCCL, and the hardware lab runs on your own machine.
- **Run** gives feedback. **Submit** records a pass. Use the requested `torch.distributed` calls directly so the grader can check the messages as well as the result.

#### Read a failure

A trace such as `[('MAX', 1), ('SUM', 1)]` means a maximum over one element followed by a sum over one element. If a worker reaches the ten-second communication timeout, compare call order, buffer sizes and branches for empty batches across ranks.

## Quiz · What changed in memory?
id: dist_process_quiz
difficulty: easy
minutes: 1
summary: Predict what an idle rank sees after a synchronous PyTorch collective.
concepts: torch.distributed, in-place operations, all-reduce

Three workers start with local counts `[2, 3]`, `[3, 5]` and `[0, 0]` respectively. All three run this code.

```python
totals = counts.clone()
result = dist.all_reduce(totals, op=dist.ReduceOp.SUM)
```

### Match
| On rank 2, after the call | Value |
|---|---|
| `counts` | `[0, 0]` |
| `totals` | `[5, 8]` |
| `result` | `None` |

### Hints
- Which tensor was passed to the collective? The clone has its own storage.

### Explanation
Rank 2 participates even with zero images. The operation writes the shared totals into the clone and returns `None` in synchronous mode. The original local counts stay at zero. Replacing `counts.clone()` with `counts` would make both names refer to the same tensor, so both would show `[5, 8]`.

## All-reduce an uneven batch
id: dist_gradient
difficulty: medium
minutes: 12
summary: Synchronize a gradient and sample count in one call.
concepts: torch.distributed, data parallelism, gradient averaging, all-reduce

Your process receives a one-dimensional mean gradient and an integer sample count. Return the example-weighted mean over the whole group as a tensor with the same shape as `mean`. An idle worker receives a finite placeholder and count zero. There is at least one example globally.

Use exactly one synchronous `dist.all_reduce` with SUM on a buffer of `mean.numel() + 1` elements. If one rank contributes `[8, 0]` once and another contributes `[0, 4]` three times, both return `[2, 3]`. See the [message simulation](#/gym/distributed-gpu/weighted_gradient) for a worked example.

**Run** checks each rank with Gloo on the CPU. **Submit** records a pass with both two and three processes. The grader creates and closes the process group.

### Starter
```python
import torch
import torch.distributed as dist


def solve(mean, count):
    # Include your count in the same message.
    return mean
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(mean, count):
    buf = torch.cat([mean * count, mean.new_tensor([count])])
    dist.all_reduce(buf)
    return buf[:-1] / buf[-1]
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    for width, offset in [(3, 1), (5, 0), (1, 2)]:
        trace.clear()
        means = torch.arange(p * width, dtype=torch.float32).view(p, width) - 2
        counts = (torch.arange(p) + offset).roll(1)
        expected = (means * counts[:, None]).sum(0) / counts.sum()
        got = solve(means[rank].clone(), int(counts[rank]))
        assert trace == [("SUM", width + 1)], f"Use one packed SUM, got {trace}"
        torch.testing.assert_close(got, expected)
```

```python file=workers.py
"""Isolated process per rank. The whole course, including this file, travels with the job."""
from datetime import timedelta
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time


def problem(path, sizes=(2, 3)):
    from gymkit.spec import Problem

    root = Path(path).resolve().parent
    meta = json.loads((root / "problem.json").read_text())

    def expected(world_size):
        if type(world_size) is not int or world_size not in sizes:
            raise ValueError(f"Use world_size {' or '.join(map(str, sizes))}.")
        return f"All {world_size} ranks passed"

    def call(module, args):
        size, = args
        message = expected(size)
        launch(path, module.__file__, size)
        return message

    return Problem(slug=root.name, title=meta["title"], difficulty=meta["difficulty"],
                   summary=meta["summary"], params=["world_size"], reference=expected,
                   functional_cases=lambda: [{"world_size": n, "_name": f"{n} Gloo ranks"} for n in sizes],
                   call=call)


def cuda():
    """Submissions use Gloo on the CPU. An optional Run on two cloud GPUs, and the course's own checks, use NCCL."""
    return os.environ.get("GYMHUB_RANK_DEVICE") == "cuda"


def launch(path, solution, size, extra_env=None):
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
               GLOO_SOCKET_IFNAME="lo0" if sys.platform == "darwin" else "lo")
    env.update(extra_env or {})
    with tempfile.TemporaryDirectory(prefix="ranks-") as tmp:
        procs = []
        # Starting CUDA in every process takes extra time.
        deadline = time.monotonic() + float(os.environ.get("GYMHUB_RANK_SECONDS") or (150 if cuda() else 45))
        try:
            for rank in range(size):
                cmd = [sys.executable, __file__, path, solution, tmp, str(rank), str(size)]
                with open(Path(tmp) / f"{rank}.log", "w") as log:
                    procs.append(subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT))
            while True:
                results = [p.poll() for p in procs]
                if any(results) or all(rc is not None for rc in results):
                    break
                if time.monotonic() > deadline:
                    raise AssertionError("Rank timeout. Check collective order, peer indices and waits."
                                         + (" With NCCL, two ranks that both post a send first also wait forever." if cuda() else ""))
                time.sleep(0.05)
            # A failing rank can disconnect a peer before the parent observes its exit.
            failures = []
            for rank, rc in enumerate(results):
                report = Path(tmp) / f"{rank}.failure"
                if report.is_file():
                    failures.append((rank, report.read_text()))
                    continue
                if rc is None:
                    continue
                with (Path(tmp) / f"{rank}.log").open("rb") as stream:
                    stream.seek(max(0, stream.seek(0, 2) - 4096))
                    log = stream.read().decode(errors="replace").strip()
                if rc != 0 or not log.endswith("RANK_OK"):
                    failures.append((rank, log))
                    continue
                if output := log.removesuffix("RANK_OK").strip():
                    print(f"Rank {rank}: {output[-1200:]}")
            if failures:
                rank, log = min(failures, key=lambda pair: ("Connection closed by peer" in pair[1],
                                                            "AssertionError" not in pair[1]))
                raise AssertionError(f"Rank {rank} failed. Check matching calls on every rank.\n{log[-1500:]}")
        finally:
            for proc in procs:
                if proc.poll() is None:
                    proc.kill()
                proc.wait()


def monitor(dist):
    """Record operation order and buffer sizes in this disposable rank process."""
    import inspect
    trace = []
    monitor.devices = set()

    def wrap(name, fn):
        signature = inspect.signature(fn)

        def record(*args, **kwargs):
            bound = signature.bind(*args, **kwargs)
            bound.apply_defaults()
            a = bound.arguments
            monitor.devices.add(a.get("input", a.get("input_tensor", a.get("tensor"))).device.type)
            if name == "all_reduce":
                op = {dist.ReduceOp.SUM: "SUM", dist.ReduceOp.MAX: "MAX"}.get(a["op"], "other")
                trace.append((op, a["tensor"].numel()))
            elif name in ("isend", "irecv", "send", "recv"):
                trace.append((name, a["tensor"].numel(), a.get("dst", a.get("src"))))
            else:
                trace.append((name, a.get("input", a.get("input_tensor", a.get("tensor"))).numel()))
            work = fn(*args, **kwargs)
            if a.get("async_op"):
                trace.append("async")
            if name in ("isend", "irecv") or (name == "all_reduce" and a["async_op"]):
                class Pending:
                    def wait(self, *args, **kwargs):
                        if name == "all_reduce":
                            trace.append("wait")
                        else:
                            if len(trace) % 4 not in (2, 3):
                                raise AssertionError("Post both isend and irecv in each hop before waiting.")
                            trace.append(("wait", name))
                        return work.wait(*args, **kwargs)
                return Pending()
            return work
        return record

    for name in ("all_reduce", "all_gather", "all_gather_into_tensor", "reduce_scatter_tensor",
                 "all_to_all_single", "isend", "irecv", "send", "recv"):
        setattr(dist, name, wrap(name, getattr(dist, name)))
    return trace


class OnGpu:
    """Call a solution's function with GPU copies of the grader's CPU tensors and return CPU results.

    A call that already has GPU inputs, such as one helper calling another, passes straight through."""

    def __init__(self, fn, ns):
        self.fn, self.__globals__, self.__name__ = fn, ns, fn.__name__

    def __call__(self, *args, **kwargs):
        import torch
        from torch.utils._pytree import tree_leaves
        if not any(isinstance(t, torch.Tensor) and t.device.type == "cpu" for t in tree_leaves((args, kwargs))):
            return self.fn(*args, **kwargs)
        args, kwargs = move((args, kwargs), "cuda")
        return move(self.fn(*args, **kwargs), "cpu")


def move(tree, device):
    import inspect
    import torch
    from torch.utils._pytree import tree_map

    def one(x):
        if isinstance(x, torch.Tensor):
            return x.to(device)
        if device == "cuda" and inspect.isfunction(x):  # a callback that returns the grader's tensors
            return lambda *args: move(x(*args), "cuda")
        return x
    return tree_map(one, tree)


def worker(path, solution, tmp, rank, size):
    import inspect
    import torch
    import torch.distributed as dist
    if cuda():
        assert torch.cuda.device_count() >= size, f"{size} ranks need {size} GPUs, found {torch.cuda.device_count()}"
        torch.cuda.set_device(rank)
        os.environ["LOCAL_RANK"] = str(rank)
    dist.init_process_group("cpu:gloo,cuda:nccl" if cuda() else "gloo", rank=rank, world_size=size,
                            timeout=timedelta(seconds=60 if cuda() else 10),
                            init_method=(Path(tmp) / "store").as_uri())
    try:
        trace = monitor(dist)
        solve = runpy.run_path(solution)["solve"]
        if cuda():
            ns = solve.__globals__
            for name, fn in list(ns.items()):
                if inspect.isfunction(fn) and inspect.unwrap(fn).__globals__ is ns:
                    ns[name] = OnGpu(fn, ns)
            solve = ns["solve"]
        grader = runpy.run_path(path)
        grader["check"](solve, rank, size, trace)
        if "check_stream" in grader:
            grader["check_stream"](solution)
        if cuda():
            print("Collectives on", " and ".join(sorted(monitor.devices)))
        else:
            # Each CPU rank owns a disposable process. Finish every check on every
            # rank before exiting. Gloo teardown can hang even after the last op.
            dist.barrier()
    except Exception:
        # Publish the original exception before disconnecting peers.
        import traceback
        report = Path(tmp) / f"{rank}.failure"
        scratch = report.with_suffix(".tmp")
        scratch.write_text(traceback.format_exc()[-4096:])
        scratch.replace(report)
        os._exit(1)  # cleanup can wait for peers still in a collective
    if cuda():
        dist.destroy_process_group()
    print("RANK_OK", flush=True)
    if not cuda():
        os._exit(0)  # skip implicit Gloo destruction at interpreter shutdown too


if __name__ == "__main__":
    worker(*sys.argv[1:4], int(sys.argv[4]), int(sys.argv[5]))
```

### Hints
- A local mean has already been divided by the local count.
- Concatenate a length-one tensor with the gradient sum. After the collective the last element holds the denominator.

### Editorial
Pack `mean * count` and `count`, sum once and divide the vector prefix by the last element. An idle rank contributes all zeros and still takes part. The buffer has just one extra element regardless of batch size.

#### PyTorch lab solution

```python
def gradient(mean, count):
    message = torch.cat((mean * count, mean.new_tensor([count])))
    dist.all_reduce(message, op=dist.ReduceOp.SUM)
    return message[:-1] / message[-1]
```

## Reduce partial linear outputs
id: dist_linear
difficulty: medium
minutes: 12
summary: Compute a full affine layer from local rows of its weight matrix.
concepts: torch.distributed, tensor parallelism, linear layer, all-reduce

Your process receives

- `x[K]`, a slice of the input vector. K can differ between ranks.
- `weight[K, M]`, the matching rows of the weight matrix W
- `bias[M]`, a full copy of the output bias, equal on all ranks.

Return the complete output `x_global @ W + bias` with M elements on every rank. Use exactly one synchronous `dist.all_reduce` with SUM on the output vector.

For partial products `[2, 8]` and `[7, -1]` and bias `[5, -2]`, both ranks return `[14, 5]`. You never need to assemble W.

**Run** checks each rank with Gloo on the CPU. **Submit** records a pass with both two and three processes. The grader creates and closes the process group.

### Starter
```python
import torch
import torch.distributed as dist


def solve(x, weight, bias):
    partial = x @ weight
    return partial + bias
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(x, weight, bias):
    partial = x @ weight
    dist.all_reduce(partial)
    return partial + bias
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    for d in (1, 4):
        trace.clear()
        x = torch.arange(2*p+1, dtype=torch.float32) - p
        w = torch.arange(x.numel()*d, dtype=torch.float32).view(-1, d) % 7 - 3
        b = torch.arange(d, dtype=torch.float32) + 0.5
        expected = x @ w + b
        got = solve(x.tensor_split(p)[rank].clone(), w.tensor_split(p)[rank].clone(), b.clone())
        assert trace == [("SUM", d)], f"Reduce the output vector once, got {trace}"
        torch.testing.assert_close(got, expected)
```

### Hints
- Each worker contributes to every output feature.
- Adding bias on all ranks before SUM counts it once per worker.

### Editorial
Reduce the local matrix product in place. Add bias to the replicated result. The output dimension controls the communication volume, even when workers hold different numbers of input features.

#### PyTorch lab solution

```python
def linear(x, weight, bias):
    partial = x @ weight
    dist.all_reduce(partial, op=dist.ReduceOp.SUM)
    return partial + bias
```

## Normalize a vocabulary with two scalars
id: dist_softmax
difficulty: medium
minutes: 18
summary: Use MAX and SUM on scalars while logits stay local.
concepts: torch.distributed, vocabulary parallelism, softmax, numerical stability

Your only input is a nonempty one-dimensional shard of logits for one token. Return this shard of the global softmax. Use exactly two synchronous `dist.all_reduce` calls on one element each, first MAX and then SUM. The grader checks that sequence as well as probabilities. Do not gather logits.

With shards `[0, 0]` and `[0]` the first rank returns two entries of 1/3 and the second returns one. Handle large positive and negative scores without overflow.

**Run** checks each rank with Gloo on the CPU. **Submit** records a pass with both two and three processes. The grader creates and closes the process group.

### Starter
```python
import torch
import torch.distributed as dist


def solve(logits):
    # Both the peak and the denominator must be shared.
    return logits.softmax(dim=0)
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(logits):
    peak = logits.max()
    dist.all_reduce(peak, op=dist.ReduceOp.MAX)
    weights = (logits - peak).exp()
    total = weights.sum()
    dist.all_reduce(total)
    return weights / total
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    x = torch.arange(2*p + 1, dtype=torch.float32)
    for scores in (1000 + x, -1000 - x, x * 0, (x - p).abs() * -12):
        trace.clear()
        got = solve(scores.tensor_split(p)[rank].clone())
        expected = [("MAX", 1), ("SUM", 1)]
        assert trace == expected, f"expected {expected}, got {trace}"
        torch.testing.assert_close(got, scores.softmax(0).tensor_split(p)[rank])
```

### Hints
- Use `logits.max()` to obtain a scalar tensor that can be reduced in place.
- Exponentiate only after subtracting the global peak. Sum local weights and reduce that scalar.

### Editorial
After MAX, every worker subtracts the same shift, so the local masses share units. SUM gives the common denominator. Both communication buffers contain one element, even when one rank owns more words.

#### PyTorch lab solution

```python
def softmax(logits):
    peak = logits.max()
    dist.all_reduce(peak, op=dist.ReduceOp.MAX)
    weights = (logits - peak).exp()
    total = weights.sum()
    dist.all_reduce(total, op=dist.ReduceOp.SUM)
    return weights / total
```

## Why post both requests before waiting?
id: dist_post_study
minutes: 5
summary: Follow one chunk through a ring and find the dependency that can stall every rank.
concepts: point-to-point communication, request lifetime, ring all-reduce

A collective hid the schedule for us. Now each rank must make its own send and receive match a neighbor's. Imagine three ranks in a circle. If each waits for its send to finish before posting a receive, every destination can be waiting too.

#### Follow chunk 0

Split a vector into three equal slices. Call their indices 0, 1 and 2. A slice keeps its index when it moves. Follow **index 0** through two rounds in each phase.

| Round | Path | What arrives |
|---|---|---|
| Reduce 0 | 0 → 1 | Rank 0's contribution |
| Reduce 1 | 1 → 2 | Sum from ranks 0 and 1 |
| Gather 0 | 2 → 0 | Complete sum |
| Gather 1 | 0 → 1 | Complete sum |

Rank 2 adds its own contribution at the end of the second reduction round. In the gather phase the receiver replaces its partial answer. Adding again would double count it.

Try four ranks below. Step through the first three rounds, then predict which rank holds the complete first chunk. Follow its copies through the last three rounds.

```widget
distributed-gpu mode=ring
```

#### A safe round

Post `irecv` into a separate buffer and `isend` from the outgoing slice. Keep both requests and wait for both before updating slices in this exercise. Posting gives the runtime work to do. Completion tells you when the incoming data is ready and the outgoing storage can be reused.

With Gloo on the CPU, either post can come first. NCCL on GPUs is stricter. It runs the messages between two ranks in the order you post them, so two ranks that both send first wait for each other until the job times out. Let even ranks post the send first and odd ranks the receive first. The same code then works on both. PyTorch's `dist.batch_isend_irecv` is another way: it starts a list of sends and receives together.

On rank r, the left neighbor is one index behind you. When you send index j, expect index `(j - 1) % P`. Draw that pair for rank 0 before writing the loop.

## Quiz · What survives the handoff?
id: dist_post_quiz
difficulty: medium
minutes: 2
summary: Predict the next transfer and choose a safe request schedule.
concepts: ring all-reduce, buffer lifetime

Three ranks have finished reduce-scatter using the schedule above. Rank 2 holds the complete sum for chunk 0. What should rank 2 do in the **first gather round**?

### Choices
- [ ] Send chunk 0 and wait for the send before posting the receive on every rank.
- [ ] Send chunk 0, receive chunk 2 and add the incoming sum to its old partial.
- [x] Post the send of chunk 0 and the receive of chunk 2, wait for both, then replace chunk 2.
- [ ] Post the send and receive of chunk 0, then overwrite the send buffer immediately.

### Hints
- Rank 1 holds the completed chunk just before chunk 0 in cyclic order.

### Explanation
Rank 1 sends chunk 2 to rank 2, which passes chunk 0 to rank 0. The incoming sum already includes rank 2's contribution. Addition would count it twice. Posting both requests before waiting lets every edge make progress. Between two GPUs with NCCL the order of the two posts matters as well. One rank must post its receive first.

## Build a ring all-reduce with point-to-point messages
id: dist_ring
difficulty: hard
minutes: 30
summary: Move equal chunks with isend and irecv, then reconstruct the sum on every rank.
concepts: torch.distributed, ring all-reduce, point-to-point, reduce-scatter, all-gather

Each worker starts with a flat vector `x` whose length is divisible by P, the number of ranks. Return the elementwise sum on every rank. Use only `dist.isend` to the next rank and `dist.irecv` from the previous rank, wrapping around the ring. Each transfer carries one chunk of length `len(x) // P`.

Split x into P chunks. Run P − 1 rounds of reduce-scatter and P − 1 rounds of all-gather. In round s of the first phase, rank r sends chunk `(r - s) % P` and adds the incoming chunk to its matching slice. In round s of the second, send `(r + 1 - s) % P` and replace the matching slice on receipt. Both phases count from zero.

```widget
distributed-gpu mode=ring
```

Post both operations before waiting. Wait for both requests before reusing buffers. The grader accepts either order of the two posts. For `[1, 2]` and `[10, 20]`, both ranks must end with `[11, 22]`.

**Run** checks each rank with Gloo on the CPU. **Submit** records a pass with both two and three processes. The grader creates and closes the process group.

#### Optional · Try it on two GPUs

If **Run on** offers **Cloud 2 × T4**, choose it and press **Run**. Two processes then run your code with NCCL, one on each GPU. Post both sends first, then try the [even and odd rule](#/gym/distributed-gpu/dist_post_study). Which version finishes? A run uses about 1 cent of your daily cloud allowance, or up to 3 cents if it hangs, and is not recorded. **Submit** still records a pass on the CPU.

### Starter
```python
import torch
import torch.distributed as dist


def solve(x):
    r, p = dist.get_rank(), dist.get_world_size()
    chunks = list(x.clone().chunk(p))
    # Run the two phases here.
    return torch.cat(chunks)
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(x):
    r, p = dist.get_rank(), dist.get_world_size()
    chunks = list(x.clone().chunk(p))
    for phase in (0, 1):
        for step in range(p - 1):
            send = (r + phase - step) % p
            recv = (send - 1) % p
            buf = torch.empty_like(chunks[recv])
            # NCCL needs one side to receive first. Gloo accepts any order.
            if r % 2:
                incoming = dist.irecv(buf, (r - 1) % p)
                outgoing = dist.isend(chunks[send], (r + 1) % p)
            else:
                outgoing = dist.isend(chunks[send], (r + 1) % p)
                incoming = dist.irecv(buf, (r - 1) % p)
            incoming.wait()
            outgoing.wait()
            if phase == 0:
                chunks[recv].add_(buf)
            else:
                chunks[recv].copy_(buf)
    return torch.cat(chunks)
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    for width in (1, 4):
        trace.clear()
        data = torch.arange(p*p*width, dtype=torch.float32).view(p, -1) % 13 - 5
        got = solve(data[rank].clone())
        expected = {("isend", width, (rank+1)%p), ("irecv", width, (rank-1)%p)}
        assert len(trace) == 8*(p-1), f"Expected two posts and two waits per round. Got {trace}"
        for i in range(0, len(trace), 4):
            assert set(trace[i:i+2]) == expected, f"Check peers and chunk size in round {i//4}"
            assert set(trace[i+2:i+4]) == {("wait", "isend"), ("wait", "irecv")}, "Wait for both requests."
        torch.testing.assert_close(got, data.sum(0))
```

### Hints
- The left neighbor has rank r − 1, so the incoming chunk index is one less than the outgoing index modulo P.
- Keep the receive buffer separate until both requests complete. Phase two copies instead of adding.

### Editorial
The first phase accumulates each chunk along its path until rank r owns the complete chunk (r + 1) mod P. Start there for all-gather. Each rank sends 2(P − 1) chunks. Waiting for a send before posting a receive can leave everyone waiting for a peer. The order of the two posts depends on the rank, so that the same code also runs with NCCL on two GPUs.

# Training · Synchronize a model update
Trace a complete update before sharding parameters, routing tokens and overlapping communication.

## How do replicas stay in sync?
id: dist_training_study
minutes: 5
summary: Walk through a training step and locate the communication in the backward pass.
concepts: data parallel training, autograd, gradient synchronization, optimizer step

Two workers start with the same scalar weight `w = 2`. Each predicts `w * x` for one example, with `x = 1`. The targets differ. Rank 0 sees 1 and rank 1 sees 5.

#### Compute locally

The squared error is `(w * x - y)²`. Its derivative with respect to w is `2 * (w * x - y) * x`. Try filling in the last column before you check it.

| Rank | Prediction | Target | Local gradient |
|---|---|---|---|
| 0 | 2 | 1 | 2 |
| 1 | 2 | 5 | −6 |

#### Synchronize before updating

Independent updates at learning rate 0.1 give weights 1.8 and 2.6. The next batch would run through two different models. Instead, sum the gradients and divide by two because the batches are equal. Both workers now use gradient −2 and obtain the same weight, `2 - 0.1 * (-2) = 2.2`.

**Check the next step.** What weight should rank 1 use for its next prediction? It starts from 2.2, even though its local gradient alone would have taken it to 2.6.

#### Make sure the replicas start together

This works because both workers began at 2. Suppose rank 1 had started at 3 because it used a different random seed. Averaging gives both workers the same gradient, so both move by the same amount. The gap of 1 stays there forever, and no number of averaged gradients can close it.

Copy the weights once before the first step. In a **broadcast**, one rank sends its tensor and every other rank overwrites its own copy.

```text
dist.broadcast(w, src=0)
```

Now both workers hold rank 0's weights. The exercises in this chapter hand you equal starting weights. You will need a broadcast yourself when you [combine two layouts](#/gym/distributed-gpu/dist_mesh).

#### Can two replicas agree and still be wrong?

Suppose each worker divides by two before the SUM and again afterward. Both report 2.1. A check that compares workers passes, but training moves only half as far as intended.

Build a stronger test. Concatenate the two batches on one worker and take **one** step on their mean loss. Its derivative is `(2 - 6) / 2 = -2`, so the reference weight is 2.2. Compare every replica with this reference after each step. If step one passes and step two fails, check for leftover gradients from step one. If earlier snapshots change, check whether they share storage with the live weights.

The next quiz asks you to find a scaling bug. Then you'll implement the loop for a vector of weights. One SUM can synchronize the whole gradient vector.

## Quiz · Why is the update too small?
id: dist_ddp_quiz
difficulty: medium
minutes: 2
summary: Diagnose a training loop whose workers agree with each other but miss the reference update.
concepts: data parallel training, gradient averaging, debugging

Two replicas start at `w = 4`. Their equal batches give local mean gradients 6 and −2. Both replicas finish at 3.75. A single worker training on the combined batch finishes at 3.5.

```python
g = local_mean_grad.clone()
g.div_(world_size)
dist.all_reduce(g, op=dist.ReduceOp.SUM)
w -= 0.25 * g / world_size
```

Which edits **independently** recover the reference SGD step for any number of equal-sized batches, one per rank? Keep the learning rate fixed. Select all that apply.

### Choices
- [x] Remove `g.div_(world_size)` and leave the update unchanged.
- [ ] Remove both divisions because the local loss already uses a mean.
- [x] Keep the first division and change the update to `w -= 0.25 * g`.
- [ ] Replace SUM with MAX and keep both divisions.

### Hints
- Trace the value of `g` on each rank immediately before and after the collective.
- Which division accounts for examples inside a batch? Which accounts for the number of batches?

### Explanation
Before SUM the two buffers hold 3 and −1. SUM gives 2 on both ranks, already the desired gradient. The last division reduces it to 1. Dividing once on either side of SUM gives `4 - 0.25 × 2 = 3.5`. Removing both uses the sum 4 and lands at 3. MAX would discard the negative contribution entirely.

## Train synchronized replicas from scratch
id: dist_ddp
difficulty: hard
minutes: 25
summary: Implement the gradient synchronization behind a miniature DDP loop.
concepts: torch.distributed, DDP, autograd, stochastic gradient descent

Your process starts with the same flat weight vector as every other process. Each local batch is a pair `(X, y)` with shapes `[B, D]` and `[B]`. Workers have equal batch sizes and the same number of steps, but different data.

For each batch, compute the mean squared error of `X @ w` against y. Use autograd for the local gradient, then one synchronous SUM all-reduce of D elements. Apply SGD using the **mean** gradient across ranks. Do not use a DDP wrapper.

Return a list of detached weight vectors, one snapshot after each update. For a scalar weight initially zero, one example per worker with x = 1 and targets 1 and 3, the mean gradient is −4. With learning rate 0.1 both weights become 0.4.

**Run** checks each rank with Gloo on the CPU. **Submit** records a pass with both two and three processes. The grader creates and closes the process group.

### Starter
```python
import torch
import torch.distributed as dist


def solve(initial, batches, lr):
    w = initial.clone().requires_grad_()
    history = []
    for x, y in batches:
        loss = ((x @ w - y) ** 2).mean()
        # Differentiate, synchronize, update and save a snapshot.
    return history
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(initial, batches, lr):
    w = initial.clone().requires_grad_()
    history = []
    for x, y in batches:
        loss = ((x @ w - y) ** 2).mean()
        grad, = torch.autograd.grad(loss, w)
        dist.all_reduce(grad)
        with torch.no_grad():
            w -= lr * grad / dist.get_world_size()
            history.append(w.clone())
    return history
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    for d, steps, lr in [(2, 3, 0.05), (4, 2, 0.025)]:
        trace.clear()
        gen = torch.Generator().manual_seed(32 + d)
        w = torch.randn(d, generator=gen)
        initial, local, expected = w.clone(), [], []
        for _ in range(steps):
            x = torch.randn(p, 3, d, generator=gen)
            y = torch.randn(p, 3, generator=gen)
            local.append((x[rank].clone(), y[rank].clone()))
            grad = 2 * ((x @ w - y).unsqueeze(-1) * x).mean((0, 1))
            w = w - lr * grad
            expected.append(w)
        got = solve(initial, local, lr)
        assert trace == [("SUM", d)] * steps, f"Reduce one gradient per step, got {trace}"
        assert isinstance(got, list) and len(got) == steps, "Return one snapshot per step in a list."
        for step, snapshot in enumerate(got, 1):
            assert isinstance(snapshot, torch.Tensor) and not snapshot.requires_grad and snapshot.grad_fn is None, (
                f"Step {step} still tracks gradients. Save a detached copy after the update.")
        torch.testing.assert_close(got, expected)
```

### Hints
- `torch.autograd.grad(loss, w)` returns a tuple and avoids accumulating into `w.grad`.
- Update parameters inside `torch.no_grad()` and clone each snapshot to prevent aliasing.

### Editorial
With equal batch sizes the average of the local gradients equals the gradient of the concatenated batch. The SUM requires one division by world size. Every rank begins from identical weights, applies the same update and stays synchronized. The history exposes errors that cancel out by the last step.

## Who owns the update when the weights are split?
id: dist_fsdp_study
minutes: 7
summary: Trace one fully sharded layer from two weight shards to two updated parameters.
concepts: FSDP, parameter sharding, reduce-scatter, memory footprint

In the replica exercise every worker kept all the weights between steps. Suppose the model is too large for that. In **fully sharded data parallelism (FSDP)**, workers can each keep a slice of the parameters and temporarily reconstruct a layer when they need it. The local batches still differ.

#### Gather by owner, compute by example

Rank 0 owns `[2]` and rank 1 owns `[-1]`. An all-gather in rank order gives both workers `w = [2, -1]`. Each worker has one example. Compute the prediction `x @ w` and subtract the target to get the error.

| Rank | Input x | Target | Prediction | Error |
|---|---|---|---|---|
| 0 | [1, 2] | 1 | 0 | −1 |
| 1 | [2, 1] | 2 | 3 | +1 |

Each example touches **both** weights. For squared error the gradient is `2 × error × x`. Rank 0 computes `[-2, -4]`. Rank 1 computes `[4, 2]`. Before reading on, decide which two numbers rank 1 needs to update its weight.

#### Follow one column through reduce-scatter

| Gradient source | Weight 0 | Weight 1 |
|---|---|---|
| Batch on rank 0 | −2 | −4 |
| Batch on rank 1 | +4 | +2 |
| SUM | +2 | −2 |
| Delivered to | Rank 0 | Rank 1 |

Rank 1 needs **−4 and +2**, the second column. A SUM reduce-scatter gives it −2. Selecting each worker's own coordinate before the exchange would leave −2 from weight 0 and +2 from weight 1. Adding those would give a convincing zero for two unrelated derivatives.

Both batches have one example, so each owner halves its received sum. With learning rate 0.1, rank 0 stores `2 - 0.1 × 1 = 1.9`. Rank 1 stores `-1 - 0.1 × (-1) = -0.9`. The next gather reconstructs `[1.9, -0.9]`.

#### Check the update on one process

Run this reference on the combined batch. Compare your distributed predictions with the corresponding rows and your updated shards with the corresponding columns. Try changing the second target from 2 to 3. That example now has zero error. Will rank 1's weight still change?

```python
w = [2, -1]
x = [[1, 2], [2, 1]]
y = [1, 2]
grad = [0, 0]
for row, target in zip(x, y):
    pred = sum(a*b for a, b in zip(row, w))
    print("prediction", pred)
    error = pred - target
    for j in range(len(w)):
        grad[j] += 2 * error * row[j] / len(y)
print("mean gradient", grad)
print("updated", [a - 0.1*g for a, g in zip(w, grad)])
```

With the changed target, rank 0 still contributes −4 to the second coordinate. Averaging with zero gives −2, so rank 1's weight moves from −1 to −0.8. This is a useful test for code that accidentally uses only the owner's own batch.

#### What memory did we save?

For P ranks and K weights per owner, each worker keeps K weights between steps. This exercise temporarily holds a full layer and its full gradient, each of length `P × K`. At eight ranks and one million float32 weights per owner, that is 4 MB of persistent weights per worker and 32 MB for **each** full buffer. These numbers exclude activations, workspaces and optimizer state.

A full model can gather one layer at a time and release buffers when safe. In the upcoming one-layer exercise, label your gather output and reduce-scatter input `P × K` and the receive buffer `K`. Decide which buffers must still be live before each operation in the quiz.

## Quiz · Put a sharded training step in order
id: dist_training_quiz
difficulty: medium
minutes: 1
summary: Reconstruct the sequence from local weights to a synchronized update.
concepts: optimizer sharding, all-gather, reduce-scatter

Each worker begins with one weight shard. The layer needs all weights for its forward pass. Workers have equal batch sizes and the optimizer needs the mean gradient. Arrange the steps for one update.

### Order
1. All-gather the weight shards into a full layer.
2. Run the local forward and backward passes to compute a full gradient.
3. Reduce-scatter the gradients with SUM to their owners.
4. Divide the received shard by the world size and update the owned weights.

### Hints
- Which buffer must exist before each collective can start? Which worker owns the final update?

### Explanation
The first exchange makes the full layer available for local computation. The second combines gradients and sends each piece to its owner. Equal batch sizes let the owner divide by the world size before updating. The next all-gather will include that new value. Slicing the local gradient down to K entries before reduce-scatter would lose contributions to the other owners. Check for a flat input of length `P × K`.

## Gather a layer and scatter its gradient
id: dist_fsdp
difficulty: hard
minutes: 25
summary: Use all-gather and reduce-scatter for one fully sharded training step.
concepts: torch.distributed, FSDP, all-gather, reduce-scatter

A linear model without bias has P × K features. Its weights are split into equal contiguous shards, one per rank. Your process receives

- `shard[K]`, the weights this rank owns
- `x[B, P·K]` and `y[B]`, a local batch that differs between ranks. B is the same everywhere.
- `lr`, the learning rate.

1. Reconstruct the weight vector in rank order using one `dist.all_gather` or `dist.all_gather_into_tensor`.
2. Compute local predictions `x @ w` and the gradient of the **mean** squared error.
3. Call `dist.reduce_scatter_tensor` with SUM on the contiguous flat gradient. Update only the K weights you own using the average gradient and learning rate `lr`.

Return `(local_predictions_before_update, updated_shard)`. The first two-rank check replays the [worked layer](#/gym/distributed-gpu/dist_fsdp_study). Rank 0 should predict 0 and store 1.9. Rank 1 should predict 3 and store −0.9. This models one layer's communication without implementing the full FSDP runtime.

**Run** checks each rank with Gloo on the CPU. **Submit** records a pass with both two and three processes. The grader creates and closes the process group.

### Starter
```python
import torch
import torch.distributed as dist


def solve(shard, x, y, lr):
    p = dist.get_world_size()
    full = shard.new_empty(p * shard.numel())
    # Gather weights, compute the local gradient, scatter sums.
    return x.new_zeros(len(y)), shard
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(shard, x, y, lr):
    p = dist.get_world_size()
    full = shard.new_empty(p * shard.numel())
    dist.all_gather_into_tensor(full, shard)
    pred = x @ full
    grad = 2 * x.T @ (pred - y) / len(y)
    local = torch.empty_like(shard)
    dist.reduce_scatter_tensor(local, grad.contiguous())
    return pred, shard - lr * local / p
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    cases = []
    if p == 2:
        cases.append((torch.tensor([2., -1.]), torch.tensor([[[1., 2.]], [[2., 1.]]]),
                      torch.tensor([[1.], [2.]]), 0.1))
    for k in (1, 3):
        gen = torch.Generator().manual_seed(k + 17)
        cases.append((torch.randn(p*k, generator=gen), torch.randn(p, 4, p*k, generator=gen),
                      torch.randn(p, 4, generator=gen), 0.125))
    for w, x, y, lr in cases:
        trace.clear()
        k = w.numel() // p
        pred = x @ w
        new = w - lr * 2 * ((pred - y).unsqueeze(-1) * x).mean((0, 1))
        got = solve(w.chunk(p)[rank].clone(), x[rank].clone(), y[rank].clone(), lr)
        assert trace in [[(g, k), ("reduce_scatter_tensor", p*k)] for g in ("all_gather", "all_gather_into_tensor")], f"Gather weights then reduce-scatter the gradient, got {trace}"
        torch.testing.assert_close(got, (pred[rank], new.chunk(p)[rank]))
```

### Hints
- The gathered weight tensor has P times as many elements as your shard.
- The local MSE gradient is `2 * x.T @ (pred - y) / len(y)`. Reduce-scatter sums across workers, so divide by P before updating.

### Editorial
All-gather provides the full layer just for local computation. Reduce-scatter sums corresponding entries before selecting the block owned by this rank. That lets each optimizer update a length-K vector. Full weights and local gradients are temporary, so account for them in peak memory.

## Which axis disappears in a two-layer network?
id: dist_mlp_study
minutes: 7
summary: Pair columns of the first projection with rows of the second, then trace gradients back to the input.
concepts: tensor parallelism, column parallelism, row parallelism, backpropagation

In the last exercise workers gathered weights to use the full layer. Can we leave the hidden units split throughout a forward and backward pass?

Write the network as `H = relu(X @ A)` and `Y = H @ B`. One column of A produces one hidden unit. One row of B feeds that unit into every output. Keeping this pair together lets each worker apply ReLU locally.

#### Follow two paths

Both ranks see the same scalar input 2. Trace one row at a time. Each row is a separate path from the shared input to the shared output.

| Rank | A | Hidden | B | Partial Y |
|---|---|---|---|---|
| 0 | 3 | 6 | 4 | 24 |
| 1 | 1 | 2 | −2 | −4 |

The output is 20. In the diagram, pick rank 0 and follow its tensor group. Only the horizontal partners combine partial outputs. The other row represents a different batch.

```widget
distributed-gpu mode=mesh
```

#### Follow the loss backward

Take `dY = 2`. Rank 0 has `dB = 6 × 2 = 12`. Its hidden derivative is `2 × 4 = 8`. The preactivation was positive, so all 8 passes through ReLU. That gives `dA = 2 × 8 = 16` and a contribution of `8 × 3 = 24` to dX.

| Rank | dB | After ReLU gate | dA | Partial dX |
|---|---|---|---|---|
| 0 | 12 | 8 | 16 | 24 |
| 1 | 4 | −4 | −8 | −4 |

Add the last column to get 20. The two dA entries belong to different weights, as do the two dB entries. Keep them local. If rank 1's A becomes −1, the gate closes and all four entries on its row become zero.

#### Scale up the shapes

For batch size N, input width D, local hidden width Hᵣ and output width O, each worker forms `[N, Hᵣ]` activations. A transpose of the local B sends dY back into that same shape. Multiply by the ReLU mask before computing dA and dX. Even when Hᵣ differs between workers, both reduced buffers have identical shapes across ranks.

## Quiz · Which tensors are complete?
id: dist_mlp_quiz
difficulty: medium
minutes: 2
summary: Determine message sizes when workers own different numbers of hidden units.
concepts: tensor parallelism, activation gradients

Two workers share a batch of 3 examples. Inputs have width 4 and outputs have width 2. Their local hidden widths are 5 and 7. Use one SUM for the forward pass and one for backward. Count elements per rank.

### Blanks
The partial output buffer contains [[6]] elements.

The partial input gradient contains [[12]] elements.

How many of the two local weight gradients require a SUM across the hidden shards? [[0]]

### Hints
- Write the input and output shapes before looking at either hidden width.

### Explanation
Each rank contributes a 3 × 2 output and a 3 × 4 input gradient. The hidden axis disappears from both products. The weights belong to disjoint hidden units, so their local gradients are already complete. Averaging dX would incorrectly halve it.

## Split an MLP forward and backward pass
id: dist_mlp
difficulty: hard
minutes: 30
summary: Partition hidden units and recover dense predictions and input gradients.
concepts: torch.distributed, tensor parallelism, MLP, backpropagation

The full network is `relu(x @ A) @ B`. Every rank has the same input `x` of shape [batch, D] and upstream output gradient `dy` of shape [batch, O]. Hidden units are split across ranks. Each rank owns the matching columns `a` of A and rows `b` of B. The local hidden width may vary.

Return `(output, dx, da, db)`. Output and dx must be complete on each worker. Keep da and db local to their weight shards. Use exactly two synchronous SUM all-reduces, first on the partial output and then on the partial input gradient. Use the ReLU derivative zero at zero.

Example with x = [[1]] and two hidden units. Rank 0 has weights 2 and 3, rank 1 has −1 and 4. The output is 6. With dy = [[1]], dx is 6 and rank 1's two parameter gradients are zero.

**Run** checks each rank with Gloo on the CPU. **Submit** records a pass with both two and three processes. The grader creates and closes the process group.

### Starter
```python
import torch
import torch.distributed as dist


def solve(x, a, b, dy):
    h = torch.relu(x @ a)
    # Combine outputs, differentiate locally, then combine input gradients.
    return h @ b, torch.zeros_like(x), torch.zeros_like(a), torch.zeros_like(b)
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(x, a, b, dy):
    h = torch.relu(x @ a)
    out = h @ b
    dist.all_reduce(out)
    dz = (dy @ b.T) * (h > 0)
    dx = dz @ a.T
    dist.all_reduce(dx)
    return out, dx, x.T @ dz, h.T @ dy
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    for d, o in [(3, 2), (2, 4)]:
        trace.clear()
        gen = torch.Generator().manual_seed(92 + o)
        def sample(rows, cols):
            return torch.randint(-2, 3, (rows, cols), generator=gen).float().requires_grad_()
        x, a, b = sample(4, d), sample(d, 2*p+1), sample(2*p+1, o)
        dy = sample(4, o).detach()
        out = torch.relu(x @ a) @ b
        dx, da, db = torch.autograd.grad(out, (x, a, b), dy)
        def part(t, dim):
            return t.detach().tensor_split(p, dim=dim)[rank].clone()
        got = solve(x.detach().clone(), part(a, 1), part(b, 0), dy)
        assert trace == [("SUM", 4*o), ("SUM", 4*d)], f"Reduce output then dx, got {trace}"
        torch.testing.assert_close(got, (out.detach(), dx, part(da, 1), part(db, 0)))
```

### Hints
- The partial outputs have full output width. Derive the local hidden gradient from `dy @ b.T`.
- Multiply by the ReLU mask before forming dx and da. Only dx is shared across hidden units.

### Editorial
The output sums contributions from distinct hidden units. During backpropagation every input affects every shard, so dx is also a sum. Each parameter belongs to exactly one rank and receives its complete gradient locally. Both reductions are sums without a data-parallel averaging factor.

## How does a token find its way back?
id: dist_moe_study
minutes: 7
summary: Derive split sizes from a traffic matrix and invert the packing permutation.
concepts: mixture of experts, all-to-all, permutation, load imbalance

A dense layer sends every example through the same weights. A mixture of experts (MoE) routes tokens to specialized layers. Here each token visits one expert. The worker running that expert might have no tokens of its own.

#### Pack by destination

Rank 0 has values `[2, 3]` going to experts `[1, 0]`. Rank 1 has value 4 going to expert 1. Select token 2 below. Which other token will share its expert?

```widget
distributed-gpu mode=route
```

Rank 0 sorts by destination. Its original indices in packed order are `[1, 0]`, so it sends `[3, 2]`. The values themselves need no global IDs if each expert preserves the order of its inputs.

#### Exchange counts before payloads

| Sender | To rank 0 | To rank 1 |
|---|---|---|
| Rank 0 | 1 | 1 |
| Rank 1 | 0 | 1 |

Read across for input split sizes and down for output split sizes. Rank 1 sends `[0, 1]` but receives `[1, 1]`. It needs space for two tokens. For the payload exchange, pass the **receive** counts as `output_split_sizes` and **send** counts as `input_split_sizes`.

Expert 0 multiplies by 10 and returns 30. Expert 1 negates its two inputs and returns `[-2, -4]`. Reverse the split lists on the return exchange. Rank 0 receives `[30, -2]` in packed order. Write the first result to slot 1 and the second to slot 0 to recover `[-2, 30]`.

#### Catch a permutation bug

Swapping two tokens hides a common mistake because swapping twice brings you home. Try a three-cycle. Predict the two printed lists before running the example.

```python
order = [2, 0, 1]
packed = [30, 10, 20]
out = [0] * len(order)
for i, slot in enumerate(order):
    out[slot] = packed[i]
print(out)
print([packed[i] for i in order])
```

The first line restores `[10, 20, 30]`. The second applies the forward permutation again. Also compare column totals in the table. With equal time per token, expert 1 takes twice as long. Balanced input batches alone cannot prevent an overloaded expert.

## Quiz · How much space does the receiver need?
id: dist_moe_quiz
difficulty: medium
minutes: 2
summary: Size an expert inbox when a worker starts with no tokens.
concepts: all-to-all, split sizes, load imbalance

Rows are sources and columns are destinations. One worker starts with no tokens. There is one expert per rank.

| Source | To 0 | To 1 | To 2 |
|---|---|---|---|
| 0 | 1 | 3 | 0 |
| 1 | 0 | 0 | 0 |
| 2 | 1 | 2 | 1 |

### Blanks
Rank 1 sends [[0]] tokens in the dispatch.

It allocates space for [[5]] incoming tokens.

In the return exchange it sends [[2]] processed tokens to rank 2.

### Hints
- Read the middle column, then reverse the directions of its arrows.

### Explanation
Rank 1 receives counts [3, 0, 2]. Its expert processes five tokens, more than either of its peers. It returns three to rank 0 and two to rank 2. Skipping the exchange on the empty source would also remove the busiest expert.

## Dispatch expert tokens with all-to-all
id: dist_moe
difficulty: hard
minutes: 30
summary: Exchange variable token counts, send payloads and invert the return permutation.
concepts: torch.distributed, mixture of experts, all-to-all, routing

Each rank owns one expert that multiplies a scalar by `scale`. Your one-dimensional float tensor `tokens` and matching int64 tensor `dest` describe local tokens and their destination ranks. Return their processed values in original order. You only know **your own** expert scale.

Use three synchronous `dist.all_to_all_single` calls. Exchange one int64 count per peer, dispatch grouped tokens, then send processed tokens back with the split sizes reversed. Include self traffic. A worker with zero tokens must still participate. The group always has at least one token.

For local tokens `[2, 3]` on rank 0 with destinations `[1, 0]` and expert scales 10 and −1, the local result is `[-2, 30]`. See [expert routing](#/gym/distributed-gpu/expert_exchange) for the complete exchange.

```widget
distributed-gpu mode=route
```

**Run** checks each rank with Gloo on the CPU. **Submit** records a pass with both two and three processes. The grader creates and closes the process group.

### Starter
```python
import torch
import torch.distributed as dist


def solve(tokens, dest, scale):
    p = dist.get_world_size()
    send = torch.bincount(dest, minlength=p)
    # Exchange counts, dispatch, process, return and undo the grouping.
    return tokens * scale
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(tokens, dest, scale):
    p = dist.get_world_size()
    send = torch.bincount(dest, minlength=p)
    recv = torch.empty_like(send)
    dist.all_to_all_single(recv, send)
    order = dest.argsort(stable=True)
    incoming = tokens.new_empty(int(recv.sum()))
    dist.all_to_all_single(incoming, tokens[order], recv.tolist(), send.tolist())
    packed = torch.empty_like(tokens)
    dist.all_to_all_single(packed, incoming * scale, send.tolist(), recv.tolist())
    out = torch.empty_like(tokens)
    out[order] = packed
    return out
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    for case in range(3):
        trace.clear()
        scales = torch.tensor([-2., 0.5, 3.])[:p]
        def routes(r):
            if case == 0:
                return torch.tensor([(r+1)%p, r, 0, (r+1)%p])
            if case == 1:
                return torch.zeros(r + 1, dtype=torch.long)
            return torch.arange(r, dtype=torch.long) % p
        dest = routes(rank)
        tokens = torch.arange(len(dest), dtype=torch.float32) + rank + 1
        expected = tokens * scales[dest]
        received = sum(int((routes(r) == rank).sum()) for r in range(p))
        got = solve(tokens, dest, float(scales[rank]))
        assert trace == [("all_to_all_single", n) for n in (p, len(dest), received)], f"Exchange counts, dispatch, return. Got {trace}"
        torch.testing.assert_close(got, expected)
```

### Hints
- Each element of the received count vector describes a different source. Counts must include zeros.
- The arguments after the two tensors are output splits, then input splits. Scatter returned values back using the original sorting indices.

### Editorial
Group tokens by destination and keep the sorting permutation. Since the expert preserves receive order, reversing the split sizes returns each block to the original source in packed order. Assigning `out[order] = packed` restores token positions even with repeated values.

## When does an asynchronous reduction save time?
id: dist_overlap_study
minutes: 6
summary: Find a missing collective and move independent work into the communication window.
concepts: gradient bucketing, asynchronous collectives, critical path, deadlock

Group gradients into **buckets** so a worker can reduce a ready bucket while computing the next one. There are two independent questions. Will all workers finish? If they do, how much of the transfer is still visible at the end?

#### Match the calls first

A model sometimes skips a branch. Rank 0 has a gradient for bucket A. Rank 1 has none. Both have bucket B.

| Call | Rank 0 | Rank 1 |
|---|---|---|
| 1 | SUM A | SUM B |
| 2 | SUM B | Exits |

If the buffers have equal shapes, the first SUM can mix unrelated gradients. A later call can hang. The fix is to send zeros for the missing contribution to A. The choice of **data** can vary, while the sequence of calls stays shared.

#### Locate the first dependency

Suppose reducing A takes 7 ms, computing B takes 4 ms and reducing B takes 3 ms. Use a model with one communication lane, one compute lane and perfect overlap between them.

| Schedule | First 7 ms | Finish |
|---|---|---|
| Wait immediately | Reduce A | Compute B then reduce B at 14 ms |
| Wait after compute | Reduce A and compute B | Reduce B at 10 ms |

With overlap, B is ready at 4 ms but the lane is busy until 7 ms. Three milliseconds of A remain exposed. The saving is `7 + 4 - max(7, 4) = 4` ms. Keep A's buffer alive and unmodified until its request completes.

#### Move the bottleneck

This timeline uses copies and a kernel to illustrate the same dependency pattern. It models GPU copy engines, not network timings. Start with one chunk, then try two with two copy engines. Follow the second input copy under the first kernel. Reduce the engines to one and look for operations competing for the same lane.

```widget
streams chunks=1 engines=2 h2d=8 kernel=8 d2h=8
```

Smaller buckets become ready earlier but cost more launches. In the next exercise you control one wait. In the performance chapter you will choose a bucket size and account for each launch.

## Quiz · Where should the wait go?
id: dist_overlap_quiz
difficulty: medium
minutes: 2
summary: Preserve call order and calculate the exposed tail of an asynchronous reduction.
concepts: overlap, latency hiding, idle ranks

Bucket A takes 5 ms to reduce. Computing B takes 8 ms and does not touch A. Reducing B takes 2 ms. Rank 1 has no local contribution to A. Assume perfect overlap between independent compute and communication. Which schedule gives both ranks correct results in the least time?

### Choices
- [ ] Rank 1 skips A and starts reducing B immediately after computing it.
- [ ] Both ranks launch A and immediately wait, then compute and reduce B in 10 ms total.
- [x] Both launch A with zeros on the idle rank, compute B, wait for A, then reduce B in 10 ms total.
- [ ] Both launch A and overwrite its buffer with B before waiting, saving 5 ms.

### Hints
- Draw two intervals starting at time zero. The next reduction starts when both have ended.

### Explanation
The first five milliseconds fit inside eight milliseconds of compute. The final SUM finishes at 10 ms. Waiting immediately takes 15 ms. A missing gradient changes the contribution, and reusing the live send buffer risks corrupting it.

## Fix a hang and overlap the next bucket
id: dist_overlap
difficulty: hard
minutes: 25
summary: Keep idle ranks participating and measure useful work before waiting.
concepts: torch.distributed, asynchronous collectives, latency hiding, debugging

A backward pass hangs when one rank has no gradient for the first bucket. Its placeholder tensor still has the right shape. The original code did this.

```python
if active:
    dist.all_reduce(first)
second = compute_next()
dist.all_reduce(second)
```

The starter omits those blocking calls so it fails quickly. Repair the schedule and overlap communication with the second bucket.

1. If `active` is false, replace the first contribution with zeros. All ranks launch `dist.all_reduce(first, async_op=True)` with SUM.
2. Call `compute_next()` exactly once while the first request is outstanding. This independent calculation returns the local second bucket.
3. Wait for the first request using `work.wait()`. Reduce the second bucket with a synchronous SUM. Return `(first_sum, second_sum, hidden_ticks)`.

#### Report the saving

`hidden_ticks` comes from a simple timing model, not from a clock. The first reduction takes `comm_ticks` and `compute_next()` takes `compute_ticks`. Run one after the other, they take the sum. Overlapped, they take as long as the longer one. Return the difference. With 7 and 4 ticks, that is `11 - 7 = 4`.

The grader checks the order of events separately. The speedup on real hardware depends on the device.

**Run** checks each rank with Gloo on the CPU. **Submit** records a pass with both two and three processes. The grader creates and closes the process group.

### Starter
```python
import torch
import torch.distributed as dist


def solve(first, active, compute_next, comm_ticks, compute_ticks):
    # A conditional collective would hang. Repair this schedule.
    if active:
        first = first.clone()
    second = compute_next()
    return first, second, 0
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(first, active, compute_next, comm_ticks, compute_ticks):
    buf = first.clone() if active else torch.zeros_like(first)
    work = dist.all_reduce(buf, async_op=True)
    second = compute_next()
    work.wait()
    dist.all_reduce(second)
    return buf, second, min(comm_ticks, compute_ticks)
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    for idle, comm, compute in [(0, 7, 4), (p-1, 2, 6), (-1, 3, 3)]:
        trace.clear()
        first = torch.arange(p*3).float().reshape(p, 3) + 1
        second = torch.arange(p*2).float().reshape(p, 2) - 3
        def compute_next():
            trace.append("compute")
            return second[rank].clone()
        got = solve(first[rank].clone(), rank != idle, compute_next, comm, compute)
        schedule = [("SUM", 3), "async", "compute", "wait", ("SUM", 2)]
        assert trace == schedule, f"expected {schedule}, got {trace}"
        if idle >= 0:
            first[idle].zero_()
        torch.testing.assert_close(got, (first.sum(0), second.sum(0), comm + compute - max(comm, compute)))
```

### Hints
- Only the choice of contribution depends on `active`. Every worker must launch the same collectives.
- Keep the first buffer alive and untouched until the wait. Overlapping two independent intervals replaces their sum with their maximum.

### Editorial
The idle rank contributes the additive identity. Calling the independent function before waiting allows the first transfer to make progress. The shorter interval can be hidden completely in this model. Use a profiler to measure real overlap on a target system.

# Advanced · Shard the loss and optimizer
Find the smallest set of statistics needed for a vocabulary loss and an optimizer step.

## Choose what crosses the network
id: dist_layout
minutes: 12
summary: Derive each communication buffer from the axes split across ranks.
concepts: tensor parallelism, context parallelism, sufficient statistics, communication volume

A tensor of logits has 4,096 token rows and 128,000 vocabulary columns. Each of eight ranks holds a disjoint set of columns. You need one loss per token and a gradient for each local logit. **How much data has to move?**

Gathering all float32 logits would put 2,000 MiB on each rank. Instead, think of each row as a competition between classes. The winning score, the sum of shifted exponentials, the correct class score and the sum of shifted scores are enough to evaluate a smoothed loss. Across all tokens those four float32 vectors occupy **64 KiB**. These numbers describe buffer sizes. The bytes sent on a link also depend on the collective algorithm.

#### A rule for partial results

Write a dense formula. Underline the index that disappears in each sum. If workers own disjoint pieces of that index, they compute **partial sums**. If they own disjoint pieces of an output index, they can often keep the result local.

| Operation | Split index | What must be combined? |
|---|---|---|
| Loss over classes | Vocabulary column | One maximum and three sums per token |
| Norm after data parallel training | Parameter index | Sum of squared entries of the averaged gradient |

#### Reconstruct one smoothed row

Take scores `[0, log(2), 0]` and label the middle class. Rank 0 holds only the first class. Rank 1 holds the other two. The shared maximum is log(2). After shifting, write `L = log(2)`.

| Rank | Sum of exponentials | Label score | Sum of scores |
|---|---|---|---|
| 0 | 0.5 | 0 | −L |
| 1 | 1.5 | 0 | −L |

Both entries in the label column are zero for different reasons. Rank 0 has no label and rank 1 has the winning label whose shifted score is zero. The normalized probabilities are `[0.25, 0.5, 0.25]`. At smoothing 0.3 the target is `[0.1, 0.8, 0.1]`. Subtract it to get the local gradient slices `[0.15]` and `[-0.3, 0.15]`. They sum to zero across the vocabulary.

For the loss, subtract the target-weighted shifted score from the log denominator. The label term vanishes here. The uniform part contributes `0.3 × (-2L) / 3`, so the loss is `log(2) + 0.2L`. Move the label to the first class and the label term changes while the normalizer stays fixed.

#### Average before clipping

The order matters. Suppose two replicas produce gradients `[6, 0]` and `[-6, 8]`. Averaging gives `[0, 4]`. Clipping that vector to norm 2 gives `[0, 2]`. Clipping each replica first and then averaging gives `[0.4, 0.8]`. The discrepancy persists even with exact arithmetic.

**Check your reasoning.** If each worker stores a different slice of the gradient, can it clip using its own norm? Each slice contributes to the squared length of the same vector. Add those contributions before choosing one scale for all workers.

For the loss, first predict the sequence of messages on a worker that owns no labels. Then compare your prediction with the grader's trace. **Run** and **Submit** use two and three CPU ranks with Gloo. Use float32 tensors and synchronous collectives unless the exercise asks for point-to-point messages. The grader checks results and message shapes. Estimate peak memory separately for the optimizer.

## Quiz · How large are the reductions?
id: dist_layout_quiz
difficulty: medium
minutes: 2
summary: Size the loss buffers and recover a single clipping norm from disjoint shards.
concepts: vocabulary parallelism, reduction buffers, gradient clipping

Eight ranks share a vocabulary. Each has a different set of columns for the same 12 token rows. The smoothed loss needs one maximum and three sums per row. Count the **elements in one rank's input buffer** for each collective.

### Blanks
The MAX buffer has [[12]] elements.

The packed SUM buffer has [[36]] elements.

Later, the squared norms of the averaged gradient shards are 9 and 16 on two ranks and zero on the other six. The global L2 norm is [[5]].

### Hints
- Every rank describes the same rows. For the norm, add contributions from disjoint coordinates before taking a square root.

### Explanation
The MAX buffer has one entry per row. The SUM buffer has `3 × 12 = 36`. Multiplying by eight would count the inputs of all ranks together. Adding more vocabulary shards leaves the per-rank buffer sizes unchanged. The global norm is `√(9 + 16) = 5`, so all ranks can use the same clipping scale. Adding local norms would give 7 and clip too aggressively for a threshold of 6.

## Compute smoothed cross-entropy without gathering logits
id: dist_cross_entropy
difficulty: hard
minutes: 40
summary: Fuse three row statistics and return the gradient of a vocabulary shard.
concepts: vocabulary parallelism, cross-entropy, label smoothing, log-sum-exp

Each rank owns `logits` of shape `[N, W]` for global classes `[start, start + W)`. Widths may differ. The shards partition `V` classes. Every worker sees the same int64 `target[N]`, vocabulary size `V` and smoothing coefficient `eps` between 0 and 1. A label of −100 marks padding.

Return `(loss, grad)`. The replicated `loss[N]` holds one cross-entropy per row. The local `grad[N, W]` is the derivative of **the sum** of losses. The target distribution places mass `1 - eps` on the label and spreads another `eps` uniformly over **all** V classes. Ignored rows have zero loss and gradient.

Use exactly two `dist.all_reduce` calls, a MAX of N elements followed by a SUM of 3N elements. No rank may gather the vocabulary. Shift logits before exponentiating and before computing the smoothed loss.

For three identical scores, label 2 and `eps = 0.3`, the loss is `log(3)`. The gradient across the shards is approximately `[0.23333, 0.23333, -0.46667]`. A rank that owns no labels still contributes to every normalizer.

### Starter
```python
import torch
import torch.distributed as dist


def solve(logits, start, target, V, eps):
    maximum = logits.amax(1)
    # Find a common reference and pack the three additive statistics.
    return maximum, torch.zeros_like(logits)
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(logits, start, target, V, eps):
    maximum = logits.amax(1)
    dist.all_reduce(maximum, op=dist.ReduceOp.MAX)
    z = logits - maximum[:, None]
    hit = target[:, None] == start + torch.arange(logits.size(1), device=logits.device)
    exp = z.exp()
    stats = torch.stack((exp.sum(1), (z * hit).sum(1), z.sum(1)))
    dist.all_reduce(stats)
    denom, correct, total = stats
    valid = target != -100
    loss = denom.log() - (1 - eps) * correct - eps * total / V
    grad = exp / denom[:, None] - (1 - eps) * hit - eps / V
    return loss * valid, grad * valid[:, None]
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    import torch.nn.functional as F
    for n, eps, offset in [(6, 0.2, 10000), (4, 0., -900), (3, 1., 0), (2, 0.1, 12)]:
        V = 2*p + 1
        x = torch.randn(n, V, generator=torch.Generator().manual_seed(101+n)) * 7 + offset
        x[0].fill_(offset)
        labels = torch.tensor([V-1, -100, 0, V//2, 1, 2])[:n]
        if n == 2:
            labels.fill_(-100)
        loss = F.cross_entropy(x.requires_grad_(), labels, ignore_index=-100,
                               label_smoothing=eps, reduction="none")
        grad, = torch.autograd.grad(loss.sum(), x)
        start = sum(a.size(1) for a in x.tensor_split(p, 1)[:rank])
        part = lambda a: a.detach().tensor_split(p, 1)[rank].clone()
        trace.clear()
        got = solve(part(x), start, labels.clone(), V, eps)
        assert trace == [("MAX", n), ("SUM", 3*n)], f"Expected row MAX then three packed sums, got {trace}"
        torch.testing.assert_close(got, (loss.detach(), part(grad)), atol=1e-5, rtol=1e-5)
```

### Hints
- Compare global column IDs with the target to form a local indicator matrix. An ignored label matches no column.
- For shifted scores z, reduce the sum of exp(z), the selected z and the sum of z. Subtract the target distribution from the normalized probabilities.

### Editorial
The common shift cancels because the target probabilities sum to one. Compute `log(sum(exp(z)))` minus the weighted mean of z. Adding the maximum back and then subtracting the original label score loses precision when a row has a large common offset. The derivative of the log normalizer is softmax. Subtract the local target mass and mask ignored rows **after** both collectives. For N tokens, the two calls use 4N elements even as V grows.

## What does an optimizer shard remember?
id: dist_adam_study
minutes: 7
summary: Compute a clipped update by hand and follow momentum into a step with a zero gradient.
concepts: AdamW, bias correction, global gradient clipping, state sharding

A training step can contain two SUMs with very different meanings. The first combines different batches for the **same coordinate**. The second combines **different coordinates** to measure the length of one vector. Which, if either, should you divide by the number of ranks?

#### From replicas to owners

Two replicas produce gradients `[6, 2]` and `[0, 6]`. Use the diagram to compare all-reduce with reduce-scatter on its example counts. Watch what changes about the location of the answer. Then follow the same exchange for these gradients.

```widget
distributed-gpu mode=counts
```

| Quantity | Owner 0 | Owner 1 |
|---|---|---|
| Received sum | 6 | 8 |
| Batch mean | 3 | 4 |
| Squared contribution | 9 | 16 |
| Clipped gradient | 0.6 | 0.8 |

The scalar SUM gives 25. Its square root is 5, so a limit of 1 gives a shared factor of approximately 0.2. Dividing the second SUM by two would underestimate the norm. Clipping both coordinates independently to 1 would leave a vector of length √2.

#### Keep raw state for the next step

Each owner stores a weight, a moving average m of the gradient and a moving average v of its square. Starting from zero on owner 0, `m = 0.1 × 0.6 = 0.06` and `v = 0.001 × 0.6² = 0.00036`. At step one, divide by 0.1 and 0.001 respectively to get the corrected estimates 0.6 and 0.36. Use those estimates for the update. Save the **raw** numbers.

Run this trace with a second gradient of zero. Then change it to −0.6. Predict the sign of the adaptive update before reading the output.

```python
m = v = 0
w = 2.0
for step, g in enumerate([0.6, 0.0], 1):
    m = 0.9*m + 0.1*g
    v = 0.999*v + 0.001*g*g
    mh = m / (1 - 0.9**step)
    vh = v / (1 - 0.999**step)
    w = 0.999*w - 0.1*mh/(vh**0.5 + 1e-8)
    print(step, round(w, 5), m, v)
```

The factor 0.999 on w is `1 - learning_rate × decay` for learning rate 0.1 and decay 0.01. Decay acts directly on the parameter. With zero gradient on step two, m falls to 0.054 and still pushes the weight down. Resetting the state would erase that history.

## Quiz · A zero gradient still moves the weight
id: dist_adam_quiz
difficulty: medium
minutes: 2
summary: Identify which quantities persist between steps on an AdamW owner.
concepts: optimizer state, momentum, weight decay

An owner ends step one with raw m = 0.06 and v = 0.00036. On step two the global gradient is all zeros, the weight is positive and the learning rate is positive. Use β₁ = 0.9, β₂ = 0.999 and positive decoupled decay. Which statement is correct?

### Choices
- [ ] The weight stays fixed because the global norm is zero.
- [x] The new raw m is 0.054 and both momentum and decay decrease the weight.
- [ ] The new raw m is 0.54 because the corrected first moment was 0.6.
- [ ] Both moments reset to zero and only decay changes the weight.

### Hints
- Apply each moving average to the raw state and the current zero observation.

### Explanation
The old first moment is multiplied by 0.9 and the second by 0.999. Both remain positive. Bias correction applies only when forming the update. Feeding a corrected value back into the recurrence would inflate the next step.

## Clip a sharded gradient and step AdamW
id: dist_adamw
difficulty: hard
minutes: 40
summary: Average gradients, clip by one global norm and maintain optimizer moments only on their owners.
concepts: optimizer sharding, reduce-scatter, gradient clipping, AdamW

Each data-parallel replica produces a flat `grad` with P·K entries on an equally sized batch. Rank r owns only block r of the weights `w` and moment vectors `m` and `v`, each of length K. The caller feeds your outputs back into the next step.

Return `(new_w, new_m, new_v, norm)`. Use a SUM `dist.reduce_scatter_tensor` on the full gradient and then one scalar SUM `dist.all_reduce`. Report the **pre-clipping** L2 norm of the averaged global gradient as a zero-dimensional tensor. Do not gather parameters or moments.

1. Average the replicas and apply one global scale `min(1, limit / (norm + 1e-6))` to the owned entries.
2. Update the raw moments with β₁ = 0.9 and β₂ = 0.999. Correct the bias of each moment for the one-based `step` when computing the update.
3. Apply decoupled weight decay 0.01 and subtract `lr * m_hat / (sqrt(v_hat) + 1e-8)`. Keep **uncorrected** moments for the next step.

If the averaged gradient is `[3, 4]` split across two workers, both must return norm 5. For a limit of 1, the two first moments on step one are approximately 0.06 and 0.08. The two ranks must agree on the scale even if one owns only zeros.

### Starter
```python
import torch
import torch.distributed as dist


def solve(w, m, v, grad, step, lr, limit):
    local = torch.empty_like(w)
    # Reduce, average, compute a global norm and update only this shard.
    return w, m, v, w.new_zeros(())
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(w, m, v, grad, step, lr, limit):
    local = torch.empty_like(w)
    dist.reduce_scatter_tensor(local, grad)
    local /= dist.get_world_size()
    squared = local.square().sum()
    dist.all_reduce(squared)
    norm = squared.sqrt()
    local *= (limit / (norm + 1e-6)).clamp(max=1)
    m = 0.9 * m + 0.1 * local
    v = 0.999 * v + 0.001 * local.square()
    mh = m / (1 - 0.9**step)
    vh = v / (1 - 0.999**step)
    w = (1 - lr * 0.01) * w - lr * mh / (vh.sqrt() + 1e-8)
    return w, m, v, norm
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    for k, limit in [(1, 0.5), (5, 20.)]:
        gen = torch.Generator().manual_seed(201 + k)
        param = torch.nn.Parameter(torch.randn(p*k, generator=gen))
        lr = 0.03
        opt = torch.optim.AdamW([param], lr=lr, weight_decay=0.01, foreach=False)
        part = lambda x: x.detach().chunk(p)[rank].clone()
        w = part(param)
        m, v = torch.zeros_like(w), torch.zeros_like(w)
        for step in range(1, 5):
            grads = torch.randn(p, p*k, generator=gen) * 3
            if step == 2:
                grads[:, :k] = 0
            if step == 3:
                grads.zero_()
            param.grad = grads.mean(0)
            norm = torch.nn.utils.clip_grad_norm_([param], limit)
            opt.step()
            state = opt.state[param]
            trace.clear()
            got = solve(w, m, v, grads[rank].clone(), step, lr, limit)
            expected = [("reduce_scatter_tensor", p*k), ("SUM", 1)]
            assert trace == expected, f"Expected {expected}, got {trace}"
            ref = (part(param), part(state["exp_avg"]), part(state["exp_avg_sq"]), norm)
            torch.testing.assert_close(got, ref, atol=2e-6, rtol=2e-5)
            w, m, v, _ = got
```

### Hints
- Distinguish two sums. The first combines replicas of the same parameters. The second combines disjoint coordinates of the averaged gradient.
- A zero gradient can still change the parameters when old momentum is nonzero. Decay the moment buffers every step.

### Editorial
Reduce-scatter adds corresponding entries and delivers K values per rank. Divide by P **before squaring** to retain cancellation between replicas. The squared norm now splits into disjoint partial sums, so a single shared scalar is enough. Applying decay directly to the weight keeps it out of the moment estimates. Each worker retains 3K trainable-state entries between steps. It still needs the P·K gradient buffer during this exercise.

## When must every rank skip a step?
id: dist_accumulate_study
minutes: 8
summary: Accumulate uneven microbatches in mixed precision and agree on when to skip an update.
concepts: gradient accumulation, mixed precision, loss scaling, state sharding

A batch does not fit in memory, so you split it into **microbatches** and add up their gradients. You also compute in 16-bit floats to save time and memory. Each of these is simple on one GPU. With several ranks, both hide a trap.

#### Divide once, by the global count

Rank 0 has two microbatches with 1 and 3 tokens. Rank 1 has one microbatch with 4 tokens. If you average the three microbatch means, a token in the first microbatch counts four times as much as one in the last.

Use sums instead. Each microbatch computes the gradient of its **summed** loss. Add these up locally, sum over ranks once and divide by the global count of 8. The ranks do not even need the same number of microbatches.

In DDP, `with model.no_sync():` around all but the last microbatch gives you this single exchange. Sending gradients after every microbatch gives the same sum, but costs one exchange for each.

#### Keep small gradients alive

The smallest positive 16-bit float (`float16`) is about 0.00000006, and the largest is 65504. Small gradients round to zero. **Loss scaling** multiplies the loss by a factor such as 1024 before backward, which multiplies every gradient by 1024. Divide it out again in 32 bits before the update.

If the factor is too large, a gradient overflows to infinity. The usual rule is to **skip** that update and halve the factor. After a number of good steps in a row, double it.

`bfloat16` has the range of a 32-bit float and rarely needs a loss scale. Unusual values can still appear, so many training loops keep the check.

#### Agree on the skip

Suppose rank 0 finds an infinity in the entries it owns and rank 1 does not.

| Layout | What each rank sees after the exchange |
|---|---|
| Replicated, all-reduce | The infinity reaches every rank. All of them skip. |
| Sharded, reduce-scatter | Only the owner of that entry sees it. |

In the second case rank 0 skips and halves its factor, while rank 1 updates its weights. Nothing crashes. From now on the shards belong to different steps, and the ranks scale their losses differently.

The cure is one more number. Each rank reports 1 if it sees a value that is not finite and 0 otherwise. Sum these flags together with the token counts, and every rank makes the same decision.

**Check yourself.** Why must a rank that finds no problem send its flag too?

## Quiz · Which step really happens?
id: dist_accumulate_quiz
difficulty: medium
minutes: 2
summary: Compute an unscaled gradient and follow the loss scale through a skipped step.
concepts: gradient accumulation, loss scaling

The loss scale is 512. Two ranks accumulate the scaled gradient of the **summed** loss for one weight. Rank 0 gets 1024 from 1 token. Rank 1 gets 3072 from 3 tokens.

### Blanks
The unscaled mean gradient is [[2]].

In the next step, one rank sees an infinity in its shard. After that step [[0]] ranks have changed their weights.

The loss scale is then [[256]].

### Hints
- Undo two factors. One comes from the scale and one from the number of tokens.

### Explanation
The sum is 4096. Dividing by `512 × 4` gives 2. An overflow anywhere makes every rank skip, so no weights change. The scale halves to 256 on all ranks.

## Accumulate, unscale and skip together
id: dist_accumulate
difficulty: hard
minutes: 40
summary: Take one mixed-precision step with uneven microbatches, sharded weights and a shared decision to skip.
concepts: gradient accumulation, mixed precision, loss scaling, reduce-scatter

Write one training step for sharded weights. Rank r owns block r of the weights, as in [sharded AdamW](#/gym/distributed-gpu/dist_adamw), but the update is plain SGD.

#### Input

| Argument | Meaning |
|---|---|
| `w[K]` | The float32 weights this rank owns |
| `grads` | A list with one **float16** tensor of P·K entries per local microbatch. Each is the gradient of the **summed** loss, multiplied by `scale`. |
| `counts` | The number of tokens in each local microbatch, a list of integers |
| `scale` | The current loss scale, a float that is equal on all ranks |
| `good` | The number of successful steps since the scale last changed |
| `interval` | Double the scale after this many successful steps in a row |
| `lr` | The learning rate |

Ranks can have **different numbers of microbatches**. A rank can have none. At least one token exists globally.

#### Step

1. Add the local microbatches in float32. Two finite float16 numbers can have a sum that float16 cannot hold.
2. Exchange gradients with one SUM `dist.reduce_scatter_tensor` of P·K elements.
3. Agree on the token count and on overflow with one SUM `dist.all_reduce` of exactly **two** elements.
4. If any entry of the summed gradient on **any** rank is infinite or NaN, skip the update. Keep `w`, halve the scale and set `good` to 0.
5. Otherwise subtract `lr` times the mean gradient per token, without the loss scale. Add 1 to `good`. If it reaches `interval`, double the scale and set `good` to 0.

Do not change the input tensors. No other communication is allowed.

#### Output

Return `(new_w, new_scale, new_good, skipped)`. `new_scale` is a float, `new_good` an integer and `skipped` a bool. The last three must be equal on all ranks.

With `scale = 512`, `lr = 0.1` and one weight per rank, suppose the summed gradient is `[4096, 0]` over 4 tokens. Rank 0 subtracts `0.1 × 4096 / (512 × 4) = 0.2`. Rank 1 keeps its weight. Both count a successful step.

**Submit** checks two and three processes. Your outputs feed the next step.

### Starter
```python
import torch
import torch.distributed as dist


def solve(w, grads, counts, scale, good, interval, lr):
    p = dist.get_world_size()
    total = torch.zeros(p * len(w))
    # Accumulate, exchange, agree, then update or skip.
    return w, scale, good, False
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(w, grads, counts, scale, good, interval, lr):
    total = torch.zeros(dist.get_world_size() * len(w), device=w.device)
    for grad in grads:
        total += grad.float()
    local = torch.empty_like(w)
    dist.reduce_scatter_tensor(local, total)
    bad = not torch.isfinite(local).all()
    stats = w.new_tensor([float(sum(counts)), float(bad)])
    dist.all_reduce(stats)
    count, flags = stats.tolist()
    if flags:
        return w, scale / 2, 0, True
    w = w - lr * local / (scale * count)
    good += 1
    if good == interval:
        return w, scale * 2, 0, False
    return w, scale, good, False
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    for k, interval, lr in [(1, 2, 0.1), (4, 3, 0.02)]:
        gen = torch.Generator().manual_seed(701 + k)
        full = torch.randn(p*k, generator=gen)
        w, scale, good = full.chunk(p)[rank].clone(), 512., 0
        ref_scale, ref_good = scale, 0
        for step in range(8):
            # Uneven work: the first rank is idle in step 1, the last has the most microbatches.
            sizes = [[1 + (r + i + step) % 4 for i in range(r + (step != 1))] for r in range(p)]
            grads = [[(torch.randn(p*k, generator=gen) * n * ref_scale).half() for n in row] for row in sizes]
            if step == 2:  # each value is finite, their float16 sum is not
                grads[-1][0][:] = 40000.
                grads[-1][1][:] = 40000.
            if step == 4:  # one entry overflows, in the last owner's shard
                grads[0][0][-1] = float("inf")
            if step == 5:  # opposite infinities cancel to NaN, in the first owner's shard
                grads[0][0][0], grads[-1][0][0] = float("inf"), -float("inf")
            total = torch.stack([g.float() for row in grads for g in row]).sum(0)
            skipped = step in (4, 5)
            if skipped:
                next_scale, next_good = ref_scale / 2, 0
            else:
                full = full - lr * total / (ref_scale * sum(map(sum, sizes)))
                next_scale, next_good = ref_scale, ref_good + 1
                if next_good == interval:
                    next_scale, next_good = ref_scale * 2, 0
            before = [w.clone()] + [g.clone() for g in grads[rank]]
            mine = grads[rank]
            trace.clear()
            got = solve(w, mine, sizes[rank], scale, good, interval, lr)
            expected = [("reduce_scatter_tensor", p*k), ("SUM", 2)]
            assert trace == expected, f"Expected {expected}, got {trace}"
            for old, now in zip(before, [w] + mine):
                assert torch.equal(old.nan_to_num(), now.nan_to_num()), "Do not change the input tensors."
            new_w, new_scale, new_good, new_skipped = got
            assert bool(new_skipped) == skipped, f"Step {step}: skipped should be {skipped} on every rank"
            assert new_scale == next_scale, f"Step {step}: expected loss scale {next_scale}, got {new_scale}"
            assert new_good == next_good, f"Step {step}: expected {next_good} successful steps, got {new_good}"
            torch.testing.assert_close(new_w, full.chunk(p)[rank], atol=2e-5, rtol=2e-5)
            w, scale, good = new_w, new_scale, new_good
            ref_scale, ref_good = next_scale, next_good
```

### Hints
- Convert each microbatch with `.float()` before you add it. An idle rank still joins both collectives, with zeros.
- After the reduce-scatter, only the owner can see a bad entry. Turn what each owner sees into a number that can be summed.
- The scaled sum contains two factors that the update must not contain, the loss scale and the global token count.

### Editorial
Check for overflow **after** the exchange. Two ranks can hold opposite infinities or large finite values, so the sum is what matters. The reduce-scatter gives each entry to one owner, which means no other rank knows about a bad one. The second element of the statistics message counts the owners that found a problem.

Every rank must send both messages in every step, including a rank with no microbatches and a rank that already knows it will skip. A rank that returns early leaves the others waiting.

PyTorch offers `torch.amp.GradScaler` for a replicated model. Its own check covers the gradients of one process, which is enough there because the all-reduce has already spread any infinity. For sharded gradients use `ShardedGradScaler` from `torch.distributed.fsdp.sharded_grad_scaler`, which exchanges the flag as you did here.

# Combine · Nest parallel layouts
Run two kinds of parallelism in one job, then split a model by layers and keep every stage busy.

## What happens when two layouts share one job?
id: dist_mesh_study
minutes: 8
summary: Follow one training step on a 2 × 2 grid and send each sum to the right group.
concepts: process groups, device mesh, tensor parallelism, data parallelism, broadcast

Until now every collective included all the ranks. Real jobs often combine layouts. Suppose a model needs two GPUs and you have four. You can train two copies of the model, each split in half. Each rank now belongs to **two groups**.

Take a model that predicts `x₀ × w₀ + x₁ × w₁` with `w = [2, 1]`. Each row of the grid is a replica with its own example. Each column holds one weight.

| Replica | Example x | Target | Holds w₀ = 2 | Holds w₁ = 1 |
|---|---|---|---|---|
| A | [1, 2] | 6 | Rank 0 | Rank 1 |
| B | [3, 1] | 5 | Rank 2 | Rank 3 |

#### Sum predictions along a row

Rank 0 computes `1 × 2 = 2` and rank 1 computes `2 × 1 = 2`. Their sum is replica A's prediction, 4. Replica B gets `6 + 1 = 7`.

What if you forget the group and sum over the whole job? Every rank gets `2 + 2 + 6 + 1 = 11`. Nothing hangs, the shapes match and all four ranks agree. The answer is still wrong, because it mixes two examples.

#### Average gradients down a column

The errors are −2 and +2. The gradient of squared error is `2 × error × x`, and each rank computes only the entry for its own weight.

| | For w₀ | For w₁ |
|---|---|---|
| Replica A | −4 | −8 |
| Replica B | 12 | 4 |
| Mean | 4 | −2 |

Rank 0 averages with rank 2, and rank 1 averages with rank 3. Divide by the number of **replicas**, which is 2, and not by the four ranks in the job. With learning rate 0.1 the weights become 1.6 and 1.2.

Select rank 3 below. Name its two partners and what it sends to each before you look.

```widget
distributed-gpu mode=mesh
```

#### Create the groups

In PyTorch, `dist.new_group(ranks)` creates a group and returns a handle. Pass the handle to a collective.

```text
rows = [dist.new_group([0, 1]), dist.new_group([2, 3])]
cols = [dist.new_group([0, 2]), dist.new_group([1, 3])]
row, col = divmod(dist.get_rank(), 2)

dist.all_reduce(prediction, group=rows[row])
dist.all_reduce(gradient, group=cols[col])
```

Every rank runs all four `new_group` calls in the same order, including those for groups it does not join. PyTorch requires this. Code that creates only its own groups may appear to work on one backend and hang on another.

`dist.broadcast(w, src=1, group=cols[1])` copies rank 1's tensor to the other members of its column. Here `src` is the rank in the **whole job**, not the position within the group.

#### Let PyTorch build the grid

`init_device_mesh` creates the same groups from the shape of the grid.

```text
from torch.distributed.device_mesh import init_device_mesh
mesh = init_device_mesh("cpu", (2, 2), mesh_dim_names=("replica", "shard"))
dist.all_reduce(prediction, group=mesh.get_group("shard"))
dist.all_reduce(gradient, group=mesh.get_group("replica"))
```

Read the names with care. The `"shard"` group contains the ranks you meet as the shard index changes, so it is a **row** of the table.

## Quiz · Which group gets the sum?
id: dist_mesh_quiz
difficulty: medium
minutes: 2
summary: Pick partners, count group creations and choose the divisor on a 2 × 3 grid.
concepts: process groups, device mesh, gradient averaging

Six ranks form two replicas of three shards. Ranks 0, 1 and 2 hold replica A. Ranks 3, 4 and 5 hold replica B, in the same shard order.

### Blanks
Rank 4 sums its partial predictions with rank 3 and rank [[5]].

It sums its gradient with rank [[1]] and divides the result by [[2]].

To create every row and column group with `dist.new_group`, each rank makes [[5]] calls.

### Hints
- Draw the grid with two rows of three. Predictions combine along a row and gradients combine down a column.
- A rank also calls `new_group` for the groups it does not belong to.

### Explanation
Rank 4 is in the middle of the second row, so its row is ranks 3, 4 and 5. Its column is ranks 1 and 4. Two replicas contribute to each gradient, so divide by 2. Dividing by six would shrink the update by a factor of three. There are two rows and three columns, which makes five groups. All six ranks make all five calls in the same order.

## Train on a grid of replicas and shards
id: dist_mesh
difficulty: hard
minutes: 35
summary: Create row and column groups, copy starting weights and take one correct step on a two-dimensional grid.
concepts: torch.distributed, process groups, broadcast, tensor parallelism, data parallelism

The job is a grid with `width` ranks per row. Number the ranks across each row, then down, as in [the grid exercise](#/gym/distributed-gpu/rank_groups). A row is one replica of a linear model without bias. The column decides which weights a rank holds.

Your process receives

- `x[N, K]`, its slice of the input features for its replica's batch
- `w[K]`, its weight shard
- `target[N]`, the targets for its replica's batch
- `width` and the learning rate `lr`.

Batches have the same size on every replica. Only the **first row** starts with the right weights. The others hold arbitrary values.

1. Create a group for every row and every column. All ranks make the same `dist.new_group` calls in the same order. You may use `init_device_mesh` instead.
2. Copy the starting shard down each column with one `dist.broadcast` from the rank in the first row.
3. Compute the partial predictions `x @ w`. Sum them along the row with one `dist.all_reduce`.
4. Compute the local gradient of the **mean** squared error over the batch. Sum it down the column with one `dist.all_reduce`, then average over the replicas.
5. Take one SGD step.

Return `(prediction, new_w)`, where `prediction[N]` is the replica's full prediction **before** the update. Make all three collective calls even when a group has a single member.

The first four-rank check uses the [worked example](#/gym/distributed-gpu/dist_mesh_study). Ranks 0 and 1 return prediction 4, and ranks 2 and 3 return 7. The new weights are 1.6 in the first column and 1.2 in the second.

**Run** and **Submit** use two processes, then four. The grader tries each grid shape that fits and checks the members of every group. It creates and closes the default process group.

### Starter
```python
import torch
import torch.distributed as dist


def solve(x, w, target, width, lr):
    rank, size = dist.get_rank(), dist.get_world_size()
    row, col = divmod(rank, width)
    # Create all row and column groups, then pick the two you belong to.
    pred = x @ w
    grad = 2 * x.T @ (pred - target) / len(target)
    return pred, w - lr * grad
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(x, w, target, width, lr):
    rank, size = dist.get_rank(), dist.get_world_size()
    row, col = divmod(rank, width)
    rows = [dist.new_group(list(range(start, start + width))) for start in range(0, size, width)]
    cols = [dist.new_group(list(range(start, size, width))) for start in range(width)]
    w = w.clone()
    dist.broadcast(w, src=col, group=cols[col])
    pred = x @ w
    dist.all_reduce(pred, group=rows[row])
    grad = 2 * x.T @ (pred - target) / len(target)
    dist.all_reduce(grad, group=cols[col])
    return pred, w - lr * grad / (size // width)
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__, sizes=(2, 4))


def check(solve, rank, p, trace):
    import inspect
    import torch
    import torch.distributed as dist
    from torch.distributed import distributed_c10d as api

    calls, created = [], []

    def record(name, fn):
        signature = inspect.signature(getattr(api, name))

        def wrapped(*args, **kwargs):
            a = signature.bind(*args, **kwargs)
            a.apply_defaults()
            group = a.arguments["group"]
            members = tuple(range(p)) if group is None else tuple(dist.get_process_group_ranks(group))
            op = "broadcast" if name == "broadcast" else {dist.ReduceOp.SUM: "SUM"}.get(a.arguments["op"], "other")
            calls.append((op, a.arguments["tensor"].numel(), members))
            return fn(*args, **kwargs)
        return wrapped

    new_group, share = dist.new_group, dist.all_gather_object

    def tracked_group(ranks=None, *args, **kwargs):
        created.append(None if ranks is None else list(ranks))
        return new_group(ranks, *args, **kwargs)

    dist.new_group = tracked_group
    for name in ("broadcast", "all_reduce"):
        setattr(dist, name, record(name, getattr(dist, name)))

    cases = []
    if p == 4:
        # The worked example. Each rank holds one feature.
        cases.append((2, torch.tensor([[[1., 2.]], [[3., 1.]]]), torch.tensor([2., 1.]),
                      torch.tensor([[6.], [5.]]), 0.1))
    for width in [n for n in (1, 2, 4) if n <= p]:
        gen = torch.Generator().manual_seed(500 + width)
        k, n = 3 * width, 5
        cases.append((width, torch.randn(p // width, n, k, generator=gen), torch.randn(k, generator=gen),
                      torch.randn(p // width, n, generator=gen), 0.05))
    for width, x, w, target, lr in cases:
        row, col = divmod(rank, width)
        k = w.numel() // width
        pred = x @ w
        grad = 2 * ((pred - target).unsqueeze(-1) * x).mean((0, 1))
        new = w - lr * grad
        start = w.chunk(width)[col].clone()
        if row:
            start = start * 0 - 7.  # Only the first row knows the starting weights.
        calls.clear()
        created.clear()
        got = solve(x[row].chunk(width, dim=1)[col].clone(), start, target[row].clone(), width, lr)
        grid = f"{p // width} × {width} grid, rank {rank}"
        orders = [None] * p
        share(orders, created)
        assert all(order == orders[0] for order in orders), (
            f"{grid}: every rank must make the same new_group calls in the same order, got {orders}")
        tensor = tuple(range(row * width, (row + 1) * width))
        data = tuple(range(col, p, width))
        expected = [("broadcast", k, data), ("SUM", x.size(1), tensor), ("SUM", k, data)]
        assert calls == expected, f"{grid}: expected (operation, elements, members) {expected}, got {calls}"
        torch.testing.assert_close(got, (pred[row], new.chunk(width)[col]), atol=1e-5, rtol=1e-5,
                                   msg=lambda detail: f"{grid}: {detail}")
```

### Hints
- Build two lists of groups with two loops. The first loop covers the starting rank of each row and the second covers each column. Index them with `row` and `col`.
- The rank in the first row of your column has the same number as the column, so `src=col`.
- The row sum completes a prediction for one batch, so do not divide it. The column sum adds gradients from `size // width` batches.

### Editorial
The two sums answer different questions. Along a row, each rank holds some of the terms of one dot product, so the sum completes it. Down a column, each rank holds an estimate of the same gradient from different examples, so the sum needs a division by the number of replicas.

A sum over the wrong group is hard to notice. The shapes match, the ranks can agree with each other and the loss may even fall. The reliable test is the one used here. Compare with one process that holds all the weights and all the examples.

The gradient uses the full prediction, so the row sum must finish first. The gradient itself needs no sum along the row, because each rank already holds every term for its own weights.

**Going further.** Add a third axis for pipeline stages. A 2 × 2 × 2 grid has eight ranks, and each rank belongs to three groups.

## Find the cycle behind a hang
id: dist_deadlock
difficulty: hard
minutes: 35
summary: Replay a job with overlapping groups and report which ranks block each other.
concepts: deadlock, process groups, collective ordering, debugging

A job on a 2 × 2 grid hangs. You check each group on its own with [your trace checker](#/gym/distributed-gpu/collective_mismatch), and every group's calls match. How can the job still be stuck?

| Rank | First call | Second call |
|---|---|---|
| 0 | Row [0, 1] | Column [0, 2] |
| 1 | Column [1, 3] | Row [0, 1] |
| 2 | Column [0, 2] | Row [2, 3] |
| 3 | Row [2, 3] | Column [1, 3] |

Rank 0 waits for rank 1, which waits for rank 3, which waits for rank 2, which waits for rank 0. Nobody can move. Each group is fine, but the ranks disagree about the **order between groups**.

Write the tool that finds this.

#### Input

- `groups[g]` lists the ranks of group g.
- `programs[r]` lists the groups that rank r calls, in order. Every entry is a group that contains r. A program can be empty.

A collective on group g completes when **every** member has g as its next call. All members then move on. A rank waits at its next call and does nothing else in the meantime. A rank exits after its last call.

#### Output

Return `[done, verdict, ranks]`.

- `done[r]` is the number of calls that rank r completes before the job ends or gets stuck.
- `verdict` is `"ok"` if every rank finishes. Then `ranks` is empty.
- Otherwise follow the waiting ranks. Start at the lowest rank that has not finished. A rank waits for the **lowest-numbered** member of its group that is not at the same call. Go to that rank and repeat.
    - If you reach a rank that has exited, `verdict` is `"exit"` and `ranks` contains only that rank.
    - If you reach a rank for the second time, `verdict` is `"cycle"`. `ranks` lists the cycle in the order you follow it, starting with its lowest rank.

```python
solve([[0, 1], [2, 3], [0, 2], [1, 3]], [[0, 2], [3, 0], [2, 1], [1, 3]])
# [[0, 0, 0, 0], "cycle", [0, 1, 3, 2]]
```

This is the job in the table. Groups 0 and 1 are the rows, 2 and 3 the columns.

### Starter
```python
def solve(groups, programs):
    # Complete every collective that can run, then follow the ranks that wait.
    return [[0] * len(programs), "ok", []]
```

### Solution
```python
def solve(groups, programs):
    done = [0] * len(programs)

    def current(rank):
        return programs[rank][done[rank]] if done[rank] < len(programs[rank]) else None

    ready = list(range(len(groups)))
    while ready:
        group = ready.pop()
        if all(current(rank) == group for rank in groups[group]):
            for rank in groups[group]:
                done[rank] += 1
            # Only these ranks moved, so only their next groups can have become ready.
            ready.extend({current(rank) for rank in groups[group]} - {None})
    waiting = [rank for rank in range(len(programs)) if current(rank) is not None]
    if not waiting:
        return [done, "ok", []]
    path, rank = [], waiting[0]
    while rank not in path:
        group = current(rank)
        if group is None:
            return [done, "exit", [rank]]
        path.append(rank)
        rank = min(other for other in groups[group] if current(other) != group)
    cycle = path[path.index(rank):]
    first = cycle.index(min(cycle))
    return [done, "cycle", cycle[first:] + cycle[:first]]
```

### Tests
```python
solve([[0, 1], [2, 3], [0, 2], [1, 3]], [[0, 2], [3, 0], [2, 1], [1, 3]]) == [[0, 0, 0, 0], "cycle", [0, 1, 3, 2]]  # the hanging grid
solve([[0, 1], [2, 3], [0, 2], [1, 3]], [[0, 2], [0, 3], [1, 2], [1, 3]]) == [[2, 2, 2, 2], "ok", []]  # rows first everywhere
solve([[0, 1], [2, 3], [0, 2], [1, 3]], [[0, 2, 0], [0, 3], [1, 2], [1, 3]]) == [[2, 2, 2, 2], "exit", [1]]  # one extra call on rank 0
solve([[0, 1, 2], [1, 2]], [[0, 0], [0, 1, 0], [0, 0, 1]]) == [[1, 1, 1], "cycle", [1, 2]]  # rank 0 waits but is not in the cycle
solve([[0, 1], [1, 2], [2, 3]], [[0], [1, 0], [2, 1], []]) == [[0, 0, 0, 0], "exit", [3]]  # a chain ends at an exited rank
solve([[0], [0, 1]], [[0, 0, 1], [1]]) == [[3, 1], "ok", []]  # a group with one member never waits
solve([[0, 1, 2, 3], [2, 3], [0, 1]], [[0, 2, 0, 2], [0, 2, 0, 2], [0, 1, 0], [0, 1, 1, 0]]) == [[2, 2, 2, 2], "cycle", [2, 3]]  # stuck after some progress
solve([[3, 4], [2, 3], [2, 4], [0, 1]], [[3, 3], [3, 3], [1, 2], [0, 1], [2, 0]]) == [[2, 2, 0, 0, 0], "cycle", [2, 3, 4]]  # an independent pair finishes
solve([[0, 1]], [[], []]) == [[0, 0], "ok", []]  # nothing to do
```

### Hints
- First simulate, then diagnose. The order in which you complete collectives does not change where the job gets stuck.
- After the simulation, every unfinished rank waits for exactly one other rank under the rule. That makes the search a walk with no choices.
- The walk can pass through ranks that are not part of the cycle. Cut them off before you rotate the list.

### Editorial
Completing one collective never prevents another, because each rank has only one next call. So any order gives the same stuck state. Instead of scanning all groups again after each step, look only at the next groups of the ranks that just moved. Each completed call then costs one check per group it leads to.

The walk visits each rank at most once before it repeats or reaches an exited rank. In the fourth test, rank 0 waits for rank 1, but the real problem is between ranks 1 and 2. Reporting everyone who waits would hide that.

**How to prevent it.** Use the same order of groups on every rank, for example always rows before columns. A cycle then cannot form, just as with locks that are always taken in the same order. PyTorch's flight recorder gives you the data for this analysis on a real job. It stores the last calls of each rank with their group.

## How do you keep a pipeline busy?
id: dist_pipeline_study
minutes: 9
summary: Split a model by layers, pass activations and gradients between stages and measure the idle time.
concepts: pipeline parallelism, microbatches, bubble, point-to-point communication

Tensor parallelism splits each layer and communicates inside every layer. **Pipeline parallelism** splits the model **between** layers. Rank 0 runs the first layers, rank 1 runs the next ones, and so on. Each rank is a **stage**. A stage exchanges tensors only with its neighbors.

#### Follow one example through two stages

Stage 0 computes `h = x × 3`. Stage 1 computes `y = h × 2` and the loss `(y - 4)²`. Take `x = 1`.

| Step | Rank 0 | Rank 1 |
|---|---|---|
| Forward | h = 3, send h | y = 6, loss = 4 |
| Backward | | dy = 4, own gradient `4 × 3 = 12` |
| Send back | | dh = `4 × 2 = 8`, send dh |
| Backward | own gradient `8 × 1 = 8` | |

One activation travels forward and one gradient travels back. Both have the shape of `h`. Each stage's weight gradient is already complete, so there is no all-reduce.

#### Find the waste

Look at the table again. While one rank works, the other waits. With four stages and one batch, each GPU is idle 75% of the time. You have four times the memory and no extra speed.

Cut the batch into **microbatches**. As soon as rank 0 finishes the first one, it starts the second while rank 1 processes the first. Here are three stages and four microbatches. Assume each forward (F) and backward (B) takes one time slot.

```text
slot     1   2   3   4   5   6   7   8   9  10  11  12
rank 0   F1  F2  F3  F4  .   .   .   .   B1  B2  B3  B4
rank 1   .   F1  F2  F3  F4  .   .   B1  B2  B3  B4  .
rank 2   .   .   F1  F2  F3  F4  B1  B2  B3  B4  .   .
```

Every rank works for 8 of the 12 slots. The idle part is called the **bubble**. With P equal stages and M microbatches, its share of the time is `(P - 1) / (M + P - 1)`. Here that is `2 / 6`, or 33%.

Run this and find how many microbatches bring four stages below 10% idle.

```python
stages = 4
for micro in [1, 4, 8, 16, 32]:
    bubble = (stages - 1) / (micro + stages - 1)
    print(micro, f"{100 * bubble:.1f}% idle")
```

#### What microbatches cost

- **Memory.** Rank 0 above holds the activations of all four microbatches until slot 9. A common alternative, called **1F1B**, alternates one forward with one backward. It limits how many microbatches are in flight. The bubble stays the same size.
- **Efficiency.** Very small microbatches use a GPU poorly.
- **Balance.** The slowest stage sets the pace for all the others.

#### Get the gradient right

If each microbatch loss is a mean, their sum is M times too large. Divide each loss by M before the backward pass. Then add up the weight gradients of all the microbatches and update once. The result matches one step on the full batch.

**Check your understanding.** Which tensors must rank 1 keep between slot 2 and slot 8? It needs the received activation of microbatch 1 and the results of its own forward pass. It needs both to compute its gradient and the one it sends back.

## Quiz · How long is the bubble?
id: dist_pipeline_quiz
difficulty: medium
minutes: 2
summary: Compute the duration and idle share of a balanced four-stage pipeline.
concepts: pipeline parallelism, bubble, microbatches

A model runs in four equal stages. On each stage, one microbatch takes 3 ms forward and 5 ms backward. The schedule runs all the forward passes, then all the backward passes. Ignore transfer time.

### Blanks
Five microbatches take [[64]] ms from start to finish.

Each stage is idle for [[37.5 ± 0.1]] percent of that time.

With 13 microbatches of the same size, the idle share falls to [[18.75 ± 0.1]] percent.

### Hints
- One stage needs 8 ms per microbatch. How many extra microbatch times does the pipeline need to fill and empty?

### Explanation
The run lasts `(5 + 4 - 1) × 8 = 64` ms. Each stage works for `5 × 8 = 40` ms and waits for 24 ms, which is 37.5%. With 13 microbatches the idle share is `3 / 16`, or 18.75%. The idle time stays at 24 ms. The useful work around it grows.

## Simulate a pipeline schedule
id: dist_pipeline_schedule
difficulty: medium
minutes: 20
summary: Compute the finish time and utilization of a pipeline with uneven stages and transfer delays.
concepts: pipeline parallelism, scheduling, critical path, load balance

The formula from the lesson needs equal stages and free transfers. Write a simulator that needs neither.

`forward[s]` and `backward[s]` give the time in ms that stage `s` spends on one microbatch. Both lists have the same positive length. There are `micro ≥ 1` microbatches, and `hop` is the time to move a tensor between neighboring stages. A transfer does not keep either stage busy.

- **Forward.** Every stage processes the microbatches in order. It starts one when the stage is free and the activation has arrived. Stage 0 has all its inputs at time 0.
- **Backward.** A stage starts its backward passes only after **all** its own forward passes. It processes the microbatches in the same order. It starts one when it is free and the gradient has arrived from the next stage. The last stage needs no incoming gradient.

Return `[finish, busy]`. `finish` is when stage 0 completes its last backward pass. `busy[s]` is the percentage of that time stage `s` spends computing. All stage times are positive and `hop` is not negative.

For `solve([1, 1, 1], [1, 1, 1], 4, 0)` the answer is `[12, [66.67, 66.67, 66.67]]`, rounded here to two decimals. Do not round your result. This is the timeline from the [lesson](#/gym/distributed-gpu/dist_pipeline_study).

### Starter
```python
def solve(forward, backward, micro, hop):
    # Track when each microbatch arrives and when each stage is free.
    return [0, [0 for _ in forward]]
```

### Solution
```python
def solve(forward, backward, micro, hop):
    arrive = [0] * micro
    free = []
    for cost in forward:
        clock = 0
        for m in range(micro):
            clock = max(clock, arrive[m]) + cost
            arrive[m] = clock + hop
        free.append(clock)

    arrive = [0] * micro
    for stage in reversed(range(len(backward))):
        clock = free[stage]
        for m in range(micro):
            clock = max(clock, arrive[m]) + backward[stage]
            arrive[m] = clock + hop
    return [clock, [100 * micro * (f + b) / clock for f, b in zip(forward, backward)]]
```

### Tests
```python
solve([1, 1, 1], [1, 1, 1], 4, 0) == [12, [66.66666666666667, 66.66666666666667, 66.66666666666667]]  # lesson timeline
solve([3, 3, 3, 3], [5, 5, 5, 5], 5, 0) == [64, [62.5, 62.5, 62.5, 62.5]]  # balanced stages
solve([2, 2], [2, 2], 1, 0) == [8, [50.0, 50.0]]  # one microbatch
solve([1, 4, 1], [2, 6, 2], 3, 0) == [36, [25.0, 83.33333333333333, 25.0]]  # slow middle stage
solve([2, 2, 2], [3, 3, 3], 4, 1.5) == [36.0, [55.55555555555556, 55.55555555555556, 55.55555555555556]]  # transfer delay
solve([5], [7], 3, 9) == [36, [100.0]]  # one stage has no transfers
solve([4, 1], [1, 3], 3, 2) == [27, [55.55555555555556, 44.44444444444444]]  # uneven directions
solve([1, 1, 1, 1], [2, 2, 2, 2], 32, 0) == [105, [91.42857142857143, 91.42857142857143, 91.42857142857143, 91.42857142857143]]  # many microbatches
```

### Hints
- Keep one list with the arrival time of each microbatch at the current stage. Update it as you move to the next stage.
- A stage starts at the later of two times, when it becomes free and when the tensor arrives.
- For the backward pass, start each stage's clock at the time its last forward pass ended and walk the stages in reverse.

### Editorial
One recurrence covers both directions. `finish = max(stage_free, tensor_arrived) + cost`. The simulation takes O(P × M) time for P stages and M microbatches.

Compare the case with one slow stage against the balanced one. The other stages wait for the slow one on every microbatch, so adding microbatches does not remove that waiting. Move layers between stages first, then tune the number of microbatches.

A transfer delay adds to the time the pipeline takes to fill and empty. It does not repeat for every microbatch, because a stage can compute while the next tensor is on its way.

## Train a model split across pipeline stages
id: dist_pipeline
difficulty: hard
minutes: 45
summary: Send activations forward and gradients back, and accumulate over microbatches to match a full-batch gradient.
concepts: torch.distributed, pipeline parallelism, point-to-point communication, autograd, gradient accumulation

Each rank is one stage of a network and owns one square matrix `w[D, D]`. A stage computes `tanh(inputs @ w)`. The output of the last stage is the prediction. The loss is the mean of `(prediction - target)²` over all examples and features.

Your process receives `w`, `x`, `target`, `batch` and `micro`.

- `x[batch, D]` is given only on rank 0. The other ranks receive `None`.
- `target[batch, D]` is given only on the last rank. The other ranks receive `None`.
- `batch` is divisible by the number of microbatches, `micro`. Each microbatch is a contiguous slice, in order.

Return `(loss, grad)`. `grad[D, D]` is the gradient of the full-batch loss for your matrix. `loss` is a detached scalar tensor on the last rank and `None` on the others. Do not update the weights.

#### Messages

Run **all the forward passes first**, then all the backward passes, both in microbatch order. Use blocking `dist.send` and `dist.recv` and no collectives. Every message holds `batch / micro × D` elements.

| Phase | For each microbatch |
|---|---|
| Forward | Receive from the previous rank, compute, send to the next rank |
| Backward | Receive a gradient from the next rank, run backward, send a gradient to the previous rank |

The first rank skips the messages with a previous rank, and the last skips those with a next rank.

#### Autograd stops at the process boundary

A received tensor has no history, so autograd cannot reach the previous rank by itself. Mark the received activation with `requires_grad_()` before you compute with it. When the gradient of your output arrives, call `output.backward(gradient)`. The received activation's `.grad` is then the tensor to send back.

With a single microbatch your result must equal ordinary backpropagation. With several it must not change. If your gradient is `micro` times too large, check how you scale each loss.

**Run** checks each rank with Gloo on the CPU. **Submit** records a pass with both two and three processes. The grader creates and closes the process group.

### Starter
```python
import torch
import torch.distributed as dist


def solve(w, x, target, batch, micro):
    rank, size = dist.get_rank(), dist.get_world_size()
    w = w.clone().requires_grad_()
    # Forward: receive, compute, send. Keep what backward will need.
    # Backward: receive a gradient, backpropagate, send one back.
    return None, torch.zeros_like(w)
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(w, x, target, batch, micro):
    rank, size = dist.get_rank(), dist.get_world_size()
    first, last = rank == 0, rank == size - 1
    w = w.clone().requires_grad_()
    rows = batch // micro
    total = w.new_zeros(())
    saved = []
    for m in range(micro):
        part = slice(m * rows, (m + 1) * rows)
        if first:
            inputs = x[part]
        else:
            inputs = w.new_empty(rows, w.size(0))
            dist.recv(inputs, rank - 1)
            inputs.requires_grad_()
        output = torch.tanh(inputs @ w)
        if last:
            output = ((output - target[part]) ** 2).mean() / micro
            total += output.detach()
        else:
            dist.send(output.detach(), rank + 1)
        saved.append((inputs, output))

    for inputs, output in saved:
        if last:
            output.backward()
        else:
            gradient = torch.empty_like(output)
            dist.recv(gradient, rank + 1)
            output.backward(gradient)
        if not first:
            dist.send(inputs.grad, rank - 1)
    return (total if last else None), w.grad
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    first, last = rank == 0, rank == p - 1
    for batch, micro, d in [(4, 1, 3), (6, 3, 2), (8, 4, 5)]:
        gen = torch.Generator().manual_seed(700 + micro)
        weights = [torch.randn(d, d, generator=gen).requires_grad_() for _ in range(p)]
        x, target = torch.randn(batch, d, generator=gen), torch.randn(batch, d, generator=gen)
        out = x
        for w in weights:
            out = torch.tanh(out @ w)
        loss = ((out - target) ** 2).mean()
        grads = torch.autograd.grad(loss, weights)
        trace.clear()
        got = solve(weights[rank].detach().clone(), x.clone() if first else None,
                    target.clone() if last else None, batch, micro)
        n = batch // micro * d
        forward = [] if first else [("recv", n, rank - 1)]
        forward += [] if last else [("send", n, rank + 1)]
        backward = [] if last else [("recv", n, rank + 1)]
        backward += [] if first else [("send", n, rank - 1)]
        expected = forward * micro + backward * micro
        assert trace == expected, f"Rank {rank}, {micro} microbatches: expected {expected}, got {trace}"
        assert isinstance(got, tuple) and len(got) == 2, "Return (loss, grad)."
        if last:
            assert isinstance(got[0], torch.Tensor) and not got[0].requires_grad, "Return a detached loss tensor on the last rank."
            torch.testing.assert_close(got[0], loss.detach(), atol=1e-5, rtol=1e-5,
                                       msg=lambda s: f"Loss with {micro} microbatches: {s}")
        else:
            assert got[0] is None, "Only the last rank knows the loss. Return None elsewhere."
        torch.testing.assert_close(got[1], grads[rank], atol=1e-5, rtol=1e-5,
                                   msg=lambda s: f"Gradient on rank {rank} with {micro} microbatches: {s}")
```

### Hints
- Save the pair (received input, output) for every microbatch. The backward loop needs both.
- Send `output.detach()`. The receiver only needs the numbers, and the history stays with you.
- The last rank divides each microbatch's mean loss by `micro`. Gradients in `w.grad` add up by themselves over repeated backward calls.

### Editorial
The chain rule splits cleanly at a stage boundary. The next stage computes the derivative of the loss with respect to your output. Passing it to `output.backward` continues the calculation on your side, and the gradient of the received input is exactly what the previous stage needs.

The full loss is the mean over equal microbatches, so each one contributes `1 / micro` of it. That factor enters once, on the last rank, and travels back to every stage with the gradients.

Blocking calls are safe here because the messages form a chain. Rank 0 never waits for anyone during the forward phase, so the first message always completes and the rest follow. In a ring, the same calls can deadlock.

Each stage holds the inputs and outputs of all the microbatches at the end of the forward phase. A 1F1B schedule would start the first backward pass earlier and free that memory sooner, with the same gradients.

# Performance · Make a distributed step faster
Measure a link, choose a collective, map ranks to devices and trade forward time for memory.

## What costs more, a message or a byte?
id: dist_link_study
minutes: 6
summary: Estimate startup time and transfer rate from two timings and test the model on a third.
concepts: latency, bandwidth, communication models, benchmarking

You have a correct training step. Now the second GPU makes it slower. Before changing the code, separate the **fixed time per message** from the **time per byte**.

The coding exercises in this chapter are Python simulations. Their inputs describe hypothetical devices. You can run them in a browser and change the inputs. Treat the results as predictions under stated assumptions. Real measurements decide whether those assumptions fit your system.

#### Fit a link

For a one-way message of S KiB, try `time = startup + S / rate`. Use microseconds (µs) and KiB per µs. Keep the same route and payload type across measurements.

| Payload | Time |
|---|---|
| 8 KiB | 6 µs |
| 40 KiB | 14 µs |

The extra 32 KiB took 8 µs. The rate is 4 KiB/µs. Sending the first 8 KiB consumed 2 µs of transfer time, leaving 4 µs of startup. At 16 KiB the two costs are equal.

#### Change the number of messages

Split 64 KiB into four serial transfers. Predict the elapsed time. Now try one packed transfer with 5 µs of total packing and unpacking overhead.

```python
sizes = [16, 16, 16, 16]
startup, rate = 4, 4
for overhead in [0, 5, 12, 16]:
    separate = sum(startup + s/rate for s in sizes)
    packed = startup + sum(sizes)/rate + overhead
    print(overhead, separate, packed)
```

You save three launches worth 12 µs. At exactly that overhead the two schedules tie. Waiting for a late tensor can also erase the saving, even if packing itself is free.

#### Test the fit

The model predicts 20 µs for 64 KiB. Suppose you observe 29 µs. Repeat with warm workers, the same peers and completed transfers. Measure several sizes around the jump. A different slope or startup cost may fit that region better. Never time just the act of posting an asynchronous request.

## Quiz · Is packing worth the delay?
id: dist_link_quiz
difficulty: medium
minutes: 2
summary: Compare saved startups with a measured packing cost.
concepts: message fusion, latency, transfer rate

A link takes 5 µs to start each transfer and moves 8 KiB/µs. Three independent 16 KiB tensors are already ready. Messages run serially. Packing and unpacking together cost 4 µs.

### Blanks
Three separate messages take [[21]] µs.

The packed transfer including overhead takes [[15]] µs.

Packing saves [[6]] µs.

### Hints
- Charge all 48 KiB in either schedule. How many startups can you avoid?

### Explanation
Each separate message takes 5 + 2 µs. The packed path takes 5 + 6 + 4 µs. Removing two launches saves 10 µs before the overhead, leaving a net saving of 6 µs.

## Calibrate a link and test message fusion
id: dist_link
difficulty: easy
minutes: 12
summary: Recover link parameters, then decide whether packing several tensors saves time.
concepts: latency, bandwidth, message fusion

Fit the link model from the lesson to two measurements. Then predict whether packing several messages into one saves time.

#### Input

- `samples` holds two measurements `[size_kib, time_us]`, in either order. Both follow `time = startup + size / rate` exactly. The sizes differ, the rate is positive and the startup is not negative.
- `sizes` lists the messages you want to send, in KiB. There is at least one, and all are positive. The link sends one message at a time.
- `overhead` is the total time in µs to pack and unpack a combined message.

#### Output

Return `[startup, rate, separate, packed, saving]`.

- `startup` is in µs and `rate` in KiB/µs.
- `separate` is the time in µs to send all messages one after another.
- `packed` is the time in µs to send them as one message, including `overhead`.
- `saving` is `separate - packed`. It is negative if packing loses.

Do not round.

```python
solve([[8, 6], [40, 14]], [16, 16, 16, 16], 5)
# [4, 4, 32, 25, 7]
```

These are the measurements from the lesson. Four messages take 8 µs each. One packed message takes 4 + 16 + 5 µs.

### Starter
```python
def solve(samples, sizes, overhead):
    (a, ta), (b, tb) = samples
    # Eliminate the shared startup first.
    return []
```

### Solution
```python
def solve(samples, sizes, overhead):
    (a, ta), (b, tb) = samples
    rate = (b - a) / (tb - ta)
    startup = ta - a / rate
    transfer = sum(sizes) / rate
    separate = len(sizes) * startup + transfer
    packed = startup + transfer + overhead
    return [startup, rate, separate, packed, separate - packed]
```

### Tests
```python
solve([[8, 6], [40, 14]], [16, 16, 16, 16], 5) == [4, 4, 32, 25, 7]  # four ready tensors
solve([[32, 7], [8, 4]], [4, 12], 3) == [3, 8, 8, 8, 0]  # reverse order and tie
solve([[2, 2], [4, 4]], [1, 5], 2) == [0, 1, 6, 8, -2]  # no startup
solve([[1, 3], [5, 11]], [3], 1) == [1, 0.5, 7, 8, -1]  # one message
solve([[2, 1.5], [6, 2.5]], [1, 3, 5], 0) == [1, 4, 5.25, 3.25, 2]  # fractional times
```

### Hints
- Take a difference of the sample times to cancel startup.
- The bytes on the wire are identical. Subtract the two schedules to check your saving.

### Editorial
The units of the slope are µs/KiB. Invert it to obtain the rate. A useful check independent of the sample sizes is `saving = (message_count - 1) × startup - overhead`. If the rate changes this saving for fixed startup, you probably counted different amounts of data.

## When does a tree beat a ring?
id: dist_algorithm_study
minutes: 6
summary: Compare round counts and bytes on the critical path of two idealized all-reduces.
concepts: ring all-reduce, binary tree, critical path

Use the link model to compare two ways of reducing a tensor of S KiB over P ranks. Here P is a power of two. A round costs one startup plus transfer time for its payload. All edges active in a round progress together. Ignore contention, reduction arithmetic and overlap across rounds.

#### Count the rounds

In the ring, watch one outgoing link. Count how many times it sends in each phase. With four ranks and 64 KiB per rank, a chunk is 16 KiB.

```widget
distributed-gpu mode=ring
```

Three reduce-scatter rounds and three all-gather rounds cost six startups and 96 KiB sent **per rank**. Simultaneous receives do not double the time in this model.

The alternative is a binary reduction tree followed by a reverse broadcast. Each level carries the whole tensor on the critical path. For four ranks, one possible reduction pairs 1 → 0 and 3 → 2, then 2 → 0. Reverse those steps to broadcast. That gives four rounds of 64 KiB each. This particular tree has no segmentation or pipelining.

#### Find the crossover

Set startup to 4 µs and rate to 4 KiB/µs. The four-rank ring costs `24 + 0.375 × S` µs. The tree costs `16 + S` µs. Solve for equality to get 12.8 KiB.

| S | Ring | Tree | Faster |
|---|---|---|---|
| 8 KiB | 27 µs | 24 µs | Tree |
| 64 KiB | 48 µs | 80 µs | Ring |

Doubling the startup shifts the crossover to 25.6 KiB. A real collective library can use other algorithms and multiple channels. Use this model to pick sizes to benchmark, then check the measurements.

#### Cross between hosts as rarely as you can

Now put the ranks on hosts. Take two hosts with four GPUs each. A local transfer costs 1 µs plus 1 µs per 16 KiB. Between hosts it costs 4 µs plus 1 µs per 4 KiB. Reduce a 64 KiB tensor.

A **flat ring** over all eight ranks sends 8 KiB chunks for 14 rounds. In every round, some chunk crosses between the hosts and takes `4 + 8 / 4 = 6` µs. The local transfers finish early and wait. The total is `14 × 6 = 84` µs.

A **two-level all-reduce** splits the work.

1. Inside each host, a reduce-scatter leaves every GPU with the host's sum for one quarter of the tensor. That takes three local rounds of 16 KiB at 2 µs each, or 6 µs.
2. Each GPU all-reduces its quarter with its partner on the other host. That takes two rounds. All four pairs share the link, so a round moves `4 × 8 = 32` KiB and takes 12 µs. The total is 24 µs.
3. Inside each host, an all-gather rebuilds the full tensor in another 6 µs.

The total is **36 µs**. The two-level plan starts a remote transfer twice instead of fourteen times. What would change if both links were equally fast?

## Quiz · Which traffic belongs on the critical path?
id: dist_algorithm_quiz
difficulty: medium
minutes: 2
summary: Distinguish simultaneous links from serialized rounds.
concepts: communication volume, critical path

Eight ranks all-reduce 64 KiB each. A round costs 2 µs plus payload divided by 8 KiB/µs. Use the ring and unsegmented binary tree models above.

### Blanks
The ring takes [[14]] rounds.

Its total time is [[42]] µs.

The tree including broadcast takes [[60]] µs.

### Hints
- A ring transfer carries one eighth of a tensor. Each tree level carries a full tensor.

### Explanation
The ring takes 14 rounds of 3 µs. The tree takes three levels up and three down at 10 µs per level. Multiplying either time by eight would charge for parallel workers as if they had to take turns.

## Choose an all-reduce for each tensor
id: dist_algorithm
difficulty: hard
minutes: 25
summary: Predict the time of a flat ring, a tree and a two-level all-reduce on hosts joined by a slower link.
concepts: collective selection, latency, bandwidth, hierarchical all-reduce

Your job has `hosts` hosts with `per_host` GPUs each. Both numbers are powers of two and at least 1. Write a planner that chooses an all-reduce for each tensor size.

#### Input

- `sizes` lists tensor sizes in KiB, all positive.
- `local = [startup, rate]` describes a link between two GPUs of the same host.
- `remote = [startup, rate]` describes the link between two hosts.

A startup is in µs and is not negative. A rate is in KiB/µs and is positive. Sending S KiB takes `startup + S / rate`. All ranks finish a round before the next one starts, so a round takes as long as its **slowest** transfer.

#### Plans

With `P = hosts × per_host` ranks and a tensor of S KiB:

| Plan | Rounds |
|---|---|
| 0, flat ring | 2 (P − 1) rounds of S / P per rank. Ranks are numbered host by host. If there are several hosts, every round contains a remote transfer. If a host has several GPUs, every round also contains a local one. |
| 1, tree | One level per halving of the ranks, first within hosts and then between them. Each level sends the full S once in each direction. |
| 2, two-level | A reduce-scatter in each host, `per_host - 1` local rounds of S / per_host. An all-reduce ring between hosts, 2 (hosts − 1) remote rounds. An all-gather in each host, the same rounds as the first phase. |

In the middle phase of plan 2, each GPU of a host reduces its own shard with its partners on the other hosts. All these rings run at the same time and **share one remote link per host**. In each round a host therefore sends S / hosts KiB as a single transfer.

#### Output

Return one row `[ring_us, tree_us, two_level_us, choice]` per size. `choice` is the number of the fastest plan. Treat times within 1e-9 µs as equal and then choose the lowest number. A single rank takes 0 µs in every plan.

```python
solve(2, 4, [64], [1, 16], [4, 4])
# [[84, 60, 36, 2]]
```

This is the example from the lesson.

### Starter
```python
def solve(hosts, per_host, sizes, local, remote):
    # Write one function for the time of a transfer, then count the rounds.
    return []
```

### Solution
```python
def solve(hosts, per_host, sizes, local, remote):
    ranks = hosts * per_host

    def send(link, size):
        return link[0] + size / link[1]

    rows = []
    for size in sizes:
        links = ([local] if per_host > 1 else []) + ([remote] if hosts > 1 else [])
        ring = 2 * (ranks - 1) * max((send(link, size / ranks) for link in links), default=0)
        tree = (2 * (per_host.bit_length() - 1) * send(local, size)
                + 2 * (hosts.bit_length() - 1) * send(remote, size))
        two_level = (2 * (per_host - 1) * send(local, size / per_host)
                     + 2 * (hosts - 1) * send(remote, size / hosts))
        times = [ring, tree, two_level]
        choice = next(i for i, t in enumerate(times) if t <= min(times) + 1e-9)
        rows.append(times + [choice])
    return rows
```

### Tests
```python
solve(2, 4, [64], [1, 16], [4, 4]) == [[84, 60, 36, 2]]  # the lesson example
solve(1, 4, [8, 64], [4, 4], [9, 1]) == [[27, 24, 27, 1], [48, 80, 48, 0]]  # one host matches the first table
solve(1, 1, [1, 16], [7, 2], [7, 2]) == [[0, 0, 0, 0], [0, 0, 0, 0]]  # no communication
solve(4, 1, [8, 4], [1, 1], [5, 2]) == [[36, 36, 36, 0], [33, 28, 33, 1]]  # one GPU per host
solve(4, 8, [1, 256, 65536], [2, 200], [15, 25]) == [[930.0775, 72.19, 118.06875, 1], [949.84, 120.64000000000001, 135.6, 1], [6009.04, 12523.84, 4623.6, 2]]  # small to large tensors
solve(2, 2, [16], [20, 1], [1, 64]) == [[144.0, 74.5, 58.25, 2]]  # the local link is the slow one
solve(2, 8, [0.5, 24], [0, 8], [6, 3]) == [[180.3125, 12.708333333333334, 12.276041666666666, 2], [195.0, 46.0, 25.25, 2]]  # fractional payloads
```

### Hints
- Which of the two links decides how long a round of the flat ring takes? Compare them for the size you actually send.
- A host with one GPU has no local rounds, and a job with one host has no remote rounds. Check that your formulas give zero there.
- In the middle phase of plan 2, add up what all GPUs of one host send in a round.

### Editorial
Start with a function for one transfer and multiply by the number of rounds. The flat ring needs care. A chunk of S / P crosses both kinds of link in every round, and the round waits for the slower one.

The two-level plan needs `2 (hosts - 1)` remote rounds instead of `2 (P - 1)`. That removes most of the slow startups. The data each host sends over the remote link also falls, from `2 S (P - 1) / P` to `2 S (hosts - 1) / hosts`. With two hosts of four GPUs, that is from 1.75 S to S.

For small tensors the tree can still win, because it has the fewest rounds. The model leaves out things that matter on a real machine, such as several network cards per host and segmented trees. Use it to decide which sizes to benchmark.

## Which neighbors should share a node?
id: dist_topology_study
minutes: 5
summary: Map a two-dimensional parallel job onto two hosts and count traffic across the slow link.
concepts: topology, device mesh, tensor parallelism, data parallelism

Four GPUs live on two hosts, with two GPUs per host. A rank is a logical worker. You choose which host runs it. A tensor group exchanges activations repeatedly within a batch. A data group exchanges gradients between copies of a weight shard.

Select rank 1. Its horizontal partner is rank 0 and its vertical partner is rank 3. Which partner should stay on the same host?

```widget
distributed-gpu mode=mesh
```

#### Weight each edge

Suppose each horizontal pair exchanges 12 MiB six times per step. Each vertical pair exchanges 32 MiB once. The table counts total traffic per pair across both directions. Treat all remote pairs as sharing one serialized bottleneck.

| Host A | Host B | Traffic across hosts |
|---|---|---|
| 0, 1 | 2, 3 | 2 × 32 = 64 MiB |
| 0, 2 | 1, 3 | 2 × 72 = 144 MiB |
| 0, 3 | 1, 2 | 64 + 144 = 208 MiB |

The first layout wins. Now accumulate work differently so each horizontal pair exchanges 12 MiB only once. The second layout wins at 24 MiB. Frequency changed the decision even though no message changed size.

#### What to measure

Draw the actual mapping from rank to device to host. Check which pairs share a network interface. When remote links run independently, the busiest link may matter more than the sum. The next exercise deliberately starts with a single bottleneck.

## Quiz · Which edges cross the network?
id: dist_topology_quiz
difficulty: medium
minutes: 2
summary: Count repeated traffic under an interleaved rank placement.
concepts: device mesh, cross-node traffic

Host A has ranks 0 and 2. Host B has 1 and 3. Horizontal pairs (0, 1) and (2, 3) each exchange 5 MiB four times. Vertical pairs (0, 2) and (1, 3) each exchange 30 MiB once. Each number includes both directions.

### Blanks
The current placement sends [[40]] MiB between hosts.

Swapping ranks 1 and 2 would send [[60]] MiB between hosts.

### Hints
- Cross out a pair if both endpoints are on the same host.

### Explanation
The initial placement cuts both horizontal pairs. The swap puts them on the same hosts but cuts both vertical pairs. Here keeping replicas of each weight shard together saves 20 MiB per step.

## Place ranks to minimize remote traffic
id: dist_topology
difficulty: hard
minutes: 30
summary: Search for the assignment of ranks to hosts that sends the least data across the network.
concepts: interconnect topology, communication volume, placement, branch and bound

In the lesson you compared three given placements. Now find the best one yourself.

#### Input

- `slots[h]` is the number of GPUs on host h. Hosts can differ in size. Every GPU gets one rank, so there are `sum(slots)` ranks, numbered from 0.
- `edges` holds one `[a, b, mib, repeats]` per exchange. Ranks a and b exchange `mib` MiB in total, `repeats` times per step. A pair can appear more than once, in either order. All numbers are nonnegative integers.

Traffic between two ranks on the same host is free. All other traffic shares one slow link.

#### Output

Return `[remote_mib, placement]`.

- `placement[r]` is the host of rank r. Host h must receive exactly `slots[h]` ranks.
- `remote_mib` is the smallest possible traffic across hosts.
- If several placements reach it, return the **lexicographically smallest** one. For example, `[0, 0, 1, 1]` comes before `[0, 1, 0, 1]`.

```python
solve([2, 2], [[0, 1, 12, 6], [2, 3, 12, 6], [0, 2, 32, 1], [1, 3, 32, 1]])
# [64, [0, 0, 1, 1]]
```

This is the first case from the lesson. The busy pairs (0, 1) and (2, 3) share a host, and only the two 32 MiB exchanges cross.

There are at most 12 ranks. With three hosts that already means 531,441 ways to assign them. Stop following a partial placement as soon as it cannot win.

### Starter
```python
def solve(slots, edges):
    # Place rank 0, then rank 1, and so on. Track the traffic already cut.
    return [0, []]
```

### Solution
```python
def solve(slots, edges):
    n = sum(slots)
    weight = [[0] * n for _ in range(n)]
    for a, b, mib, repeats in edges:
        if a != b:
            weight[a][b] += mib * repeats
            weight[b][a] += mib * repeats
    free, place = list(slots), []
    best = [float("inf"), []]

    def search(cut):
        rank = len(place)
        if cut >= best[0]:
            return
        if rank == n:
            best[:] = [cut, place[:]]
            return
        for host in range(len(slots)):
            if free[host]:
                extra = sum(weight[rank][other] for other in range(rank) if place[other] != host)
                free[host] -= 1
                place.append(host)
                search(cut + extra)
                place.pop()
                free[host] += 1

    search(0)
    return best
```

### Tests
```python
solve([2, 2], [[0, 1, 12, 6], [2, 3, 12, 6], [0, 2, 32, 1], [1, 3, 32, 1]]) == [64, [0, 0, 1, 1]]  # frequent activations
solve([2, 2], [[0, 1, 12, 1], [2, 3, 12, 1], [0, 2, 32, 1], [1, 3, 32, 1]]) == [24, [0, 1, 0, 1]]  # frequency flips the decision
solve([1, 3], [[0, 1, 5, 1], [1, 2, 5, 1], [2, 3, 1, 1]]) == [1, [1, 1, 1, 0]]  # hosts of different sizes
solve([1, 1], [[1, 0, 2, 3], [0, 1, 1, 4]]) == [10, [0, 1]]  # repeated edges
solve([3], [[0, 2, 9, 9]]) == [0, [0, 0, 0]]  # one host
solve([2, 2], []) == [0, [0, 0, 1, 1]]  # no traffic
solve([2, 2, 2], [[0, 1, 10, 1], [1, 2, 9, 1], [2, 3, 2, 1], [0, 4, 9, 1], [4, 5, 1, 1], [3, 5, 1, 1]]) == [13, [0, 1, 1, 2, 0, 2]]  # the busiest pair must split
solve([4, 4, 4], [[0, 5, 7, 2], [5, 10, 7, 2], [10, 3, 7, 2], [1, 4, 6, 2], [4, 8, 6, 2], [8, 11, 6, 2], [2, 6, 5, 2], [6, 7, 5, 2], [7, 9, 5, 2], [0, 1, 3, 1], [1, 2, 3, 1], [3, 4, 3, 1], [4, 6, 3, 1], [9, 10, 3, 1], [10, 11, 3, 1]]) == [18, [0, 1, 2, 0, 1, 0, 2, 2, 1, 2, 0, 1]]  # three shuffled replicas
```

### Hints
- Add up all the traffic of each pair first. The order of the endpoints does not matter.
- When you place rank r, only its edges to ranks that already have a host can add to the cut.
- Traffic never decreases as you place more ranks. If a partial placement already costs as much as the best complete one, stop there. Trying hosts in increasing order finds the lexicographically smallest winner first.

### Editorial
This is a small graph partitioning problem. The search assigns ranks in order and tries hosts in order, so complete placements appear in lexicographic order. Accept a new one only when it is **strictly** cheaper. The first placement to reach the minimum is then the answer required on ties.

Placing the heaviest pairs together first looks reasonable but can fail. In the seventh test, the busiest pair is (0, 1) with 10 MiB. Keeping it together cuts both 9 MiB exchanges, because each host has only two GPUs.

The worst case is exponential in the number of ranks. Real clusters have thousands, so schedulers use structure instead. They fill a host with one tensor parallel group before they start the next. Your search is useful for checking such a rule on a small job.

## When should a bucket leave?
id: dist_bucket_study
minutes: 6
summary: Simulate a backward pass to find the trade-off between startup costs and late launches.
concepts: gradient bucketing, overlap, critical path

Four gradients become ready at times 2, 4, 8 and 10 ms after backward starts. Each needs 1 ms of transfer. Each bucket costs another 3 ms to launch. The compute lane and one serial communication lane can run together.

#### Trace the queue

A bucket can start once all its gradients are ready **and** the previous bucket finishes. Track those two clocks separately. With two gradients per bucket, the first bucket starts at 4 and finishes at 9. The next starts at 10 and finishes at 15.

| Group size | Start times | Finish times |
|---|---|---|
| 1 | 2, 6, 10, 14 | 6, 10, 14, 18 |
| 2 | 4, 10 | 9, 15 |
| 4 | 10 | 17 |

The middle choice wins. Launching every gradient immediately adds startups. Waiting for all gradients loses the chance to overlap. The **exposed tail** is the time between the end of compute and the last reduction finishing. Here the best tail is 5 ms.

#### Try a different launch cost

Run the simulator. Change the startup to zero, then to 8 ms. Does the winning bucket size stay the same? Move the last ready time from 10 to 20 to see how a late gradient changes the timeline.

```python
ready = [2, 4, 8, 10]
startup = 3
for size in [1, 2, 4]:
    end = 0
    for i in range(0, len(ready), size):
        group = ready[i:i+size]
        start = max(end, group[-1])
        end = start + startup + len(group)
        print(size, "." * start + "#" * (end-start), end)
```

Each dot is one millisecond before launch. Each # marks one millisecond of communication. At zero startup, launching separately and in pairs gives different tails. At 8 ms, a single bucket wins. In a real trace, check whether simultaneous work changes the measured transfer durations.

## Quiz · How long is the exposed tail?
id: dist_bucket_quiz
difficulty: medium
minutes: 2
summary: Find the critical path when ready buckets queue behind a busy lane.
concepts: latency hiding, gradient bucketing

Two buckets are ready at 3 and 6 ms. Their transfers including startup take 5 and 4 ms. One communication lane processes them in order. Independent compute ends at 9 ms.

### Blanks
The second bucket starts at [[8]] ms.

The last transfer finishes at [[12]] ms.

The exposed tail is [[3]] ms.

### Hints
- The second bucket can be ready while the first is still on the wire.

### Explanation
Bucket 1 occupies the lane from 3 to 8. Bucket 2 waits two milliseconds in the queue and runs from 8 to 12. Only the final three milliseconds extend beyond compute.

## Tune gradient buckets against a trace
id: dist_bucket
difficulty: hard
minutes: 30
summary: Compare fixed bucket sizes, then find the best way to cut a gradient trace into buckets.
concepts: event simulation, gradient bucketing, scheduling, dynamic programming

A fixed number of gradients per bucket is easy to configure, but gradients do not arrive evenly. How much time could a better choice of cuts save?

#### Input

- `ready[i]` is the time in ms when gradient i is ready. The times never decrease. Compute ends at the last one.
- `transfer[i]` is the time in ms to send gradient i, without the startup.
- `startup` is the extra time in ms that every bucket costs.
- `sizes` lists the fixed bucket sizes to compare. Each is a positive integer.

All times are nonnegative integers. There is at least one gradient and at least one size.

#### Schedule

A bucket holds **consecutive** gradients. It starts once all of them are ready and the previous bucket has finished. It takes `startup` plus the sum of its transfer times. The **tail** is the time from the end of compute to the end of the last bucket.

#### Output

Return `[tails, best_size, best_tail]`.

- `tails` has the tail for each size, in the order of `sizes`. The final bucket can be shorter.
- `best_size` is the size with the smallest tail. On a tie, choose the smallest size.
- `best_tail` is the smallest tail over **every** way to cut the gradients into consecutive buckets, which can have different lengths.

```python
solve([1, 2, 3, 10], [1, 1, 1, 1], 3, [1, 2, 4])
# [[7, 5, 7], 2, 4]
```

The best fixed size is 2, with a tail of 5 ms. Cutting after the third gradient does better. The first bucket holds three gradients and runs from 3 to 9. The second holds the late one and runs from 10 to 14, so the tail is only 4 ms.

The largest test has 40 gradients, which can be cut in more than 500 billion ways.

### Starter
```python
def solve(ready, transfer, startup, sizes):
    # Simulate each fixed size, then look for the best cuts.
    return [[], 0, 0]
```

### Solution
```python
def solve(ready, transfer, startup, sizes):
    n = len(ready)
    prefix = [0]
    for t in transfer:
        prefix.append(prefix[-1] + t)

    def send(finish, start, stop):
        return max(finish, ready[stop - 1]) + startup + prefix[stop] - prefix[start]

    tails = []
    for size in sizes:
        finish = 0
        for start in range(0, n, size):
            finish = send(finish, start, min(start + size, n))
        tails.append(finish - ready[-1])
    best = [0]
    for stop in range(1, n + 1):
        best.append(min(send(best[start], start, stop) for start in range(stop)))
    return [tails, min(zip(tails, sizes))[1], best[n] - ready[-1]]
```

### Tests
```python
solve([1, 2, 3, 10], [1, 1, 1, 1], 3, [1, 2, 4]) == [[7, 5, 7], 2, 4]  # the example
solve([2, 4, 8, 10], [1, 1, 1, 1], 3, [1, 2, 4]) == [[8, 5, 7], 2, 5]  # the lesson trace
solve([1, 1, 1], [1, 2, 3], 2, [2, 3, 1]) == [[10, 8, 12], 3, 8]  # all ready together
solve([0, 10, 20], [1, 2, 3], 1, [2, 1, 4]) == [[4, 4, 7], 1, 4]  # late final gradient
solve([0, 0, 1], [4, 1, 2], 0, [3, 2, 1]) == [[7, 6, 6], 1, 6]  # busy lane and a tie
solve([4], [0], 2, [8, 1]) == [[2, 2], 1, 2]  # startup only
solve([0, 1, 2, 12, 13, 30], [4, 1, 1, 3, 3, 2], 4, [1, 2, 3, 6]) == [[8, 9, 12, 18], 1, 6]  # uneven gaps
solve([7, 8, 9, 10, 10, 12, 13, 14, 21, 21, 28, 30, 31, 32, 33, 33, 33, 33, 34, 41, 41, 42, 49, 56, 57, 59, 60, 61, 63, 64, 65, 67, 69, 70, 72, 73, 74, 76, 83, 84], [2, 1, 1, 1, 2, 2, 1, 1, 2, 5, 1, 1, 1, 1, 5, 1, 2, 1, 2, 1, 5, 1, 1, 5, 1, 1, 2, 2, 1, 1, 5, 1, 1, 1, 1, 1, 1, 5, 1, 5], 3, [1, 2, 4, 8, 16]) == [[119, 60, 35, 29, 37], 8, 22]  # 40 gradients
```

### Hints
- A bucket starts at the later of two times. Which two?
- Suppose the last bucket holds gradients i to n − 1. Which single number do you need to know about everything before it?
- Finishing the earlier gradients sooner can never make the last bucket finish later. Compute the earliest finish time for each prefix.

### Editorial
Both parts use `finish = max(finish, ready_last) + startup + payload_time`. For the free choice of cuts, let `best[j]` be the earliest time at which the first j gradients can all be sent. Try every start i of the last bucket and keep the smallest result. Only the earliest finish of the prefix matters, because the formula never gets better when `finish` grows.

With prefix sums each candidate takes constant time, so n gradients need O(n²) steps. That replaces a search over `2 ** (n - 1)` sets of cuts.

Greedy rules fail here. Sending whatever is ready can occupy the lane just before a large gradient arrives. Waiting to fill a bucket can leave the lane idle. In practice you would measure the ready times over several steps, because they vary, and prefer cuts that also work for a slow step.

## Does doubling the GPUs help?
id: dist_scale_study
minutes: 5
summary: Separate strong scaling from weak scaling and measure useful work per GPU.
concepts: strong scaling, weak scaling, throughput, parallel efficiency

The team reports a 1.6× speedup on two GPUs. Was the batch fixed? Did they time a whole step? Include the exposed communication tail and compare the **same amount of useful work**.

#### Hold the global batch fixed

This is strong scaling. Each step processes 120 examples. Use the slowest rank's elapsed time for the synchronized step. The values below are illustrative.

| GPUs | Step ms | Examples/s | Efficiency |
|---|---|---|---|
| 1 | 120 | 1000 | 100% |
| 2 | 75 | 1600 | 80% |
| 4 | 60 | 2000 | 50% |
| 8 | 64 | 1875 | 23.4% |

Four GPUs maximize throughput here. Eight spend more time per step despite processing fewer examples per rank. If the team requires at least 70% efficiency, the fastest qualifying choice is two GPUs.

#### Hold the local batch fixed

This is weak scaling. With 120 examples per GPU, four GPUs now process 480 examples. Suppose a step takes 150 ms. Throughput is 3200 examples/s and efficiency is `3200 / (4 × 1000) = 80%`. Comparing just 120 and 150 ms would hide the extra work.

#### Find the lost time

An efficiency of 80% tells you that time is lost, but not where. Split a step into parts that add up.

Take the two-GPU row above. The ideal step is `120 / 2 = 60` ms. Suppose the ranks compute for 60 and 66 ms and then exchange gradients for 9 ms.

| Part | Calculation | Lost |
|---|---|---|
| Extra compute | mean 63 − ideal 60 | 3 ms |
| Waiting for the slowest rank | 66 − mean 63 | 3 ms |
| Exchange | | 9 ms |

The parts add up to 15 ms, which is exactly `75 - 60`. A faster network could win back at most 9 of them. If one rank took 72 ms, which row would grow, and would a faster network help?

#### Collect evidence

Warm up first. Time a window of completed steps, including outstanding communication. Collect elapsed times on every rank and use the slowest for the window. Count actual examples, excluding padding. Repeat to see variability. If the global batch changes, report that separately because faster throughput alone does not tell you time to a target validation score.

## Quiz · What changed with the batch?
id: dist_scale_quiz
difficulty: medium
minutes: 2
summary: Compare two measurements that have the same elapsed time and different workloads.
concepts: scaling efficiency, throughput

One GPU processes 100 examples in 100 ms. Four GPUs process 400 examples in 125 ms.

### Blanks
Each GPU still handles [[100]] examples per step.

Global throughput on four GPUs is [[3200]] examples/s.

Efficiency relative to one GPU is [[80]] percent.

### Hints
- Divide total examples by seconds. Then divide by four times single-GPU throughput.

### Explanation
The local batch stays fixed, so this is weak scaling. The 25% longer step processes four times the work. Throughput grows by 3.2×, which is 80% of ideal linear scaling.

## Pick a configuration under an efficiency target
id: dist_scale
difficulty: medium
minutes: 20
summary: Score each run, explain where its lost time went and pick the fastest one that is efficient enough.
concepts: parallel efficiency, throughput, stragglers, performance diagnosis

You have one trace per configuration. Report how well each one scales and what holds it back.

#### Input

Each run is `[examples, compute_ms, exchange_ms]`.

- `examples` is the number of examples in the **global** batch.
- `compute_ms[r]` is the compute time of rank r. Its length is the number of GPUs P.
- `exchange_ms` is the communication time that is not hidden behind compute.

The ranks start together and wait for the slowest one before the exchange. A step therefore takes `max(compute_ms) + exchange_ms`. The first run is the baseline, with one GPU and no exchange. All batches and compute times are positive.

#### Output

Return `[rates, efficiencies, losses, best]`.

- `rates[i]` is the global throughput in examples per second.
- `efficiencies[i]` is `100 × rate / (P × baseline rate)`.
- `losses[i]` is `[extra, waiting, exchange]` in ms. The **ideal** step would divide the baseline's time per example evenly over P GPUs. `extra` is the mean compute time minus the ideal step. It can be negative. `waiting` is the slowest compute time minus the mean. `exchange` is the exchange time.
- `best` is the index of the fastest run whose efficiency is at least `floor_pct`. On a tie, prefer fewer GPUs and then the lower index.

Do not round anything.

```python
solve([[120, [120], 0], [120, [60, 66], 9]], 70)
# [[1000, 1600], [100, 80], [[0, 0, 0], [3, 3, 9]], 1]
```

The second run takes `66 + 9 = 75` ms instead of the ideal 60 ms. The three losses, 3 + 3 + 9, explain the missing 15 ms.

### Starter
```python
def solve(runs, floor_pct):
    # Find the step time and the ideal step time of each run first.
    return [[], [], [], 0]
```

### Solution
```python
def solve(runs, floor_pct):
    examples, (single,), _ = runs[0]
    per_example = single / examples
    rates, efficiencies, losses = [], [], []
    for n, compute, exchange in runs:
        p = len(compute)
        ideal = per_example * n / p
        mean, slowest = sum(compute) / p, max(compute)
        step = slowest + exchange
        rates.append(1000 * n / step)
        efficiencies.append(100 * n * per_example / (step * p))
        losses.append([mean - ideal, slowest - mean, exchange])
    eligible = [i for i, e in enumerate(efficiencies) if e >= floor_pct]
    best = min(eligible, key=lambda i: (-rates[i], len(runs[i][1]), i))
    return [rates, efficiencies, losses, best]
```

### Tests
```python
solve([[120, [120], 0], [120, [60, 66], 9]], 70) == [[1000, 1600], [100, 80], [[0, 0, 0], [3, 3, 9]], 1]  # the example
solve([[120, [120], 0], [120, [60, 60], 15], [120, [30, 30, 30, 30], 30]], 70) == [[1000, 1600, 2000], [100, 80, 50], [[0, 0, 0], [0, 0, 15], [0, 0, 30]], 1]  # strong scaling below the target
solve([[100, [100], 0], [400, [100, 100, 100, 108], 17]], 80) == [[1000, 3200], [100, 80], [[0, 0, 0], [2, 6, 17]], 1]  # weak scaling
solve([[50, [50], 0], [100, [40, 200], 0]], 0) == [[1000, 500], [100, 25], [[0, 0, 0], [70, 80, 0]], 0]  # straggler
solve([[64, [64], 0], [64, [28, 24], 4]], 50) == [[1000, 2000], [100, 100], [[0, 0, 0], [-6, 2, 4]], 1]  # smaller batches compute faster
solve([[20, [20], 0], [60, [40, 40, 40], 0], [30, [20, 20], 0], [60, [40, 40], 0]], 50) == [[1000, 1500, 1500, 1500], [100, 50, 75, 75], [[0, 0, 0], [20, 0, 0], [5, 0, 0], [10, 0, 0]], 2]  # ties
solve([[8, [16], 0], [24, [19, 23], 9]], 75.5) == [[500, 750], [100, 75], [[0, 0, 0], [-3, 2, 9]], 0]  # just below the target
```

### Hints
- The baseline gives the time for one example on one GPU. How long would this run's batch take if P GPUs shared it perfectly?
- Check your work with an identity. The three losses must add up to the step time minus the ideal step time.
- The one-GPU baseline always qualifies, so there is always an answer.

### Editorial
The three losses telescope. `(mean - ideal) + (max - mean) + exchange` equals the step minus the ideal step, so nothing is left unexplained.

Each part points to a different fix. A large `extra` means that small local batches use the GPU badly, or that ranks repeat work. A large `waiting` means uneven work, slow data loading or one slow machine. A large `exchange` sends you back to the bucket, algorithm and placement exercises.

An average hides the straggler. In the fourth test the mean compute time is 120 ms, but the step takes 200 ms. The efficiency target keeps you from paying for GPUs that mostly wait. It says nothing about accuracy, and a larger batch can need more steps to reach the same loss.

## Will the fastest plan fit?
id: dist_memory_study
minutes: 6
summary: Estimate peak memory per GPU and choose the fastest feasible training plan.
concepts: memory budgeting, replication, parameter sharding, peak memory

A model fits between steps and still runs out of memory during backward. To estimate the **peak**, track temporary buffers too. List which allocations coexist when the largest layer is active.

#### Budget one GPU

Use a simplified model with four workers. The full weights, gradients and optimizer state occupy 800, 800 and 1600 MiB respectively. There are 500 MiB of live activations and 100 MiB reserved for other work. All shards are equal.

| Layout | Model state per rank | Extra at peak |
|---|---|---|
| Replicated | 800 + 800 + 1600 | 0 |
| Optimizer sharded | 800 + 800 + 400 | 0 |
| Fully sharded | 200 + 200 + 400 | 400 |

The last row keeps all local shards while materializing a full layer and its gradient in separate buffers of 200 MiB each. The owner keeps its own shard too. The peak estimates, including the shared 600 MiB allowance on each GPU, are 3800, 2600 and 1800 MiB.

#### Try prefetching

Run the example, then change how many additional full weight buffers you keep ready. At a 1900 MiB budget, can you prefetch one layer?

```python
state = (800 + 800 + 1600) / 4
for extra in [0, 1, 2]:
    peak = state + 500 + 100 + 400 + extra*200
    print(extra, peak, "fits" if peak <= 1900 else "too large")
```

The first prefetch raises the peak to 2000 MiB. It might hide communication and still be infeasible. Real peaks depend on lifetimes, reuse, precision and allocator behavior. Measure at the worst step and leave headroom before committing to a plan.

#### Bring the measurements together

First reject layouts that exceed memory. Then compare measured step times for the same global batch. If the winner is slower than expected, return to the link, placement and bucket models to identify a testable cause. The next chapter uses the same reasoning to avoid materializing a full attention matrix.

## Quiz · What is live at the peak?
id: dist_memory_quiz
difficulty: medium
minutes: 2
summary: Include temporary gather buffers when deciding whether a shard fits.
concepts: peak memory, prefetching

Eight ranks evenly shard 3200 MiB of combined model state. Each GPU also needs 300 MiB of activations and 100 MiB of workspace. During backward each keeps a full 150 MiB layer and a 150 MiB gradient in separate temporary buffers, alongside the persistent shards.

### Blanks
Persistent model state per rank is [[400]] MiB.

The peak per GPU is [[1100]] MiB.

Prefetching a second 150 MiB layer raises the peak to [[1250]] MiB.

### Hints
- Only the persistent model state is split across eight ranks.

### Explanation
The first peak is 400 + 300 + 100 + 150 + 150 MiB. Prefetching adds one more full weight buffer. Dividing activations or temporary buffers by eight would underestimate the requirement.

## Choose the fastest training plan that fits
id: dist_memory
difficulty: medium
minutes: 18
summary: Combine a per-rank memory budget with measured step times for three training layouts.
concepts: capacity planning, sharding, performance engineering

You measured three ways to train the same model with the same global batch. Find the fastest one that fits in GPU memory.

#### Input

- `state = [weights, gradients, optimizer]` gives the size of each part in MiB for the whole model.
- `p` is the number of GPUs. A sharded part is split into `p` equal pieces.
- `base` is the memory in MiB that every GPU needs for activations and workspace in any plan.
- `buffers` is the extra memory in MiB per GPU that plan 2 needs for full layers during a step.
- `times[i]` is the measured step time of plan i.
- `budget` is the memory of one GPU in MiB.

#### Plans

| Plan | On each GPU, in addition to `base` |
|---|---|
| 0 | All weights, gradients and optimizer state |
| 1 | All weights and gradients, and one shard of the optimizer state |
| 2 | One shard of each part, and `buffers` |

Assume that everything listed for a plan is in memory at the same time.

#### Output

Return `[peaks, chosen]`. `peaks` holds the peak memory per GPU of the three plans in MiB. `chosen` is the plan with the lowest step time among those with a peak of at most `budget`. On a tie choose the lower number. Use −1 if none fits. Do not round.

```python
solve([800, 800, 1600], 4, 600, 400, [10, 12, 15], 1900)
# [[3800, 2600, 1800], 2]
```

This is the model from the lesson. Plan 0 is the fastest, but only plan 2 fits.

### Starter
```python
def solve(state, p, base, buffers, times, budget):
    weights, gradients, optimizer = state
    return [[], -1]
```

### Solution
```python
def solve(state, p, base, buffers, times, budget):
    w, g, opt = state
    peaks = [base + w + g + opt,
             base + w + g + opt / p,
             base + (w + g + opt) / p + buffers]
    candidates = [i for i, peak in enumerate(peaks) if peak <= budget]
    return [peaks, min(candidates, key=lambda i: (times[i], i), default=-1)]
```

### Tests
```python
solve([800,800,1600], 4, 600, 400, [10,12,15], 1900) == [[3800,2600,1800],2]  # only full sharding fits
solve([800,800,1600], 4, 600, 600, [10,12,15], 1900) == [[3800,2600,2000],-1]  # prefetch exceeds capacity
solve([8,8,16], 2, 4, 4, [7,5,8], 28) == [[36,28,24],1]  # exact capacity
solve([3,2,5], 4, 1, 2, [9,7,7], 8) == [[11,7.25,5.5],1]  # tie
solve([10,10,20], 1, 0, 10, [4,5,5], 50) == [[40,40,50],0]  # one GPU
solve([2,2,8], 2, 0, 5, [1,3,2], 9) == [[12,8,11],1]  # buffers dominate
```

### Hints
- Write the three estimates before comparing durations. The last plan can require more space than the second one.
- Filter by capacity first. Treat an empty list of candidates as a useful outcome.

### Editorial
Peak memory is a feasibility constraint. A replicated model may win on time when capacity is abundant. Full sharding saves persistent storage but needs temporary storage. If no layout fits, consider reducing activation memory, disabling prefetch or shrinking the largest materialized layer. Re-measure step time whenever such a change affects work or communication.

## What if you throw activations away?
id: dist_recompute_study
minutes: 7
summary: Trade forward time for memory by keeping only some activations and recomputing the rest.
concepts: activation checkpointing, activation recomputation, peak memory, scheduling

Sharding reduces the memory for weights and optimizer state. The activations that backward needs can still fill the GPU. Before you add GPUs, consider storing fewer of them.

**Activation checkpointing** keeps the outputs of a few layers during the forward pass and discards the others. When backward reaches a group of discarded activations, it runs those layers forward again from the last kept output.

#### Follow six layers

Each layer's output takes 100 MiB and each forward pass through a layer takes 5 ms. Without checkpointing, backward starts with all 600 MiB stored.

Now keep only the outputs of layers 3 and 6. That is 200 MiB for the whole pass. To run backward through layers 4 to 6, recompute the outputs of layers 4 and 5 from the output of layer 3. They take another 200 MiB until this group is done. Layers 1 to 3 then need the outputs of 1 and 2 in the same way.

| Keep | Stored all the time | Largest group of recomputed outputs | Peak | Extra time |
|---|---|---|---|---|
| All six | 600 | 0 | 600 MiB | 0 ms |
| 3 and 6 | 200 | 200 | 400 MiB | 20 ms |
| 2, 4 and 6 | 300 | 100 | 400 MiB | 15 ms |
| 6 | 100 | 500 | 600 MiB | 25 ms |

Two results may surprise you. Keeping 2, 4 and 6 has the same peak as keeping 3 and 6, but costs less time. Keeping only the last output saves **nothing**, because backward needs all the others at once.

For N equal layers, groups of about √N layers give a peak that grows with √N instead of N. Real layers are not equal, so the best cut depends on the size and time of each one.

#### Try uneven layers

Run this example. The third choice needs only 7 MiB. If you may use 11 MiB, which choice brings the extra time down to 4 ms?

```python
memory = [4, 1, 4, 1, 4, 1]  # MiB per layer output
time = [2, 1, 2, 1, 2, 1]    # ms per layer
for keep in [{0, 1, 2, 3, 4, 5}, {2, 5}, {1, 3, 5}]:
    kept = group = largest = extra = 0
    for i in range(6):
        if i in keep:
            kept, group = kept + memory[i], 0
        else:
            group, extra = group + memory[i], extra + time[i]
            largest = max(largest, group)
    print(sorted(keep), "peak", kept + largest, "extra", extra)
```

#### In PyTorch

Wrap a group of layers in `torch.utils.checkpoint.checkpoint(function, x, use_reentrant=False)`. PyTorch restores the random state by default, so dropout repeats the same choices in the second forward pass. In a tensor parallel layer, the forward pass also contains collectives. Recomputing it runs them **again**, so every rank of the group must recompute the same layers in the same order.

## Quiz · What does recomputing cost?
id: dist_recompute_quiz
difficulty: medium
minutes: 2
summary: Compute the peak memory and extra time of a checkpointed eight-layer model.
concepts: activation checkpointing, peak memory

Eight layers each produce a 50 MiB output and take 4 ms in the forward pass. You keep the outputs of layers 4 and 8 and recompute the others, one group at a time.

### Blanks
The kept outputs take [[100]] MiB for the whole pass.

The peak, with one recomputed group, is [[250]] MiB.

Recomputing adds [[24]] ms per step.

### Hints
- Each group has four layers. How many of its outputs were discarded?

### Explanation
Each group discards three outputs, or 150 MiB. Only one group is live at a time, so the peak is 100 + 150 MiB instead of 400. Both groups are recomputed once, which costs 6 × 4 ms.

## Choose which activations to keep
id: dist_recompute
difficulty: hard
minutes: 40
summary: Find the smallest recomputation time that fits a memory budget for layers of different sizes.
concepts: activation checkpointing, dynamic programming, peak memory, capacity planning

A model has layers of different sizes. Decide which outputs to keep so that backward fits in memory and recomputes as little as possible.

#### Input

- `memory[i]` is the size of layer i's output in MiB, a positive integer.
- `time[i]` is the forward time of layer i in ms, a nonnegative integer.
- `budget` is the memory for activations in MiB, a nonnegative integer.

#### Rules

Choose a set of layers whose outputs you keep. The **last** layer's output is always kept, because the loss uses it. A **group** is a maximal run of consecutive layers whose outputs are not kept.

- The peak is the sum of all kept outputs plus the sum of the outputs in the **largest** group. Use zero for the group if everything is kept.
- The extra time is the sum of `time[i]` over all layers that are not kept.

#### Output

Return `[extra, peak]`. `extra` is the smallest extra time among all choices with a peak of at most `budget`. `peak` is the smallest peak that is possible with this extra time. Return `[-1, -1]` if no choice fits.

```python
solve([4, 1, 4, 1, 4, 1], [2, 1, 2, 1, 2, 1], 11)
# [4, 11]
```

Keep the outputs of layers 0, 1, 3 and 5. They take 7 MiB. Layers 2 and 4 form two groups of 4 MiB each, so the peak is 11 MiB. Recomputing both takes 4 ms. With a budget of 10 this choice no longer fits, and the answer becomes `[6, 7]`.

There are up to 28 layers and `budget` is at most 200. Trying every subset is too slow for the largest test.

### Starter
```python
def solve(memory, time, budget):
    # What must you remember about the layers you have already decided?
    return [-1, -1]
```

### Solution
```python
def solve(memory, time, budget):
    n = len(memory)
    groups = {0}
    for i in range(n - 1):
        total = 0
        for j in range(i, n - 1):
            total += memory[j]
            groups.add(total)
    best = None
    for limit in sorted(groups):
        # state: (kept MiB, MiB in the open group) -> least extra time
        states = {(0, 0): 0}
        for i in range(n):
            following = {}
            for (kept, group), extra in states.items():
                options = [((kept + memory[i], 0), extra)]
                if i < n - 1 and group + memory[i] <= limit:
                    options.append(((kept, group + memory[i]), extra + time[i]))
                for state, cost in options:
                    if state[0] + limit <= budget and cost < following.get(state, float("inf")):
                        following[state] = cost
            states = following
        for (kept, _), extra in states.items():
            if best is None or (extra, kept + limit) < best:
                best = (extra, kept + limit)
    return list(best) if best else [-1, -1]
```

### Tests
```python
solve([4, 1, 4, 1, 4, 1], [2, 1, 2, 1, 2, 1], 11) == [4, 11]  # the example
solve([4, 1, 4, 1, 4, 1], [2, 1, 2, 1, 2, 1], 10) == [6, 7]  # a smaller budget
solve([100, 100, 50], [5, 5, 5], 200) == [-1, -1]  # no choice fits
solve([10, 10, 10, 10, 10, 10], [5, 5, 5, 5, 5, 5], 40) == [15, 40]  # six equal layers
solve([3, 3, 3], [1, 1, 1], 9) == [0, 9]  # everything fits
solve([3, 3, 3], [1, 1, 1], 5) == [-1, -1]  # nothing fits
solve([7], [4], 7) == [0, 7]  # one layer
solve([1, 9, 1, 9, 1, 9, 1], [9, 1, 9, 1, 9, 1, 9], 22) == [2, 22]  # large outputs that are cheap to recompute
solve([5, 2, 6, 3, 4, 2], [0, 3, 0, 2, 1, 4], 15) == [1, 13]  # free layers
solve([5, 2, 3, 2, 3, 3, 12, 8, 3, 2, 5, 8, 2, 2, 12, 8, 12, 3, 8, 2, 3, 3, 2, 8, 2, 8, 5, 3], [2, 5, 1, 8, 8, 2, 6, 1, 5, 1, 4, 9, 5, 9, 8, 7, 8, 3, 3, 9, 7, 3, 9, 9, 5, 3, 3, 8], 80) == [38, 80]  # 28 layers
```

### Hints
- The peak has two parts, and the largest group is only known at the end. What becomes easier if you decide on a limit for the group size first?
- For a fixed limit, walk through the layers once. Two numbers describe everything that matters about the past. One is the memory already kept. What is the other?
- For the same state, only the smallest extra time can be useful. Try each possible group size as the limit.

### Editorial
Fix a limit on the size of a group. The budget for kept outputs is then `budget - limit`, and the problem becomes a walk over the layers. The state is the memory kept so far and the size of the open group. For each state, store the smallest extra time. Keeping a layer closes the group. Dropping it extends the group, which is allowed only up to the limit.

Try every sum of consecutive layers as the limit. A limit larger than the largest group actually used overestimates the peak, but the exact size is also tried, so the minimum is right.

There are at most n² limits. For each one, a layer has at most `budget` values of kept memory and n possible open groups, which gives O(n⁴ × budget) steps in the worst case. The budget removes most states long before that. Trying all subsets would take `2 ** (n - 1)`.

Frameworks usually checkpoint every block, or every k-th block. Compare that rule with your optimum before you accept it for a model with uneven layers.

# Attention · Distribute a sequence
Compute one attention row by hand, then split its forward pass, backward pass and communication across workers.

## How can two workers share one attention row?
id: dist_attention_study
minutes: 7
summary: Combine weighted values with a shared denominator and trace a causal mask.
concepts: attention, softmax, causal masking, context parallelism

A **query** represents the current token. Its similarity to each **key** gives a score. Softmax turns those scores into weights. The output is a weighted average of the corresponding **values**. We will use one number per value so you can check every step yourself.

#### Combine two partial answers

Rank 0 holds a value of 2 and rank 1 holds a value of 10. The scores are 0 and log(3). Exponentiating gives weights 1 and 3 before normalization.

| Owner | Weight | Value | Weight × value |
|---|---|---|---|
| Rank 0 | 1 | 2 | 2 |
| Rank 1 | 3 | 10 | 30 |

Averaging the two local answers gives 6. The correct result is **(2 + 30) / (1 + 3) = 8**. This is the same mistake we saw with uneven batches. Keep the weighted sum and the total weight separate until you have combined both ranks.

#### What if the second key is in the future?

In **causal attention**, a token can use only its own position and earlier positions. If the second key is hidden, rank 1 contributes zero to both sums. The result becomes 2. Giving that key a score of zero would be a mistake because exp(0) is 1.

Try **Causal** with **Q0** below. Step through the tiles, which are small blocks of keys. Predict which tiles have no visible keys. Then switch to **Full** and watch the denominator change as more keys arrive.

```widget
flash-attention mode=forward
```

#### Choose where the query lives

If every rank has the same query, they can agree on a maximum score, subtract it for numerical stability and sum their contributions. Saving the log of the global sum of exponentials lets you reconstruct probabilities during backward without storing the full row.

If each rank has a **different query**, adding their answers would mix unrelated rows. Keep the query fixed and rotate blocks of keys and values around a ring. With three ranks, rank 1 sees blocks 1, 0, 2 in that order. Block 2 is entirely in its future. Rank 1 still has to forward block 0 so rank 2 can finish.

## Quiz · What does the causal mask remove?
id: dist_attention_quiz
difficulty: medium
minutes: 2
summary: Merge two attention contributions, then hide a future key.
concepts: attention, normalization, causal masking

Two workers score the same query. Each has one key and a scalar value. Their unnormalized weights already use the same scale.

| Rank | Weight | Value |
|---|---|---|
| 0 | 2 | 4 |
| 1 | 1 | 10 |

### Blanks
With both keys visible, the sum of the weights is [[3]] and the attention output is [[6]].

Now rank 1's key is hidden by the causal mask. The new output is [[4]].

### Hints
- Multiply each value by its weight. Remove a hidden key from both the weighted sum and the denominator.

### Explanation
With both keys visible, the output is `(2 × 4 + 1 × 10) / 3 = 6`. When only rank 0's key is visible, rank 1 contributes zero to both sums. The remaining ratio is `8 / 2 = 4`. Keeping the old denominator would dilute the visible value.

## Attend over a partitioned KV cache
id: dist_attention
difficulty: hard
minutes: 40
summary: Compute exact causal attention over uneven key blocks with two reductions.
concepts: context parallelism, causal attention, KV cache, online softmax

A decoder replicates `q[N, D]` and int64 query positions `pos[N]` across workers. Each rank stores its own contiguous range of `k[S, D]` and `v[S, E]` starting at global token `start`. These ranges partition the cache in rank order. S can vary. All positions are zero-based and each query has at least one visible key globally.

Compute scores `q @ k.T / sqrt(D)`. A key at position j is visible to row i exactly when `j <= pos[i]`. Return `(out, lse)` on every rank, where `out[N, E]` is softmax-weighted attention over all visible keys and `lse[N]` is the log of the sum of exponentials of the visible scores.

Use `dist.all_reduce` twice. Reduce N maxima first, then sum a single packed tensor of N·(E + 1) elements. Keep the KV cache partitioned. Some rows have **no visible keys locally**.

Try one query with two equal visible scores and values 2 and 8 on separate ranks. The output is 5. Now mask the second key. The second rank must contribute zero mass and zero weighted value. The result is 2, even if the masked score was much larger.

### Starter
```python
import torch
import torch.distributed as dist


def solve(q, k, v, pos, start):
    scores = (q @ k.T) / q.size(1)**0.5
    # Apply the global causal mask before reducing the maximum.
    return scores.softmax(1) @ v, scores.logsumexp(1)
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(q, k, v, pos, start):
    scores = (q @ k.T) / q.size(1)**0.5
    keys = start + torch.arange(len(k), device=q.device)
    scores.masked_fill_(keys > pos[:, None], -torch.inf)
    maximum = scores.amax(1)
    dist.all_reduce(maximum, op=dist.ReduceOp.MAX)
    weights = (scores - maximum[:, None]).exp()
    packed = torch.cat((weights.sum(1, keepdim=True), weights @ v), dim=1)
    dist.all_reduce(packed)
    return packed[:, 1:] / packed[:, :1], maximum + packed[:, 0].log()
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    cases = runpy.run_path(str(Path(__file__).resolve().parents[1] / "dist_attention" / "cases.py"))
    for q, k, v, pos, start, out, lse, dy, gradients in cases["examples"](rank, p):
        n, d = q.shape
        trace.clear()
        got = solve(q, k, v, pos, start)
        expected = [("MAX", n), ("SUM", n * (v.size(1) + 1))]
        assert trace == expected, f"Expected {expected}, got {trace}"
        torch.testing.assert_close(got, (out, lse), atol=2e-5, rtol=2e-5)
```

```python file=cases.py
def examples(rank, p):
    """Dense oracle shared by the forward and backward exercises."""
    import torch
    cases = []
    if p == 2:
        import math
        # The two-key row from the lessons, with loss = 2 * out.
        cases.append((torch.ones(1, 1), torch.tensor([[0.], [math.log(3)]]),
                      torch.tensor([[2.], [10.]]), torch.tensor([1]), torch.tensor([[2.]])))
    for n, d, e, scale in [(5, 3, 2, 1), (3, 2, 4, 25), (1, 4, 1, 0)]:
        gen = torch.Generator().manual_seed(301 + d)
        length = 2*p + 1
        q = torch.randn(n, d, generator=gen) * scale
        k = torch.randn(length, d, generator=gen)
        v = torch.randn(length, e, generator=gen)
        pos = torch.tensor([length-1, 0, 2, 1, length-2])[:n]
        cases.append((q, k, v, pos, torch.randn(n, e, generator=gen)))
    for q, k, v, pos, dy in cases:
        for tensor in (q, k, v):
            tensor.requires_grad_()
        scores = (q @ k.T) / q.size(1)**0.5
        scores = scores.masked_fill(torch.arange(len(k)) > pos[:, None], -torch.inf)
        out = scores.softmax(1) @ v
        dq, dk, dv = torch.autograd.grad(out, (q, k, v), dy)
        start = sum(len(t) for t in k.tensor_split(p)[:rank])
        part = lambda x: x.detach().tensor_split(p)[rank].clone()
        yield (q.detach(), part(k), part(v), pos, start, out.detach(), scores.logsumexp(1).detach(),
               dy, (dq, part(dk), part(dv)))
```

### Hints
- Mask with negative infinity. Local maxima can be negative infinity, so wait for the global maximum before exponentiating.
- Use one extra column alongside the unnormalized output to carry the denominator. Restore the shared maximum when reporting lse.

### Editorial
A local softmax divides by the wrong denominator and is undefined on a fully masked shard. Shift every worker by the same row maximum m. Each contributes `sum(exp(score - m))` and `exp(score - m) @ v`. Divide the second sum by the first after reduction. The saved log normalizer is `m + log(denominator)`. Communication uses N·(E + 2) elements of collective input regardless of cache length. Each worker still materializes N·S scores.

## Which attention gradient needs to travel?
id: dist_backward_study
minutes: 8
summary: Recover a softmax row from its log normalizer and trace the derivatives to their owners.
concepts: attention backward, softmax derivative, activation recomputation, all-reduce

Return to the two-key example. The shared query is `q = 1`. Rank 0 holds key 0 with value 2. Rank 1 holds key log(3) with value 10. Both keys are visible. With one feature, the score scale is 1. The forward pass saved output 8 and log normalizer `lse = log(4)`.

Suppose the loss is twice the output. Its derivative with respect to the output is `dy = 2`. If we increase the first score, should the loss rise or fall? The first value is below 8, so giving it more probability pulls the output **down**.

#### Rebuild one probability per owner

Each owner recomputes its score and uses `p = exp(score - lse)`. Rank 0 gets 1/4 and rank 1 gets 3/4. A local softmax on each one-key shard would give 1 on **both** workers. Reapply the causal mask before exponentiating so a hidden key gets zero probability.

#### Account for the other keys

Increasing score j raises its own probability, but it also changes the denominator for every key. Let `g_j = dy · v_j` measure how the loss responds to probability j. Differentiating softmax gives `dS_j = p_j × (g_j - Σ_i p_i g_i)`.

The sum looks like another collective. Expand it first. Since `dy` is shared, `Σ_i p_i (dy · v_i) = dy · (Σ_i p_i v_i) = dy · out`. Every worker already has both operands. Here this correction is `2 × 8 = 16`.

| Owner | p | g | dS | dV = p × dy |
|---|---|---|---|---|
| Rank 0 | 1/4 | 4 | −3 | 0.5 |
| Rank 1 | 3/4 | 20 | +3 | 1.5 |

The score gradients sum to zero **across the row**. Adding a constant to every visible score leaves softmax unchanged, so the loss cannot change in that direction. A nonzero sum on just one shard is fine.

#### Trace the shared input

Each score is `q × k` here. Its contributions to dQ are `-3 × 0` and `3 × log(3)`. Both owners need their sum, `3 × log(3)`. The derivatives of the two distinct keys are `-3 × q` and `3 × q`. Summing those would destroy the information each owner needs.

In the exercise each rank sees all N queries and S local keys. The local probability and score-gradient matrices have shape `[N, S]`. Multiply by the local keys to obtain a partial `[N, D]` query gradient. Apply the forward scale `1 / sqrt(D)` to both query and key derivatives. The value path bypasses the scaled scores.

#### Predict before you click

This diagram uses six keys and `dy = 1`. Choose **Full** and **Q1**. Its query is zero, so each key has equal weight and the output is 19/6. Predict the sign for K0 with value 2, then K1 with value 6. Switch to **Causal** and **Q0**. Why does the only visible key have zero score gradient?

```widget
flash-attention mode=backward
```

With only one visible key, its probability stays at 1 for any finite score. Its value still receives the full upstream gradient. Use this case as a unit test, then try the quiz with several visible keys.

## Quiz · Why does only dQ disagree?
id: dist_backward_quiz
difficulty: hard
minutes: 2
summary: Use a two-rank gradient trace to distinguish a missing reduction from incorrect normalization.
concepts: attention backward, gradient ownership, debugging

Two ranks have identical queries and different keys. Their local dK and dV match the corresponding slices of a dense reference. For one query, the local contributions to dQ are `[3, -1]` and `[-1, 5]`. Both ranks return `[1, 2]`. The loss is defined once over the shared output.

Which change restores the correct dQ while preserving the other gradients?

### Choices
- [ ] Skip the dQ reduction because every rank already has the full query.
- [x] Sum the partial dQ vectors and remove the division by the world size.
- [ ] Double the upstream gradient before differentiating all three inputs.
- [ ] Normalize probabilities within each shard and average the resulting dQ vectors.

### Hints
- Compare the observed vector with both the sum and the mean of the two contributions.
- Are these two estimates of the same derivative or two terms of a single derivative?

### Explanation
The two terms add to `[2, 4]`. The observed `[1, 2]` is their mean. Unlike the DDP exercise with separate batches, both shards contribute to one loss. Scaling the upstream derivative would also double the already correct dK and dV. A local softmax would change the forward function itself.

## Recompute attention probabilities in backward
id: dist_attention_backward
difficulty: hard
minutes: 45
summary: Recover local probabilities from a saved log normalizer and communicate only the query gradient.
concepts: attention backward, activation recomputation, softmax Jacobian, context parallelism

Use the layout and causal mask from [partitioned attention](#/gym/distributed-gpu/dist_attention). The forward pass saved only the replicated output `out[N, E]` and log normalizer `lse[N]` alongside the inputs. Every rank receives the **same** upstream output gradient `dy[N, E]`. There is no gradient through the auxiliary lse output.

Return `(dq, dk, dv)` for the scalar loss `sum(out * dy)`. Replicate `dq[N, D]` and keep `dk[S, D]` and `dv[S, E]` on the owner of the corresponding keys. Derive the gradients manually. You may recompute local scores. Use exactly one SUM `dist.all_reduce` of N·D elements.

**Derivation checkpoint.** If a row has probabilities p and upstream probability gradients g, the score gradient is `p * (g - sum(p * g))`. Express the inner sum using two tensors already replicated. A query with only one visible key has zero score gradient, even when its output gradient is nonzero.

The first two-rank check uses the [two-key walkthrough](#/gym/distributed-gpu/dist_backward_study). Both ranks should obtain `dq = 3 × log(3)`. If your local key gradients are correct but dQ is half this value, revisit the reduction in the quiz.

### Starter
```python
import torch
import torch.distributed as dist


def solve(q, k, v, pos, start, out, lse, dy):
    # Reconstruct only the columns owned by this rank.
    return torch.zeros_like(q), torch.zeros_like(k), torch.zeros_like(v)
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(q, k, v, pos, start, out, lse, dy):
    scale = q.size(1)**-0.5
    scores = (q @ k.T) * scale
    keys = start + torch.arange(len(k), device=q.device)
    scores.masked_fill_(keys > pos[:, None], -torch.inf)
    prob = (scores - lse[:, None]).exp()
    delta = (out * dy).sum(1, keepdim=True)
    ds = prob * (dy @ v.T - delta)
    dq = (ds @ k) * scale
    dist.all_reduce(dq)
    return dq, (ds.T @ q) * scale, prob.T @ dy
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    cases = runpy.run_path(str(Path(__file__).resolve().parents[1] / "dist_attention" / "cases.py"))
    for q, k, v, pos, start, out, lse, dy, gradients in cases["examples"](rank, p):
        n, d = q.shape
        trace.clear()
        got = solve(q, k, v, pos, start, out, lse, dy)
        assert trace == [("SUM", n*d)], f"Only reduce dq, got {trace}"
        torch.testing.assert_close(got, gradients, atol=4e-5, rtol=4e-5)
```

### Hints
- For a visible key, its probability is exp(score − lse). A masked score must stay at negative infinity.
- Expand the sum of p times g. Since g is a dot product with dy, the weighted values combine to out.

### Editorial
The probability gradient for key j is `dy · v_j`. Weight by p and sum over j to obtain `dy · out`. This scalar per row is available everywhere. With the local score gradients in hand, `dk` and `dv` sum over the already replicated query rows. Only `dq` sums over sharded key positions. Do not divide by the world size. Each key contributes once to the same loss.

## How does a query see the whole ring?
id: dist_ring_study
minutes: 8
summary: Trace three ranks, merge a changing softmax maximum and debug a stalled transfer.
concepts: ring attention, causal masking, point-to-point communication, online softmax

In the last two exercises every worker held the same queries. Now each worker owns a different contiguous block of queries. Adding row 0 on two workers would mix different tokens. Keep the queries in place and move the keys and values (KV) instead.

#### Trace three ranks on paper

Send to the next rank and receive from the previous one, wrapping from 2 to 0. Each cell names the **original owner** of the tile being processed. Read across for one worker, then follow tile 0 down the diagonal.

| Query owner | Local tile | After hop 1 | After hop 2 |
|---|---|---|---|
| Rank 0 | 0 · causal | 2 · skip | 1 · skip |
| Rank 1 | 1 · causal | 0 · full | 2 · skip |
| Rank 2 | 2 · causal | 1 · full | 0 · full |

On its own tile a worker uses the lower triangle including the diagonal. Every key from an earlier block is visible. A later block contributes nothing. **Skip** means skip the arithmetic. Rank 0 must still forward tile 2 to rank 1 on hop 2 because rank 1 posts a matching receive.

For P ranks, after h hops the owner is `(rank - h) % P`. Process P tiles with just P − 1 exchanges. For each exchange post both nonblocking operations before waiting, in the [order that also works on GPUs](#/gym/distributed-gpu/dist_post_study). Keep the outgoing buffer unchanged until its send completes, and read the incoming buffer only after its receive completes.

#### Change the scale without losing the earlier tiles

Follow rank 2 with one token per rank. It sees scores `[0, 0, log(2)]` and values `[2, 6, 10]` in arrival order. The first two tiles give running maximum `m = 0`, shifted weight sum `z = 2` and shifted weighted value sum `a = 8`.

The last score raises the maximum to log(2). Every old weight must shrink by `exp(old_m - new_m) = 1/2`. The new key has shifted weight 1.

| State | Old | × ½ | Key | New |
|---|---|---|---|---|
| Mass z | 2 | 1 | +1 | 2 |
| Sum a | 8 | 4 | +10 | 14 |

The output is `a / z = 7` and the saved log normalizer is `m + log(z) = log(4)`. Check directly with unshifted weights 1, 1 and 2. They give `(2 + 6 + 20) / 4 = 7`.

#### Break the merge

Change **Last score** to **log(4)**. Predict the result with **Both**, then try **Only z**. Can a weighted average of 2, 6 and 10 ever be 12?

```widget
flash-attention mode=merge
```

Rescaling both old sums gives `12 / 1.5 = 8`. Rescaling only the denominator gives `18 / 1.5 = 12`. An output outside the visible value range is a quick way to catch this bug. A test with all scores equal would miss it.

#### Generalize to a block

Keep one maximum and mass per query and one weighted sum per output feature. Use the larger of the running and tile maxima for each row. Scale the old sums once, then accumulate all visible keys of the tile relative to that maximum. Leave a row unchanged if the tile contributes no visible keys. This avoids evaluating `-inf - (-inf)` on an empty row.

The state holds `B × (E + 2)` numbers for B queries and E value features, independent of the number of ranks. The packed KV buffers and temporary tile scores use additional space. In the coding exercise, check your message schedule separately from your numerical result.

## Quiz · A masked tile stalls the ring
id: dist_ring_quiz
difficulty: hard
minutes: 2
summary: Identify the missing message and preserve the running attention state on a fully masked tile.
concepts: ring attention, deadlock, causal masking, point-to-point communication

Four workers send clockwise, starting with their own tiles. After hop 1, rank 1 holds tile 0. After hop 2, it holds tile 3, entirely in its future. A worker skips the rest of the loop whenever its current tile is fully masked. All peers otherwise expect three exchanges.

Consider rank 1 just after its second receive. Which two actions must it take to finish correctly? Assume the other ranks follow the full schedule.

### Choices
- [x] Keep its running maximum, mass and weighted sum unchanged for tile 3.
- [ ] Replace masked scores with zero and include those keys in the mass.
- [ ] Finish early because rank 1 has already seen every visible key.
- [x] Send tile 3 to rank 2 and receive tile 2 from rank 0 on hop 3.
- [ ] Send its original tile 1 to rank 2 to restart the rotation.

### Hints
- Write down the four owners rank 1 sees, beginning with its own tile.
- Which neighbor is waiting for a message from rank 1, even if that neighbor will also mask the tile?

### Explanation
Rank 1 sees tiles 1, 0, 3 and 2. Its numerical answer is complete after tile 0, but rank 2 still expects a receive and rank 0 still has a send to complete. Forward the current tile and accept the next one. A score of zero would add weight 1 per hidden key. Sending tile 1 again would deliver a duplicate when rank 2 expects tile 3.

## Stream causal attention around a ring
id: dist_ring_attention
difficulty: hard
minutes: 60
summary: Rotate KV tiles with point-to-point messages and merge softmax statistics without gathering the sequence.
concepts: ring attention, causal masking, online softmax, point-to-point communication

Now the queries are sharded too. Rank r owns **the same contiguous block of B positions** for `q[B, D]`, `k[B, D]` and `v[B, E]`, beginning at r·B. Return only this rank's `(out[B, E], lse[B])` using causal scaled dot-product attention across all P·B tokens. Use the same score scale and log normalizer as in [partitioned attention](#/gym/distributed-gpu/dist_attention).

Keep queries fixed. Process the local block first. Rotate a contiguous packed KV tile clockwise for P − 1 hops. Per hop use one `dist.isend` of B·(D + E) elements to the next rank and one `dist.irecv` of the same size from the previous rank, wrapping at the ends. Post both before waiting and keep the send buffer alive until completion. Use no collectives. Process one tile at a time without retaining the full history.

| Tile owner | Visible keys for this rank |
|---|---|
| Earlier rank | All keys |
| This rank | Lower triangle including the diagonal |
| Later rank | None. Continue forwarding tiles |

**Numerical challenge.** One tile has a single score 0 and value 4. The next has score log(3) and value 8. The correct output is 7. Averaging separately normalized outputs would give 6. Track a running maximum, mass and weighted value sum. Whenever the maximum increases, rescale both old sums before adding the next tile.

**After it passes**, derive the bytes sent per rank for B = 512, D = E = 128, P = 8 and two-byte elements. Which rank has the most useful work under this contiguous causal layout?

The first three-rank check follows the [ring walkthrough](#/gym/distributed-gpu/dist_ring_study). Rank 2 should return 7. If you get 6, check how you rescale both running sums when the last tile arrives.

The grader also replays a longer ring locally using simulated transfers. For 32 tiles with B = 8, D = E = 64, keep live temporary PyTorch tensor storage within 12 float32 KV tiles (48 KiB). Reuse buffers or release old ones as you go. The replay checks tensor storage, not GPU allocator overhead or execution time.

#### Optional · Try it on two GPUs

If **Run on** offers **Cloud 2 × T4**, choose it and press **Run**. Two processes then run your code with NCCL, one on each GPU. The order of your two posts now matters, as in the [ring lesson](#/gym/distributed-gpu/dist_post_study). A run uses about 1 cent of your daily cloud allowance, or up to 3 cents if it hangs, and is not recorded. **Submit** still records a pass on the CPU.

### Starter
```python
import torch
import torch.distributed as dist


def solve(q, k, v):
    r, p = dist.get_rank(), dist.get_world_size()
    tile = torch.cat((k, v), dim=1)
    # Keep one running softmax state per local query.
    return torch.zeros_like(v), q.new_zeros(len(q))
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(q, k, v):
    r, p = dist.get_rank(), dist.get_world_size()
    b, d = q.shape
    tile = torch.cat((k, v), dim=1)
    maximum = q.new_full((b,), -torch.inf)
    mass = q.new_zeros(b)
    total = torch.zeros_like(v)
    for hop in range(p):
        owner = (r - hop) % p
        if owner <= r:
            scores = (q @ tile[:, :d].T) / d**0.5
            if owner == r:
                scores.masked_fill_(torch.ones_like(scores, dtype=torch.bool).triu(1), -torch.inf)
            peak = torch.maximum(maximum, scores.amax(1))
            correction = (maximum - peak).exp()
            weight = (scores - peak[:, None]).exp()
            total = total * correction[:, None] + weight @ tile[:, d:]
            mass = mass * correction + weight.sum(1)
            maximum = peak
        if hop < p - 1:
            buf = torch.empty_like(tile)
            # NCCL needs one side to receive first. Gloo accepts any order.
            if r % 2:
                recv = dist.irecv(buf, (r - 1) % p)
                send = dist.isend(tile, (r + 1) % p)
            else:
                send = dist.isend(tile, (r + 1) % p)
                recv = dist.irecv(buf, (r - 1) % p)
            recv.wait()
            send.wait()
            tile = buf
    return total / mass[:, None], maximum + mass.log()
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    cases = []
    if p == 3:
        import math
        # Rank 2 visits owners 2, 1, 0 in this order.
        cases.append((torch.ones(3, 1), torch.tensor([[math.log(2)], [0.], [0.]]),
                      torch.tensor([[10.], [6.], [2.]])))
    for b, d, e, scale in [(1, 3, 2, 1.), (4, 2, 5, 0.), (3, 4, 3, 8.), (5, 3, 1, 1.)]:
        n = p*b
        gen = torch.Generator().manual_seed(401 + b)
        q = torch.randn(n, d, generator=gen) * scale
        k = torch.randn(n, d, generator=gen) * scale
        v = torch.randn(n, e, generator=gen)
        if scale == 8.:
            q[:, 0] = 16
            k[:, 0] = torch.linspace(40, -40, n)
        cases.append((q, k, v))
    for q, k, v in cases:
        n, d = q.shape
        b, e = n // p, v.size(1)
        scores = (q @ k.T) / d**0.5
        scores.masked_fill_(torch.ones(n, n, dtype=torch.bool).triu(1), -torch.inf)
        part = lambda x: x.chunk(p)[rank].clone()
        expected = part(scores.softmax(1) @ v), part(scores.logsumexp(1))
        trace.clear()
        got = solve(part(q), part(k), part(v))
        count = b * (d + e)
        pair = {("isend", count, (rank+1)%p), ("irecv", count, (rank-1)%p)}
        assert len(trace) == 4*(p-1), f"Expected two posts and two waits per hop. Got {trace}"
        for i in range(0, len(trace), 4):
            assert set(trace[i:i+2]) == pair, f"Check KV size and peers on hop {1+i//4}"
            assert set(trace[i+2:i+4]) == {("wait", "isend"), ("wait", "irecv")}, "Wait for both requests."
        torch.testing.assert_close(got, expected, atol=5e-5, rtol=5e-5)


def check_stream(solution):
    """Replay the last rank with identical tiles. Bound live storage, including views and lists."""
    import weakref
    from unittest.mock import patch
    import torch
    import torch.distributed as dist
    from torch.utils._python_dispatch import TorchDispatchMode
    from torch.utils._pytree import tree_leaves

    p, b, d = 32, 8, 64
    q, k, v = torch.zeros(b, d), torch.ones(b, d), torch.ones(b, d)
    inputs = {t.untyped_storage() for t in (q, k, v)}
    budget = 12 * b * 2 * d * q.element_size()

    class StorageCheck(TorchDispatchMode):
        def __init__(self):
            super().__init__()
            self.live = weakref.WeakKeyDictionary()

        def __torch_dispatch__(self, func, types, args=(), kwargs=None):
            result = func(*args, **(kwargs or {}))
            for t in tree_leaves(result):
                if isinstance(t, torch.Tensor):
                    storage = t.untyped_storage()
                    if storage not in inputs:
                        self.live[storage] = storage.nbytes()
            used = sum(self.live.values())
            assert used <= budget, (f"Streaming check: {used} live tensor bytes exceed {budget}. "
                                    "Merge each tile and release it instead of keeping the KV history.")
            return result

    # Identical tiles allow loopback with any valid packing convention.
    pending = {}
    class Request:
        def wait(self):
            return True

    def post(kind):
        def transfer(tensor, *args, **kwargs):
            pending[kind] = tensor
            if len(pending) == 2:
                pending["recv"].copy_(pending["send"])
                pending.clear()
            return Request()
        return transfer

    with patch.multiple(dist, get_world_size=lambda *a, **kw: p, get_rank=lambda *a, **kw: p-1,
                        isend=post("send"), irecv=post("recv")):
        solve = runpy.run_path(solution)["solve"]
        with StorageCheck():
            out, lse = solve(q, k, v)
    torch.testing.assert_close(out, torch.ones_like(v), atol=5e-5, rtol=5e-5)
    counts = torch.arange((p-1)*b + 1, p*b + 1, dtype=q.dtype)
    torch.testing.assert_close(lse, counts.log(), atol=5e-5, rtol=5e-5)
```

### Hints
- On hop h the tile belongs to (r − h) mod P. Skip arithmetic on future tiles, but never skip a required send or receive.
- Let M be the larger of the old maximum m and the current tile maximum. Multiply each old sum by exp(m − M) and exponentiate the incoming scores relative to M.
- Processing the diagonal block first guarantees at least one visible score in every row. This avoids subtracting negative infinity from itself.

### Editorial
After any prefix of tiles, mass is the sum of exponentials of all visible scores shifted by the running maximum. The numerator uses the same weights. Changing the shift from m to M multiplies both by exp(m − M), preserving their ratio. Divide once at the end. A rank stores a constant number of KV buffers, B² scores and B rows of accumulators, independent of P for fixed B.

Each rank sends `(P - 1) * B * (D + E) * 2` bytes, or **1.75 MiB** here, and receives the same amount. Rank 0 uses only its triangular tile. Rank P − 1 also processes P − 1 full tiles. Equal network traffic can therefore coexist with uneven computation. As an extension, pair early and late sub-blocks on each rank and derive a mask from explicit global positions.

## Can you split heads instead of moving keys?
id: dist_ulysses_study
minutes: 7
summary: Exchange a sequence split for a head split, compute attention locally and compare the traffic with a ring.
concepts: context parallelism, multi-head attention, all-to-all, communication volume

Ring attention keeps the sequence split and moves keys and values past every query. There is another way. Attention mixes **positions** but never mixes **heads**. If one rank has all positions of a head, it can compute that head alone.

This method is known as **Ulysses** sequence parallelism.

#### Follow four tokens and two heads

Two ranks each hold two tokens. A cell names a token and a head.

| | Before | After the exchange |
|---|---|---|
| Rank 0 | t0h0, t0h1, t1h0, t1h1 | t0h0, t1h0, t2h0, t3h0 |
| Rank 1 | t2h0, t2h1, t3h0, t3h1 | t0h1, t1h1, t2h1, t3h1 |

Each rank keeps half of its data and sends the other half. This is an **all-to-all**. Rank 0 can now compute causal attention for head 0 over all four tokens, with an ordinary mask. A second all-to-all returns the outputs to the ranks that own the tokens.

#### Get the order right

`dist.all_to_all_single` cuts a flat buffer into P equal parts. Part d goes to rank d. In a tensor of shape `[tokens, heads, width]`, the heads for one destination are **not** contiguous, so move the head axis to the front before you flatten it.

On the way back the tokens for one destination have to be contiguous. Which axis belongs in front now?

A wrong order often keeps all shapes valid. Test it with values that encode their token and head, such as `10 × token + head`.

#### Compare the traffic

Count tensors of B tokens with H heads of width D, so `N = B × H × D` numbers. Each rank starts with one such tensor for q, k and v.

| Method | Sent per rank | For P = 8 |
|---|---|---|
| Ring | keys and values, P − 1 times | 14 N |
| All-to-all | q, k, v and the output, once each, of which (P − 1) / P leaves the rank | 3.5 N |

The all-to-all sends less, but it has limits. You need at least P heads to split. Every rank sends to every other rank, which is hard on a slow network. And one rank must handle all the scores of a head, unless its attention kernel works in tiles.

The ring talks only to neighbors, works with a single head and can overlap each transfer with compute. Some systems use both, with the all-to-all inside a host and a ring between hosts.

## Quiz · What crosses in the exchange?
id: dist_ulysses_quiz
difficulty: medium
minutes: 2
summary: Count the shapes and traffic when a sequence split becomes a head split.
concepts: all-to-all, multi-head attention, communication volume

Four ranks hold 256 tokens each. A model has 8 heads. You exchange the sequence split for a head split.

### Blanks
After the exchange each rank has [[2]] heads.

It has [[1024]] tokens for each of them.

A rank keeps part of its own data. It sends [[75]] percent of each tensor to other ranks.

### Hints
- The number of token-head pairs per rank does not change.

### Explanation
Each rank had 256 × 8 = 2048 pairs of token and head. Afterwards it has 1024 × 2, the same number. One quarter of its data was already in the right place. The other three quarters go to the three other ranks.

## Swap a sequence split for a head split
id: dist_ulysses
difficulty: hard
minutes: 45
summary: Compute multi-head causal attention on a split sequence with two all-to-all exchanges.
concepts: context parallelism, multi-head attention, all-to-all, tensor layouts

The sequence is split across ranks. Rank r holds tokens `r × B` to `(r + 1) × B - 1`. Compute exact causal attention without a ring.

#### Input

`q`, `k` and `v` are float32 tensors of shape `[B, H, D]` for B local tokens, H heads and width D. All ranks have the same shapes. H is a multiple of the number of ranks P, and every tensor already contains all H heads.

#### Steps

1. Exchange q, k and v **together** in one `dist.all_to_all_single` of 3·B·H·D elements. Afterwards rank r holds heads `r × H / P` to `(r + 1) × H / P - 1` for all P·B tokens.
2. For each head, compute `softmax(q @ k.T / sqrt(D)) @ v`. Token i sees tokens 0 to i of the **whole** sequence.
3. Return the results to the owners of the tokens with a second `dist.all_to_all_single` of B·H·D elements.

Use no other communication and do not change the inputs.

#### Output

Return this rank's `out` with shape `[B, H, D]`, with heads in their original order.

With B = 1, H = 2, D = 1 and two ranks, let every query be 0, so all visible tokens get equal weight. If rank 0 has values `[2, 10]` for its two heads and rank 1 has `[4, 30]`, rank 0 returns `[2, 10]` and rank 1 returns `[3, 20]`.

**Submit** checks two and three processes.

### Starter
```python
import torch
import torch.distributed as dist


def solve(q, k, v):
    p = dist.get_world_size()
    B, H, D = q.shape
    # Heads to the front, exchange, attend, tokens to the front, exchange.
    return torch.zeros_like(q)
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(q, k, v):
    p = dist.get_world_size()
    B, H, D = q.shape
    # [3, B, H, D] -> [P, 3, H/P, B, D]: part d holds the heads of rank d.
    packed = torch.stack((q, k, v)).view(3, B, p, H // p, D).permute(2, 0, 3, 1, 4).contiguous()
    received = torch.empty_like(packed)
    dist.all_to_all_single(received, packed)
    # [P, 3, H/P, B, D] -> [3, H/P, P * B, D]: join the token blocks in rank order.
    q, k, v = received.permute(1, 2, 0, 3, 4).reshape(3, H // p, p * B, D)
    scores = q @ k.transpose(-1, -2) / D**0.5
    future = torch.ones(p * B, p * B, dtype=torch.bool, device=q.device).triu(1)
    out = scores.masked_fill(future, -torch.inf).softmax(-1) @ v
    # [H/P, P * B, D] -> [P, H/P, B, D]: part d holds the tokens of rank d.
    parts = out.view(H // p, p, B, D).transpose(0, 1).contiguous()
    result = torch.empty_like(parts)
    dist.all_to_all_single(result, parts)
    return result.reshape(H, B, D).transpose(0, 1).contiguous()
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    import torch
    cases = []
    # Equal weights: every output is the mean of the visible values of its own head.
    v = torch.arange(p, dtype=torch.float32)[:, None, None] + 100 * torch.arange(p)[None, :, None]
    cases.append((torch.zeros_like(v), torch.zeros_like(v), v))
    for b, h, d in [(3, p, 2), (2, 2*p, 5), (4, 3*p, 1)]:
        gen = torch.Generator().manual_seed(811 + d)
        cases.append(tuple(torch.randn(p*b, h, d, generator=gen) * s for s in (2, 2, 1)))
    for q, k, v in cases:
        n, h, d = q.shape
        full = torch.nn.functional.scaled_dot_product_attention(
            *(t.transpose(0, 1) for t in (q, k, v)), is_causal=True).transpose(0, 1)
        mine = [t.chunk(p)[rank].clone() for t in (q, k, v)]
        before = [t.clone() for t in mine]
        trace.clear()
        got = solve(*mine)
        size = n // p * h * d
        expected = [("all_to_all_single", 3 * size), ("all_to_all_single", size)]
        assert trace == expected, f"Pack q, k and v, then return the output. Expected {expected}, got {trace}"
        assert all(torch.equal(a, b) for a, b in zip(before, mine)), "Do not change q, k or v."
        assert got.shape == mine[0].shape, f"Expected shape {tuple(mine[0].shape)}, got {tuple(got.shape)}"
        torch.testing.assert_close(got, full.chunk(p)[rank], atol=2e-5, rtol=2e-5)
```

### Hints
- Split the head axis into `[P, H / P]` and move the P axis to the front. Do the same with the token axis on the way back.
- `permute` changes only the view. Call `.contiguous()` before you pass a buffer to a collective.
- If the shapes are right and the values are wrong, set q to zero and use values that name their token and head. Then print what each rank receives.

### Editorial
Both exchanges follow the same pattern. Put the destination rank on the first axis, make the buffer contiguous, exchange, and read the first axis as the **source** rank. After the first exchange, the source blocks are blocks of tokens. After the second, they are blocks of heads.

Calling `view` where you need `permute` is the typical bug. The number of elements is right and the program runs, but tokens and heads are mixed up.

The mask is the ordinary causal mask, because each rank sees whole sequences. This also means you can use any fast single-GPU attention kernel, such as `scaled_dot_product_attention`, without changes. Ring attention needs its own running softmax.

Each rank here computes `H / P` score matrices of `(P × B)²` entries. With a tiled kernel, those scores never exist in memory all at once.

# Checkpoint · Choose a layout
Mix ideas from every chapter before you start the capstone. Match problems to methods, then design a layout of your own.

## Which layout solves your problem?
id: dist_choose_study
minutes: 8
summary: Compare six ways to split training by what they divide, what they send and when to use them.
concepts: parallelism strategies, communication patterns, memory, system design

You have now built six ways to divide a training job. Each one splits something different, and that decides what must travel.

| Layout | What is split | What travels | Use it when |
|---|---|---|---|
| [Data parallel](#/gym/distributed-gpu/dist_ddp) | Examples | Every gradient, once per step | The model fits on one GPU |
| [Fully sharded](#/gym/distributed-gpu/dist_fsdp) | Examples, and storage of all model state | Weights before each layer, gradients after it | Model state does not fit, but one layer does |
| [Tensor parallel](#/gym/distributed-gpu/dist_mlp) | The weights within a layer | Activations, several times per layer | Layers are large and links are fast |
| [Pipeline](#/gym/distributed-gpu/dist_pipeline) | Layers | Activations at each stage boundary | Links between hosts are slow |
| [Ring attention](#/gym/distributed-gpu/dist_ring_attention) | Positions in a sequence | Keys and values | One sequence does not fit |
| [Head exchange](#/gym/distributed-gpu/dist_ulysses) | Positions, then heads | Queries, keys, values and outputs, once each | One sequence does not fit and there are enough heads |

[Expert routing](#/gym/distributed-gpu/dist_moe) adds one more pattern. It splits a layer by expert and sends tokens with an all-to-all.

#### Decide in this order

1. **Does it fit?** Add up weights, gradients, optimizer state, activations and temporary buffers for one GPU. If everything fits, start with data parallelism.
2. **What is too large?** If it is the stored state, shard it. If it is a single layer, split the layer. If it is the sequence, split the positions.
3. **Which link carries the most traffic?** Put tensor parallel groups inside a host. Let stage boundaries or gradient sums cross between hosts.
4. **What limits the speed now?** Measure it. Then change one thing.

#### Work through a case

A model has 10 billion parameters. Weights and gradients use 2 bytes each per parameter, and AdamW keeps two 4-byte moments. That is 12 bytes per parameter, or **120 GB** of state. You have two hosts with four 48 GB GPUs each.

One GPU cannot hold a replica. Four can, at `120 / 4 = 30` GB each, which leaves 18 GB for activations and buffers. So use tensor parallelism across the four GPUs of each host, and data parallelism between the two hosts.

Now count the traffic between hosts. Each GPU sums the gradients of its own quarter of the model with one partner on the other host. That is 2.5 billion values, or 5 GB, once per step. The frequent activation sums stay inside a host.

**Try a variation.** If activations need 25 GB per GPU, the plan no longer fits. You could use a smaller batch, [recompute activations](#/gym/distributed-gpu/dist_recompute) during backward, or spread one replica over all eight GPUs at 15 GB of state each. Which would you measure first?

## Quiz · Match the symptom to the exchange
id: dist_choose_quiz
difficulty: hard
minutes: 3
summary: Diagnose six problems from different chapters and choose the communication that fixes each one.
concepts: collectives, debugging, parallelism strategies

Each row describes a different training job. Choose the exchange that fixes it. Two options are unused.

### Match
| Situation | Exchange |
|---|---|
| Replicas apply identical averaged gradients, yet their weights differ by a constant from step one. | Broadcast the weights from one rank before training. |
| Each rank stores one slice of the weights and has a gradient for all of them from its own batch. | Reduce-scatter the gradients with SUM. |
| Each rank holds different rows of a weight matrix and computes a partial output for the same tokens. | All-reduce the output with SUM and do not divide. |
| Vocabulary slices are normalized separately and their probabilities add up to 4 on four ranks. | All-reduce a MAX, then a SUM of shifted exponentials. |
| Tokens on every rank need experts that live on other ranks. | Exchange counts, then use all-to-all. |
| One stage has the activations that the next group of layers needs. | Send them to a single neighbor. |
| | All-gather the full gradient on every rank, then average the weights. |
| | All-reduce the output and divide by the number of ranks. |

### Hints
- Ask who has the missing data and who needs it. Is it everyone, one owner or one neighbor?
- Divide only when the ranks computed the same quantity from different examples.

### Explanation
Averaging gradients moves every replica by the same amount, so it can never close a gap in the starting weights. A broadcast can. With sharded weights, each owner needs the summed gradient for its own slice, which is a reduce-scatter. Partial products are terms of one sum, so they need no division. A softmax needs one shared peak and one shared denominator. Expert traffic differs for every pair of ranks, so it needs counts and an all-to-all. Pipeline stages talk only to their neighbors.

## Design a layout for sixteen GPUs
id: dist_design
difficulty: hard
minutes: 25
summary: Choose a layout, estimate its memory and decide what crosses the slow link.
concepts: system design, tensor parallelism, pipeline parallelism, memory budgeting, topology
words: 120-400
pass_score: 0.75

You are asked to train a model with 40 billion parameters.

- Weights and gradients use 2 bytes each per parameter. AdamW keeps two 4-byte moments per parameter.
- You have two hosts with eight GPUs each. Every GPU has 80 GB of memory.
- Links inside a host are much faster than the link between the hosts.
- Assume 15 GB per GPU for activations and temporary buffers.

Propose a layout for all sixteen GPUs. In your answer

1. calculate the total model state and the state per GPU
2. say which ranks form each kind of group and where you place them
3. name the traffic that crosses between the hosts
4. describe one other layout and explain why you did not choose it
5. say what you would measure first and what result would change your mind.

More than one layout is reasonable. Show the arithmetic behind yours.

### Rubric
1. Calculates about 480 GB of model state from 12 bytes per parameter and shows that it does not fit on one 80 GB GPU.
2. Proposes a layout that uses all sixteen GPUs and gives a correct state per GPU for it, such as 60 GB for two replicas of eight shards or 30 GB for sixteen shards.
3. Checks the total, including the 15 GB for activations and buffers, against 80 GB.
4. Places the groups with frequent traffic, such as tensor parallel groups, inside one host.
5. Names what crosses between hosts in the proposed layout, such as gradients once per step or activations at a stage boundary.
6. Compares the choice with a second layout using memory, traffic or idle time.
7. Names a specific measurement and a result that would change the decision.

### Hints
- Start with bytes per parameter. How many GPUs does one replica need at the very least?
- Eight GPUs per host is a natural size for a group with frequent traffic.

### Explanation
The state is `40 × 10⁹ × 12 bytes = 480 GB`, and each GPU has `80 - 15 = 65` GB to spare for it. One replica therefore needs at least eight GPUs.

**One good answer.** Use tensor parallelism across the eight GPUs of each host and data parallelism between the two hosts. Each GPU holds `480 / 8 = 60` GB of state and reaches 75 GB with activations and buffers. That fits, with 5 GB to spare. The frequent activation sums stay inside a host. Between hosts, each GPU sums the gradients of its 5 billion parameters with one partner. That is a 10 GB tensor per GPU, once per step.

**An alternative.** Use the same groups of eight, but make the two hosts two pipeline stages. Each GPU holds 30 GB, which leaves far more room. Only the activations and gradients at one boundary cross between hosts. In exchange, two stages with M microbatches are idle for `1 / (M + 1)` of the time, and there is a single replica. Fully sharded training over sixteen GPUs also stores 30 GB each, but moves weights and gradients between hosts for every layer.

**What to measure first.** Record the peak memory of one real step, because 5 GB is a thin margin. If the peak goes above 80 GB, move to the pipeline layout or recompute activations. Next, compare the time of the gradient sum between hosts with the time of a step. If that sum dominates, the pipeline layout becomes attractive for speed as well.

# Capstone · Train a distributed transformer
Build one decoder in seven milestones, from causal attention to profiling and recovery after a worker failure.

## Project brief · One block across many ranks
id: dist_transformer_study
minutes: 9
summary: Plan a tensor-parallel decoder block and trace one prediction from input features to vocabulary shards.
concepts: transformer training, tensor parallelism, attention heads, residual connections

Split the weights of a transformer block across workers and train **the same model** a single worker would train on the same tokens. Compare each rank’s final weight shard against the corresponding slice of the reference weights. Agreement on the initial loss alone cannot verify the updates.

Each milestone has a short study, a quiz and a coding task. Keep the starter function names. The project workspace brings your previous passing Python code into an untouched starter. You can also import your previous draft. Each file runs independently, so edits to an earlier step leave your later work intact. Save before switching devices. From step 4 onward you can download your Python project. Use the project history to restore local snapshots or compare a newer draft with a passing submission.

| Step | What you build | First thing to check |
|---|---|---|
| 1 | Causal attention, MLP and readout | Residuals agree across ranks |
| 2 | Mean token loss and backward pass | All seven gradient shards match |
| 3 | Clipping and sharded AdamW | The next step uses the updated state |
| 4 | Character language model | Loss falls and the model completes a prompt |
| 5 | Checkpoint and restart | The first update on a new rank count matches uninterrupted training |
| 6 | Profile the training loop | Throughput counts every target exactly once |
| 7 | Survive a failed worker | Replay from the latest intact generation agrees with uninterrupted training |

#### Read the model

Start with `x[B,T,D]`, a batch of B sequences with T token positions and D features. Assume a frozen input pipeline has already embedded tokens and positions. The target at each position is already the next token ID. There is no embedding update, dropout, bias, final normalization or trainable normalization parameter.

Each worker sees the **same** x. We split attention by head, the feed-forward network by hidden unit and the classifier by vocabulary column. This differs from the ring exercise, where workers held different positions of the sequence. Here one rank can compute its head for all positions locally.

```text
x ─┬─ norm → head → project ┐
   │                       SUM
   └──── residual ──────── (+) → u

u ─┬─ norm → local MLP ─────┐
   │                       SUM
   └──── residual ──────── (+) → z

z → classifier → vocabulary slice
```

Both sublayers use **pre-normalization**. Normalize each token's D features before entering the branch. Preserve the original unnormalized input for the residual.

#### Trace a head

Use one head per rank. If P = 2 and D = 8, each head is four features wide. A query and key with dot product 6 get score `6 / √4 = 3`. Scaling by √8 would silently change the attention distribution. Every head uses the same causal rule. Query i can see keys 0 through i.

Choose **Causal** and **Q0** below. Only one value can reach that query, even if another key has a much larger score. Now try Q4 and step through the tiles. Each head performs its own normalization over visible positions.

```widget
flash-attention mode=forward
```

#### Trace a residual

For one output coordinate, suppose x is 3 and two heads contribute 2 and −1 after projection. Sum the contributions first. The answer is `3 + (2 - 1) = 4`. Including x on each rank before SUM would give 7. With P ranks this mistake adds P copies of x.

The feed-forward branch repeats the pattern with its own weights. Each worker can emit its local vocabulary scores immediately after the second residual. The loss will need only a few summaries of those scores.

**Your debugging plan.** Start with a sequence of length one. Its attention weight must be 1. Then change a future input and check that earlier outputs stay fixed. Finally compare a two-rank run with the single-worker calculation for the same weights. The grader performs dense comparisons at each milestone using Gloo on CPUs.

## Quiz · Where does the residual belong?
id: dist_transformer_quiz
difficulty: medium
minutes: 2
summary: Predict the head scale, residual value and message size for a three-rank block.
concepts: attention scaling, tensor parallelism, residual connections

Three ranks share `x[2,5,12]`. Each owns one equal head. A query and a visible key have dot product 10. At one output coordinate, x is 4 and the projected head contributions are 3, −2 and 1.

### Blanks
The scaled attention score is [[5]].

The first residual at this coordinate is [[6]].

Each rank supplies [[120]] elements to the first SUM.

### Hints
- Divide model width by the number of heads. The local projection expands the head back to model width before communication.

### Explanation
The head width is 4, giving scale 1/2. The contributions sum to 2 and the residual adds 4 once. Each projection already has shape [2,5,12]. Reducing a 40-element head directly would add different features and lose the output projection.

## Milestone 1 · Build the tensor-parallel decoder
id: dist_transformer_forward
difficulty: hard
minutes: 40
summary: Implement one local attention head, two residuals and a vocabulary shard with exactly two reductions.
concepts: PyTorch, causal self-attention, tensor parallelism, pre-normalization

Implement `solve(x, w)` for the [capstone model](#/gym/distributed-gpu/dist_transformer_study). Return `(u, z, logits)`. Every worker gets the same float32 `x[B,T,D]`. With P ranks, H = D/P is the head width, K the local hidden width and J the local vocabulary width. All partitions are equal and contiguous in rank order.

| Local key in w | Shape | Role |
|---|---|---|
| `q`, `k`, `v` | [D,H] each | One head's projection columns |
| `o` | [H,D] | Corresponding output rows |
| `a` | [D,K] | Hidden columns |
| `b` | [K,D] | Matching output rows |
| `c` | [D,J] | Local classifier columns |

1. Normalize x over D with `F.layer_norm(x, (D,), eps=1e-5)`. Project into q, k and v. Compute scores `q @ k.transpose(-1,-2) / sqrt(H)`. Mask future keys with negative infinity, apply softmax over keys, multiply by v and project with `w["o"]`.
2. SUM the projected branch across ranks and add x once to form u.
3. Normalize u the same way. Compute `relu(norm(u) @ w["a"]) @ w["b"]`. SUM this branch and add u once to form z.
4. Return u and z of shape `[B,T,D]` and local `logits = z @ w["c"]` of shape `[B,T,J]`.

Use exactly two synchronous `dist.all_reduce` calls, each summing B·T·D elements. No gathers. Both residuals are replicated. For B = 2, T = 4, D = 8, J = 5, each SUM carries 64 elements and each rank keeps 40 logits.

**Project handoff.** Keep `attention` and `mlp` as differentiable local computations with no communication or residual addition inside them. Put the two reductions in `block`. The workspace reuses those helpers in milestone 2. The grader calls only `solve`.

### Starter
```python
import torch
import torch.distributed as dist
import torch.nn.functional as F


def attention(x, w):
    # Return just this head's projected contribution.
    return torch.zeros_like(x)


def mlp(u, w):
    # Return the local contribution from the hidden shard.
    return torch.zeros_like(u)


@torch.no_grad()
def block(x, w):
    # Reduce each branch before adding its residual.
    u = x
    z = u
    return u, z, z @ w["c"]


def solve(x, w):
    return block(x, w)
```

### Solution
```python
import torch
import torch.distributed as dist
import torch.nn.functional as F


def attention(x, w):
    a = F.layer_norm(x, (x.size(-1),))
    q, k, v = (a @ w[key] for key in ("q", "k", "v"))
    scores = (q @ k.transpose(-1, -2)) / q.size(-1)**0.5
    mask = torch.ones_like(scores, dtype=torch.bool).triu(1)
    probs = scores.masked_fill(mask, -torch.inf).softmax(-1)
    return (probs @ v) @ w["o"]


def mlp(u, w):
    a = F.layer_norm(u, (u.size(-1),))
    return F.relu(a @ w["a"]) @ w["b"]


@torch.no_grad()
def block(x, w):
    branch = attention(x, w)
    dist.all_reduce(branch)
    u = x + branch
    branch = mlp(u, w)
    dist.all_reduce(branch)
    z = u + branch
    return u, z, z @ w["c"]


def solve(x, w):
    return block(x, w)
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    shared = Path(__file__).resolve().parents[1] / "dist_transformer_forward" / "project.py"
    runpy.run_path(str(shared))["check_project"](solve, rank, p, trace, "forward")
```

```python file=project.py
"""Independent dense model. Only the local slices enter the learner's function."""
import torch
import torch.nn.functional as F


AXIS = {"q": 1, "k": 1, "v": 1, "o": 0, "a": 1, "b": 0, "c": 1}


def dense(x, w, heads):
    b, t, d = x.shape
    h = d // heads
    a = F.layer_norm(x, (d,))
    def project(name):
        return (a @ w[name]).reshape(b, t, heads, h).transpose(1, 2)
    q, k, v = [project(key) for key in ("q", "k", "v")]
    scores = q @ k.transpose(-1, -2) / h**0.5
    causal = torch.ones(t, t, dtype=torch.bool).triu(1)
    context = scores.masked_fill(causal, -torch.inf).softmax(-1) @ v
    u = x + context.transpose(1, 2).reshape(b, t, d) @ w["o"]
    z = u + F.relu(F.layer_norm(u, (d,)) @ w["a"]) @ w["b"]
    return u, z, z @ w["c"]


def check_project(solve, rank, p, trace, stage, stress=False):
    required = ["attention", "mlp", "block"]
    if stage != "forward":
        required.append("differentiate")
    for name in required:
        assert callable(solve.__globals__.get(name)), f"Keep {name} as a top-level helper for the next milestone."

    def shard(mapping):
        return {k: t.detach().chunk(p, dim=AXIS[k])[rank].contiguous().clone()
                for k, t in mapping.items()}

    def same(actual, expected, name):
        assert isinstance(actual, torch.Tensor), f"{name} must be a tensor"
        torch.testing.assert_close(actual, expected, atol=3e-5, rtol=6e-5,
                                   msg=lambda detail: f"{name} on rank {rank}: {detail}")

    def state(actual, expected, name):
        assert isinstance(actual, dict) and actual.keys() == AXIS.keys(), f"{name} needs all seven shards"
        for key, ref in shard(expected).items():
            same(actual[key], ref, f"{name}[{key}]")
            assert not actual[key].requires_grad, f"Detach {name}[{key}] before returning it"

    cases = [(2, 4, 4, 6, 5), (1, 1, 3, 5, 4), (2, 5, 2, 7, 3)]
    if stress:
        cases.append(cases[0])
    for case, (batch, t, h, hidden, width) in enumerate(cases):
        gen = torch.Generator().manual_seed(611 + case % 3)
        d, n = p * h, batch * t
        shapes = {key: (d, d) for key in ("q", "k", "v", "o")}
        shapes.update(a=(d, p*hidden), b=(p*hidden, d), c=(d, p*width))
        w = {key: torch.nn.Parameter(torch.randn(shape, generator=gen) / shape[0]**0.5)
             for key, shape in shapes.items()}
        if case == 3:
            # A common offset leaves probabilities unchanged but can overflow exp.
            with torch.no_grad():
                w["c"][0, :] += 100.
        local = shard(w)
        lr = 0.003
        if stage == "train":
            opt = torch.optim.AdamW(list(w.values()), lr=lr, weight_decay=0.01, foreach=False)
            m = {k: torch.zeros_like(a) for k, a in local.items()}
            v = {k: torch.zeros_like(a) for k, a in local.items()}
        for step in range(1, 4 if stage == "train" else 2):
            x = torch.randn(batch, t, d, generator=gen)
            labels = torch.randint(p*width, (batch, t), generator=gen)
            if case == 2:
                labels.remainder_(width)  # most ranks own no target
            if n > 1:
                labels[0, 1] = -100  # Later tokens still attend to this input.
            u, z, logits = dense(x, w, p)
            schedule = [("SUM", n*d)] * 2
            trace.clear()
            if stage == "forward":
                out_u, out_z, local_logits = solve(x.clone(), local)
                assert trace == schedule, f"Expected two residual reductions {schedule}, got {trace}"
                same(out_u, u.detach(), "Attention residual")
                same(out_z, z.detach(), "MLP residual")
                same(local_logits, logits.detach().chunk(p, -1)[rank], "Vocabulary slice")
                continue

            schedule += [("MAX", n), ("SUM", 2*n), ("SUM", n*d), ("SUM", n*d)]
            if stage == "train":
                opt.zero_grad(set_to_none=True)
            loss = F.cross_entropy(logits.flatten(0, 1), labels.flatten(), ignore_index=-100)
            loss.backward()
            if stage == "backward":
                value, grads = solve(x.clone(), local, labels.clone())
                assert trace == schedule, f"Check loss and backward reductions. Expected {schedule}, got {trace}"
                same(value, loss.detach(), "Mean token loss")
                state(grads, {k: a.grad for k, a in w.items()}, "Gradient")
                continue

            limit = [0.15, 100., 0.4][step-1]
            norm = torch.nn.utils.clip_grad_norm_(list(w.values()), limit)
            opt.step()
            value, found, local, m, v = solve(x.clone(), local, labels.clone(), m, v, step, lr, limit)
            schedule.append(("SUM", 1))
            assert trace == schedule, f"Step {step}: expected {schedule}, got {trace}"
            same(value, loss.detach(), f"Step {step} loss before update")
            same(found, norm, f"Step {step} norm before clipping")
            state(m, {k: opt.state[a]["exp_avg"] for k, a in w.items()}, f"Step {step} m")
            state(v, {k: opt.state[a]["exp_avg_sq"] for k, a in w.items()}, f"Step {step} v")
            state(local, w, f"Step {step} weights")
```

### Hints
- Use the last two axes for the score matrix. An upper triangular mask with diagonal 1 excludes only future positions.
- Both local branches end at width D. A SUM mutates its buffer, so keep the residual in a separate tensor.
- If only logits fail, check whether you accidentally normalized z or applied softmax. The next milestone needs raw local scores.

### Editorial
The dense attention output concatenates the heads and multiplies by a matrix. Partition that matrix by rows. Its product becomes the sum of `head_r @ o_r`, so no worker needs the concatenated heads. The ReLU branch uses the same decomposition along its hidden dimension. The classifier splits the output dimension instead, so each column already contains a full dot product.

For one-token sequences every head returns its sole value. Any sensitivity to q or k in that case points to an attention bug. For longer sequences compare the first residual before investigating the MLP. Save the three helpers for [milestone 2](#/gym/distributed-gpu/dist_transformer_backward).

## Project lab · Follow a gradient across the shards
id: dist_transformer_grad_study
minutes: 8
summary: Reconstruct a global loss from local scores and derive the two activation gradients that need a SUM.
concepts: vocabulary parallelism, cross-entropy, residual gradients, recomputation

The block now produces one vocabulary slice per worker. Every position has **one** target across the whole vocabulary. How can we compute its loss without moving all the logits? And how does a class on rank 1 train an attention head on rank 0?

#### Trace one target

Two ranks each own two classes. The target is global class 2. The four logits are `[0, 0, log(2), 0]`. After reducing the row maximum log(2) and subtracting it everywhere, the unnormalized weights are `[0.5, 0.5, 1, 0.5]`.

| Owner | Mass | Selected shifted logit | Local probabilities |
|---|---|---|---|
| 0 | 1 | 0 | 0.2, 0.2 |
| 1 | 1.5 | 0 | 0.4, 0.2 |

The two zeros in the middle column have different meanings. Rank 0 owns no target. Rank 1 owns the winning score, whose shifted value is zero. A packed SUM gives mass 2.5 and selected score 0. The loss is `log(2.5) - 0`. For this one valid token the derivatives of the logits are `[0.2, 0.2, -0.6, 0.2]`.

Try target 3. The mass stays fixed. The selected score becomes −log(2), so the loss rises to log(5). An implementation that always assumes the winner is correct misses this change.

#### Cross the vocabulary boundary

Call the logit derivative G. Flatten batch and time into rows. Each local classifier gradient is `z.T @ G`. Every class also contributes to the same residual stream, so compute `G @ c.T` locally and SUM to obtain dZ.

#### Cross the residual boundary

The second residual is `z = u + Σ mlp_r(u)`. Each rank has the full dZ. Use it as the upstream gradient of the local MLP. That gives complete gradients for a and b and a **partial** gradient for u. SUM the partials, then add dZ for the identity path.

For one coordinate, if dZ is 3 and the two MLP branches contribute 4 and −2, the correct dU is 5. Adding the identity before the reduction would give 8. This is the same residual bug from forward, now running in reverse.

Each attention head receives the full dU. Its q, k, v and o gradients are local. We stop at the frozen inputs, so we do not need dX.

#### Separate the local graphs

One implementation runs `block` without a tape, then recomputes each branch with gradients enabled. Make a fresh leaf with `u.detach().requires_grad_()` and similarly enable the local weight tensors. For a branch returning a tensor y, use `torch.autograd.grad(y, inputs, grad_outputs=upstream)`. That computes the gradient of the scalar product of y with the supplied upstream tensor. It includes the derivative of layer normalization.

You choose where the two gradient SUMs occur. The grader checks them, so simply calling backward on a rank's local cross-entropy will not work.

## Quiz · Where is a SUM missing?
id: dist_transformer_grad_quiz
difficulty: hard
minutes: 2
summary: Localize a missing gradient reduction using the first parameter family that disagrees.
concepts: gradient synchronization, debugging, residual connections

A two-rank run matches the dense loss. Every local classifier and MLP weight gradient is correct. Only the attention parameters disagree. At one coordinate, dZ = 2 and the local MLP contributions to dU are 5 and −1. The ranks use 7 and 1 as the upstream gradients for their attention heads. What is the fix?

### Choices
- [ ] Average the classifier weight gradients between the two vocabulary shards.
- [x] SUM the MLP input contributions, then add dZ once to get 6 on both workers.
- [ ] SUM the two observed upstream gradients to get 8 on both workers.
- [ ] Average the observed gradients to get 4 because the ranks share a batch.

### Hints
- Which path from u to z is already replicated? Separate it from the local MLP derivatives.

### Explanation
Each worker included its own MLP contribution and one copy of dZ. The branch sum is 4 and the identity path contributes 2 once. Summing the observed gradients would double the identity. Averaging them would halve the contributions from different hidden units.

## Milestone 2 · Backpropagate a sharded token loss
id: dist_transformer_backward
difficulty: hard
minutes: 50
summary: Train all seven parameter shards from shared labels using a stable loss and two activation-gradient reductions.
concepts: vocabulary parallelism, cross-entropy, PyTorch autograd, activation recomputation

Reuse the three functions from [milestone 1](#/gym/distributed-gpu/dist_transformer_forward). Implement `differentiate(x, w, targets)` and return `(loss, grads)` through `solve`. Inputs and the model are unchanged. The input weights arrive without gradient tracking. Enable it on local leaves as needed.

The replicated int64 `targets[B,T]` already correspond to the logits at the same positions. Rank r owns classes `[r × J, (r + 1) × J)`. A target of −100 contributes zero loss and zero logit derivative. It does not remove that position from the attention context. There is at least one valid target globally.

Compute mean cross-entropy over valid positions with no smoothing. Return a scalar tensor loss and a dictionary with all seven **detached** local gradients in the same shapes and keys as w. Do not average across ranks. With a single visible token the q and k gradients should be zero, even if the value gradient is nonzero.

#### Communication contract

Use only synchronous `dist.all_reduce` calls in the following order. N = B × T. The denominator of the mean is the replicated valid count, so there is no count collective.

| Calls | Operation | Elements per call |
|---|---|---|
| 1–2 | SUM each forward branch | N × D |
| 3 | MAX over vocabulary | N |
| 4 | SUM mass and selected shifted score together | 2N |
| 5 | SUM classifier contributions to dZ | N × D |
| 6 | SUM MLP contributions to dU before the residual | N × D |

Use a causal mask, both pre-normalizations and both residuals exactly as in milestone 1. Keep vocabulary scores and weight gradients sharded. See the [worked derivative](#/gym/distributed-gpu/dist_transformer_grad_study) if the loss agrees but earlier gradients fail.

### Starter
```python
import torch
import torch.distributed as dist
import torch.nn.functional as F

# Project import: attention, mlp and block from milestone 1.


def differentiate(x, w, targets):
    # u, z, logits = block(x, w)
    # 1. Compute the mean loss and local logit derivative.
    # 2. Form grads["c"] and synchronize dz.
    # 3. Recompute the MLP, synchronize its du and add dz.
    # 4. Differentiate the attention branch with that du.
    return x.new_zeros(()), {k: torch.zeros_like(t) for k, t in w.items()}


def solve(x, w, targets):
    return differentiate(x, w, targets)
```

### Solution
```python
import torch
import torch.distributed as dist
import torch.nn.functional as F


def attention(x, w):
    a = F.layer_norm(x, (x.size(-1),))
    q, k, v = (a @ w[key] for key in ("q", "k", "v"))
    scores = (q @ k.transpose(-1, -2)) / q.size(-1)**0.5
    mask = torch.ones_like(scores, dtype=torch.bool).triu(1)
    probs = scores.masked_fill(mask, -torch.inf).softmax(-1)
    return (probs @ v) @ w["o"]


def mlp(u, w):
    a = F.layer_norm(u, (u.size(-1),))
    return F.relu(a @ w["a"]) @ w["b"]


@torch.no_grad()
def block(x, w):
    branch = attention(x, w)
    dist.all_reduce(branch)
    u = x + branch
    branch = mlp(u, w)
    dist.all_reduce(branch)
    z = u + branch
    return u, z, z @ w["c"]


def differentiate(x, w, targets):
    u, z, logits = block(x, w)
    peak = logits.amax(-1)
    dist.all_reduce(peak, op=dist.ReduceOp.MAX)
    shifted = logits - peak.unsqueeze(-1)
    width = logits.size(-1)
    ids = dist.get_rank() * width + torch.arange(width, device=x.device)
    hit = targets.unsqueeze(-1) == ids
    exp = shifted.exp()
    stats = torch.stack([exp.sum(-1), (shifted * hit).sum(-1)])
    dist.all_reduce(stats)
    denom, selected = stats
    valid = targets != -100
    count = valid.sum()
    loss = ((denom.log() - selected) * valid).sum() / count
    dlogits = (exp / denom.unsqueeze(-1) - hit.float()) * valid.unsqueeze(-1) / count

    grads = {"c": z.flatten(0, 1).T @ dlogits.flatten(0, 1)}
    dz = dlogits @ w["c"].T
    dist.all_reduce(dz)

    leaves = {name: t.detach().requires_grad_() for name, t in w.items()}
    u = u.detach().requires_grad_()
    du, grads["a"], grads["b"] = torch.autograd.grad(
        mlp(u, leaves), (u, leaves["a"], leaves["b"]), dz)
    du = du.contiguous()
    dist.all_reduce(du)
    du = du + dz
    names = ("q", "k", "v", "o")
    values = torch.autograd.grad(attention(x, leaves), [leaves[k] for k in names], du)
    grads.update(zip(names, values))
    return loss, grads


def solve(x, w, targets):
    return differentiate(x, w, targets)
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    shared = Path(__file__).resolve().parents[1] / "dist_transformer_forward" / "project.py"
    runpy.run_path(str(shared))["check_project"](solve, rank, p, trace, "backward", stress=True)
```

### Hints
- Compare each target with the global class IDs on this worker. Multiply the local shifted scores by that mask. Sum over the local class dimension, then pack the result with the local mass.
- The derivative of mean cross-entropy is probability minus the target indicator, masked and divided by the valid count. A rank with no correct labels still contributes probability mass.
- Use the local classifier transpose to propagate into z. For the MLP, include u among the differentiable inputs. Only its branch derivative crosses the network. The raw activation u must be normalized again inside the differentiable branch.

### Editorial
All workers use the same shifted denominator. The selected shifted score enters the global loss exactly once, on its owner. Subtracting the indicator from probabilities before masking gives the correct derivative even on a rank with no labels. Only valid positions contribute to the mean.

Local matrix products give all seven weight gradients. Two SUMs reconnect the split computations where separate classes or hidden units depend on a shared input. A third would be necessary for the input gradient if earlier layers were trainable. The reference recomputes two local branches to avoid differentiating through the communication calls. Carry `differentiate` and its three helpers into [milestone 3](#/gym/distributed-gpu/dist_transformer_train).

## Project lab · Budget and verify a training step
id: dist_transformer_step_study
minutes: 7
summary: Count the bytes in seven reductions, estimate optimizer memory and design a three-step correctness check.
concepts: sharded AdamW, gradient clipping, communication volume, performance engineering

The seven parameter gradients are ready. Each rank owns different parameters, so adding gradients by local index would mix unrelated weights. To clip the model as a whole we only need one more number from each rank.

#### Clip once across the entire model

Sum the squared entries of **all seven** gradients on a rank. SUM those scalar results across workers and take the square root. If the two contributions are 9 and 16, the global norm is 5. With a limit of 1 every owner multiplies its gradients by approximately 0.2.

AdamW uses the clipped gradients to update each shard's raw first and second moments. The owner also updates the weights. The next forward pass can begin directly with these new shards.

#### Count persistent state

Use B = 2, T = 4, D = 8 and P = 2. Each rank has head width H = 4, MLP width K = 6 and vocabulary width J = 5.

| Local weights | Entries |
|---|---|
| q, k, v and o | 4 × 8 × 4 = 128 |
| a and b | 2 × 8 × 6 = 96 |
| c | 8 × 5 = 40 |

Each owner keeps 264 weights plus 528 moment entries. At four bytes per entry this is **3168 bytes per rank** between steps. Gradients, activations and temporary tensors add to peak memory.

#### Count communication

There are four activation SUMs, one row MAX, one packed row SUM and one scalar SUM. With N = B × T, each rank supplies `4 × N × D + 3 × N + 1` elements across the seven calls.

Run this model. Change T from 4 to 8. Which costs grow with the number of tokens? For a second experiment, set T back to 4 and vocabulary size to 12 so all widths divide evenly. Compare two and four ranks with those dimensions fixed.

```python
B, T, D, P = 2, 4, 8, 2
hidden, vocab = 12, 10
N = B*T
local = (4*D*D + 2*D*hidden + D*vocab) // P
payload = 4*N*D + 3*N + 1
print("persistent bytes", 12*local)
print("input bytes", 4*payload)
print("ring bytes sent", 4*payload*2*(P-1)/P)
print("ring rounds", 7*2*(P-1))
```

The reduction sizes are independent of vocabulary width. For two ranks the 281 input elements occupy 1124 bytes. An ideal equal-chunk ring sends that many bytes per rank, while four ranks would send 1686 bytes each. This is a bandwidth model that permits fractional chunks. It does not predict the actual algorithm used for the scalar reduction.

#### Know what a passing step proves

Use the loss **before** the update to verify forward. Compare the global norm before clipping, then raw moments and updated weights on every owner. Repeat on different inputs. A matching first update can hide an incorrect constant gradient scale because the ratio of first and second moments largely cancels it. Checking the unclipped norm and moment buffers exposes that bug.

## Quiz · Account for one optimizer step
id: dist_transformer_step_quiz
difficulty: hard
minutes: 2
summary: Audit communication and state for a different transformer configuration.
concepts: collective costs, memory accounting, AdamW

Four ranks train a block with B = 1, T = 3, D = 8. Each worker owns head width H = 2, MLP width K = 4 and vocabulary width J = 3. Use float32 weights and two float32 moment buffers.

### Blanks
The number of parameter entries per rank is [[152]].

Persistent weights and moments occupy [[1824]] bytes per rank.

The number of input elements per rank across all seven reductions is [[106]].

### Hints
- Count four head projections, two MLP matrices and a classifier. Each parameter occupies three persistent float32 slots.
- For the reductions, add four activation tensors, three row vectors and one scalar.

### Explanation
Each rank holds 64 attention, 64 MLP and 24 classifier entries. Multiplying 152 by 12 gives 1824 bytes. The reduction inputs total 4 × 3 × 8 + 3 × 3 + 1 = 106 elements. This last number counts buffers before any choice of network algorithm.

## Milestone 3 · Train the distributed transformer
id: dist_transformer_train
difficulty: hard
minutes: 45
summary: Complete a three-step training run with distributed attention, vocabulary loss, global clipping and sharded AdamW.
concepts: end-to-end training, tensor parallelism, gradient clipping, sharded optimizer, distributed correctness

Implement **one** training step. The grader calls it three times, carrying your updated weights and moments into each new batch. Start with the helpers from [milestone 2](#/gym/distributed-gpu/dist_transformer_backward). The [block specification](#/gym/distributed-gpu/dist_transformer_forward) and the [communication budget](#/gym/distributed-gpu/dist_transformer_step_study) apply throughout.

#### Inputs and result

`x, w, targets` follow milestone 2. The dictionaries `m` and `v` have the same seven keys and local shapes as w. They start at zero. `step` is one-based. `lr` and `limit` are positive scalars.

Return `(loss, norm, new_w, new_m, new_v)`. Both loss and norm are zero-dimensional tensors measured **before** the update. The norm is measured before clipping. Return detached state dictionaries on the original owners.

1. Compute the distributed mean token loss and all seven gradients using the six reductions from milestone 2.
2. Use one additional synchronous scalar SUM to measure the global L2 norm over all parameters. Multiply each local gradient by `min(1, limit / (norm + 1e-6))`. Do not average gradients across tensor-parallel workers.
3. Update the raw moments with β₁ = 0.9 and β₂ = 0.999. Divide each by `1 - beta**step` for the update only. Apply `new_w = (1 - lr × 0.01) × w - lr × m_hat / (sqrt(v_hat) + 1e-8)`. Use these settings for all seven weights.

Keep parameters, moments and vocabulary columns sharded throughout. No other communication is needed. Use float32 and the standard `torch.distributed` calls directly.

#### Acceptance test

The grader compares your trajectory with a dense PyTorch model trained by AdamW. It checks the collective sequence, loss, unclipped norm, both moment dictionaries and every updated weight on each rank. The clipping limit changes between steps. Cases include a one-token sequence, ignored labels and an entire vocabulary shard with no selected targets. **Submit** checks two and three Gloo processes.

#### Optional · Try it on two GPUs

If **Run on** offers **Cloud 2 × T4**, choose it and press **Run**. Two processes then run your code with NCCL, one on each GPU. A tensor that you create without a device lands on the CPU and fails there. Create new tensors with `new_tensor`, `zeros_like` or `device=`. A run uses about 1 cent of your daily cloud allowance and is not recorded. **Submit** still records a pass on the CPU.

### Starter
```python
import torch
import torch.distributed as dist
import torch.nn.functional as F

# Project import: attention, mlp, block and differentiate from milestone 2.


def solve(x, w, targets, m, v, step, lr, limit):
    # loss, grads = differentiate(x, w, targets)
    # Sum squared gradients across all local tensors, then all ranks.
    # Apply one clipping scale and update the owned parameter shards.
    return x.new_zeros(()), x.new_zeros(()), w, m, v
```

### Solution
```python
import torch
import torch.distributed as dist
import torch.nn.functional as F


def attention(x, w):
    a = F.layer_norm(x, (x.size(-1),))
    q, k, v = (a @ w[key] for key in ("q", "k", "v"))
    scores = (q @ k.transpose(-1, -2)) / q.size(-1)**0.5
    mask = torch.ones_like(scores, dtype=torch.bool).triu(1)
    probs = scores.masked_fill(mask, -torch.inf).softmax(-1)
    return (probs @ v) @ w["o"]


def mlp(u, w):
    a = F.layer_norm(u, (u.size(-1),))
    return F.relu(a @ w["a"]) @ w["b"]


@torch.no_grad()
def block(x, w):
    branch = attention(x, w)
    dist.all_reduce(branch)
    u = x + branch
    branch = mlp(u, w)
    dist.all_reduce(branch)
    z = u + branch
    return u, z, z @ w["c"]


def differentiate(x, w, targets):
    u, z, logits = block(x, w)
    peak = logits.amax(-1)
    dist.all_reduce(peak, op=dist.ReduceOp.MAX)
    shifted = logits - peak.unsqueeze(-1)
    width = logits.size(-1)
    ids = dist.get_rank() * width + torch.arange(width, device=x.device)
    hit = targets.unsqueeze(-1) == ids
    exp = shifted.exp()
    stats = torch.stack([exp.sum(-1), (shifted * hit).sum(-1)])
    dist.all_reduce(stats)
    denom, selected = stats
    valid = targets != -100
    count = valid.sum()
    loss = ((denom.log() - selected) * valid).sum() / count
    dlogits = (exp / denom.unsqueeze(-1) - hit.float()) * valid.unsqueeze(-1) / count

    grads = {"c": z.flatten(0, 1).T @ dlogits.flatten(0, 1)}
    dz = dlogits @ w["c"].T
    dist.all_reduce(dz)

    leaves = {name: t.detach().requires_grad_() for name, t in w.items()}
    u = u.detach().requires_grad_()
    du, grads["a"], grads["b"] = torch.autograd.grad(
        mlp(u, leaves), (u, leaves["a"], leaves["b"]), dz)
    du = du.contiguous()
    dist.all_reduce(du)
    du = du + dz
    names = ("q", "k", "v", "o")
    values = torch.autograd.grad(attention(x, leaves), [leaves[k] for k in names], du)
    grads.update(zip(names, values))
    return loss, grads


def solve(x, w, targets, m, v, step, lr, limit):
    loss, grads = differentiate(x, w, targets)
    squared = sum(g.square().sum() for g in grads.values())
    dist.all_reduce(squared)
    norm = squared.sqrt()
    scale = (limit / (norm + 1e-6)).clamp(max=1)
    updated, first, second = {}, {}, {}
    with torch.no_grad():
        for name, g in grads.items():
            clipped = scale * g
            first[name] = 0.9 * m[name] + 0.1 * clipped
            second[name] = 0.999 * v[name] + 0.001 * clipped.square()
            mh = first[name] / (1 - 0.9**step)
            vh = second[name] / (1 - 0.999**step)
            updated[name] = (1 - lr * 0.01) * w[name] - lr * mh / (vh.sqrt() + 1e-8)
    return loss.detach(), norm.detach(), updated, first, second
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    shared = Path(__file__).resolve().parents[1] / "dist_transformer_forward" / "project.py"
    runpy.run_path(str(shared))["check_project"](solve, rank, p, trace, "train", stress=True)
```

### Hints
- If the call trace is longer than seven entries, look for a norm reduction inside a loop. Add the squared contributions locally first.
- If a step passes for the loss but fails for m, check the clipping scale and the gradient denominator. If only weights fail, check bias correction, decay and the placement of epsilon.
- If step one passes but step two fails, inspect the state you returned. The next call needs raw moments and updated weights. Do not reset either moment at the start of a call.

### Editorial
The first six operations communicate only shared activations and vocabulary statistics. By the optimizer boundary each derivative is complete on its owner. A single scalar reduction suffices because the squared norm is additive over disjoint parameters. Decoupled decay changes the weight without entering either moment estimate.

**Project retrospective.** A two-rank run of the first case has 264 local parameters, 3168 bytes of persistent trainable state and 1124 bytes of collective inputs per step. What would change if you trained the embedding layer? The frozen-input boundary would disappear. Each head would need to contribute to dX, and the residual would again be added once after the branch SUM. If you instead added a second data-parallel replica, synchronize the matching parameter gradients across replicas before computing the clipping norm.

You have now trained a decoder block whose model state stays split from the first projection through the optimizer step. Next, [train on text](#/gym/distributed-gpu/dist_transformer_text_study) and use the model to finish a prompt.

## Study · Turn a sentence into training data
id: dist_transformer_text_study
minutes: 8
summary: Build next-character examples and decode across vocabulary shards.
concepts: language modeling, teacher forcing, tensor parallelism, greedy decoding

What should follow `the ca`? In our tiny corpus it is `t`. A causal model sees just the prefix at that position. During training we can predict every next character in one forward pass because the triangular mask hides the answers.

#### Shift by one

Encode characters using the 12 symbols in `" acehimnorst"`, starting with a space at ID 0. The string `"cat "` maps to [2, 1, 11, 0].

| Visible prefix | Input at this position | Label |
|---|---|---|
| c | 2 | 1 (a) |
| ca | 1 | 11 (t) |
| cat | 11 | 0 (space) |

Use the entire sequence except its last ID for the input. Remove the first ID for the labels. The supplied `features` turns each ID into a fixed one-hot vector plus a small sinusoidal position signal. The model still learns all seven projection matrices. Keeping embeddings fixed makes every parameter update testable using your existing backward pass.

#### Keep the model fixed

Earlier, each rank owned one head. Now fix D = 12 with **six heads of width 2**, MLP width 24 and 12 vocabulary entries. Two workers each own three heads. Three workers own two each. Compute each local head separately and add its projected contribution before the first SUM. The starter adapts your single-head function. Combining six projection columns into a single wide head would change both the scores and their scale.

#### Read a training run

Train repeatedly on `"the cat sat on the mat "` twice in a row. A uniform predictor has mean loss ln(12) ≈ 2.485. A falling loss measures how well the decoder fits this sequence. It says little about unseen sentences. Use `"the rain is on the sea "` as a held-out sequence. Run a forward pass on it without updating any weights. The same token shift and vocabulary reduction give mean negative log likelihood. Perplexity is the exponential of that mean.

| Completed updates | Training loss | Held-out loss |
|---|---|---|
| 0 | 2.515 | 2.539 |
| 8 | 1.543 | 2.410 |
| 16 | 0.621 | 3.310 |
| 40 | 0.025 | 10.866 |

These are measurements from the seed-73 example. Among these four checkpoints, which would you keep for generalization? At step 8 the unseen sentence still benefits from training. By step 40 the decoder confidently memorizes a very short string. Compare several checkpoints and reserve a separate test set before making claims about a real model.

For generation, append one character at a time. Take at most the last 12 IDs, recompute positions starting at zero, and select only the last row of local logits. Gather these short vectors in rank order. The index of the largest value in the concatenated vector is already a global token ID. A softmax would preserve the ordering. In a tie choose the lowest ID. Every rank must append the same token.

## Quiz · Check the language model shapes
id: dist_transformer_text_quiz
difficulty: hard
minutes: 2
summary: Compute the prediction count, local head count and generation payload.
concepts: next-token prediction, tensor parallelism

A sequence contains 23 characters. Three ranks split six heads and a 12-character vocabulary evenly.

### Blanks
The number of next-character labels is [[22]].

Each rank owns [[2]] heads.

For one new character, each rank contributes [[4]] logits to the gather.

### Hints
- The last character has no successor.
- Divide the head and vocabulary counts separately. Generation only needs the final position.

### Explanation
Shifting loses one position, so there are 22 training labels. Each rank owns two heads and four class scores for the final position.

## Milestone 4 · Train and sample a language model
id: dist_transformer_text
difficulty: hard
minutes: 35
summary: Train a causal character model and generate text with distributed greedy decoding.
concepts: language modeling, tensor parallelism, greedy decoding, AdamW

Implement `fit(ids, state, steps, prompt, length)` and `validation_loss(ids, state)`. The workspace renames your [milestone 3](#/gym/distributed-gpu/dist_transformer_train) entry point to `train_step`. Keep its helpers and the supplied multi-head adapter above `fit`.

- `ids` and `prompt` are 1-D long tensors with IDs in [0, 12). The prompt is nonempty. The corpus has at least two characters.
- `state` contains `step` (completed updates, possibly nonzero) and dictionaries `w`, `m` and `v` with the local weights and raw moments from milestone 3. Use the [six-head layout](#/gym/distributed-gpu/dist_transformer_text_study).
- For each of `steps` positive updates use the same whole corpus, one batch, shifted by one. Use `features` for inputs. Pass the next one-based step, learning rate 0.015 and clip limit 1.0 to `train_step`. Carry all returned state forward. Record the mean loss **before** every update.
- Starting from `prompt`, greedily generate `length` characters using the final weights. Each character needs two block SUMs and one `dist.all_gather` of only the last position's local logits. Use the last 12 IDs or the full prefix if shorter. Never gather during training.
- Return `(new_state, curve, suffix)`. The curve is a 1-D float tensor of length `steps`. The suffix is a 1-D long tensor containing only the generated IDs, empty if `length` is zero. Return detached weights and moments.

For `validation_loss`, return a scalar float tensor giving mean next-character cross-entropy on the supplied sequence without changing the state. Use exactly the first four reductions from milestone 2, including the row maximum and packed statistics. No backward pass or gather. Keep `fit` as a top-level function so the exported project can call it. A prompt may be longer than the context window.

#### What the grader checks

It trains a dense model on the same text and compares the training loss before every update, the held-out loss at the same points, the final state and the generated IDs. The run shows you both curves and the text.

#### Train longer on your machine

Download your Python project. With PyTorch installed, run

```bash
torchrun --local-addr=127.0.0.1 --nproc-per-node=2 transformer.py --steps 40
```

| Add | Effect |
|---|---|
| `--temperature 0.7` | Samples from the distribution with a fixed seed instead of taking the best character |
| `--patience 4` | Stops when the held-out loss no longer improves |
| `--corpus text.txt --window 12 --batch 3 --accumulate 2 --warmup 4` | Trains on your own text in mini-batches, with six windows per update. Use only characters from the model's alphabet. |

Gradients from equal micro-batches are added up before the single clipping step.

### Starter
```python
import torch
import torch.distributed as dist
import torch.nn.functional as F

# Project import: train_step and helpers from milestone 3.

if "attention" not in globals():
    raise ValueError("Import the training helpers from milestone 3 first.")

# One local shard can now contain several independent 2-wide heads.
one_head = attention


def attention(x, w):
    parts = []
    for i in range(0, w["q"].size(1), 2):
        one = {name: w[name][:, i:i+2] for name in ("q", "k", "v")}
        one["o"] = w["o"][i:i+2]
        parts.append(one_head(x, one))
    return sum(parts)


def features(ids):
    # Shared, frozen token and position features. No trainable embedding table.
    tokens = F.one_hot(ids, 12).float()
    positions = torch.arange(len(ids), device=ids.device)[:, None]
    frequencies = torch.arange(1, 13, device=ids.device)[None, :]
    return (tokens + 0.1 * torch.sin(positions * frequencies * 0.1)).unsqueeze(0)


def validation_loss(ids, state):
    # Score held-out targets without a backward pass.
    raise NotImplementedError


def fit(ids, state, steps, prompt, length):
    # Build one shifted batch, carry AdamW state, then decode from the prompt.
    raise NotImplementedError


def solve(ids, state, steps, prompt, length):
    return fit(ids, state, steps, prompt, length)
```

### Solution
```python
import torch
import torch.distributed as dist
import torch.nn.functional as F


def attention(x, w):
    a = F.layer_norm(x, (x.size(-1),))
    q, k, v = (a @ w[key] for key in ("q", "k", "v"))
    scores = (q @ k.transpose(-1, -2)) / q.size(-1)**0.5
    mask = torch.ones_like(scores, dtype=torch.bool).triu(1)
    probs = scores.masked_fill(mask, -torch.inf).softmax(-1)
    return (probs @ v) @ w["o"]


def mlp(u, w):
    a = F.layer_norm(u, (u.size(-1),))
    return F.relu(a @ w["a"]) @ w["b"]


@torch.no_grad()
def block(x, w):
    branch = attention(x, w)
    dist.all_reduce(branch)
    u = x + branch
    branch = mlp(u, w)
    dist.all_reduce(branch)
    z = u + branch
    return u, z, z @ w["c"]


def differentiate(x, w, targets):
    u, z, logits = block(x, w)
    peak = logits.amax(-1)
    dist.all_reduce(peak, op=dist.ReduceOp.MAX)
    shifted = logits - peak.unsqueeze(-1)
    width = logits.size(-1)
    ids = dist.get_rank() * width + torch.arange(width, device=x.device)
    hit = targets.unsqueeze(-1) == ids
    exp = shifted.exp()
    stats = torch.stack([exp.sum(-1), (shifted * hit).sum(-1)])
    dist.all_reduce(stats)
    denom, selected = stats
    valid = targets != -100
    count = valid.sum()
    loss = ((denom.log() - selected) * valid).sum() / count
    dlogits = (exp / denom.unsqueeze(-1) - hit.float()) * valid.unsqueeze(-1) / count

    grads = {"c": z.flatten(0, 1).T @ dlogits.flatten(0, 1)}
    dz = dlogits @ w["c"].T
    dist.all_reduce(dz)

    leaves = {name: t.detach().requires_grad_() for name, t in w.items()}
    u = u.detach().requires_grad_()
    du, grads["a"], grads["b"] = torch.autograd.grad(
        mlp(u, leaves), (u, leaves["a"], leaves["b"]), dz)
    du = du.contiguous()
    dist.all_reduce(du)
    du = du + dz
    names = ("q", "k", "v", "o")
    values = torch.autograd.grad(attention(x, leaves), [leaves[k] for k in names], du)
    grads.update(zip(names, values))
    return loss, grads


def train_step(x, w, targets, m, v, step, lr, limit):
    loss, grads = differentiate(x, w, targets)
    squared = sum(g.square().sum() for g in grads.values())
    dist.all_reduce(squared)
    norm = squared.sqrt()
    scale = (limit / (norm + 1e-6)).clamp(max=1)
    updated, first, second = {}, {}, {}
    with torch.no_grad():
        for name, g in grads.items():
            clipped = scale * g
            first[name] = 0.9 * m[name] + 0.1 * clipped
            second[name] = 0.999 * v[name] + 0.001 * clipped.square()
            mh = first[name] / (1 - 0.9**step)
            vh = second[name] / (1 - 0.999**step)
            updated[name] = (1 - lr * 0.01) * w[name] - lr * mh / (vh.sqrt() + 1e-8)
    return loss.detach(), norm.detach(), updated, first, second


# One local shard can now contain several independent 2-wide heads.
one_head = attention


def attention(x, w):
    parts = []
    for i in range(0, w["q"].size(1), 2):
        one = {name: w[name][:, i:i+2] for name in ("q", "k", "v")}
        one["o"] = w["o"][i:i+2]
        parts.append(one_head(x, one))
    return sum(parts)


def features(ids):
    # Shared, frozen token and position features. No trainable embedding table.
    tokens = F.one_hot(ids, 12).float()
    positions = torch.arange(len(ids), device=ids.device)[:, None]
    frequencies = torch.arange(1, 13, device=ids.device)[None, :]
    return (tokens + 0.1 * torch.sin(positions * frequencies * 0.1)).unsqueeze(0)


@torch.no_grad()
def validation_loss(ids, state):
    scores = block(features(ids[:-1]), state["w"])[2][0]
    peak = scores.amax(-1)
    dist.all_reduce(peak, op=dist.ReduceOp.MAX)
    scores = scores - peak[:, None]
    width = scores.size(-1)
    classes = dist.get_rank() * width + torch.arange(width, device=ids.device)
    hit = ids[1:, None] == classes
    stats = torch.stack([scores.exp().sum(-1), (scores * hit).sum(-1)])
    dist.all_reduce(stats)
    return (stats[0].log() - stats[1]).mean()


def fit(ids, state, steps, prompt, length):
    x, targets = features(ids[:-1]), ids[1:].unsqueeze(0)
    losses = []
    for _ in range(steps):
        step = state["step"] + 1
        loss, _, w, m, v = train_step(x, state["w"], targets, state["m"], state["v"], step, 0.015, 1.)
        losses.append(loss.detach())
        state = dict(step=step, w=w, m=m, v=v)
    sequence = prompt.clone()
    for _ in range(length):
        logits = block(features(sequence[-12:]), state["w"])[2][0, -1].contiguous()
        shards = [torch.empty_like(logits) for _ in range(dist.get_world_size())]
        dist.all_gather(shards, logits)
        token = torch.cat(shards).argmax().reshape(1)
        sequence = torch.cat([sequence, token])
    return state, torch.stack(losses), sequence[len(prompt):]


def solve(ids, state, steps, prompt, length):
    return fit(ids, state, steps, prompt, length)
```

### Files
```python file=problem.py
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


def check(solve, rank, p, trace):
    shared = Path(__file__).with_name("language.py")
    runpy.run_path(str(shared))["check_text"](solve, rank, p, trace)
```

```python file=language.py
from pathlib import Path
import runpy
import torch
import torch.nn.functional as F

base = Path(__file__).resolve().parents[1]
project = runpy.run_path(str(base / "dist_transformer_forward" / "project.py"))
dense, axes = project["dense"], project["AXIS"]
alphabet = " acehimnorst"


def ids(text):
    return torch.tensor([alphabet.index(c) for c in text])


def encode(tokens):
    t = torch.arange(len(tokens)).float().unsqueeze(1)
    pos = (t * torch.arange(1., 13.) * 0.1).sin() / 10
    return (torch.eye(12)[tokens] + pos)[None]


def initial(seed):
    rng = torch.Generator().manual_seed(seed)
    shapes = {k: (12, 12) for k in axes}
    shapes.update(a=(12, 24), b=(24, 12))
    w = {k: torch.randn(*shape, generator=rng) * 0.12 for k, shape in shapes.items()}
    return dict(step=0, w=w, m={k: torch.zeros_like(t) for k, t in w.items()},
                v={k: torch.zeros_like(t) for k, t in w.items()})


def shard(state, rank, p):
    result = {"step": state["step"]}
    for key in ("w", "m", "v"):
        result[key] = {k: t.chunk(p, dim=axes[k])[rank].detach().clone().contiguous()
                       for k, t in state[key].items()}
    return result


def teacher(tokens, seed, steps, prompt, length):
    weights = {k: torch.nn.Parameter(t) for k, t in initial(seed)["w"].items()}
    opt = torch.optim.AdamW(list(weights.values()), lr=0.015, weight_decay=0.01, foreach=False)
    history, losses = [], []
    for step in range(1, steps+1):
        opt.zero_grad(set_to_none=True)
        logits = dense(encode(tokens[:-1]), weights, 6)[2]
        loss = F.cross_entropy(logits[0], tokens[1:])
        losses.append(loss.detach())
        loss.backward()
        torch.nn.utils.clip_grad_norm_(list(weights.values()), 1.)
        opt.step()
        state = {"step": step, "w": {k: w.detach().clone() for k, w in weights.items()}}
        for name, key in [("m", "exp_avg"), ("v", "exp_avg_sq")]:
            state[name] = {k: opt.state[w][key].clone() for k, w in weights.items()}
        history.append(state)
    with torch.no_grad():
        seq = prompt.clone()
        for _ in range(length):
            logits = dense(encode(seq[-12:]), weights, 6)[2]
            seq = torch.cat((seq, logits[0, -1].argmax().view(1)))
    return history, torch.stack(losses), seq[len(prompt):]


def compare_state(got, expected, label):
    assert got.keys() == expected.keys() and got["step"] == expected["step"], f"{label}: check completed step"
    for group in ("w", "m", "v"):
        assert got[group].keys() == axes.keys(), f"{label}: missing {group} entries"
        for k, ref in expected[group].items():
            value = got[group][k]
            assert not value.requires_grad, f"Detach {group}[{k}]"
            torch.testing.assert_close(value, ref, atol=0.00015, rtol=0.0002,
                                       msg=lambda s: f"{label} {group}[{k}]: {s}")


def schedule(tokens):
    n = len(tokens)-1
    return [("SUM", n*12)]*2 + [("MAX", n), ("SUM", 2*n)] + [("SUM", n*12)]*2 + [("SUM", 1)]


def check_validation(fn, tokens, full, rank, p, trace):
    local = shard(full, rank, p)
    ref = F.cross_entropy(dense(encode(tokens[:-1]), full["w"], 6)[2][0], tokens[1:])
    trace.clear()
    result = fn(tokens.clone(), local)
    assert trace == schedule(tokens)[:4], "Validation needs two residual SUMs, row MAX and packed SUM."
    torch.testing.assert_close(result, ref, atol=0.00015, rtol=0.0002,
                               msg=lambda s: "Check held-out loss. " + s)
    compare_state(local, shard(full, rank, p), "Validation changed state")
    return result.item()


def check_text(solve, rank, p, trace, smoke=False):
    ns = solve.__globals__
    for helper in ("fit", "validation_loss", "block", "features", "train_step"):
        assert callable(ns.get(helper)), f"Your downloadable project needs a top-level {helper} function."
    cases = [
        ("the cat sat on the mat " * 2, 73, 0, 16, "the ", 12),
        ("the rain is on the sea ", 49, 3, 5, "rain ", 4),
        ("a cat sits ", 55, 1, 2, "a ", 0),
        ("the sea ", 14, 2, 2, "the cat sat on the mat ", 5),
    ]
    for i, (text, seed, warm, steps, prefix, length) in enumerate(cases):
        if smoke and i != 3:
            continue
        tokens, prompt = ids(text), ids(prefix)
        history, losses, suffix = teacher(tokens, seed, warm+steps, prompt, length)
        start = initial(seed) if not warm else history[warm-1]
        # Test the exported helper directly, as well as the exercise entry point.
        functions = [ns["fit"]] if smoke else [solve] + ([ns["fit"]] if i == 3 else [])
        for fn in functions:
            trace.clear()
            result, curve, generated = fn(tokens.clone(), shard(start, rank, p), steps, prompt.clone(), length)
            expected = schedule(tokens)*steps
            for j in range(length):
                expected += [("SUM", 12*min(12, len(prompt)+j))]*2 + [("all_gather", 12//p)]
            assert trace == expected, "Check greedy generation. Use seven reductions per update and two SUMs plus one last-row gather per character."
            torch.testing.assert_close(curve, losses[warm:], atol=0.00015, rtol=0.0002,
                                       msg=lambda s: "Check shifted labels and pre-update losses. " + s)
            compare_state(result, shard(history[-1], rank, p), "Final")
            torch.testing.assert_close(generated, suffix, msg=lambda s: "Check greedy generation, including long prompts. " + s)
        held = ids("the rain is on the sea " if i == 0 else "a cat sits ")
        points = [start] + history[:-1] if i == 0 else [history[-1]]
        val = [check_validation(ns["validation_loss"], held, state, rank, p, trace) for state in points]
        if i == 0 and rank == 0:
            print("Training loss:", " ".join(f"{x:.3f}" for x in curve.tolist()))
            print("Validation loss:", " ".join(f"{x:.3f}" for x in val))
            print("Sample:", prefix + "".join(alphabet[k] for k in generated.tolist()))
```

### Hints
- The target shape is [1, number of IDs − 1]. Start each iteration at the previous completed step plus one.
- Slice one contiguous vector from batch zero and its final position. Gather equally shaped buffers. Append the resulting global ID on every rank.
- If loss matches and generation diverges late, check how you truncate the context and reset positions.

### Editorial
The training sequence supplies the entire history in parallel. Decoding must wait for each prediction to extend that history. For 16 updates and 12 generated characters the model performs 112 training reductions, 24 inference reductions and 12 small gathers. A larger vocabulary could use a distributed maximum with an explicit tie rule. For this alphabet a tiny gather makes the ordering easy to audit.

Try two prompts with identical last 12 characters. Once their contexts match, every subsequent greedy choice should match too. Next, [restart the model](#/gym/distributed-gpu/dist_transformer_resume_study) on a different number of workers.

## Study · Resume with a different number of workers
id: dist_transformer_resume_study
minutes: 8
summary: Reconstruct training state and redistribute it without changing the model.
concepts: distributed checkpoints, resharding, AdamW

A training job loses a worker after update 6. You have three replacement workers and two checkpoint files. Which tensors must move before update 7?

#### Rebuild one parameter at a time

In milestone 4 the model has a fixed number of heads. Worker count only changes ownership. Read the old pieces in old rank order, concatenate along the original split axis and split evenly across the new workers.

| Matrix | Full shape | Two workers, each | Three workers, each | Split axis |
|---|---|---|---|---|
| q, k, v, c | 12 × 12 | 12 × 6 | 12 × 4 | 1 |
| o | 12 × 12 | 6 × 12 | 4 × 12 | 0 |
| a | 12 × 24 | 12 × 12 | 12 × 8 | 1 |
| b | 24 × 12 | 12 × 12 | 8 × 12 | 0 |

New rank 1 needs columns [4, 8) of q. Columns 4 and 5 came from old rank 0, columns 6 and 7 from old rank 1. Loading only the file with your own rank misses half the slice. Apply this same mapping to **both** moments for every weight.

#### Test continuity

A restored model can predict perfectly while its next update is wrong. Zeroing the moments keeps the logits unchanged but changes AdamW. Reusing step 6 instead of advancing to 7 changes bias correction. Compare all three groups just after loading and again after an update on the same corpus. Reduction order can change floating-point roundoff, so compare within tolerance.

For this small deterministic run, every update uses the same data and there is no dropout. A shuffled or stochastic job would also need sampler and random generator state. Real large models should read only overlapping pieces. Here, reconstructing a matrix on CPU is small enough to reveal the layout clearly.

## Quiz · Trace a shard across the restart
id: dist_transformer_resume_quiz
difficulty: hard
minutes: 2
summary: Locate the new interval and the correct AdamW step.
concepts: checkpointing, resharding

Two workers save a 12 × 24 projection a after step 6. Three workers load it. Columns use zero-based, half-open intervals.

### Blanks
New rank 1 starts at column [[8]].

It needs [[4]] columns from old rank 0.

The next AdamW bias correction uses step [[7]].

### Hints
- Old rank 0 owns [0, 12). The new ranks each own eight columns.

### Explanation
New rank 1 owns [8, 16). Four columns come from each old rank. Six updates have already completed.

## Milestone 5 · Save, reshard and resume
id: dist_transformer_resume
difficulty: hard
minutes: 40
summary: Write real checkpoint files, restart on a new process group and match uninterrupted training.
concepts: distributed checkpoints, fault recovery, resharding, AdamW

Use your [language model](#/gym/distributed-gpu/dist_transformer_text) and implement `solve(folder, state, ids)`. The grader starts independent jobs, first on two ranks and then three, and tests the reverse direction too. The folder is shared. The writer job exits before the reader job begins.

**Save when state is supplied.** Write one `rank-{rank}.pt` per worker in a fresh directory. Store exactly `rank`, `world`, `step` (integers) and `w`, `m`, `v` (detached CPU tensor dictionaries). Save local shards only, without collectives. Write a temporary file and rename it when complete. Return `None`.

**Load when state is None.** Implement a separate `restore(folder, ids)` helper returning only the restored state. The launcher calls it to avoid taking a trial update. Read with `torch.load(path, map_location="cpu", weights_only=True)`. Check that all old ranks from 0 to world − 1 are present, agree on world size and step, and match their filenames. Raise `ValueError` for missing or inconsistent shards before any collective. Reject malformed or truncated files with `ValueError` as well. Keep the validation and generation functions working. Reshard each weight and both raw moments using the [layout table](#/gym/distributed-gpu/dist_transformer_resume_study). Put the new local tensors on `ids.device`.

Return `(restored, continued)`. Keep the restored state intact. Use `fit` on the provided IDs for one more update with zero generation and return its new state as `continued`. This uses exactly seven reductions. No weights or moments travel through collectives.

#### Run your project locally

The grader uses temporary storage. Download the project to keep your checkpoint files. With PyTorch installed, use a fresh directory for each save.

```bash
torchrun --local-addr=127.0.0.1 --nproc-per-node=2 transformer.py --steps 16 --save step16
torchrun --local-addr=127.0.0.1 --nproc-per-node=3 transformer.py --resume step16 --steps 4 --save step20
```

The launcher trains on two copies of the first sentence, using CPU processes by default. With a CUDA-enabled PyTorch build and one NVIDIA GPU per process, append `--cuda` to each command for NCCL. Compare with 20 uninterrupted updates on the same corpus. Inspect the final loss and generated text, then compare the moments. A production checkpoint format would also include a manifest that identifies a complete generation of files.

### Starter
```python
from pathlib import Path
import torch
import torch.distributed as dist
import torch.nn.functional as F

# Project import: fit and helpers from milestone 4.


def restore(folder, ids):
    # Validate and redistribute the saved tensors without a trial update.
    raise NotImplementedError


def solve(folder, state, ids):
    if state is not None:
        # Save this rank's local checkpoint.
        raise NotImplementedError
    # Validate old shards, resplit each tensor, then advance one update.
    raise NotImplementedError
```

### Solution
```python
import torch
import torch.distributed as dist
import torch.nn.functional as F


def attention(x, w):
    a = F.layer_norm(x, (x.size(-1),))
    q, k, v = (a @ w[key] for key in ("q", "k", "v"))
    scores = (q @ k.transpose(-1, -2)) / q.size(-1)**0.5
    mask = torch.ones_like(scores, dtype=torch.bool).triu(1)
    probs = scores.masked_fill(mask, -torch.inf).softmax(-1)
    return (probs @ v) @ w["o"]


def mlp(u, w):
    a = F.layer_norm(u, (u.size(-1),))
    return F.relu(a @ w["a"]) @ w["b"]


@torch.no_grad()
def block(x, w):
    branch = attention(x, w)
    dist.all_reduce(branch)
    u = x + branch
    branch = mlp(u, w)
    dist.all_reduce(branch)
    z = u + branch
    return u, z, z @ w["c"]


def differentiate(x, w, targets):
    u, z, logits = block(x, w)
    peak = logits.amax(-1)
    dist.all_reduce(peak, op=dist.ReduceOp.MAX)
    shifted = logits - peak.unsqueeze(-1)
    width = logits.size(-1)
    ids = dist.get_rank() * width + torch.arange(width, device=x.device)
    hit = targets.unsqueeze(-1) == ids
    exp = shifted.exp()
    stats = torch.stack([exp.sum(-1), (shifted * hit).sum(-1)])
    dist.all_reduce(stats)
    denom, selected = stats
    valid = targets != -100
    count = valid.sum()
    loss = ((denom.log() - selected) * valid).sum() / count
    dlogits = (exp / denom.unsqueeze(-1) - hit.float()) * valid.unsqueeze(-1) / count

    grads = {"c": z.flatten(0, 1).T @ dlogits.flatten(0, 1)}
    dz = dlogits @ w["c"].T
    dist.all_reduce(dz)

    leaves = {name: t.detach().requires_grad_() for name, t in w.items()}
    u = u.detach().requires_grad_()
    du, grads["a"], grads["b"] = torch.autograd.grad(
        mlp(u, leaves), (u, leaves["a"], leaves["b"]), dz)
    du = du.contiguous()
    dist.all_reduce(du)
    du = du + dz
    names = ("q", "k", "v", "o")
    values = torch.autograd.grad(attention(x, leaves), [leaves[k] for k in names], du)
    grads.update(zip(names, values))
    return loss, grads


def train_step(x, w, targets, m, v, step, lr, limit):
    loss, grads = differentiate(x, w, targets)
    squared = sum(g.square().sum() for g in grads.values())
    dist.all_reduce(squared)
    norm = squared.sqrt()
    scale = (limit / (norm + 1e-6)).clamp(max=1)
    updated, first, second = {}, {}, {}
    with torch.no_grad():
        for name, g in grads.items():
            clipped = scale * g
            first[name] = 0.9 * m[name] + 0.1 * clipped
            second[name] = 0.999 * v[name] + 0.001 * clipped.square()
            mh = first[name] / (1 - 0.9**step)
            vh = second[name] / (1 - 0.999**step)
            updated[name] = (1 - lr * 0.01) * w[name] - lr * mh / (vh.sqrt() + 1e-8)
    return loss.detach(), norm.detach(), updated, first, second


# One local shard can now contain several independent 2-wide heads.
one_head = attention


def attention(x, w):
    parts = []
    for i in range(0, w["q"].size(1), 2):
        one = {name: w[name][:, i:i+2] for name in ("q", "k", "v")}
        one["o"] = w["o"][i:i+2]
        parts.append(one_head(x, one))
    return sum(parts)


def features(ids):
    # Shared, frozen token and position features. No trainable embedding table.
    tokens = F.one_hot(ids, 12).float()
    positions = torch.arange(len(ids), device=ids.device)[:, None]
    frequencies = torch.arange(1, 13, device=ids.device)[None, :]
    return (tokens + 0.1 * torch.sin(positions * frequencies * 0.1)).unsqueeze(0)


@torch.no_grad()
def validation_loss(ids, state):
    scores = block(features(ids[:-1]), state["w"])[2][0]
    peak = scores.amax(-1)
    dist.all_reduce(peak, op=dist.ReduceOp.MAX)
    scores = scores - peak[:, None]
    width = scores.size(-1)
    classes = dist.get_rank() * width + torch.arange(width, device=ids.device)
    hit = ids[1:, None] == classes
    stats = torch.stack([scores.exp().sum(-1), (scores * hit).sum(-1)])
    dist.all_reduce(stats)
    return (stats[0].log() - stats[1]).mean()


def fit(ids, state, steps, prompt, length):
    x, targets = features(ids[:-1]), ids[1:].unsqueeze(0)
    losses = []
    for _ in range(steps):
        step = state["step"] + 1
        loss, _, w, m, v = train_step(x, state["w"], targets, state["m"], state["v"], step, 0.015, 1.)
        losses.append(loss.detach())
        state = dict(step=step, w=w, m=m, v=v)
    sequence = prompt.clone()
    for _ in range(length):
        logits = block(features(sequence[-12:]), state["w"])[2][0, -1].contiguous()
        shards = [torch.empty_like(logits) for _ in range(dist.get_world_size())]
        dist.all_gather(shards, logits)
        token = torch.cat(shards).argmax().reshape(1)
        sequence = torch.cat([sequence, token])
    return state, torch.stack(losses), sequence[len(prompt):]


from pathlib import Path


def solve(folder, state, ids):
    folder = Path(folder)
    rank = dist.get_rank()
    world = dist.get_world_size()
    if state is not None:
        # The caller provides a fresh shared directory and joins all writers.
        path = folder / f"rank-{rank}.pt"
        tmp = path.with_suffix(".tmp")
        payload = dict(rank=rank, world=world, step=state["step"])
        for group in ("w", "m", "v"):
            payload[group] = {k: t.detach().cpu().clone() for k, t in state[group].items()}
        torch.save(payload, tmp)
        tmp.replace(path)
        return None

    restored = restore(folder, ids)
    continued, _, _ = fit(ids, restored, 1, ids[:3], 0)
    return restored, continued


def restore(folder, ids):
    folder = Path(folder)
    rank, world = dist.get_rank(), dist.get_world_size()
    files = sorted(folder.glob("rank-*.pt"))
    try:
        parts = [torch.load(f, map_location="cpu", weights_only=True) for f in files]
        for item in parts:
            if not isinstance(item, dict) or any(type(item[k]) is not int for k in ("world", "rank", "step")):
                raise ValueError("Bad metadata")
            for group in ("w", "m", "v"):
                for key in "qkvoabc":
                    t = item[group][key]
                    shape = list({"a": (12, 24), "b": (24, 12)}.get(key, (12, 12)))
                    shape[0 if key in ("o", "b") else 1] //= len(files)
                    if list(t.shape) != shape or t.dtype != torch.float32 or not t.isfinite().all():
                        raise ValueError("Invalid tensor")
    except Exception as exc:
        raise ValueError("Malformed checkpoint") from exc
    if not parts or any(files[i].name != f"rank-{i}.pt" or
                        a["world"] != len(parts) or a["rank"] != i or
                        a["step"] != parts[0]["step"] for i, a in enumerate(parts)):
        raise ValueError("Missing or inconsistent checkpoint shards")
    restored = {"step": parts[0]["step"]}
    for group in ("w", "m", "v"):
        restored[group] = {}
        for name in ("q", "k", "v", "o", "a", "b", "c"):
            dim = 0 if name in ("o", "b") else 1
            full = torch.cat([a[group][name] for a in parts], dim=dim)
            local = full.chunk(world, dim=dim)[rank]
            restored[group][name] = local.clone().contiguous().to(ids.device)
    return restored
```

### Files
```python file=problem.py
from pathlib import Path
import os
import runpy
import tempfile


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    helpers = runpy.run_path(str(worker))
    problem = helpers["problem"](__file__)

    def run(module, args):
        size, = args
        result = expected(size)
        with tempfile.TemporaryDirectory(prefix="resume-") as tmp:
            for phase, ranks in [("save", size), ("load", 5-size)]:
                helpers["launch"](__file__, module.__file__, ranks,
                                  {"CHECKPOINT_DIR": tmp, "CHECKPOINT_PHASE": phase})
        return result + f", resumed on {5-size}"

    expected = problem.reference
    problem.reference = lambda world_size: expected(world_size) + f", resumed on {5-world_size}"
    problem.call = run
    return problem


def check(solve, rank, p, trace):
    import torch
    base = Path(__file__).resolve().parents[1]
    lib = runpy.run_path(str(base / "dist_transformer_text" / "language.py"))
    folder = Path(os.environ["CHECKPOINT_DIR"])
    saving = os.environ["CHECKPOINT_PHASE"] == "save"
    old = p if saving else 5-p
    steps = 4 + old
    ids = lib["ids"]("the cat sat on the mat ")
    history, _, _ = lib["teacher"](ids, 90 + old, steps+1, ids[:3], 0)
    ns = solve.__globals__
    assert callable(ns.get("restore")), "Define restore for a read-only restart."
    trace.clear()
    if saving:
        ref = lib["shard"](history[-2], rank, p)
        from unittest.mock import patch
        # Python 3.10 pathlib caches the OS functions, so observe Path calls directly too.
        with (
            patch("os.replace", wraps=os.replace) as moved,
            patch("os.rename", wraps=os.rename) as renamed,
            patch.object(Path, "replace", autospec=True, side_effect=Path.replace) as replaced_path,
            patch.object(Path, "rename", autospec=True, side_effect=Path.rename) as renamed_path,
        ):
            assert solve(folder, lib["shard"](history[-2], rank, p), ids.clone()) is None
        moves = (moved, renamed, replaced_path, renamed_path)
        assert any(len(call.args) >= 2 and Path(call.args[1]) == folder / f"rank-{rank}.pt" and
                   Path(call.args[0]) != Path(call.args[1]) for op in moves for call in op.call_args_list), "Publish each shard with an atomic rename."
        assert not trace, "Save only local state."
        path = folder / f"rank-{rank}.pt"
        assert path.is_file(), f"Missing {path.name}"
        stored = torch.load(path, map_location="cpu", weights_only=True)
        assert stored.pop("world") == p and stored.pop("rank") == rank, "Check checkpoint metadata."
        lib["compare_state"](stored, ref, "On disk")
    else:
        # Reject missing and inconsistent parts before entering any collective.
        with tempfile.TemporaryDirectory() as broken:
            for i in range(old):
                if i == old - 1:
                    try:
                        solve(Path(broken), None, ids.clone())
                    except ValueError:
                        pass
                    else:
                        raise AssertionError("Reject an incomplete checkpoint with ValueError.")
                item = torch.load(folder / f"rank-{i}.pt", weights_only=True, map_location="cpu")
                if i == old-1:
                    item["step"] += 1
                torch.save(item, Path(broken) / f"rank-{i}.pt")
            try:
                solve(Path(broken), None, ids.clone())
            except ValueError:
                pass
            else:
                raise AssertionError("Reject mixed checkpoint steps with ValueError.")
            path = Path(broken) / f"rank-{old-1}.pt"
            for field in ("rank", "world", "truncated"):
                bad = dict(item, step=steps)
                if field == "truncated":
                    path.write_bytes(b"half")
                else:
                    bad[field] += 1
                    torch.save(bad, path)
                try:
                    solve(Path(broken), None, ids.clone())
                except ValueError:
                    pass
                else:
                    raise AssertionError(f"Reject inconsistent {field} before training.")
        state = ns["restore"](folder, ids.clone())
        lib["compare_state"](state, lib["shard"](history[-2], rank, p), "Restored")
        assert not trace, "Validate all parts before training."
        restored, continued = solve(folder, None, ids.clone())
        assert trace == lib["schedule"](ids), "Resume with exactly one training step."
        lib["compare_state"](restored, lib["shard"](history[-2], rank, p), "Restored")
        lib["compare_state"](continued, lib["shard"](history[-1], rank, p), "After resume")
        lib["check_text"](solve, rank, p, trace, smoke=True)
        if not rank:
            print(f"Resumed {old} → {p} ranks at step {steps}. Step {steps+1} matches uninterrupted training.")
```

### Hints
- Write distinct filenames for every rank. Check the number of files against the old world size before splitting.
- Use the matrix name to choose the axis even when the matrix is square. Clone each new piece to avoid retaining the full storage.
- Check the step and both moment buffers if the loss matches but the next weights differ.

### Editorial
Each file belongs to a particular partition of the model. Reassembling the logical matrices first separates the checkpoint format from the current process layout. A multi-rank save also needs a way to detect partial writes. A temporary file and rename protects each individual file. Checking membership and steps protects this exercise against a missing worker or a mixed generation.

You have trained and restarted a language model. For a scaling experiment, measure checkpoint bytes per worker and peak host memory for two and three processes. Sketch a reader that loads only the intersecting columns or rows, and compare its peak memory with the full-matrix reader.

## Study · Measure a real training step
id: dist_transformer_profile_study
minutes: 8
summary: Time a synchronized training window and distinguish throughput, memory and communication costs.
concepts: profiling, strong scaling, synchronization

Your model fits on one worker. Does splitting it across three workers help? Hold the model, batch and number of updates fixed. Use the [scaling exercise](#/gym/distributed-gpu/dist_scale) as your prediction, then check it against the same code on different group sizes.

#### Establish a fair baseline

Warm up before measurement. Synchronize devices and align the ranks at the start. Time complete training updates, synchronizing the device before stopping the timer. Keep text generation, validation and filesystem work outside the window. Collect **one row per worker** after timing.

| Rank | Elapsed ms | Inside reductions ms | Peak allocated bytes |
|---|---|---|---|
| 0 | 16 | 8 | 4096 |
| 1 | 20 | 5 | 3584 |

For 90 target positions the job processes 90 / 0.020 = 4500 tokens/s. Both ranks see the same 90 tokens. Counting twice would be a tensor-parallel accounting error. The critical rank spends 5 / 20 = 25% of elapsed time inside reductions. Peak allocation is the largest measurement on either rank. Against 3000 tokens/s on one device, efficiency is 4500 / (2 × 3000) = 75%.

#### Interpret the measurement

Synchronous call time includes waiting for peers. It cannot separate slow links from a worker arriving late. Compare a second run with a larger batch before drawing conclusions. The CPU lab reports persistent parameter and moment bytes as a lower bound. CUDA peak allocation also captures temporary tensors. Compare like with like.

## Quiz · Read the slowest rank
id: dist_transformer_profile_quiz
difficulty: hard
minutes: 2
summary: Recover useful throughput and efficiency from a synchronized window.
concepts: throughput, parallel efficiency

Two ranks process the same 120 targets. They take 30 and 40 ms respectively. The second rank spends 10 ms in collectives. A single worker processes 2000 targets per second.

### Blanks
Throughput is [[3000]] tokens/s.

The slowest rank spends [[25]] percent of the window in communication.

Parallel efficiency is [[75]] percent.

### Hints
- Count each target once. Divide useful throughput by the ideal throughput at two workers.

### Explanation
The window lasts 0.040 seconds, so 120 targets give 3000 tokens/s. Communication accounts for 10 of 40 ms and ideal throughput is 4000 tokens/s.

## Milestone 6 · Profile and optimize training
id: dist_transformer_profile
difficulty: hard
minutes: 30
summary: Measure actual training and aggregate throughput, collective share, memory and efficiency.
concepts: profiling, distributed performance, critical path

Keep your previous helpers. The workspace renames the milestone 5 entry point to `checkpoint`. Implement `profile(tokens, elapsed_ms, collective_ms, peak_bytes, baseline)` and call it from `solve`.

Each rank receives the same positive count of predicted tokens across the whole window and single-worker baseline in tokens/s. Local elapsed time is positive. Use exactly one `dist.all_gather` with three float64 elements per rank in the order elapsed ms, collective ms, memory bytes. Use CPU with Gloo and the current CUDA device with NCCL.

Return the same tuple on every worker. Use ordinary Python numbers and do not round.

1. Slowest rank ID, choosing the lowest ID on ties.
2. Useful tokens per second using that rank's elapsed time.
3. Percentage of that same rank's time inside collectives.
4. Largest memory value across ranks, in bytes.
5. Efficiency in percent relative to ideal linear scaling.

For example, two ranks each predict 100 tokens. Rank 0 takes 50 ms, 10 of them in collectives, and rank 1 takes 80 ms, 20 of them in collectives. Rank 1 is the slowest. The group handles `200 / 0.08 = 2500` tokens/s, and 25% of rank 1's time is communication. With a baseline of 2000 tokens/s, the efficiency is `2500 / (2 × 2000)`, or 62.5%.

The grader also saves and restores your trained model and checks it against a dense model. Speed has no pass threshold.

#### Benchmark your training loop

Choose **Benchmark project**. The runner warms up once and then times three windows of four updates on one, two and three CPU workers. Each window predicts 180 tokens. Compare

- the median rate and the spread between trials
- the time the slowest worker spends in reductions
- the largest allocation for parameters and moments.

In **Benchmark comparison** you can switch metrics and compare with an earlier run after you change the attention code. Trust a speedup only if it is larger than the spread between trials.

**Make a decision.** Which group has the highest throughput within 10 KiB of parameter and moment memory per worker? How does your choice change at 6 KiB?

#### Optimize your own run

Download your project. Run the same benchmark on one worker and record its tokens/s. Pass that rate as `--baseline` on the next run, replacing 3000 below.

```bash
torchrun --local-addr=127.0.0.1 --nproc-per-node=1 transformer.py --steps 20 --profile
torchrun --local-addr=127.0.0.1 --nproc-per-node=2 transformer.py --steps 20 --profile --baseline 3000
```

The launcher warms up a scratch copy and benchmarks three consecutive windows before your requested training run. Repeat with three workers. Try batching the local attention heads into one matrix multiplication. Preserve the head dimension through softmax. Run the correctness checks before comparing median rates. Report the fastest configuration, the memory cost and a reason the smaller group may win.

### Starter
```python
# Project import: checkpoint, restore and training helpers from milestone 5.


def profile(tokens, elapsed_ms, collective_ms, peak_bytes, baseline):
    # Gather measurements once, then choose the critical rank.
    raise NotImplementedError


def solve(tokens, elapsed_ms, collective_ms, peak_bytes, baseline):
    return profile(tokens, elapsed_ms, collective_ms, peak_bytes, baseline)
```

### Solution
```python
import torch
import torch.distributed as dist
import torch.nn.functional as F


def attention(x, w):
    a = F.layer_norm(x, (x.size(-1),))
    q, k, v = (a @ w[key] for key in ("q", "k", "v"))
    scores = (q @ k.transpose(-1, -2)) / q.size(-1)**0.5
    mask = torch.ones_like(scores, dtype=torch.bool).triu(1)
    probs = scores.masked_fill(mask, -torch.inf).softmax(-1)
    return (probs @ v) @ w["o"]


def mlp(u, w):
    a = F.layer_norm(u, (u.size(-1),))
    return F.relu(a @ w["a"]) @ w["b"]


@torch.no_grad()
def block(x, w):
    branch = attention(x, w)
    dist.all_reduce(branch)
    u = x + branch
    branch = mlp(u, w)
    dist.all_reduce(branch)
    z = u + branch
    return u, z, z @ w["c"]


def differentiate(x, w, targets):
    u, z, logits = block(x, w)
    peak = logits.amax(-1)
    dist.all_reduce(peak, op=dist.ReduceOp.MAX)
    shifted = logits - peak.unsqueeze(-1)
    width = logits.size(-1)
    ids = dist.get_rank() * width + torch.arange(width, device=x.device)
    hit = targets.unsqueeze(-1) == ids
    exp = shifted.exp()
    stats = torch.stack([exp.sum(-1), (shifted * hit).sum(-1)])
    dist.all_reduce(stats)
    denom, selected = stats
    valid = targets != -100
    count = valid.sum()
    loss = ((denom.log() - selected) * valid).sum() / count
    dlogits = (exp / denom.unsqueeze(-1) - hit.float()) * valid.unsqueeze(-1) / count

    grads = {"c": z.flatten(0, 1).T @ dlogits.flatten(0, 1)}
    dz = dlogits @ w["c"].T
    dist.all_reduce(dz)

    leaves = {name: t.detach().requires_grad_() for name, t in w.items()}
    u = u.detach().requires_grad_()
    du, grads["a"], grads["b"] = torch.autograd.grad(
        mlp(u, leaves), (u, leaves["a"], leaves["b"]), dz)
    du = du.contiguous()
    dist.all_reduce(du)
    du = du + dz
    names = ("q", "k", "v", "o")
    values = torch.autograd.grad(attention(x, leaves), [leaves[k] for k in names], du)
    grads.update(zip(names, values))
    return loss, grads


def train_step(x, w, targets, m, v, step, lr, limit):
    loss, grads = differentiate(x, w, targets)
    squared = sum(g.square().sum() for g in grads.values())
    dist.all_reduce(squared)
    norm = squared.sqrt()
    scale = (limit / (norm + 1e-6)).clamp(max=1)
    updated, first, second = {}, {}, {}
    with torch.no_grad():
        for name, g in grads.items():
            clipped = scale * g
            first[name] = 0.9 * m[name] + 0.1 * clipped
            second[name] = 0.999 * v[name] + 0.001 * clipped.square()
            mh = first[name] / (1 - 0.9**step)
            vh = second[name] / (1 - 0.999**step)
            updated[name] = (1 - lr * 0.01) * w[name] - lr * mh / (vh.sqrt() + 1e-8)
    return loss.detach(), norm.detach(), updated, first, second


# One local shard can now contain several independent 2-wide heads.
one_head = attention


def attention(x, w):
    parts = []
    for i in range(0, w["q"].size(1), 2):
        one = {name: w[name][:, i:i+2] for name in ("q", "k", "v")}
        one["o"] = w["o"][i:i+2]
        parts.append(one_head(x, one))
    return sum(parts)


def features(ids):
    # Shared, frozen token and position features. No trainable embedding table.
    tokens = F.one_hot(ids, 12).float()
    positions = torch.arange(len(ids), device=ids.device)[:, None]
    frequencies = torch.arange(1, 13, device=ids.device)[None, :]
    return (tokens + 0.1 * torch.sin(positions * frequencies * 0.1)).unsqueeze(0)


@torch.no_grad()
def validation_loss(ids, state):
    scores = block(features(ids[:-1]), state["w"])[2][0]
    peak = scores.amax(-1)
    dist.all_reduce(peak, op=dist.ReduceOp.MAX)
    scores = scores - peak[:, None]
    width = scores.size(-1)
    classes = dist.get_rank() * width + torch.arange(width, device=ids.device)
    hit = ids[1:, None] == classes
    stats = torch.stack([scores.exp().sum(-1), (scores * hit).sum(-1)])
    dist.all_reduce(stats)
    return (stats[0].log() - stats[1]).mean()


def fit(ids, state, steps, prompt, length):
    x, targets = features(ids[:-1]), ids[1:].unsqueeze(0)
    losses = []
    for _ in range(steps):
        step = state["step"] + 1
        loss, _, w, m, v = train_step(x, state["w"], targets, state["m"], state["v"], step, 0.015, 1.)
        losses.append(loss.detach())
        state = dict(step=step, w=w, m=m, v=v)
    sequence = prompt.clone()
    for _ in range(length):
        logits = block(features(sequence[-12:]), state["w"])[2][0, -1].contiguous()
        shards = [torch.empty_like(logits) for _ in range(dist.get_world_size())]
        dist.all_gather(shards, logits)
        token = torch.cat(shards).argmax().reshape(1)
        sequence = torch.cat([sequence, token])
    return state, torch.stack(losses), sequence[len(prompt):]


from pathlib import Path


def checkpoint(folder, state, ids):
    folder = Path(folder)
    rank = dist.get_rank()
    world = dist.get_world_size()
    if state is not None:
        # The caller provides a fresh shared directory and joins all writers.
        path = folder / f"rank-{rank}.pt"
        tmp = path.with_suffix(".tmp")
        payload = dict(rank=rank, world=world, step=state["step"])
        for group in ("w", "m", "v"):
            payload[group] = {k: t.detach().cpu().clone() for k, t in state[group].items()}
        torch.save(payload, tmp)
        tmp.replace(path)
        return None

    restored = restore(folder, ids)
    continued, _, _ = fit(ids, restored, 1, ids[:3], 0)
    return restored, continued


def restore(folder, ids):
    folder = Path(folder)
    rank, world = dist.get_rank(), dist.get_world_size()
    files = sorted(folder.glob("rank-*.pt"))
    try:
        parts = [torch.load(f, map_location="cpu", weights_only=True) for f in files]
        for item in parts:
            if not isinstance(item, dict) or any(type(item[k]) is not int for k in ("world", "rank", "step")):
                raise ValueError("Bad metadata")
            for group in ("w", "m", "v"):
                for key in "qkvoabc":
                    t = item[group][key]
                    shape = list({"a": (12, 24), "b": (24, 12)}.get(key, (12, 12)))
                    shape[0 if key in ("o", "b") else 1] //= len(files)
                    if list(t.shape) != shape or t.dtype != torch.float32 or not t.isfinite().all():
                        raise ValueError("Invalid tensor")
    except Exception as exc:
        raise ValueError("Malformed checkpoint") from exc
    if not parts or any(files[i].name != f"rank-{i}.pt" or
                        a["world"] != len(parts) or a["rank"] != i or
                        a["step"] != parts[0]["step"] for i, a in enumerate(parts)):
        raise ValueError("Missing or inconsistent checkpoint shards")
    restored = {"step": parts[0]["step"]}
    for group in ("w", "m", "v"):
        restored[group] = {}
        for name in ("q", "k", "v", "o", "a", "b", "c"):
            dim = 0 if name in ("o", "b") else 1
            full = torch.cat([a[group][name] for a in parts], dim=dim)
            local = full.chunk(world, dim=dim)[rank]
            restored[group][name] = local.clone().contiguous().to(ids.device)
    return restored


def profile(tokens, elapsed_ms, collective_ms, peak_bytes, baseline):
    row = torch.tensor([elapsed_ms, collective_ms, peak_bytes], dtype=torch.float64,
                       device='cuda' if dist.get_backend() == 'nccl' else 'cpu')
    rows = [torch.empty_like(row) for _ in range(dist.get_world_size())]
    dist.all_gather(rows, row)
    times = torch.stack(rows)
    slow = int(times[:, 0].argmax())
    duration, communication, _ = times[slow].tolist()
    rate = 1000 * tokens / duration
    return (slow, rate, 100 * communication / duration,
            int(times[:, 2].max()), 100 * rate / (baseline * len(rows)))


def solve(tokens, elapsed_ms, collective_ms, peak_bytes, baseline):
    return profile(tokens, elapsed_ms, collective_ms, peak_bytes, baseline)
```

### Files
```python file=problem.py
from pathlib import Path
import runpy
import tempfile


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    helpers = runpy.run_path(str(worker))
    problem = helpers["problem"](__file__)

    def run(module, args):
        size, = args
        message = problem.reference(size)
        with tempfile.TemporaryDirectory() as tmp:
            for count in ([1, 2] if size == 2 else [3]):
                helpers["launch"](__file__, module.__file__, count, {"PROFILE_ROOT": tmp})
        return message

    problem.call = run
    return problem


def check(solve, rank, p, trace):
    import os
    shared = runpy.run_path(str(Path(__file__).with_name("verification.py")))
    shared["measure"](solve, rank, p, trace, Path(os.environ["PROFILE_ROOT"]), 6)
```

```python file=verification.py
"""Exercise the submitted module with the same launcher appended by Download."""
import contextlib
import io
import json
import os
from pathlib import Path
import runpy


def assemble(solve, milestone):
    ns = solve.__globals__
    ns["_MILESTONE"] = milestone
    path = Path(__file__).with_name("transformer_run.py")
    exec(compile(path.read_text(), str(path), "exec"), ns)
    run = ns["_run_project"]
    if os.environ.get("GYMHUB_RANK_DEVICE") != "cuda":
        return run
    move = runpy.run_path(str(Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"))["move"]
    return lambda options: move(run([*options, "--cuda"]), "cpu")


def measure(solve, rank, p, trace, root, milestone):
    import torch
    import torch.distributed as dist
    ns = solve.__globals__
    for name in ("checkpoint", "restore", "profile", "fit"):
        assert callable(ns.get(name)), f"Define {name} for the exported project."
    base = Path(__file__).resolve().parents[1]
    lib = runpy.run_path(str(base / "dist_transformer_text" / "language.py"))
    run = assemble(solve, milestone)
    if p > 1:
        lib["check_text"](solve, rank, p, trace, smoke=True)
    # Observe the actual wire format, even when all_gather was imported directly.
    def capture(original):
        def gather(*args, **kwargs):
            buf = args[1] if len(args) > 1 else kwargs["tensor"]
            assert buf.dtype == torch.float64, "Gather float64 measurements."
            assert buf.flatten().tolist() == list(rows[rank]), "Gather exact elapsed ms, collective ms and bytes without rounding."
            return original(*args, **kwargs)
        return gather

    for fn in ([solve, ns["profile"]] if milestone == 6 else [ns["profile"]]):
        for n, base_rate, rows in [
            (90, 3000., [(21., 8., 400), (45., 3., 300), (36., 14., 502)]),
            (50, 1000., [(20., 2., 97), (20., 8., 116), (18., 9., 5)]),
            (120, 2400., [(0.375, 0.125, 16777217), (0.25, 0.125, 300), (0.5625, 0., 100)]),
        ]:
            trace.clear()
            with ns["_instrument_collective"]("all_gather", capture):
                result = fn(n, *rows[rank], base_rate)
            assert trace == [("all_gather", 3)], "Gather exactly three numbers per rank."
            slow = max(range(p), key=lambda r: rows[r][0])
            ms, comm, _ = rows[slow]
            rate = 1000*n/ms
            ref = (slow, rate, comm/ms*100, max(x[2] for x in rows[:p]), rate/base_rate*100/p)
            assert isinstance(result, tuple) and len(result) == 5 and all(type(x) in (float, int) for x in result)
            assert result[3] == ref[3], "Return the exact maximum byte count."
            torch.testing.assert_close(result, ref, atol=1e-8, rtol=1e-9,
                                       msg=lambda s: "Check slowest rank, token count, memory and efficiency. " + s)
    folder = root / f"benchmark-{p}"
    # Keep the course monitor's signature binding and trace allocation outside
    # the timed path. The exported timer still wraps the real Gloo operation.
    raw_reduce = dist.distributed_c10d.all_reduce
    with ns["_instrument_collective"]("all_reduce", lambda _: raw_reduce), contextlib.redirect_stdout(io.StringIO()):
        result = run(["--steps", "4", "--length", "0", "--profile", "--save", str(folder)])
    tokens = lib["ids"]("the cat sat on the mat " * 2)
    assert (folder / f"rank-{rank}.pt").is_file(), "Missing checkpoint shard after training."
    restored = ns["restore"](folder, tokens)
    history, _, _ = lib["teacher"](tokens, 73, 4, tokens[:3], 0)
    lib["compare_state"](restored, lib["shard"](history[-1], rank, p), "Benchmark checkpoint")
    report = result["measurement"]
    assert report["share"] > 0, "No time recorded for synchronous reductions."
    if not rank:
        print("BENCHMARK", json.dumps(report, allow_nan=False, separators=(",", ":")))
```

```python file=transformer_run.py
# GymHub · launcher appended to your transformer project
# torchrun --local-addr=127.0.0.1 --nproc-per-node=2 transformer.py --steps 16
def _instrument_collective(name, wrap):
    """Time module calls and direct imports in this single-threaded rank."""
    import contextlib
    import torch.distributed as dist

    @contextlib.contextmanager
    def instrument():
        original = getattr(dist, name)
        aliases = [key for key, value in globals().items() if value is original]
        measured = wrap(original)
        try:
            setattr(dist, name, measured)
            for key in aliases:
                globals()[key] = measured
            yield
        finally:
            for key in aliases:
                globals()[key] = original
            setattr(dist, name, original)
    return instrument()


def _run_project(argv=None):
    import argparse
    import hashlib
    import json
    import math
    import os
    import sys
    import time
    from pathlib import Path
    import torch
    import torch.distributed as dist

    alphabet = " acehimnorst"
    parser = argparse.ArgumentParser(description="Train the GymHub character decoder.")
    parser.add_argument("--steps", type=int, default=16, help="Additional optimizer updates")
    parser.add_argument("--prompt", default="the ")
    parser.add_argument("--length", type=int, default=12)
    parser.add_argument("--temperature", type=float, default=0., help="Zero selects greedy decoding")
    parser.add_argument("--corpus", type=Path, help="Plain text in the course alphabet")
    parser.add_argument("--validation", default="the rain is on the sea ")
    parser.add_argument("--window", type=int, help="Targets per sampled window")
    parser.add_argument("--batch", type=int, default=1)
    parser.add_argument("--accumulate", type=int, default=1, help="Micro-batches per update")
    parser.add_argument("--warmup", type=int, default=0, help="Linear learning-rate warmup updates")
    parser.add_argument("--patience", type=int, default=0, help="Stop after this many unimproved validations")
    parser.add_argument("--cuda", action="store_true", help="Use NCCL and one GPU per rank")
    if _MILESTONE >= 5:
        parser.add_argument("--resume", type=Path, help="A single set of shards")
        parser.add_argument("--save", type=Path, help="A fresh output directory")
    if _MILESTONE >= 6:
        parser.add_argument("--profile", action="store_true")
        parser.add_argument("--baseline", type=float, help="Measured one-worker tokens/s")
    if _MILESTONE >= 7:
        parser.add_argument("--checkpoints", type=Path, help="New root for committed generations")
        parser.add_argument("--every", type=int, default=4)
        parser.add_argument("--fail-at", type=int, help="Simulate losing the last rank during a save")
        parser.add_argument("--recover", type=Path, help="Root containing committed generations")
        parser.add_argument("--best", action="store_true")
    args = parser.parse_args(argv)
    args.profile = getattr(args, "profile", False)
    args.recover = getattr(args, "recover", None)
    args.checkpoints = getattr(args, "checkpoints", None)
    args.resume = getattr(args, "resume", None)
    corpus = args.corpus.read_text().strip("\r\n").replace("\n", " ") if args.corpus else "the cat sat on the mat " * 2
    if len(corpus) < 2 or len(args.validation) < 2 or not args.prompt or set(corpus + args.validation + args.prompt) - set(alphabet):
        parser.error(f"Use a nonempty prompt and sequences of at least two characters from {alphabet!r}")
    if min(args.steps, args.batch, args.accumulate) < 1 or min(args.length, args.warmup, args.patience, args.temperature) < 0:
        parser.error("Check steps, batch size, accumulation, length, warmup, patience and temperature.")
    if args.window is not None and not 1 <= args.window < len(corpus):
        parser.error("Choose a positive window shorter than the corpus.")
    if args.profile and args.baseline is not None and (not math.isfinite(args.baseline) or args.baseline <= 0):
        parser.error("Use a positive baseline.")
    if args.resume and args.recover or getattr(args, "best", False) and not args.recover:
        parser.error("Choose a single restart source. --best requires --recover.")
    if args.checkpoints and args.every < 1:
        parser.error("Choose a positive save interval.")
    if getattr(args, "fail_at", None) is not None and (not args.checkpoints or args.fail_at % args.every):
        parser.error("Choose a scheduled checkpoint step for --fail-at.")
    if sys.platform == "darwin":
        os.environ.setdefault("GLOO_SOCKET_IFNAME", "lo0")
    device = torch.device("cuda", int(os.environ["LOCAL_RANK"])) if args.cuda else torch.device("cpu")
    if args.cuda:
        torch.cuda.set_device(device)
    owns_group = not dist.is_initialized()
    if owns_group:
        dist.init_process_group("nccl" if args.cuda else "gloo")
    try:
        world, rank = dist.get_world_size(), dist.get_rank()
        if world not in (1, 2, 3, 6):
            parser.error("Choose 1, 2, 3 or 6 processes for six heads.")
        def encode(text):
            return torch.tensor([alphabet.index(c) for c in text], device=device)
        ids, prompt, held = map(encode, (corpus, args.prompt, args.validation))
        config = dict(corpus=hashlib.sha256(corpus.encode()).hexdigest(), window=args.window,
                      validation_text=args.validation, batch=args.batch, accumulate=args.accumulate,
                      warmup=args.warmup, patience=args.patience)
        seed, cursor, best, stale = 73, 0, float("inf"), 0
        stride = args.batch * args.accumulate

        def fingerprint(meta):
            fields = {k: v for k, v in meta.items() if k != "training_sha256"}
            return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()

        def accept(folder, meta):
            # Called only after the selector verifies all shard hashes.
            try:
                step = meta["step"]
                score, low, count = meta["validation"], meta["best_loss"], meta["stale"]
                if json.dumps(meta["config"], sort_keys=True) != json.dumps(config, sort_keys=True):
                    raise ValueError("different corpus or training settings")
                if (type(meta["seed"]) is not int or meta["seed"] != seed or
                        type(meta["cursor"]) is not int or meta["cursor"] != step * stride):
                    raise ValueError("inconsistent sampler seed or cursor")
                if (type(low) not in (int, float) or not math.isfinite(low) or not 0 <= low <= score or
                        type(count) is not int or not 0 <= count < step or (count == 0 and low != score)):
                    raise ValueError("invalid validation history")
                # Pre-v10 exports have no training digest. Still check every invariant.
                if "training_sha256" in meta and meta["training_sha256"] != fingerprint(meta):
                    raise ValueError("training metadata digest mismatch")
                if restore(folder, ids)["step"] != step:
                    raise ValueError("optimizer step differs from manifest")
                return True
            except (KeyError, TypeError, ValueError, OverflowError, OSError) as exc:
                if not rank:
                    print(f"Skipping {folder.name}: {exc}")
                return False

        if args.recover:
            args.resume, meta = select_checkpoint(args.recover, args.best, accept=accept)
            seed, cursor, best, stale = (meta[k] for k in ("seed", "cursor", "best_loss", "stale"))
        if args.resume:
            state = restore(args.resume, ids)
            if not args.recover:
                cursor = state["step"] * stride
            if not rank:
                print(f"Restored step {state['step']} on {world} ranks, next window {cursor}")
        else:
            generator = torch.Generator().manual_seed(seed)
            weights = {}
            for name in "qkvoabc":
                shape = {"a": (12, 24), "b": (24, 12)}.get(name, (12, 12))
                full = torch.randn(*shape, generator=generator) * 0.12
                axis = 0 if name in ("o", "b") else 1
                weights[name] = full.chunk(world, dim=axis)[rank].clone().contiguous().to(device)
            state = {"step": 0, "w": weights}
            for group in ("m", "v"):
                state[group] = {k: torch.zeros_like(w) for k, w in weights.items()}

        fail_at = getattr(args, "fail_at", None)
        if fail_at is not None and not state["step"] < fail_at <= state["step"] + args.steps:
            parser.error("--fail-at must be within this run's scheduled updates.")

        def save_files(directory, interrupt=False):
            if rank == 0:
                directory.mkdir(parents=True, exist_ok=False)
            dist.barrier()
            if interrupt and rank == world - 1:
                raise RuntimeError("Simulated worker loss before checkpoint publication")
            writer = solve if _MILESTONE == 5 else checkpoint
            writer(directory, state, ids)
            dist.barrier()

        def update(current, offset, sampled=None):
            if not (args.window or args.batch > 1 or args.accumulate > 1 or args.warmup):
                new, losses, _ = fit(ids, current, 1, prompt, 0)
                return new, losses[0]
            # Equal-size windows have equal statistical weight. Apply AdamW once
            # after all micro-batches, using raw moments at the saved boundary.
            window = args.window or len(ids)-1
            step = current["step"] + 1
            lr = 0.015 * min(1., step / max(1, args.warmup))
            params = {k: torch.nn.Parameter(t.clone()) for k,t in current["w"].items()}
            opt = torch.optim.AdamW(params.values(), lr=lr, foreach=False)
            for k,t in params.items():
                t.grad = torch.zeros_like(t)
                opt.state[t] = dict(step=torch.tensor(float(step-1)), exp_avg=current["m"][k].clone(),
                                    exp_avg_sq=current["v"][k].clone())
            loss = ids.new_zeros((), dtype=torch.float32)
            for micro in range(args.accumulate):
                windows = []
                for j in range(args.batch):
                    g = torch.Generator().manual_seed(seed + offset + micro * args.batch + j)
                    start = torch.randint(len(ids)-window, (), generator=g).item()
                    if sampled is not None:
                        sampled.append(start)
                    windows.append(ids[start:start+window+1])
                x = torch.cat([features(piece[:-1]) for piece in windows])
                value, grads = differentiate(x, current["w"], torch.stack(windows)[:, 1:])
                loss += value.detach() / args.accumulate
                for k,t in params.items():
                    t.grad.add_(grads[k].detach(), alpha=1/args.accumulate)
            norm2 = sum(t.grad.square().sum() for t in params.values())
            dist.all_reduce(norm2)
            scale = (norm2.sqrt() + 1e-6).reciprocal().clamp(max=1.)
            for t in params.values():
                t.grad.mul_(scale)
            opt.step()
            return dict(step=step, w={k:t.detach() for k,t in params.items()},
                        m={k:opt.state[t]["exp_avg"] for k,t in params.items()},
                        v={k:opt.state[t]["exp_avg_sq"] for k,t in params.items()}), loss

        def sync():
            if args.cuda:
                torch.cuda.synchronize()

        def benchmark():
            # Keep the original on CPU while measuring CUDA peak allocation.
            import copy
            scratch = copy.deepcopy(state)
            if args.cuda:
                for group in ("w", "m", "v"):
                    state[group] = {k: v.cpu() for k, v in state[group].items()}
            scratch, _ = update(scratch, cursor)
            def stamp():
                if not args.cuda:
                    return time.perf_counter()
                event = torch.cuda.Event(enable_timing=True)
                event.record()
                return event
            def wrap(original):
                def timed(*a, **kw):
                    start = stamp()
                    value = original(*a, **kw)
                    spans.append((start, stamp()))
                    return value
                return timed
            trials = []
            n = args.steps * stride * (args.window or len(ids)-1)
            for trial in range(3):
                spans = []
                sync()
                dist.barrier()
                sync()
                if args.cuda:
                    torch.cuda.reset_peak_memory_stats()
                with _instrument_collective("all_reduce", wrap):
                    start = time.perf_counter()
                    for i in range(args.steps):
                        offset = cursor + (1 + trial * args.steps + i) * stride
                        scratch, _ = update(scratch, offset)
                    sync()
                    elapsed = 1000 * (time.perf_counter() - start)
                if not spans:
                    raise ValueError("No reductions observed. Use synchronous torch.distributed.all_reduce.")
                comm = sum(a.elapsed_time(b) if args.cuda else 1000*(b-a) for a,b in spans)
                memory = torch.cuda.max_memory_allocated() if args.cuda else sum(
                    t.numel()*t.element_size() for k in ("w","m","v") for t in scratch[k].values())
                trials.append(profile(n, elapsed, comm, memory, args.baseline or 1.))
            del scratch
            if args.cuda:
                for group in ("w", "m", "v"):
                    state[group] = {k: v.to(device) for k, v in state[group].items()}
            slow, rate, share, _, efficiency = sorted(trials, key=lambda row: row[1])[1]
            size = max(t[3] for t in trials)
            rates = [round(t[1], 2) for t in trials]
            if not rank:
                metric = "peak CUDA allocation" if args.cuda else "persistent tensor bytes"
                print(f"Profile {world} ranks: {rate:.2f} tokens/s, slowest rank {slow}, {share:.1f}% in reductions, {metric} {size}")
                print(f"Trial range {min(rates)}–{max(rates)} tokens/s")
                if args.baseline:
                    print(f"Efficiency {efficiency:.2f}%")
            return dict(ranks=world, rates=rates, slow=slow, share=round(share, 3), memory=size, tokens=n)

        measurement = benchmark() if args.profile else None
        if args.checkpoints and not rank:
            args.checkpoints.mkdir(parents=True, exist_ok=False)
        losses, validation, sampled = [], [], []
        for _ in range(args.steps):
            state, value = update(state, cursor, sampled if argv is not None else None)
            cursor += args.batch*args.accumulate
            losses.append(value.item())
            score = validation_loss(held, state).item()
            if not math.isfinite(score):
                raise ValueError("Nonfinite validation loss")
            validation.append(score)
            best, stale = (score, 0) if score < best else (best, stale+1)
            step = state["step"]
            if args.checkpoints and step % args.every == 0:
                folder = args.checkpoints / f"step-{step}"
                save_files(folder, args.fail_at == step)
                if rank == 0:
                    meta = dict(world=world, step=step, cursor=cursor, validation=score,
                                seed=seed, stale=stale, best_loss=best, config=config)
                    commit(folder, dict(meta, training_sha256=fingerprint(meta)))
                dist.barrier()
            if args.patience and stale >= args.patience:
                if fail_at is not None:
                    raise ValueError("Early stopping prevented the requested worker interruption")
                if not rank:
                    print("Early stopping at", step)
                break

        # Sample only after the measured training window. Rank zero draws
        # from normalized class probabilities and shares each decision.
        seq = prompt.clone()
        rng = torch.Generator().manual_seed(seed + state["step"])
        with torch.no_grad():
            for _ in range(args.length):
                row = block(features(seq[-12:]), state["w"])[2][0,-1].contiguous()
                scores = row.new_empty(row.numel()*world)
                dist.all_gather_into_tensor(scores, row)
                token = seq.new_empty(1)
                if not rank:
                    if args.temperature:
                        probs = torch.softmax(scores.cpu() / args.temperature, 0)
                        token.copy_(torch.multinomial(probs, 1, generator=rng))
                    else:
                        token[0] = scores.argmax()
                dist.broadcast(token, 0)
                seq = torch.cat([seq, token])
        if rank == 0:
            print("Training loss:", " ".join(f"{v:.4f}" for v in losses))
            print("Validation loss (after update):", " ".join(f"{v:.4f}" for v in validation))
            print(f"Validation perplexity: {math.exp(min(700.,score)):.3f}")
            print("Sample:", "".join(alphabet[i] for i in seq.tolist()))
            print(f"Step {state['step']} on {world} ranks")
        if getattr(args, "save", None):
            save_files(args.save)
            if rank == 0:
                print("Saved", args.save)
        return dict(state=state, sampled=sampled, validation=validation, losses=losses,
                    sequence=seq, measurement=measurement)
    except Exception:
        if owns_group and args.cuda:
            # Closing NCCL can wait for peers that are still in a collective.
            # Exit now, so that torchrun sees the failure and stops them.
            import traceback
            traceback.print_exc()
            sys.stderr.flush()
            os._exit(1)
        raise
    finally:
        if owns_group:
            dist.destroy_process_group()


if __name__ == "__main__":
    _run_project()
```

### Hints
- Use equally shaped receive buffers in rank order. Keep the three columns together until you select the slowest row.
- Convert milliseconds to seconds before computing the rate. The memory maximum can come from a different row.

### Editorial
Taking separate maxima for communication and total time can produce a ratio that no rank observed. Select the critical rank first. This metric describes where one worker spent time. A trace with per-operation timestamps would help locate the worker that delayed a collective.

## Study · Survive an interrupted write
id: dist_transformer_recover_study
minutes: 8
summary: Publish a complete generation, validate its contents and choose a restart point.
concepts: fault tolerance, manifests, replay

A training job has written four directories. Which one do you trust?

| Step | Files | Validation loss | Decision |
|---|---|---|---|
| 2 | All shards and manifest | 1.1 | Best intact validation score |
| 4 | All shards and manifest | 1.4 | Latest intact training state |
| 6 | One truncated shard | 0.9 | Skip even though the score is attractive |
| 7 | Worker lost before commit | Unknown | Ignore partial directory |

A file rename protects one worker's output. A **manifest** makes the whole group visible together. Write into a new directory, wait for every worker, hash each finished file, then publish a small JSON manifest with an atomic rename on the same filesystem. Readers ignore directories without that final record. Recompute hashes before loading tensors. A digest detects accidental changes. Only load checkpoints from a trusted source.

#### Resume the data stream too

For deterministic replay store the seed, the index of the next training window, the optimizer step and the run configuration. The launcher derives each sampled window from the seed and cursor, so a different worker count reads the same data. The next window index is completed updates × micro-batches per update × windows per micro-batch. At step 4 with two of each the next index must be 16. Even if every tensor digest matches, resuming at index 0 silently repeats examples. A job using dropout would also need the relevant generator states. Use the latest valid step to minimize lost work. Choose the lowest validation loss for evaluation.

A real rank failure can leave its peers blocked in a collective. Stop the failed group, start a fresh group and read the same selected generation on every rank. Here the launcher handles process lifetime and you implement the checkpoint protocol.

## Quiz · How much work is lost?
id: dist_transformer_recover_quiz
difficulty: hard
minutes: 2
summary: Distinguish best, latest and incomplete checkpoint generations.
concepts: fault recovery, validation

Steps 3 and 9 are intact with validation losses 1.2 and 1.5. Step 12 has a broken hash. Step 15 has no manifest. Training must reach step 17.

### Blanks
For minimal replay choose step [[9]].

For the best intact validation loss choose step [[3]].

Minimal replay requires [[8]] more updates.

### Hints
- Discard unpublished or damaged directories before comparing step numbers and validation losses.

### Explanation
Only 3 and 9 qualify. The later state has completed nine updates, leaving eight. The lower validation loss belongs to the earlier state.

## Milestone 7 · Recover after losing a worker
id: dist_transformer_recover
difficulty: hard
minutes: 45
summary: Commit checkpoint generations and replay training on a new process group after a worker failure.
concepts: fault recovery, integrity checks, resharding, deterministic replay

Keep the earlier helpers, including `profile`, `checkpoint`, `restore` and `fit`. Implement the following two functions using the standard library. No collectives are needed inside either function.

#### Publish with `commit(folder, meta)`

All ranks have written their shards to a fresh `step-N` directory and passed a barrier. Now one coordinator calls your function.

1. Check that the shards are exactly `rank-0.pt` to `rank-{world-1}.pt`. Raise `ValueError` if one is missing or there is an extra one.
2. Write `manifest.json` **atomically**, so that a reader never sees half a file. It has two keys. `meta` is the dictionary you received, with all its fields. `sha256` maps each shard's filename to the lowercase hex SHA-256 digest of its bytes.

| Field of `meta` | Valid value |
|---|---|
| `world` | The integer 1, 2, 3 or 6 |
| `step`, `cursor` | Nonnegative integers |
| `seed` | An integer |
| `validation` | A finite number, the held-out loss |
| Anything else | Run settings. Keep them unchanged. |

#### Select with `select_checkpoint(root, best=False, accept=None)`

Look at every `step-N` directory in `root` and call this function from `solve`. **Skip** a checkpoint, without raising an error, in any of these cases:

- its manifest is missing or malformed, or a field above is invalid. A boolean does not count as an integer.
- the step in the manifest differs from the directory name
- a shard is missing, there is an extra one, or a digest does not match
- `accept` is given and `accept(folder, meta)` returns false. Call it only after the digests match. The launcher uses it to check run settings and the next data window.

Return `(folder, meta)`, a `Path` and a dictionary. By default choose the highest step **as a number**. With `best=True` choose the lowest validation loss, and the later step on a tie. Raise `ValueError` if no checkpoint is left.

#### Verify your project

Choose **Verify project** to run everything you have built. The runner measures scaling, stops a writer at step 8, damages the checkpoint of step 6 and restarts from step 4 with a different number of workers. Each update uses two micro-batches of two windows, so the next four updates must replay exactly the same 16 windows. The final weights, both AdamW moments, both loss curves and the generated text must match a run without interruption. It tests 2 → 3 and 3 → 2 workers.

#### Run a failure drill

Use a fresh project directory. The first command fails on purpose during the third save. The second resumes from the last intact checkpoint, at step 8, and completes four more steps.

```bash
torchrun --local-addr=127.0.0.1 --nproc-per-node=2 transformer.py --steps 12 --checkpoints runs --every 4 --fail-at 12
torchrun --local-addr=127.0.0.1 --nproc-per-node=3 transformer.py --recover runs --steps 4 --save recovered
```

Compare with an uninterrupted 12-step run. For a second drill, corrupt a copy of the newest complete shard and predict the fallback step. Use `--best` with `--recover` to select for validation.

### Starter
```python
# Project import: profile and checkpoint helpers from milestone 6.

from pathlib import Path
import hashlib
import json


def commit(folder, meta):
    raise NotImplementedError


def select_checkpoint(root, best=False, accept=None):
    # Check accept(folder, meta) after shard validation and before ranking.
    raise NotImplementedError


def solve(root, best=False):
    return select_checkpoint(root, best)
```

### Solution
```python
import torch
import torch.distributed as dist
import torch.nn.functional as F


def attention(x, w):
    a = F.layer_norm(x, (x.size(-1),))
    q, k, v = (a @ w[key] for key in ("q", "k", "v"))
    scores = (q @ k.transpose(-1, -2)) / q.size(-1)**0.5
    mask = torch.ones_like(scores, dtype=torch.bool).triu(1)
    probs = scores.masked_fill(mask, -torch.inf).softmax(-1)
    return (probs @ v) @ w["o"]


def mlp(u, w):
    a = F.layer_norm(u, (u.size(-1),))
    return F.relu(a @ w["a"]) @ w["b"]


@torch.no_grad()
def block(x, w):
    branch = attention(x, w)
    dist.all_reduce(branch)
    u = x + branch
    branch = mlp(u, w)
    dist.all_reduce(branch)
    z = u + branch
    return u, z, z @ w["c"]


def differentiate(x, w, targets):
    u, z, logits = block(x, w)
    peak = logits.amax(-1)
    dist.all_reduce(peak, op=dist.ReduceOp.MAX)
    shifted = logits - peak.unsqueeze(-1)
    width = logits.size(-1)
    ids = dist.get_rank() * width + torch.arange(width, device=x.device)
    hit = targets.unsqueeze(-1) == ids
    exp = shifted.exp()
    stats = torch.stack([exp.sum(-1), (shifted * hit).sum(-1)])
    dist.all_reduce(stats)
    denom, selected = stats
    valid = targets != -100
    count = valid.sum()
    loss = ((denom.log() - selected) * valid).sum() / count
    dlogits = (exp / denom.unsqueeze(-1) - hit.float()) * valid.unsqueeze(-1) / count

    grads = {"c": z.flatten(0, 1).T @ dlogits.flatten(0, 1)}
    dz = dlogits @ w["c"].T
    dist.all_reduce(dz)

    leaves = {name: t.detach().requires_grad_() for name, t in w.items()}
    u = u.detach().requires_grad_()
    du, grads["a"], grads["b"] = torch.autograd.grad(
        mlp(u, leaves), (u, leaves["a"], leaves["b"]), dz)
    du = du.contiguous()
    dist.all_reduce(du)
    du = du + dz
    names = ("q", "k", "v", "o")
    values = torch.autograd.grad(attention(x, leaves), [leaves[k] for k in names], du)
    grads.update(zip(names, values))
    return loss, grads


def train_step(x, w, targets, m, v, step, lr, limit):
    loss, grads = differentiate(x, w, targets)
    squared = sum(g.square().sum() for g in grads.values())
    dist.all_reduce(squared)
    norm = squared.sqrt()
    scale = (limit / (norm + 1e-6)).clamp(max=1)
    updated, first, second = {}, {}, {}
    with torch.no_grad():
        for name, g in grads.items():
            clipped = scale * g
            first[name] = 0.9 * m[name] + 0.1 * clipped
            second[name] = 0.999 * v[name] + 0.001 * clipped.square()
            mh = first[name] / (1 - 0.9**step)
            vh = second[name] / (1 - 0.999**step)
            updated[name] = (1 - lr * 0.01) * w[name] - lr * mh / (vh.sqrt() + 1e-8)
    return loss.detach(), norm.detach(), updated, first, second


# One local shard can now contain several independent 2-wide heads.
one_head = attention


def attention(x, w):
    parts = []
    for i in range(0, w["q"].size(1), 2):
        one = {name: w[name][:, i:i+2] for name in ("q", "k", "v")}
        one["o"] = w["o"][i:i+2]
        parts.append(one_head(x, one))
    return sum(parts)


def features(ids):
    # Shared, frozen token and position features. No trainable embedding table.
    tokens = F.one_hot(ids, 12).float()
    positions = torch.arange(len(ids), device=ids.device)[:, None]
    frequencies = torch.arange(1, 13, device=ids.device)[None, :]
    return (tokens + 0.1 * torch.sin(positions * frequencies * 0.1)).unsqueeze(0)


@torch.no_grad()
def validation_loss(ids, state):
    scores = block(features(ids[:-1]), state["w"])[2][0]
    peak = scores.amax(-1)
    dist.all_reduce(peak, op=dist.ReduceOp.MAX)
    scores = scores - peak[:, None]
    width = scores.size(-1)
    classes = dist.get_rank() * width + torch.arange(width, device=ids.device)
    hit = ids[1:, None] == classes
    stats = torch.stack([scores.exp().sum(-1), (scores * hit).sum(-1)])
    dist.all_reduce(stats)
    return (stats[0].log() - stats[1]).mean()


def fit(ids, state, steps, prompt, length):
    x, targets = features(ids[:-1]), ids[1:].unsqueeze(0)
    losses = []
    for _ in range(steps):
        step = state["step"] + 1
        loss, _, w, m, v = train_step(x, state["w"], targets, state["m"], state["v"], step, 0.015, 1.)
        losses.append(loss.detach())
        state = dict(step=step, w=w, m=m, v=v)
    sequence = prompt.clone()
    for _ in range(length):
        logits = block(features(sequence[-12:]), state["w"])[2][0, -1].contiguous()
        shards = [torch.empty_like(logits) for _ in range(dist.get_world_size())]
        dist.all_gather(shards, logits)
        token = torch.cat(shards).argmax().reshape(1)
        sequence = torch.cat([sequence, token])
    return state, torch.stack(losses), sequence[len(prompt):]


from pathlib import Path


def checkpoint(folder, state, ids):
    folder = Path(folder)
    rank = dist.get_rank()
    world = dist.get_world_size()
    if state is not None:
        # The caller provides a fresh shared directory and joins all writers.
        path = folder / f"rank-{rank}.pt"
        tmp = path.with_suffix(".tmp")
        payload = dict(rank=rank, world=world, step=state["step"])
        for group in ("w", "m", "v"):
            payload[group] = {k: t.detach().cpu().clone() for k, t in state[group].items()}
        torch.save(payload, tmp)
        tmp.replace(path)
        return None

    restored = restore(folder, ids)
    continued, _, _ = fit(ids, restored, 1, ids[:3], 0)
    return restored, continued


def restore(folder, ids):
    folder = Path(folder)
    rank, world = dist.get_rank(), dist.get_world_size()
    files = sorted(folder.glob("rank-*.pt"))
    try:
        parts = [torch.load(f, map_location="cpu", weights_only=True) for f in files]
        for item in parts:
            if not isinstance(item, dict) or any(type(item[k]) is not int for k in ("world", "rank", "step")):
                raise ValueError("Bad metadata")
            for group in ("w", "m", "v"):
                for key in "qkvoabc":
                    t = item[group][key]
                    shape = list({"a": (12, 24), "b": (24, 12)}.get(key, (12, 12)))
                    shape[0 if key in ("o", "b") else 1] //= len(files)
                    if list(t.shape) != shape or t.dtype != torch.float32 or not t.isfinite().all():
                        raise ValueError("Invalid tensor")
    except Exception as exc:
        raise ValueError("Malformed checkpoint") from exc
    if not parts or any(files[i].name != f"rank-{i}.pt" or
                        a["world"] != len(parts) or a["rank"] != i or
                        a["step"] != parts[0]["step"] for i, a in enumerate(parts)):
        raise ValueError("Missing or inconsistent checkpoint shards")
    restored = {"step": parts[0]["step"]}
    for group in ("w", "m", "v"):
        restored[group] = {}
        for name in ("q", "k", "v", "o", "a", "b", "c"):
            dim = 0 if name in ("o", "b") else 1
            full = torch.cat([a[group][name] for a in parts], dim=dim)
            local = full.chunk(world, dim=dim)[rank]
            restored[group][name] = local.clone().contiguous().to(ids.device)
    return restored


def profile(tokens, elapsed_ms, collective_ms, peak_bytes, baseline):
    row = torch.tensor([elapsed_ms, collective_ms, peak_bytes], dtype=torch.float64,
                       device='cuda' if dist.get_backend() == 'nccl' else 'cpu')
    rows = [torch.empty_like(row) for _ in range(dist.get_world_size())]
    dist.all_gather(rows, row)
    times = torch.stack(rows)
    slow = int(times[:, 0].argmax())
    duration, communication, _ = times[slow].tolist()
    rate = 1000 * tokens / duration
    return (slow, rate, 100 * communication / duration,
            int(times[:, 2].max()), 100 * rate / (baseline * len(rows)))


import hashlib
import math
import json
from pathlib import Path


def commit(folder, meta):
    folder = Path(folder)
    if {p.name for p in folder.glob("rank-*.pt")} != {f"rank-{i}.pt" for i in range(meta["world"])}:
        raise ValueError("Unexpected checkpoint files")
    hashes = {}
    for i in range(meta["world"]):
        path = folder / f"rank-{i}.pt"
        if not path.is_file():
            raise ValueError("Incomplete snapshot")
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    tmp = folder / "manifest.tmp"
    tmp.write_text(json.dumps(dict(meta=meta, sha256=hashes)))
    tmp.replace(folder / "manifest.json")


def select_checkpoint(root, best=False, accept=None):
    candidates = []
    for folder in Path(root).glob("step-*"):
        try:
            data = json.loads((folder / "manifest.json").read_text())
            meta, hashes = data["meta"], data["sha256"]
            step, world = meta["step"], meta["world"]
            if type(step) is not int or type(world) is not int or type(meta["validation"]) not in (int, float):
                continue
            if step < 0 or not math.isfinite(meta["validation"]) or not isinstance(hashes, dict):
                continue
            if folder.name != f"step-{step}" or world not in (1, 2, 3, 6):
                continue
            names = {f"rank-{i}.pt" for i in range(world)}
            if names != set(hashes) or names != {f.name for f in folder.glob("rank-*.pt")}:
                continue
            if any(hashlib.sha256((folder / n).read_bytes()).hexdigest() != hashes[n] for n in names):
                continue
            if type(meta["cursor"]) is not int or type(meta["seed"]) is not int or meta["cursor"] < 0:
                continue
            if accept is not None and not accept(folder, meta):
                continue
            key = (meta["validation"] if best else 0, -step)
            candidates.append((key, folder, meta))
        except (OSError, KeyError, TypeError, ValueError, OverflowError):
            continue
    if not candidates:
        raise ValueError("No complete checkpoint")
    _, path, meta = min(candidates, key=lambda item: item[0])
    return path, meta


def solve(root, best=False):
    return select_checkpoint(root, best)
```

### Files
```python file=problem.py
from pathlib import Path
import contextlib
import hashlib
import io
import json
import os
import runpy
import tempfile


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    helpers = runpy.run_path(str(worker))
    problem = helpers["problem"](__file__)

    def run(module, args):
        size, = args
        message = problem.reference(size)
        with tempfile.TemporaryDirectory(prefix="failure-") as tmp:
            env = {"RECOVERY_ROOT": tmp}
            if size == 2:
                helpers["launch"](__file__, module.__file__, 1, env | {"PHASE": "baseline"})
            try:
                helpers["launch"](__file__, module.__file__, size, env | {"PHASE": "save"})
            except AssertionError:
                if not (Path(tmp) / "interrupted").is_file():
                    raise
            else:
                raise AssertionError("Missing worker interruption")
            root = Path(tmp) / "runs"
            assert not (root / "step-8" / "manifest.json").exists(), "Never publish a partial generation."
            path = root / "step-6" / "rank-0.pt"
            path.write_bytes(path.read_bytes()[:-13])
            helpers["launch"](__file__, module.__file__, 5-size, env | {"PHASE": "load"})
        return message

    problem.call = run
    return problem


def protocols(ns, solve, old):
    from unittest.mock import patch
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        folder = root / "step-10"
        folder.mkdir()
        meta = dict(step=10, world=old, seed=21, cursor=40, validation=1.1, run="trial")
        for i in range(old-1):
            (folder / f"rank-{i}.pt").write_bytes(b"complete")
        def reject():
            try:
                ns["commit"](folder, dict(meta))
            except ValueError:
                assert not (folder / "manifest.json").exists(), "Never publish an invalid set."
                return
            raise AssertionError("Reject a missing or extra rank before publishing.")
        reject()
        (folder / f"rank-{old-1}.pt").write_bytes(b"complete")
        extra = folder / "rank-99.pt"
        extra.write_bytes(b"extra")
        reject()
        extra.unlink()
        manifest = folder / "manifest.json"
        manifest.write_text("{")
        try:
            solve(root, False)
        except ValueError:
            pass
        else:
            raise AssertionError("No valid generations must raise ValueError.")
        manifest.unlink()
        # Python 3.10 pathlib caches the OS functions, so observe Path calls directly too.
        with (
            patch("os.replace", wraps=os.replace) as moved,
            patch("os.rename", wraps=os.rename) as renamed,
            patch.object(Path, "replace", autospec=True, side_effect=Path.replace) as replaced_path,
            patch.object(Path, "rename", autospec=True, side_effect=Path.rename) as renamed_path,
        ):
            ns["commit"](folder, dict(meta))
        moves = (moved, renamed, replaced_path, renamed_path)
        assert any(len(c.args) >= 2 and Path(c.args[1]) == manifest and
                   Path(c.args[0]) != manifest for op in moves for c in op.call_args_list), "Publish the manifest by atomic rename."
        data = json.loads(manifest.read_text())
        assert data["meta"] == meta, "Preserve validation, sampler and run metadata."
        assert data["sha256"] == {f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                                  for f in folder.glob("rank-*.pt")}, "Hash every saved shard."
        other = root / "step-9"
        other.mkdir()
        for f in folder.glob("rank-*.pt"):
            (other / f.name).write_bytes(f.read_bytes())
        older = dict(meta, step=9, cursor=36)
        ns["commit"](other, older.copy())
        for fn in (solve, ns["select_checkpoint"]):
            for best in (True, False):
                assert fn(root, best) == (folder, meta), "Choose the later numeric step on a tie."
            for field, bad in [("step", 11), ("cursor", "40"), ("seed", True), ("cursor", -1),
                               ("world", False), ("validation", float("nan"))]:
                manifest.write_text(json.dumps(dict(data, meta=dict(meta, **{field: bad}))))
                assert fn(root) == (other, older), f"Reject invalid {field} metadata."
            manifest.write_text(json.dumps(data))
            extra.write_bytes(b"unexpected")
            assert fn(root) == (other, older), "Reject extra shards when reading."
            extra.unlink()
            manifest.write_text(json.dumps(dict(data, meta=dict(meta, validation=1.5))))
            assert fn(root, True) == (other, older), "Choose the lowest intact validation loss."
            manifest.write_text(json.dumps(data))
        assert ns["select_checkpoint"](root, accept=lambda f, m: f != folder) == (other, older), "Apply accept before ranking."


def check(solve, rank, p, trace):
    import torch
    base = Path(__file__).resolve().parents[1]
    shared = runpy.run_path(str(base / "dist_transformer_profile" / "verification.py"))
    ns = solve.__globals__
    for fn in ("commit", "select_checkpoint", "profile", "checkpoint", "restore", "fit", "differentiate"):
        assert callable(ns.get(fn)), f"Missing project function {fn}."
    tmp = Path(os.environ["RECOVERY_ROOT"])
    root = tmp / "runs"
    phase = os.environ["PHASE"]
    if phase == "baseline":
        shared["measure"](solve, rank, p, trace, tmp, 7)
        return
    run = shared["assemble"](solve, 7)
    options = ["--window", "9", "--batch", "2", "--accumulate", "2", "--warmup", "3", "--length", "5"]
    if phase == "save":
        protocols(ns, solve, p)
        try:
            run(options + ["--steps", "8", "--checkpoints", str(root), "--every", "2", "--fail-at", "8"])
        except RuntimeError as exc:
            if rank == p-1 and "Simulated worker loss" in str(exc):
                (tmp / "interrupted").touch()
                os._exit(86)
            raise
        raise AssertionError("Expected a worker loss at step 8.")
    old = 5-p
    for fn in (solve, ns["select_checkpoint"]):
        folder, meta = fn(root)
        assert folder == root / "step-4", "Skip damaged or incomplete generations."
        assert meta["world"] == old and meta["cursor"] == 16 and meta["seed"] == 73, "Preserve sampler state."
    shared["measure"](solve, rank, p, trace, tmp, 7)
    with contextlib.redirect_stdout(io.StringIO()):
        control = run(options + ["--steps", "8"])
        trace.clear()
        resumed = run(options + ["--steps", "4", "--recover", str(root), "--save", str(tmp / "final")])
    assert resumed["sampled"] == control["sampled"][16:], "Resume at the next window of the shuffled stream."
    assert resumed["state"]["step"] == 8
    compare = runpy.run_path(str(base / "dist_transformer_text" / "language.py"))["compare_state"]
    compare(resumed["state"], control["state"], "Replay")
    final = torch.load(tmp / "final" / f"rank-{rank}.pt", weights_only=True, map_location="cpu")
    assert final.pop("rank") == rank and final.pop("world") == p
    compare(final, control["state"], "Final checkpoint")
    for name in ("losses", "validation"):
        torch.testing.assert_close(resumed[name], control[name][4:], atol=0.00015, rtol=0.0002)
    torch.testing.assert_close(resumed["sequence"], control["sequence"])
    if not rank:
        print(f"Recovered {old} → {p} ranks. Ignored partial step 8 and damaged step 6. Replayed 16 windows from step 4.")
        print(f"VERIFIED {old}->{p} windows=16 weights=ok moments=ok losses=ok sample=ok")
```

### Hints
- Check the exact filename set independently of the hash table. Read only the expected rank files in that folder.
- Compare integer steps. A string sort would put step 9 after step 10. Handle a bad directory locally, then keep searching.

### Editorial
The manifest is a commit point. All tensor files are immutable after publication. A fresh group can reconstruct the logical matrices and remap them to new workers. For a large checkpoint, read just the intersecting rows or columns and validate independently hashed chunks. Compare the extra storage cost with the replay cost you measured in the failure drill.

# Production · Move to NCCL and PyTorch APIs
Learn what changes when tensors live on GPUs, how to debug a stuck job and which library calls replace your loops.

## What changes when the tensors live on GPUs?
id: dist_nccl_study
minutes: 9
summary: Compare Gloo with NCCL, time a GPU collective correctly and collect evidence from a stuck job.
concepts: NCCL, CUDA streams, profiling, debugging, deadlock

Your graded code ran on Gloo with CPU tensors. On NVIDIA GPUs you would use **NCCL**. The calls to `torch.distributed` look the same. What they mean for your clock, your devices and your error messages is different.

#### Give each process its own GPU

`torchrun` sets `LOCAL_RANK`, the position of a process on its host. Select the device before you create any tensors.

```text
local_rank = int(os.environ["LOCAL_RANK"])
torch.cuda.set_device(local_rank)
dist.init_process_group("nccl")
```

`LOCAL_RANK` restarts from 0 on every host, while `dist.get_rank()` counts across the whole job. If you use the global rank as a device number, a job on two hosts with eight GPUs each fails on the second host, because it has no GPU number 8.

#### `wait()` does not mean finished

The CPU puts work into a queue for the GPU, called a **stream**, and moves on. Collectives join the same system. With NCCL, `work.wait()` makes your GPU stream wait for the collective. By default it does **not** make the CPU wait.

| | Gloo on CPU | NCCL on GPU |
|---|---|---|
| After `work.wait()`, can the next tensor operation use the result? | Yes | Yes, the GPU runs it after the collective |
| Has the transfer finished when `wait()` returns? | Yes | Not necessarily |
| Does `time.perf_counter()` around it measure the transfer? | Yes | No |

To measure elapsed time on a GPU, empty the queue before you read each clock.

```text
torch.cuda.synchronize()
start = time.perf_counter()
dist.all_reduce(gradient)
torch.cuda.synchronize()
elapsed = time.perf_counter() - start
```

Use this in benchmarks only. In a training loop it removes the overlap you worked for.

#### Find out why a job is stuck

A mismatch on a GPU can look like a job that does nothing. The default timeout is 10 minutes for NCCL and 30 minutes for the other backends. Collect evidence in this order.

1. **Reproduce it small.** Use two ranks and a short timeout, with Gloo if you can. If it hangs only with NCCL, look at your point-to-point calls first. Two ranks that both post a send before a receive pass with Gloo and [hang with NCCL](#/gym/distributed-gpu/dist_post_study).
2. **Turn on call checks.** With `TORCH_DISTRIBUTED_DEBUG=DETAIL`, PyTorch compares each collective across ranks before running it. Turn it off again when you measure speed.
3. **Record the last calls.** PyTorch's flight recorder keeps recent collectives in memory. Set `TORCH_NCCL_TRACE_BUFFER_SIZE=2000` and `TORCH_NCCL_DUMP_ON_TIMEOUT=true` to write one file per rank when a call times out. Then compare the files with the `torchfrtrace` tool. The [flight recorder tutorial](https://docs.pytorch.org/tutorials/unstable/flight_recorder_tutorial.html) shows the details.
4. **Check the setup.** `NCCL_DEBUG=INFO` prints which devices and network interfaces NCCL selected.

When one rank fails, the others can stay blocked in a collective, and closing the process group can block too. Print the error and end the failed process with `os._exit(1)` instead of cleaning up. `torchrun` then stops the remaining processes on that host.

Save this deliberately broken program as `mismatch.py`. Rank 0 sends eight numbers and rank 1 sends four.

```text
import torch
import torch.distributed as dist

dist.init_process_group("gloo")
size = 8 if dist.get_rank() == 0 else 4
dist.all_reduce(torch.ones(size))
```

Run it twice and compare the last error on each rank.

```bash
torchrun --local-addr=127.0.0.1 --nproc-per-node=2 mismatch.py
TORCH_DISTRIBUTED_DEBUG=DETAIL torchrun --local-addr=127.0.0.1 --nproc-per-node=2 mismatch.py
```

The first run typically ends with a connection error, which only tells you that a peer went away. The second names the cause. This is an extract from PyTorch 2.16.

```text
RuntimeError: Detected mismatch between collectives on ranks.
Rank 0 is running collective: ... OpType=ALLREDUCE, TensorShape=[8] ...
but Rank 1 is running collective: ... OpType=ALLREDUCE, TensorShape=[4] ...
```

This is the comparison you wrote in [Find the first broken collective](#/gym/distributed-gpu/collective_mismatch).

## Quiz · Why is this all-reduce so fast?
id: dist_nccl_quiz
difficulty: medium
minutes: 2
summary: Explain an impossible timing on NCCL and repair the measurement.
concepts: NCCL, CUDA streams, benchmarking

A colleague times a 1 GB all-reduce on two GPUs with NCCL.

```python
start = time.perf_counter()
work = dist.all_reduce(gradient, async_op=True)
work.wait()
print(time.perf_counter() - start)
```

It prints 0.0002 seconds, which would mean about 5 TB per second. Which statements are correct? Select all that apply.

### Choices
- [x] `wait()` made the GPU stream wait, but it returned to the CPU before the transfer had finished.
- [x] Calling `torch.cuda.synchronize()` before each clock reading makes the measurement include the transfer.
- [ ] The next GPU operation on `gradient` may read a half-reduced tensor unless you call `synchronize()` first.
- [ ] Removing `async_op=True` is enough to make this timing correct.
- [ ] The number is right, because NCCL sends only the difference between the tensors.

### Hints
- Which processor does `time.perf_counter()` observe, and which one moves the data?

### Explanation
The clock measured how long the CPU needed to queue the work. `wait()` orders later GPU operations after the collective, so using `gradient` next is safe. That ordering happens on the GPU, and the CPU does not see it. A call without `async_op=True` also returns once the work is queued and ordered, so it has the same problem. Synchronize before both clock readings.

## Time a collective on a device with a queue
id: dist_measure
difficulty: hard
minutes: 30
summary: Benchmark work that runs asynchronously and report the slowest rank, not your own clock.
concepts: benchmarking, CUDA streams, NCCL, stragglers, profiling

Write the timing loop you would use for NCCL. You do not need a GPU. The grader passes in a simulated device that queues work as a GPU does, and three functions to use it.

- `run()` adds the collective to the queue and returns almost at once. On a GPU this is `dist.all_reduce(buffer)`.
- `sync()` waits until the queue is empty. On a GPU this is `torch.cuda.synchronize()`.
- `clock()` returns the CPU time in seconds, like `time.perf_counter()`.

#### What to do

1. Call `run()` exactly `warmup` times without measuring. The first calls are slow, because connections are set up.
2. Measure `repeats` further calls of `run()`, one at a time. Each time must contain the whole collective and nothing that was queued before it.
3. **After** the last measurement, exchange the times with a single `dist.all_reduce` with MAX on a **float64** tensor of `repeats` elements. For each repetition this gives the time of the slowest rank.

Work from earlier code can still be in the queue when your function starts. `repeats` is odd and positive, and `warmup` can be 0.

#### Output

Return `(median, spread)` as Python floats, equal on all ranks.

- `median` is the median over the repetitions of the slowest rank's time, in seconds.
- `spread` is the largest of these times minus the smallest, divided by the median.

Suppose rank 0 measures 1, 5 and 2 ms and rank 1 measures 4, 1 and 3 ms. The slowest times are 4, 5 and 3 ms. The median is 4 ms and the spread is 0.5. Both ranks alone would report a smaller median, 2 or 3 ms.

**Submit** checks two and three processes. If you have a machine with PyTorch, run the same function there in [the torchrun lab](#/gym/distributed-gpu/torchrun_lab).

#### Optional · Try it on two GPUs

If **Run on** offers **Cloud 2 × T4**, choose it and press **Run**. Two processes then run your code with NCCL, one on each GPU. After the simulated checks, your function times real all-reduces of 4 KiB, 1 MiB and 64 MiB. Estimate the [startup and rate](#/gym/distributed-gpu/dist_link_study) from the output. A run uses about 1 cent of your daily cloud allowance and is not recorded. **Submit** still records a pass on the CPU.

### Starter
```python
import torch
import torch.distributed as dist


def solve(run, sync, clock, warmup, repeats):
    start = clock()
    for _ in range(repeats):
        run()
    # What did this clock really measure?
    return (clock() - start) / repeats, 0.0
```

### Solution
```python
import torch
import torch.distributed as dist


def solve(run, sync, clock, warmup, repeats):
    for _ in range(warmup):
        run()
    times = []
    for _ in range(repeats):
        sync()
        start = clock()
        run()
        sync()
        times.append(clock() - start)
    slowest = torch.tensor(times, dtype=torch.float64)
    dist.all_reduce(slowest, op=dist.ReduceOp.MAX)
    median = slowest.median()
    return median.item(), ((slowest.max() - slowest.min()) / median).item()
```

### Files
```python file=problem.py
import os
from pathlib import Path
import runpy


def build():
    worker = Path(__file__).resolve().parents[1] / "dist_gradient" / "workers.py"
    return runpy.run_path(str(worker))["problem"](__file__)


class Device:
    """A CPU clock and one queue. Only sync() makes the CPU wait for the queue."""

    def __init__(self, durations, pending, trace):
        self.durations, self.trace = list(durations), trace
        self.now, self.calls = 100., 0
        self.idle_at = self.now + pending

    def clock(self):
        assert not self.trace, "Exchange the times after the last measurement."
        return self.now

    def run(self):
        assert not self.trace, "Exchange the times after the last measurement."
        assert self.calls < len(self.durations), "Too many calls of run(). Use warmup + repeats."
        self.now += 2e-5
        self.idle_at = max(self.idle_at, self.now) + self.durations[self.calls]
        self.calls += 1

    def sync(self):
        self.now = max(self.now, self.idle_at)


def check(solve, rank, p, trace):
    import random
    import statistics
    # A slow warm-up, a busy queue at the start, and a different straggler in each repetition.
    for warmup, repeats, pending in [(2, 5, 0.05), (0, 3, 0.02), (3, 1, 0.), (1, 9, 0.5)]:
        rng = random.Random(900 + repeats)
        rows = [[0.2 + 0.1 * r for _ in range(warmup)] + [rng.uniform(0.001, 0.009) for _ in range(repeats)]
                for r in range(p)]
        if repeats == 3:  # the two-rank example from the statement
            rows = [[t / 1000 for t in ([1, 5, 2], [4, 1, 3], [1, 1, 1])[r]] for r in range(p)]
        slowest = [max(times) + 2e-5 for times in zip(*rows)][warmup:]
        median = statistics.median(slowest)
        trace.clear()
        device = Device(rows[rank], pending, trace)
        got = solve(device.run, device.sync, device.clock, warmup, repeats)
        assert device.calls == warmup + repeats, f"Call run() {warmup + repeats} times, not {device.calls}."
        assert trace == [("MAX", repeats)], f"Expected one MAX of {repeats} elements, got {trace}"
        assert isinstance(got, tuple) and len(got) == 2, "Return (median, spread)."
        for name, value, want in zip(("median", "spread"), got, (median, (max(slowest) - min(slowest)) / median)):
            assert abs(float(value) - want) <= 1e-8 + 1e-6 * want, (
                f"{name} with warmup={warmup}, repeats={repeats}: expected {want:.6f}, got {float(value):.6f}")
    if os.environ.get("GYMHUB_RANK_DEVICE") == "cuda":
        measure_gpus(solve, rank)


def measure_gpus(solve, rank):
    """Report real all-reduces. Their speed never decides a pass."""
    import time
    import torch
    import torch.distributed as dist
    for kib in (4, 1024, 65536):
        buffer = torch.zeros(kib * 256, device="cuda")
        median, spread = solve(lambda: dist.all_reduce(buffer), torch.cuda.synchronize, time.perf_counter, 5, 11)
        if rank == 0:
            print(f"Real all-reduce of {kib:>5} KiB: median {1000 * median:8.3f} ms, spread {100 * spread:.0f}%")
```

### Hints
- Before you read the start time, the queue must be empty. Before you read the end time, it must be empty again.
- Keep a list of times. A reduction between two measurements would disturb the next one.
- Reduce first and take the median second. The slowest rank can change from one repetition to the next.

### Editorial
Without the first `sync()`, the time includes the warm-up or other earlier work. Without the second one, it contains only the time to queue the call, a few microseconds here.

The order of the two statistics matters. A synchronous training step waits for the slowest rank **in that step**. If ranks take turns being slow, each rank's own median looks fine while every step is late.

Report the spread together with the median. A new setting that is 3% faster means little if the repetitions differ by 20%.

#### PyTorch lab solution

```python
def measure(run, sync, clock, warmup, repeats, device):
    for _ in range(warmup):
        run()
    times = []
    for _ in range(repeats):
        sync()
        start = clock()
        run()
        sync()
        times.append(clock() - start)
    slowest = torch.tensor(times, dtype=torch.float64, device=device)
    dist.all_reduce(slowest, op=dist.ReduceOp.MAX)
    median = slowest.median()
    return median.item(), ((slowest.max() - slowest.min()) / median).item()
```

## Which PyTorch API replaces your loop?
id: dist_api_study
minutes: 10
summary: Map each lab to its library counterpart, then check two of them against numbers you already know.
concepts: DistributedDataParallel, FSDP, DTensor, DeviceMesh, distributed checkpointing

You wrote the communication by hand to see what must happen. At work, start with the library version. Your own version remains useful as a small reference when the library's result surprises you.

| You built | PyTorch provides | What it does for you |
|---|---|---|
| [Synchronized replicas](#/gym/distributed-gpu/dist_ddp) | `DistributedDataParallel` | Broadcasts starting weights and averages gradients in buckets during backward |
| [A sharded layer](#/gym/distributed-gpu/dist_fsdp) | `fully_shard`, known as FSDP2 | Gathers weights and scatters gradients layer by layer |
| [A split MLP](#/gym/distributed-gpu/dist_mlp) | `DTensor` | Tracks how a tensor is split and which sum it still needs |
| [Row and column groups](#/gym/distributed-gpu/dist_mesh) | `init_device_mesh` | Creates and names the groups of a grid |
| [Pipeline stages](#/gym/distributed-gpu/dist_pipeline) | `torch.distributed.pipelining` | Runs schedules such as 1F1B |
| [Save and reshard](#/gym/distributed-gpu/dist_transformer_resume) | `torch.distributed.checkpoint` | Saves shards and loads them into a different layout |

#### Check two of them yourself

Save this as `apis.py`. It needs PyTorch and two CPU processes.

```text
import torch
import torch.distributed as dist
from torch.distributed.device_mesh import init_device_mesh
from torch.distributed.tensor import Shard, distribute_tensor
from torch.nn.parallel import DistributedDataParallel

dist.init_process_group("gloo")
rank = dist.get_rank()

# Rank 0 starts at zero. Rank 1 starts somewhere else.
model = torch.nn.Linear(1, 1, bias=False)
torch.nn.init.constant_(model.weight, 5.0 * rank)
ddp = DistributedDataParallel(model)
target = torch.tensor([[1.0 + 2 * rank]])
loss = ((ddp(torch.ones(1, 1)) - target) ** 2).mean()
loss.backward()
torch.optim.SGD(ddp.parameters(), lr=0.1).step()
print(f"rank {rank} weight {model.weight.item():.4f}")

# Two input features on two ranks, as in the row-sharded layer.
mesh = init_device_mesh("cpu", (2,), mesh_dim_names=("shard",))
x = distribute_tensor(torch.tensor([[2.0, 3.0]]), mesh, [Shard(1)])
w = distribute_tensor(torch.tensor([[1.0, 4.0], [2.0, 0.0]]), mesh, [Shard(0)])
y = x @ w
print(f"rank {rank} placement {y.placements} result {y.full_tensor().tolist()}")
dist.destroy_process_group()
```

```bash
torchrun --local-addr=127.0.0.1 --nproc-per-node=2 apis.py
```

Predict the weight before you run it. Zero start, targets 1 and 3 and learning rate 0.1 are the numbers from the [replica lab](#/gym/distributed-gpu/dist_ddp), so both ranks print **0.4000**. Rank 1 began at 5. DDP copied rank 0's weight when you wrapped the model.

The second part prints a `Partial(sum)` placement on both ranks. `DTensor` knows that each rank holds partial products and still owes a SUM. Asking for `full_tensor()` performs it and gives `[8, 8]`. You can check that by hand from `2 × [1, 4] + 3 × [2, 0]`.

#### Mistakes the library cannot fix

- **Uneven batches.** DDP averages over ranks, not over examples. If the batch sizes differ, weight the losses as you did in the [uneven batch lab](#/gym/distributed-gpu/dist_gradient).
- **Gradient accumulation.** Inside `ddp.no_sync()`, include the **forward** pass as well as the backward pass. Otherwise the gradients still synchronize at every microbatch.
- **Skipped layers.** If a rank does not use some parameters in a step, DDP can raise an error or hang, because it expects a gradient for each one. The option `find_unused_parameters=True` handles this at the cost of extra work per step. This is the idle branch from the [overlap lab](#/gym/distributed-gpu/dist_overlap).
- **Different code paths.** Every rank must still make the same calls in the same order. An evaluation that runs only on rank 0 can hang the job if it uses the wrapped model.

**Finish with your own test.** Replace one hand-written part of your transformer project with its library version, and compare the weights after three steps. Agreement within rounding error tells you that you understand both.

# Optional hardware lab
Run the same calculations with one process per worker and check every rank against a dense reference.

## Run your collectives with torchrun
id: torchrun_lab
minutes: 30
summary: Replace incorrect local calculations with real distributed PyTorch code, then measure your own link.
concepts: torch.distributed, torchrun, Gloo, NCCL, all-reduce

Save [distributed_gpu.py](/static/distributed_gpu.py) and open it in an editor. This optional lab runs on your machine with a distributed build of PyTorch. The starter sets up a process group, passes only local tensors to your functions and checks each result against a single-process calculation. It deliberately starts with four **incorrect** implementations.

#### Start on two CPU processes

From the folder containing the file, run the first command. Read the per-rank error, fix `gradient` and run it again. Repeat for the other functions.

```bash
torchrun --local-addr=127.0.0.1 --nproc-per-node=2 distributed_gpu.py gradient
torchrun --local-addr=127.0.0.1 --nproc-per-node=2 distributed_gpu.py linear
torchrun --local-addr=127.0.0.1 --nproc-per-node=2 distributed_gpu.py softmax
torchrun --local-addr=127.0.0.1 --nproc-per-node=2 distributed_gpu.py measure
```

| Function to edit | What is local | What to return |
|---|---|---|
| [gradient](#/gym/distributed-gpu/dist_gradient) | Mean gradient vector and integer count | Global example-weighted mean on every rank, including idle workers |
| [linear](#/gym/distributed-gpu/dist_linear) | Input slice, matching weight rows and full bias | Full output vector on every rank |
| [softmax](#/gym/distributed-gpu/dist_softmax) | One vocabulary shard | Just this shard's probabilities under the global softmax |
| [measure](#/gym/distributed-gpu/dist_measure) | The times on this rank's clock | The median and spread of the slowest rank's time |

Use `dist.all_reduce(buffer, op=dist.ReduceOp.SUM)` or `dist.ReduceOp.MAX`. These calls update the tensor in place. All ranks must make matching calls in the same order, even when the local example count is zero. A local vocabulary may have a different length from its neighbors, so reduce scalar summaries. Each process exercise includes the corresponding lab solution in its own editorial after submission. For credit on the board, submit the linked exercises in the table.

#### Change the world size and device

Once each task passes, check all of them together. The first command uses Gloo on three CPU processes. The second needs a CUDA build of PyTorch with NCCL and two visible NVIDIA GPUs.

```bash
torchrun --local-addr=127.0.0.1 --nproc-per-node=3 distributed_gpu.py all
torchrun --local-addr=127.0.0.1 --nproc-per-node=2 distributed_gpu.py all --cuda
```

If Gloo cannot resolve the network interface on macOS, run `export GLOO_SOCKET_IFNAME=lo0` in the same terminal and retry. If the default port is busy, add `--master-port=29579` before the filename.

The launcher sets `LOCAL_RANK` to select a device on this host. The process group rank identifies the worker across the job. The script checks every rank and prints a pass line per task. These checks run outside the board and do not affect your graded exercise count.

#### Measure your own link

After `measure` passes, the script times real all-reduces from 4 KiB to 16 MiB. It fits the [startup and rate](#/gym/distributed-gpu/dist_link_study) to the smallest and largest size, then predicts the sizes in between. This is a sample from two CPU processes. Yours will differ. On two NVIDIA T4 GPUs with NCCL, the same script measured a startup of 75 µs and a rate of 4.0 GB/s.

```text
All-reduce on 2 ranks (gloo), startup 403 us, 1.64 GB/s
   KiB  median ms  spread  predicted ms
     4      0.405     62%         0.405
    64      0.434     63%         0.443
  1024      0.989     42%         1.041
  4096      2.866     43%         2.955
 16384     10.612     26%        10.612
```

Run it with and without `--cuda` if you can, and answer three questions.

1. Where is the prediction off by more than the spread? A library can switch algorithms between small and large tensors, which one straight line cannot describe.
2. At which size does the transfer take as long as the startup? Tensors much smaller than this gain from being packed together.
3. On GPUs, remove the second `sync()` and run it again. How fast does your network appear to be now?

**Explain your result.** Which functions return identical outputs across ranks? Why can two correct softmax outputs have different lengths? Predict which test breaks if you move bias inside the reduction, then try it.
