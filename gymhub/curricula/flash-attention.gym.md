---
id: flash-attention
title: FlashAttention from FA1 to FA4
publish: upload
langs: python
gpu: false
order: 0.6
prerequisites: gpu-interview
next: flash-kernels, triton, gpu
---

Learn how FlashAttention computes the same weighted average with less GPU memory traffic. Start with one query, trace the online softmax and compare FA1–FA4. The explanations, quizzes and Python exercises work without a GPU.

- [FlashAttention](https://arxiv.org/pdf/2205.14135): Algorithm 1, normalized output after each tile.
- [FlashAttention-2](https://arxiv.org/pdf/2307.08691): Section 3, query ownership and delayed normalization.
- [FlashAttention-3](https://arxiv.org/pdf/2407.08608): Overlapping matrix products and softmax on Hopper.
- [FlashAttention-4](https://arxiv.org/pdf/2603.05451): Section 3.1.4, conditional rescaling on Blackwell.
- [Triton fused attention tutorial](https://triton-lang.org/main/getting-started/tutorials/06-fused-attention.html): Compare your kernel with a full forward and backward implementation.

# Foundations · What is FlashAttention?
Compute one attention row by hand, then see why a GPU benefits from working in tiles.

## What does attention compute?
id: attention_basics
minutes: 10
summary: Turn queries and keys into weights, use them to mix values, then stream one row a tile at a time.
concepts: self-attention, QKV, softmax, causal masking, online softmax

**FlashAttention computes exact attention in small blocks.** A straightforward implementation writes a score for every pair of tokens to GPU memory. FlashAttention uses each block of scores immediately and keeps just enough information to finish each row. Both methods include every allowed key. Different rounding can produce small numerical differences.

Start with one row. By the end of this lesson you should be able to explain why its output is 7, why hiding a key changes the weights of the other keys, and how to reach 7 while reading one key at a time.

#### One token asks a question

For the three tokens “The”, “cat” and “slept”, compute one output feature for the final token. Each attention head uses learned projections to turn the token representations into three sets of vectors.

| Vector | Job in this head |
|---|---|
| Query Q | Describes what the current position is looking for. |
| Key K | Participates in a similarity score with that query. |
| Value V | Supplies the information mixed into the output. |

Each query gets a row of scores, one score per key. For N tokens and a head width of D, Q, K and V each have shape [N, D] in this course. Different heads and batches can run independently.

#### Do the arithmetic for one row

First, take the dot product of the query with every key and divide by √D. The division keeps score magnitudes from growing too quickly as the head gets wider. Then **softmax** converts scores into nonnegative weights that sum to one. Finally, multiply those weights by the values and add.

Use scaled scores `[0, 0, log(2)]` and values `[2, 6, 10]` for one feature. Here and throughout the course, log means natural logarithm unless we specify a base.

| Key | Score | Exponential | Weight | Value | Contribution |
|---|---|---|---|---|---|
| The | 0 | 1 | ¼ | 2 | 0.5 |
| cat | 0 | 1 | ¼ | 6 | 1.5 |
| slept | log(2) | 2 | ½ | 10 | 5 |

The exponentials sum to 4. The output feature is **0.5 + 1.5 + 5 = 7**. Repeat this weighted sum for every feature, using the same weights. These numbers illustrate the computation and do not come from a trained model.

**Hide the last key.** With only “The” and “cat” visible, each has weight ½. The output becomes 4. When “slept” arrives, those two weights both shrink to ¼. The next challenge is to update 4 to 7 without storing the old scores.

#### From one row to all rows

For one head, matrix multiplication computes all the dot products at once. Read each row of this pseudocode as one query and each score column as one key.

```python
scores = (Q @ K.T) / sqrt(D)          # [N, N]
weights = softmax(scores, dim=-1)     # normalize each row
output = weights @ V                  # [N, D]
```

In **full attention**, every query sees every key. In **causal attention**, query i can see only keys j ≤ i. Exclude future positions before the softmax. Setting their scores to zero would still give them weight because exp(0) = 1.

<figure class="diagram">
<svg role="img" aria-label="Causal attention: mask the future keys, softmax each row, weight the values" viewBox="0 0 480 170" width="480" style="max-width:100%" text-anchor="middle">
<text x="70" y="18" class="d-muted d-bold">1 · Scores Q·Kᵀ/√D</text>
<rect x="15" y="30" width="20" height="20" rx="3" class="d-a"/><rect x="37" y="30" width="20" height="20" rx="3" class="d-fill"/><text x="47.0" y="45" class="d-muted">×</text><rect x="59" y="30" width="20" height="20" rx="3" class="d-fill"/><text x="69.0" y="45" class="d-muted">×</text><rect x="81" y="30" width="20" height="20" rx="3" class="d-fill"/><text x="91.0" y="45" class="d-muted">×</text><rect x="103" y="30" width="20" height="20" rx="3" class="d-fill"/><text x="113.0" y="45" class="d-muted">×</text>
<rect x="15" y="52" width="20" height="20" rx="3" class="d-b"/><rect x="37" y="52" width="20" height="20" rx="3" class="d-b"/><rect x="59" y="52" width="20" height="20" rx="3" class="d-fill"/><text x="69.0" y="67" class="d-muted">×</text><rect x="81" y="52" width="20" height="20" rx="3" class="d-fill"/><text x="91.0" y="67" class="d-muted">×</text><rect x="103" y="52" width="20" height="20" rx="3" class="d-fill"/><text x="113.0" y="67" class="d-muted">×</text>
<rect x="15" y="74" width="20" height="20" rx="3" class="d-a"/><rect x="37" y="74" width="20" height="20" rx="3" class="d-a"/><rect x="59" y="74" width="20" height="20" rx="3" class="d-a"/><rect x="81" y="74" width="20" height="20" rx="3" class="d-fill"/><text x="91.0" y="89" class="d-muted">×</text><rect x="103" y="74" width="20" height="20" rx="3" class="d-fill"/><text x="113.0" y="89" class="d-muted">×</text>
<rect x="15" y="96" width="20" height="20" rx="3" class="d-a"/><rect x="37" y="96" width="20" height="20" rx="3" class="d-a"/><rect x="59" y="96" width="20" height="20" rx="3" class="d-a"/><rect x="81" y="96" width="20" height="20" rx="3" class="d-a"/><rect x="103" y="96" width="20" height="20" rx="3" class="d-fill"/><text x="113.0" y="111" class="d-muted">×</text>
<rect x="15" y="118" width="20" height="20" rx="3" class="d-a"/><rect x="37" y="118" width="20" height="20" rx="3" class="d-a"/><rect x="59" y="118" width="20" height="20" rx="3" class="d-a"/><rect x="81" y="118" width="20" height="20" rx="3" class="d-a"/><rect x="103" y="118" width="20" height="20" rx="3" class="d-a"/>
<text x="70" y="160" class="d-muted">× = future key, masked</text>
<path class="d-line" d="M135 85L168 85" marker-end="url(#d-arrow)"/>
<text x="225" y="18" class="d-muted d-bold">2 · Softmax row 1 (green)</text>
<rect x="182" y="105" width="34" height="25" rx="3" class="d-b"/><text x="199" y="148" class="d-muted">0.25</text>
<rect x="232" y="55" width="34" height="75" rx="3" class="d-b"/><text x="249" y="148" class="d-muted">0.75</text>
<text x="225" y="160" class="d-muted">two visible keys</text>
<path class="d-line" d="M282 85L312 85" marker-end="url(#d-arrow)"/>
<text x="395" y="18" class="d-muted d-bold">3 · Weight the values</text>
<rect x="322" y="58" width="146" height="56" rx="7" class="d-c"/>
<text x="395" y="81" class="d-text">0.25 × 2 + 0.75 × 6</text>
<text x="395" y="102" class="d-text d-bold">= 5</text>
<text x="395" y="140" class="d-muted">output = weights · V</text>
</svg>
<figcaption>Mask before the softmax, then normalize each row and mix the values. Here a row sees two keys with scores 0 and log(3), so their weights are ¼ and ¾. Adapted from Chapter 32 of <a href="https://ykirpichev.github.io/llm-book-site/32-flashattention-and-io-aware-exact-attention.html">Engineering Large Language Models</a>.</figcaption>
</figure>

#### Stream the row one tile at a time

With 4,096 tokens, each query has 4,096 scores. FlashAttention never keeps the whole row. It reads the keys a **tile** (a few keys) at a time and carries just three numbers per query from one tile to the next.

| State | Meaning | Start |
|---|---|---|
| m | Largest score read so far | −∞ |
| z | Sum of exp(score − m) over the keys read | 0 |
| a | Sum of exp(score − m) × value over the keys read | 0 |

At any moment the output is **a ÷ z**. Subtracting m keeps every exponential at most 1, so nothing overflows, and the shift cancels in the division. There is one rule. **When a tile brings a score above m, first multiply the old z and a by exp(old m − new m)**, because the old terms were measured against the old maximum. Then add the tile's own terms.

Here is “The cat slept” again, one key per tile.

| Tile | Score | m | Old z and a × | z | a | a ÷ z |
|---|---|---|---|---|---|---|
| 1 · The | 0 | 0 | nothing yet | 1 | 2 | 2 |
| 2 · cat | 0 | 0 | 1 (m unchanged) | 1 + 1 = 2 | 2 + 6 = 8 | 4 |
| 3 · slept | log(2) | log(2) | exp(0 − log(2)) = ½ | 2 × ½ + 1 = 2 | 8 × ½ + 10 = 14 | 7 |

After two tiles the running answer is 4, the hidden-key answer. The third tile raises m, halves both old sums and adds its own weight exp(log(2) − log(2)) = 1. The result 14 ÷ 2 = 7 equals the dense answer, and no old score was stored.

<figure class="diagram">
<svg role="img" aria-label="Two tile states merged under one maximum give 5, not the average 4" viewBox="0 0 480 194" width="480" style="max-width:100%" text-anchor="middle">
<rect x="4" y="14" width="176" height="62" rx="7" class="d-a"/>
<text x="92" y="36" class="d-text d-bold">Tile A · score 0, V 2</text>
<text x="92" y="58" class="d-text">m = 0, z = 1, a = 2</text>
<rect x="4" y="96" width="176" height="62" rx="7" class="d-b"/>
<text x="92" y="118" class="d-text d-bold">Tile B · score log 3, V 6</text>
<text x="92" y="140" class="d-text">m = log 3, z = 1, a = 6</text>
<path class="d-line" d="M182 45L214 76" marker-end="url(#d-arrow)"/>
<path class="d-line" d="M182 127L214 98" marker-end="url(#d-arrow)"/>
<rect x="220" y="34" width="256" height="96" rx="7" class="d-c"/>
<text x="348" y="56" class="d-text d-bold">Common max m = log 3</text>
<text x="348" y="78" class="d-text">scale A by exp(0 − log 3) = ⅓, B by 1</text>
<text x="348" y="100" class="d-text">z = ⅓ + 1 = 4/3,  a = ⅔ + 6 = 20/3</text>
<text x="348" y="122" class="d-text d-bold">output a ÷ z = 5</text>
<text x="240" y="182" class="d-muted">Wrong: averaging the tiles' own outputs, (2 + 6) ÷ 2 = 4, ignores that B carries 3× the weight.</text>
</svg>
<figcaption>Each tile keeps m, z and a. To combine them, rescale both to the larger maximum, add the sums and divide once. Adapted from Chapter 31 of <a href="https://ykirpichev.github.io/llm-book-site/31-softmax-normalization-top-k-and-sampling.html">Engineering Large Language Models</a>.</figcaption>
</figure>

For a longer treatment with derivations, see [Chapter 32, FlashAttention and IO-Aware Exact Attention](https://ykirpichev.github.io/llm-book-site/32-flashattention-and-io-aware-exact-attention.html), of Yury Kirpichev's *Engineering Large Language Models* (free, CC BY 4.0). The diagrams in this lesson are adapted from it.

**Try a six-token example.** The widget streams a longer row. It has six tokens, numbered 0 to 5, and each token has a query, a key and a value. To keep the arithmetic visible, each of these is a single number instead of a vector. **Q4** means the query of token 4: the widget computes token 4's output, so its scores are Q4 × K0, Q4 × K1 and so on up to K5, already scaled. The K row shows the keys and V the values. The outlined columns are the next tile. Before each *Next tile*, predict what the tile will do to m, then read the step box to see how z and a changed. P shows each read key's current share of the weight, exp(score − m) ÷ z. Watch the old shares shrink when a larger score arrives. After the last tile, a ÷ z equals *Dense*, the answer computed with every key at once.

Then choose Q0 and Causal. Which tiles can you skip? Why is the final output exactly 2?

```widget
flash-attention
```

Only the first key is visible to Q0 under the causal mask. It gets all the weight. You now have everything needed to [trace the memory cost](#/gym/flash-attention/memory_traffic).

## Why does FlashAttention use tiles?
id: memory_traffic
minutes: 7
summary: Compare materialized attention with tiled attention and account for the memory each needs.
concepts: GPU memory, tiling, fusion, online softmax, recomputation

**The output has N rows, but a straightforward implementation writes N² scores.** With 4,096 tokens, one head produces 16,777,216 scores. At two bytes each, that is 32 MiB for one matrix. Writing a second matrix of probabilities costs another 32 MiB of storage if both are live at once.

Scale that to a model. With 2,048 tokens and 32 heads, one FP16 score or probability tensor across all heads is 256 MiB. Writing scores and probabilities and reading each back moves at least 1 GiB before Q, K, V or the output are counted. FlashAttention keeps a few numbers per row and a small output accumulator on chip, so what it saves grows with N, not N². Total traffic can still be larger than the inputs, because different query tiles reread K and V.

#### Follow the data

A GPU has large device memory, often called HBM, and much smaller on-chip storage such as registers and shared memory. Arithmetic can stall while the GPU transfers data. A kernel is a function launched on the GPU. Fusing several operations into a single kernel lets intermediate results stay close to the processors.

| Step | Straightforward implementation | FlashAttention |
|---|---|---|
| Scores | Write the full QKᵀ matrix to device memory. | Form a small block of scores on chip. |
| Softmax | Read the scores and write a matrix of probabilities. | Update a maximum and a weight sum for each query in the block. |
| Mix values | Read probabilities and multiply by V. | Immediately add this tile's weighted values to a running vector. |
| Finish | Write the output. | Normalize the vector and write the output. |

A **tile** is a small rectangle of the full matrix. A program can hold a block of queries and visit successive blocks of keys and values. Once the program has incorporated a score tile, it can reuse that storage for the next one.

**Experiment.** Double the sequence length. What grows fourfold? Now change only the tile width. Which quantity stays fixed?

```widget
flash-attention mode=memory
```

At 4,096 tokens, a 64 × 64 tile of FP16 scores takes **8 KiB**. There are 64 query blocks and 64 key blocks, so the grid covers 4,096 score tiles. A program can reuse its tile space 64 times as it works across one query block.

The calculator counts score storage alone. Q, K, V, output, accumulators, concurrent blocks and other working storage also take space. Larger tiles can improve data reuse but consume more registers and shared memory, which can reduce the number of blocks that run at once.

#### What still costs work?

Full attention still evaluates all N² query–key pairs. At fixed head width the arithmetic remains quadratic. The [original FlashAttention paper](https://arxiv.org/abs/2205.14135) shows how to cut data movement and avoid saving the full score and probability matrices. The speedup depends on the input shape, precision, hardware and baseline. A framework's optimized attention call may already use a fused kernel.

During training, backward needs probabilities again. Instead of saving every probability, forward can save one number per query, the **log-sum-exp** of its scores. Backward recomputes each tile and recovers the probabilities with `exp(score − logsumexp)`. Extra arithmetic can be cheaper than moving a large saved matrix.

For the three-token row, the saved log-sum-exp is `log(4)`. Backward recovers the last weight as `exp(log(2) − log(4)) = ½`. How can we compute that same log-sum-exp when we see only a few keys at a time?

## What changes when context doubles?
id: memory_check
difficulty: easy
minutes: 2
summary: Predict the change in score storage and arithmetic at a fixed tile shape.
concepts: complexity, tiling, memory

Full attention grows from 4,096 to 8,192 tokens. Keep the number of heads, feature width, precision and tile shape fixed. What happens to the number of score dot products and the storage for **one** score tile?

### Choices
- [ ] Twice as many dot products and twice as much tile storage.
- [x] Four times as many dot products and the same tile storage.
- [ ] The same number of dot products and four times as much tile storage.
- [ ] Twice as many dot products and the same tile storage.

### Hints
- There is one dot product per query–key pair. A tile covers only a fixed rectangle of pairs.

### Explanation
Doubling both axes of the score matrix multiplies its area by four. A fixed 64 × 64 tile still holds 4,096 entries. More tiles must be processed to cover the larger matrix.

# FA1 · Keep a running answer
Use a single query to see why a tile with a larger maximum changes the weight of everything you have already read.

## Merge two tiles without losing the old weights
id: version_map
minutes: 7
summary: Repair an incorrect weighted average and trace the state shared by all four versions.
concepts: FlashAttention, softmax, tiling

Return to “The cat slept.” The scores are `[0, 0, log(2)]` and the values are `[2, 6, 10]`. The first tile has two keys and an average of 4. The second has one key with value 10. Averaging 4 and 10 gives 7. That happens to work because the two tiles carry equal weight. If the last score were zero, the correct answer would be 6.

<figure class="diagram">
<svg role="img" aria-label="Three equal-score keys split over parts: merged sums give 2, averaged local means give 1.5" viewBox="0 0 480 208" width="480" style="max-width:100%" text-anchor="middle">
<rect x="10" y="10" width="140" height="56" rx="7" class="d-a"/>
<text x="80" y="32" class="d-text d-bold">Part A · 1 key</text>
<text x="80" y="54" class="d-text">V: 0</text>
<path class="d-line" d="M80 68L80 88" marker-end="url(#d-arrow)"/>
<rect x="10" y="92" width="140" height="30" rx="7" class="d-fill"/>
<text x="80" y="112" class="d-text">z = 1, a = 0</text>
<rect x="170" y="10" width="140" height="56" rx="7" class="d-a"/>
<text x="240" y="32" class="d-text d-bold">Part B · 2 keys</text>
<text x="240" y="54" class="d-text">V: 3, 3</text>
<path class="d-line" d="M240 68L240 88" marker-end="url(#d-arrow)"/>
<rect x="170" y="92" width="140" height="30" rx="7" class="d-fill"/>
<text x="240" y="112" class="d-text">z = 2, a = 6</text>
<rect x="330" y="10" width="140" height="56" rx="7" class="d-b"/>
<text x="400" y="32" class="d-text d-bold">Part C · 0 keys</text>
<text x="400" y="54" class="d-text">all masked</text>
<path class="d-line" d="M400 68L400 88" marker-end="url(#d-arrow)"/>
<rect x="330" y="92" width="140" height="30" rx="7" class="d-fill"/>
<text x="400" y="112" class="d-text">z = 0, a = 0</text>
<rect x="10" y="140" width="225" height="36" rx="7" class="d-box"/>
<text x="122" y="163" class="d-text">✗ Local means (0 + 3) ÷ 2 = 1.5</text>
<rect x="245" y="140" width="225" height="36" rx="7" class="d-c"/>
<text x="357" y="163" class="d-text d-bold">✓ Merged sums (0 + 6) ÷ 3 = 2</text>
<text x="240" y="198" class="d-muted">All scores are 0, so every visible key has the same weight. An empty part adds nothing.</text>
</svg>
<figcaption>Part A carries a third of the weight and part B two thirds, so their local answers cannot be averaged. Adding z and a, then dividing once, gives the true answer 2. Adapted from Chapter 32 of <a href="https://ykirpichev.github.io/llm-book-site/32-flashattention-and-io-aware-exact-attention.html">Engineering Large Language Models</a>.</figcaption>
</figure>

The same rule lets independent programs each process part of a row and merge later. Skip an empty part before rescaling, since its m is −∞.

#### What survives between tiles?

You streamed this state in [the first lesson](#/gym/flash-attention/attention_basics). Here the first tile holds two keys, the second holds one, and you can see what breaks when the rescale is wrong. Recall why m exists: a large score can make exp overflow. Subtracting the same m from every score multiplies every exponential by the same factor, so it cancels in the final division.

| State | Meaning | After the first two keys |
|---|---|---|
| m | Largest visible score so far | 0 |
| z | Sum of shifted weights, called the mass | 1 + 1 = 2 |
| a | Sum of shifted weights times values | 2 + 6 = 8 |

The output is `a / z = 4`. In a real head, a has one entry per value feature. All features share m and z.

#### A new maximum changes the units

The last score raises m from 0 to log(2). An old weight of 1 now counts as ½ because `exp(0 − log(2)) = ½`. Halve **both** old sums. The new key has shifted weight 1 and contributes 10 to the numerator. The output becomes `(8 × ½ + 10) / (2 × ½ + 1) = 7`.

**Break the update.** Choose “Neither” and predict the output before looking at the result. Then set the last score to 0. Why does the bug disappear? Try log(8) and repair the update.

```widget
flash-attention mode=merge
```

#### Translate the trace into code

Start with `m = −∞`, `z = 0` and `a = 0`. Skip an entirely masked tile. Otherwise, for one row of scaled scores s and the corresponding values V, use this update.

```text
t     = max(m, max(s))
alpha = exp(m - t)
p     = exp(s - t)
z     = alpha * z + sum(p)
a     = alpha * a + p @ V
m     = t
```

With the first visible tile, alpha is zero. Later, a constant maximum gives alpha = 1. When the maximum rises, alpha lies between zero and one. After the last tile, return `a / z` and, for training, save `m + log(z)`.

**FA1 and FA2 store different forms of the same state.** FA1 keeps the normalized output between tiles. Recover a as `out × z` before merging. FA2 keeps a directly and divides once at the end. The next Python exercise asks for the FA1 form.

#### How the versions fit together

Each version removes a different bottleneck in the same row calculation.

| Version | What held the row up | What to practice | What to check |
|---|---|---|---|
| FA1 | Writing the score and probability matrices to memory | Keep a normalized output between visits to a query | Can you recover the old weighted sum? |
| FA2 | Too few independent blocks, and warps sharing partial rows | Assign each program a query tile and divide once | Can you skip future keys and still include the diagonal? |
| FA3 | Hopper matrix units waiting on loads and softmax | Start the next score product during softmax | Which operations can run together? |
| FA4 | Blackwell matrix units outpacing exponentials | Allow small increases in the score maximum | Do you know the scale of the stored sums? |

The bottleneck column follows the FA1 to FA4 summary in [Chapter 32 of *Engineering Large Language Models*](https://ykirpichev.github.io/llm-book-site/32-flashattention-and-io-aware-exact-attention.html).

The math target stays `softmax(Q Kᵀ / √d) V`. The FP32 exercises model selected ideas from each paper. The [FP16 hardware lab](#/gym/flash-kernels/fp16_tiles) explores the instructions and scheduling choices available on H100 and B200. The paper names describe the ideas being studied, so a higher version number alone cannot predict the winner.

**Choose a session.** Start with FA1 for a ten-minute warm-up. If you already solved [tiled attention](#/gym/gpu-interview/flash_attention_tiles), go straight to [the FA2 program](#/gym/flash-attention/query_tile). For a GPU session, open [the kernel lab](#/gym/flash-attention/kernel_lab).

## Recover the old numerator
id: normalized_row
difficulty: easy
minutes: 10
summary: Return the normalized state after every key tile for one row.
concepts: FlashAttention, online softmax, rescaling

Implement `solve(scores, values, block)`. Both lists have the same positive length. Scores are already scaled, values are scalars and `block >= 1`. Visit consecutive tiles, including a short final tile.

Return a list of triples `[m, z, out]`, one per tile. Over the prefix seen so far, `m` is the maximum score, `z = Σ exp(score − m)`, and `out` is the softmax-weighted average. Keep only this triple between tiles. Use the **normalized** output in your next update as in FA1.

For `scores=[0,0,0]`, `values=[2,6,10]`, `block=2`, return `[[0,2,4], [0,3,6]]`. A plain average of the two tile averages would give 7.

### Starter
```python
from math import exp

def solve(scores, values, block):
    m, z, out = float("-inf"), 0.0, 0.0
    trace = []
    for start in range(0, len(scores), block):
        tile = scores[start:start + block]
        # Change the scale of the old state, then include this tile.
        # Append a fresh [m, z, out] after each update.
    return trace
```

### Hints
- The old output was divided by z. Undo that division before adding the new weighted values.
- If the maximum rises, one unit of old weight becomes `exp(old_m - new_m)` units of new weight.

### Solution
```python
from math import exp

def solve(scores, values, block):
    m, z, out = float("-inf"), 0.0, 0.0
    trace = []
    for start in range(0, len(scores), block):
        tile = scores[start:start + block]
        new_m = max(m, max(tile))
        old_weight = z * exp(m - new_m)
        weights = [exp(s - new_m) for s in tile]
        z = old_weight + sum(weights)
        out = (old_weight * out + sum(w * values[start+i] for i, w in enumerate(weights))) / z
        m = new_m
        trace.append([m, z, out])
    return trace
```

### Tests
```python
solve([0,0,0], [2,6,10], 2) == [[0,2,4],[0,3,6]]  # unequal tile sizes
solve([0,0,0.6931471805599453], [2,6,10], 2) == [[0,2,4],[0.6931471805599453,2,7]]  # larger maximum
solve([-1000], [-7], 8) == [[-1000,1,-7]]  # one negative score
solve([1000,1001,999,1004,1002], [-3,5,2,0,9], 1) == [[1000, 1.0, -3.0], [1001, 1.3678794411714423, 2.848468629040039], [1001, 1.5032147244080551, 2.7720805120504775], [1004, 1.0748406542556836, 0.19301867523326527], [1004, 1.2101759374922962, 1.1779129167405684]]  # avoid overflow
solve([-5,-2,-9,-6,-2,-2,-1], [1,-1,2,4,0,6,7], 3) == [[-2, 1.0506989503334185, -0.9026269298166467], [-2, 3.069014589222153, 1.6698758636897904], [-1, 2.129027372030049, 4.1734247641569]]  # tied maximum
```

### Editorial
Think of the previous answer as one extra value whose weight is `z × exp(m − new_m)`. In the opening example the old weight falls from 2 to 1, the new key contributes weight 1, and `(4 + 10) / 2 = 7`. This costs linear time, with one tile of scratch space. In FA1 a key/value tile can serve many query tiles as their states are read and written back.

## Merge attention across devices
id: shard_merge
difficulty: medium
minutes: 12
summary: Combine per-device attention results for one query row without the full score row.
concepts: FlashAttention, online softmax, distributed inference, KV cache sharding

**The same idea, one level up.** Long-context serving often splits one sequence's KV cache across several GPUs. Each GPU attends the same query to its own keys and sends back three numbers per row: its maximum score `m`, its shifted mass `l = Σ exp(score − m)` and its **normalized** output `out`. Every partial answer is correct on its own device. The merged answer is not their average.

Implement `solve(shards)`. Each shard is `[m, l, out]`, where `out` is a list of floats (one value per feature, the same width for every nonempty shard). A device that holds no keys for this row sends `[None, 0, None]`. Return the merged `[m, l, out]` in the same format, so your function could merge the results of earlier merges. If every shard is empty, return `[None, 0, None]`.

For `[[0, 2, [4]], [0, 1, [10]]]` return `[0, 3, [6]]`. Averaging the two outputs gives 7, which is wrong: the first device saw two keys and the second saw one.

### Starter
```python
def solve(shards):
    # Averaging the outputs ignores how much mass each device saw.
    # Fix the weights, then make the result safe for very large scores.
    full = [s for s in shards if s[0] is not None]
    if not full:
        return [None, 0, None]
    m = max(s[0] for s in full)
    l = sum(s[1] for s in full)
    width = len(full[0][2])
    out = [sum(s[2][i] for s in full) / len(full) for i in range(width)]
    return [m, l, out]
```

### Hints
- Give each device a weight equal to its mass expressed in the units of the global maximum: `l × exp(m − global_m)`.
- The merged output is the weighted average of the normalized outputs, and the merged `l` is the sum of those weights.
- Subtract the global maximum before calling `exp`, or a score near 1000 overflows.

### Solution
```python
from math import exp

def solve(shards):
    full = [s for s in shards if s[0] is not None and s[1] > 0]
    if not full:
        return [None, 0, None]
    m = max(s[0] for s in full)
    weights = [s[1] * exp(s[0] - m) for s in full]
    l = sum(weights)
    width = len(full[0][2])
    out = [sum(w * s[2][i] for w, s in zip(weights, full)) / l for i in range(width)]
    return [m, l, out]
```

### Tests
```python
solve([[0, 2, [4]], [0, 1, [10]]]) == [0, 3, [6]]  # averaging fails here
solve([[None, 0, None], [2, 1, [7, 1]]]) == [2, 1, [7, 1]]  # empty partition
solve([[None, 0, None], [None, 0, None]]) == [None, 0, None]  # no keys at all
solve([[3, 2, [5]], [5, 1, [1]]]) == [5, 1.2706705664732254, [1.8520558313536062]]  # uneven mass, later maximum
solve([[-1000, 1, [3, -2]], [1000, 2, [5, 4]], [None, 0, None]]) == [1000, 2.0, [5.0, 4.0]]  # overflow without a shift
solve([[1, 4, [0.5, 2]], [1, 4, [0.5, 2]], [4, 0.5, [-3, 8]], [2, 7, [1, 1]]]) == [4, 1.8456435295992004, [-0.19153468056153958, 3.112161142942627]]  # four devices, late peak
solve([[0.25, 1.5, [2]]]) == [0.25, 1.5, [2.0]]  # one device
```

### Editorial
Write each device's partial result as mass and an average. Device i holds mass `l_i` measured relative to its own peak `m_i`. In the units of the global peak `m`, that mass is `l_i exp(m_i − m)`. The merged output is the mass-weighted average of the device outputs. The merged mass is the sum of the converted masses. This is the same correction FA1 applies between key tiles (Algorithm 1, line 11 of the FlashAttention paper), so a tile, a GPU or a whole node can be treated as one shard. Averaging only works when every device happens to hold the same mass. In the first test the devices hold masses 2 and 1, so the answer is (2 × 4 + 1 × 10) / 3 = 6, not 7. Only `[m, l, out]` crosses the network, so communication per row grows with the head width, not with the sequence length.

# FA2 · Own a query tile
Move the query loop into the launch grid. Practice the exact tile boundaries before writing the inner loop in Triton or CUDA.

## Which keys does this program visit?
id: tile_bounds
difficulty: easy
minutes: 3
summary: Count key tiles for an interior block of a causal head.
concepts: causal mask, Triton

**Why split the queries?** Every query normalizes its own row. Two programs can own different rows without combining partial outputs. Splitting the key axis instead would require merging statistics for the same query. [FA2](https://arxiv.org/abs/2307.08691) exposes more parallel work across query blocks and reduces non-matrix arithmetic. Keeping a numerator until the end saves a vector division on each intermediate tile.

A **program** here is one instance of a Triton kernel. In the CUDA exercises a thread block does the corresponding work. If eight heads each have 1,024 queries, one program per head gives only eight independent programs. Splitting each head into groups of 32 queries gives 8 × 32 = 256 programs. Each still visits the keys its queries need.

One head has 10 tokens numbered 0 through 9. A program owns query rows 4 through 7 inclusive. Keys arrive in blocks of three, starting at 0. Under the causal rule `key <= query`, how many key blocks must this program load if it skips every entirely future block?

### Answer
- 3

### Hints
- Find the largest key used by any row in this program.

### Explanation
Load keys 0–2, 3–5 and 6–8. Mask 8 for every row here and mask 5–7 wherever they exceed the query index. Skip the last block starting at 9.

## Write one causal query program
id: query_tile
difficulty: hard
minutes: 25
summary: Compute one block of output vectors, log-sum-exp and the key tile count.
concepts: FlashAttention-2, causal mask, logsumexp, tiling

Implement `solve(Q, K, V, start, rows, block)` in NumPy. Each input is a list of `N` rows. Q and K have width `d`, V has width `dv`. One program owns rows `start` through `min(start + rows, N) - 1`. All dimensions and tile sizes are positive, with `0 <= start < N`.

For query i, use scores `Q[i] · K[j] / √d` for `j <= i`. Stream key/value tiles of width `block` starting at key zero. Skip entirely future tiles. Keep an **unnormalized** vector per row and divide just once after the loop. Form at most one tile of scores at a time.

Return `[output, lse, visits]`. Output contains only the owned rows, each of width `dv`. For each owned row return the natural log of the sum of the exponentials of its visible scores in `lse`. Count each loaded key tile once per program in `visits`.

For each owned row, compute `lse = m + log(z)`. A tile can contain a visible key for one row and no visible keys for another. Count the visit once and preserve the state of the fully masked row.

With three zero scores per row, `V=[[2],[6],[10]]`, `start=1`, `rows=4`, `block=2`, the result is `[[[4],[6]], [log(2),log(3)], 2]`. The second tile is entirely masked for query 1.

### Starter
```python
import numpy as np

def solve(Q, K, V, start, rows, block):
    q, k, v = (np.asarray(x, dtype=float) for x in (Q, K, V))
    end = min(start + rows, len(q))
    ids = np.arange(start, end)
    m = np.full(len(ids), -np.inf)
    z = np.zeros(len(ids))
    acc = np.zeros((len(ids), v.shape[1]))
    visits = 0
    for j in range(0, end, block):
        keys = np.arange(j, min(j + block, len(k)))
        visits += 1
        # Compute and mask this score tile. Update m, z and acc.
    # Return [output, lse, visits] using lists for the arrays.
```

### Hints
- Use global indices in the comparison `keys[None, :] <= ids[:, None]`. A masked score is negative infinity.
- Take the maximum of each tile row and its previous maximum. Even if the tile row is fully masked, key zero was visible in the first tile.
- Broadcast one scale per row with `scale[:, None]`. Recover log-sum-exp by adding m to the log of z.

### Solution
```python
import numpy as np

def solve(Q, K, V, start, rows, block):
    q, k, v = (np.asarray(x, dtype=float) for x in (Q, K, V))
    end = min(start + rows, len(q))
    ids = np.arange(start, end)
    m = np.full(len(ids), -np.inf)
    z = np.zeros(len(ids))
    acc = np.zeros((len(ids), v.shape[1]))
    visits = 0
    for j in range(0, end, block):
        keys = np.arange(j, min(j + block, len(k)))
        visits += 1
        scores = q[start:end] @ k[keys].T / np.sqrt(q.shape[1])
        scores[keys[None, :] > ids[:, None]] = -np.inf
        new_m = np.maximum(m, scores.max(axis=1))
        alpha = np.exp(m - new_m)
        p = np.exp(scores - new_m[:, None])
        acc = alpha[:, None] * acc + p @ v[keys]
        z = alpha * z + p.sum(axis=1)
        m = new_m
    return [(acc / z[:, None]).tolist(), (m + np.log(z)).tolist(), visits]
```

### Tests
```python
solve([[0],[0],[0]], [[0],[0],[0]], [[2],[6],[10]], 1, 4, 2) == [[[4],[6]], [0.69314718056,1.09861228867], 2]  # masked row and partial tile
solve([[1],[2],[3]], [[-2],[900],[3]], [[-3,4],[1,1],[6,0]], 0, 1, 2) == [[[-3,4]],[-2],1]  # future key would win
solve([[1,0],[0,2]], [[1,0],[0,1]], [[1,2],[3,4]], 0, 2, 1) == [[[1.0, 2.0], [2.608859365013914, 3.608859365013914]], [0.7071067811865475, 1.6318352839548387], 2]  # scale by head width
solve([[1],[1],[1],[1]], [[1000],[999],[1002],[1003]], [[1],[2],[7],[-4]], 2, 2, 2) == [[[6.104778473022103], [-0.9320628164630991]], [1002.1698460195563, 1003.361849039092], 2]  # late maximum
solve([[2,0],[1,1],[0,1],[3,2],[1,-2]], [[0,1],[1,0],[2,-1],[0,0],[1,1]], [[3],[2],[1],[0],[-1]], 1, 3, 3) == [[[2.5], [2.435946100171984], [1.5125610975271315]], [1.4002539617464929, 1.258797203834439, 3.413594346562747], 2]  # unaligned query start
solve([[1]], [[-800]], [[2,4,6]], 0, 4, 8) == [[[2,4,6]], [-800], 1]  # one token
```

### Editorial
A query program can keep its numerator until the last key tile. For each row, multiply both saved sums by `exp(old_m − new_m)`, add the new contributions, then store the new maximum. The loop ends after `ceil(end / block)` visits. A row with no visible keys in a later tile keeps its old maximum and adds zeros. LSE is useful in backward because a probability can be recovered as `exp(score − lse)`.

## Finish the Triton update
id: triton_update
difficulty: medium
minutes: 5
summary: Fill the mask, rescale direction and reduction axis in a Triton kernel.
concepts: Triton, causal mask, rescaling

The kernel has loaded a tile with zero padding. `s` is a matrix of scaled scores, `i` and `j` hold global query and key indices, and `N` is the sequence length. Fill the causal comparison, the two names in the exponent and the key reduction axis. Use `m` and `new_m` exactly as written.

### Blanks
```python
visible = (j[None, :] < N) & (j[None, :] [[<=]] i[:, None])
s = tl.where(visible, s, -float("inf"))
new_m = tl.maximum(m, tl.max(s, axis=1))
alpha = tl.exp([[m]] - [[new_m]])
p = tl.exp(s - new_m[:, None])
z = z * alpha + tl.sum(p, axis=[[1]])
acc = acc * alpha[:, None] + tl.dot(p, v, input_precision="ieee")
m = new_m
```

### Hints
- The diagonal is visible. For a rising maximum the multiplier must be at most one.

### Explanation
Each query row reduces over columns. A zero-padded key still has a finite dot product, so the score mask is necessary. Using a strict comparison would leave query zero with no visible keys.

## Assign query rows to CUDA warps
id: cuda_warp_rows
difficulty: medium
minutes: 5
summary: Divide a query tile between warps so each warp owns its output rows.
concepts: CUDA, FlashAttention-2, warps

A CUDA block of 128 threads owns 16 query rows of one head. Its four warps get consecutive, disjoint groups of rows. Within a warp, each lane handles one of 32 output columns. All warps reuse a shared K/V tile. The tile loader and the attention math are supplied.

Fill in the four **integer constants** for the warp index, lane index, rows per warp and row offset. Use zero-based indexing. Every thread participates in both barriers, including threads whose query rows are past the end.

### Blanks
```cpp
int warp = threadIdx.x / [[32]];
int lane = threadIdx.x % [[32]];
int first = blockIdx.x * 16 + warp * [[4]];
for (int j = 0; j < N; j += 32) {
    load_kv_tile(j);
    __syncthreads();
    for (int r = 0; r < [[4]]; ++r) {
        if (first + r < N)
            update_row(first + r, lane, j);
    }
    __syncthreads();
}
```

### Hints
- Threads 0–31 form warp zero. Divide the 16 query rows evenly across the warps.

### Explanation
Warp 2 owns rows 8–11 within the block. Its lanes cooperate on the same output rows, so no other warp has a partial numerator to merge into them. The first barrier waits for the shared tile to be ready. The second prevents an early overwrite. In a causal kernel you can also bound the outer loop by the last query in the block.

# FA3 · Overlap independent work
Model one way to hide softmax latency while respecting the dependencies of the two matrix products.

## Find the independent operation
id: overlap_dependency
difficulty: medium
minutes: 3
summary: Decide what can run while a tile's probabilities are computed.
concepts: FlashAttention-3, dependencies, Tensor Cores

**What can overlap?** A tile needs two matrix products. First compute scores from Q and K, then mix V with weights derived from those scores. Between them sits a row reduction and exponentiation. [FA3](https://arxiv.org/abs/2407.08608) uses asynchronous operations on Hopper to keep different parts of the GPU busy at the same time. The next two exercises isolate the dependency that makes this possible.

The first score product `S0 = Q @ K0.T` just finished. Softmax is computing the unnormalized weights `P0` on the scalar units. Both K tiles and both V tiles are already on chip. What useful work can you issue immediately on an independent matrix unit?

### Choices
- [ ] Multiply P0 by V0.
- [x] Compute S1 from Q and K1.
- [ ] Divide the final output by the row sum.
- [ ] Compute P1 from S1.

### Hints
- Check which operands are ready before softmax finishes.

### Explanation
The second score product only needs Q and K1. The first value product needs P0, which is still in flight. Overlapping the next score product with the current softmax requires room for both tiles.

## Schedule a two-stage attention loop
id: overlap_tiles
difficulty: medium
minutes: 15
summary: Simulate one tile of lookahead and include the final drain.
concepts: FlashAttention-3, pipelining, latency

Implement `solve(qk, softmax, pv)`. The three nonempty, equal-length lists give positive integer durations per key tile in arbitrary ticks. Use this simplified FA3 schedule with two buffers.

1. Run the first QK product alone, starting at time 0.
2. For tile i, start its softmax and the **next** QK product together. There is no next product for the last tile.
3. Wait for both to finish. The matrix unit now runs the current PV product. Only after PV finishes may the next iteration start.

Return `[serial_ticks, pipelined_ticks, pv_starts]`, where the last item is the list of start times for the PV products. Serial execution runs everything one operation at a time. Ignore transfer and synchronization costs.

For `qk=[4,4]`, `softmax=[3,3]`, `pv=[2,2]`, return `[18,15,[8,13]]`. The first softmax starts at tick 4 and ends at 7. The next score product occupies the matrix unit until 8, so PV₀ starts at 8. The last softmax has no later product to overlap. PV₁ starts at 13 and finishes at 15.

**Change one duration.** Set softmax to 6 ticks. Which operation now delays PV₀? Then try one tile. Explain why lookahead saves no time.

```widget
flash-attention mode=schedule
```

The diagram uses the same durations for each tile. Your function must also handle unequal durations. For tile i, the time saved is the shorter of its softmax and the **next** score product. The final tile saves zero ticks in this model.

### Starter
```python
def solve(qk, softmax, pv):
    serial = sum(qk) + sum(softmax) + sum(pv)
    starts = []
    # Account for the first product, the overlap and the final tile.
    return [serial, 0, starts]
```

### Hints
- Only the first QK runs in the prologue. For tile i, the product that can hide behind softmax is indexed by i + 1.
- The duration of two concurrent operations with a common start is the longer duration.

### Solution
```python
def solve(qk, softmax, pv):
    serial = sum(qk) + sum(softmax) + sum(pv)
    t = qk[0]
    starts = []
    for i, duration in enumerate(softmax):
        ahead = qk[i + 1] if i + 1 < len(qk) else 0
        t += max(duration, ahead)
        starts.append(t)
        t += pv[i]
    return [serial, t, starts]
```

### Tests
```python
solve([4,4], [3,3], [2,2]) == [18,15,[8,13]]  # next product is slower
solve([5], [3], [7]) == [15,15,[8]]  # no lookahead
solve([9,1,4], [6,2,7], [1,2,3]) == [35,32,[15,20,29]]  # bottleneck changes
solve([3,2,4,6], [2,4,6,8], [1,2,3,4]) == [45, 33, [5, 10, 18, 29]]  # exact overlap
```

### Editorial
Each overlap saves `min(softmax[i], qk[i+1])` ticks. That gives an independent check on your total. The very first QK and the last softmax are exposed, even if every other pair overlaps perfectly. For an interview follow-up, describe what might happen to occupancy if the second score tile doubles register use.

# FA4 · Choose when to rescale
Keep the same attention result while reducing the number of times you multiply the running output vector.

## Keep the old reference or move it?
id: scale_boundary
difficulty: medium
minutes: 3
summary: Track a score shift through two small increases.
concepts: FlashAttention-4, numerical stability

**Why would a maximum be expensive?** When a larger score arrives, the usual update rescales every component of the old numerator. With a width of 64, that is a vector of 64 numbers for every affected row. A small change in the maximum may be safe to ignore temporarily.

[FlashAttention-4](https://arxiv.org/pdf/2603.05451) targets Blackwell GPUs. We will study one of its techniques, conditional rescaling. A common shift cancels in the final division, so it may lag behind the true maximum. The important invariant is that the old sums and the incoming tile use the **same** shift. If the allowed gap is τ, any new shifted weight is at most exp(τ). A larger threshold leaves less headroom before overflow.

In this exercise the stored shift is 6. We only change it when the next tile maximum exceeds the stored shift by **strictly more** than 2. Two tiles arrive with maxima 8 and 9. What shifts do we use for them, in order?

### Choices
- [ ] 8, 9
- [ ] 6, 6
- [x] 6, 9
- [ ] 8, 8

### Hints
- When you skip a rescale, the old sums still refer to the old shift.

### Explanation
The first gap equals the threshold, so the shift stays 6. The second gap is now 3. Changing to 9 requires multiplying both old sums by `exp(6 − 9)`. Comparing only consecutive tile maxima would miss the second update.

## Spend fewer rescales
id: conditional_rescale
difficulty: hard
minutes: 18
summary: Implement a thresholded online softmax and report exactly which tiles rescaled the accumulator.
concepts: FlashAttention-4, softmax, numerical stability

**Try the threshold first.** Compare the stored shifts at τ = 0 and τ = 2. Count how many times the vector must be rescaled. Watch the final answer as you move the slider.

```widget
flash-attention mode=rescale
```

Write `solve(scores, values, block, tau)` for a single query. Scores are finite and already scaled. Each value is a vector of the same positive width. Process the nonempty input in consecutive tiles of size `block >= 1`. This is a per-row model of the FA4 conditional rescaling idea. Use natural exponentials and `0 <= tau <= 5`.

- Initialize a shift from the first tile maximum. Initialization is free.
- On later tiles, move the shift to the tile maximum only when `tile_max - shift > tau`. Rescale both previous sums when you move it.
- Compute new weights relative to the **stored shift**, even when some weights exceed one. Keep the unnormalized vector and divide once at the end.

Return `[output_vector, logsumexp, changed]`, where `changed` lists zero-based tile indices at which you rescaled existing state. A dense answer alone will miss the trace. You can check your answer by repeating the run with `tau=0`. The output and log-sum-exp should agree within rounding.

For `scores=[6,8,9]`, `values=[[1],[1],[1]]`, `block=1`, `tau=2`, return `[[1], 9.3490122, [2]]`.

### Starter
```python
from math import exp, log

def solve(scores, values, block, tau):
    shift = max(scores[:block])
    z = 0.0
    acc = [0.0] * len(values[0])
    changed = []
    for start in range(0, len(scores), block):
        tile = scores[start:start + block]
        # Decide whether to change the shift, then accumulate this tile.
    # Return [output_vector, logsumexp, changed].
```

### Hints
- If you change the shift from r to t, multiply the old weights by `exp(r - t)`. Compute that factor before assigning the new shift.
- The log of the original weight sum is `shift + log(z)`, even if the shift differs from the maximum.

### Solution
```python
from math import exp, log

def solve(scores, values, block, tau):
    shift = max(scores[:block])
    z = 0.0
    acc = [0.0] * len(values[0])
    changed = []
    for start in range(0, len(scores), block):
        tile = scores[start:start + block]
        peak = max(tile)
        if peak - shift > tau:
            factor = exp(shift - peak)
            z *= factor
            acc = [x * factor for x in acc]
            shift = peak
            changed.append(start // block)
        for i, s in enumerate(tile, start):
            weight = exp(s - shift)
            z += weight
            for j, x in enumerate(values[i]):
                acc[j] += weight * x
    return [[x / z for x in acc], shift + log(z), changed]
```

### Tests
```python
solve([6,8,9], [[1],[1],[1]], 1, 2) == [[1],9.3490122,[2]]  # cumulative drift
solve([0,0,0], [[1,2],[3,4],[5,6]], 2, 0) == [[3,4],1.098612288668,[]]  # tied scores
solve([1000,1001,1002,1004,1006], [[1,-3],[7,4],[2,0],[5,8],[-1,2]], 2, 3) == [[-0.20384772997976972, 2.6677136249509514], 1006.1508890418654, [2]]  # threshold and short final tile
solve([1000,1001,1002,1004,1006], [[1,-3],[7,4],[2,0],[5,8],[-1,2]], 2, 0) == [[-0.2038477299797698, 2.6677136249509514], 1006.1508890418654, [1, 2]]  # same answer, more rescales
solve([-1000], [[4,-1]], 4, 1) == [[4,-1],-1000,[]]  # no initial rescale
solve([-3,1,0,-2,2,4], [[5],[1],[-3],[4],[9],[6]], 2, 5) == [[5.988697957465918], 4.1879959474740955, []]  # finish below threshold
```

### Editorial
A common shift cancels in a normalized average. Keeping it fixed leaves the previous sums intact and bounds new weights by `exp(tau)`. Skipping the multiply is useful only if the hardware actually avoids work. A branchless select that evaluates both branches can preserve the result while saving no instructions. A production implementation also has to choose a safe threshold for its precision and account for how rows share execution resources.

# Serving lab · Sharded attention under traffic
Take the device merge into a serving loop. Size a sharded KV cache, read a per-worker trace and reproduce a scheduling regression on CPU before you touch a GPU.

## Size a sharded KV cache
id: kv_shard_cost
difficulty: easy
minutes: 8
summary: Count the KV cache each worker holds and the bytes it sends per generated token.
concepts: KV cache, context parallelism, distributed inference, communication

**Memory moves, the answer does not.** Split one long sequence's KV cache across workers by token. Every worker keeps keys and values for its tokens in every layer. When the model generates the next token, each worker attends the new query to its own keys and sends back the summary from [Merge attention across devices](#/gym/flash-attention/shard_merge): `m` and `l` as two 4-byte floats, plus one output vector of `head_dim` values per query head.

Implement `solve(tokens, workers, layers, q_heads, kv_heads, head_dim, dtype_bytes)`. Deal the tokens as evenly as possible, so no two workers differ by more than one token. Return `[largest_worker_bytes, sent_bytes]`:

- `largest_worker_bytes`: KV cache bytes on the busiest worker. One token stores a key and a value for every layer and KV head.
- `sent_bytes`: bytes all workers send for one generated token, summed over layers and query heads. A worker that holds no tokens sends nothing.

For 128,000 tokens on 4 workers with 32 layers, 32 query heads, 8 KV heads, width 128 and FP16 values, return `[4194304000, 1081344]`. Each worker holds about 3.9 GiB, and the whole cluster sends about 1 MiB per token.

### Starter
```python
def solve(tokens, workers, layers, q_heads, kv_heads, head_dim, dtype_bytes):
    per_token = layers * kv_heads * head_dim * dtype_bytes
    largest = tokens * per_token // workers
    # Each worker returns m, l and an output vector for every query head.
    sent = 0
    return [largest, sent]
```

### Hints
- One token stores two vectors per layer and KV head: the key and the value.
- With 10 tokens on 4 workers, the busiest worker holds 3 tokens.
- With 3 tokens on 4 workers, one worker is empty. Count only the workers that hold at least one token.

### Solution
```python
def solve(tokens, workers, layers, q_heads, kv_heads, head_dim, dtype_bytes):
    per_token = 2 * layers * kv_heads * head_dim * dtype_bytes
    busiest = -(-tokens // workers)
    senders = min(tokens, workers)
    per_head = 8 + head_dim * dtype_bytes
    return [busiest * per_token, senders * layers * q_heads * per_head]
```

### Tests
```python
solve(128000, 4, 32, 32, 8, 128, 2) == [4194304000, 1081344]  # 8B-class model, 128k context
solve(10, 4, 1, 1, 1, 4, 4) == [96, 96]  # uneven split
solve(3, 4, 2, 4, 2, 8, 2) == [128, 576]  # one worker is empty
solve(0, 4, 2, 4, 2, 8, 2) == [0, 0]  # no context yet
solve(256000, 4, 32, 32, 8, 128, 2) == [8388608000, 1081344]  # context doubles, traffic stays put
solve(131072, 8, 80, 64, 8, 128, 1) == [2684354560, 5570560]  # FP8 cache on eight workers
```

### Editorial
The cache grows with the context and shrinks with the number of workers: `ceil(tokens / workers) × 2 × layers × kv_heads × head_dim × dtype_bytes`. The traffic per generated token is `workers × layers × q_heads × (8 + head_dim × dtype_bytes)` and does not depend on the context length at all. Doubling 128,000 tokens to 256,000 doubles each worker's cache and leaves the 1 MiB per token unchanged. Grouped-query attention shrinks the cache by sharing KV heads, but every query head still sends its own output. The trade-off at small contexts runs the other way: with 2,000 tokens a 4-way split saves about 190 MiB per worker and adds the same 1 MiB per token, plus a round trip on every step.

## Read a per-worker trace
id: shard_trace
difficulty: medium
minutes: 3
summary: Find the worker that dominates a merge when the maximum score is not the whole story.
concepts: online softmax, distributed inference, debugging

Four workers report their summaries for one query row. Width is 1.

| Worker | `m` | `l` | `out` |
|---|---|---|---|
| 0 | 2.0 | 3.0 | 1.0 |
| 1 | 6.0 | 1.0 | 5.0 |
| 2 | empty | 0 | — |
| 3 | 5.0 | 4.0 | −1.0 |

Which worker's output receives the largest weight in the merged answer?

### Choices
- [ ] Worker 0, because it reports the most keys with a moderate score.
- [ ] Worker 1, because it holds the largest score.
- [ ] Worker 2, because an empty worker resets the running maximum.
- [x] Worker 3, because its mass is largest after moving to the global maximum.

### Hints
- Convert each mass to the global maximum 6: `l × exp(m − 6)`.

### Explanation
The weights are `3e⁻⁴ ≈ 0.055`, `1`, nothing for the empty worker and `4e⁻¹ ≈ 1.47`. Worker 3 dominates even though worker 1 holds the peak score. The merged output is `(0.055 × 1 + 1 × 5 + 1.47 × −1) / 2.53 ≈ 1.42`. When a merged answer looks wrong, print these converted weights per worker first. A weight far from the share of keys a worker holds is usually a real late maximum, a missing shift, or a worker that reported `l` relative to the wrong `m`.

## Reproduce a streaming regression
id: prefill_chunking
difficulty: hard
minutes: 20
summary: Simulate a serving loop where one long prompt freezes every chat, then fix it with chunked prefill.
concepts: LLM serving, chunked prefill, time to first token, inter-token latency, scheduling

**One long prompt, every chat stalls.** A serving engine runs in steps. Each step processes one decode token for every request that is already generating, plus some prompt tokens (prefill) for requests that are waiting. A step costs `4 + tokens` ticks, so a step that reads a 400-token prompt takes 400 ticks longer for everyone in it.

Implement `solve(requests, chunk)`. Each request is `[arrival, prompt_tokens, output_tokens]` with integer ticks and at least one prompt and one output token. Start the clock at 0 and repeat until every request has produced all its tokens:

1. **Decode.** Every request whose prompt is fully read and that still owes tokens adds one token to this step.
2. **Prefill.** Requests that have arrived (`arrival ≤ now`) and still have prompt left wait in order of arrival, ties by list position. If `chunk` is 0, read the whole remaining prompt of the first waiting request. Otherwise read up to `chunk` prompt tokens in total, in queue order, splitting a prompt across steps when needed.
3. If the step has no work, jump the clock to the next arrival with prompt left. Otherwise advance the clock by `4 + tokens` and stamp the step's end time on one new token for each decoding request and for each request whose prompt finished in this step. That is its first token. It starts decoding in the next step.

Return `[ttft, worst_gap]`, one entry per request: time from arrival to the first token, and the largest gap between consecutive tokens of that request (0 if it produces one token).

For a chat `[0, 4, 6]` and a document `[10, 400, 2]`, the unchunked engine (`chunk=0`) returns `[[8, 408], [405, 6]]`. The chat's third token waits behind the whole document. With `chunk=64`, the chat's worst gap falls to 69 ticks and the document's first token arrives 27 ticks later: `[[8, 435], [69, 5]]`.

**Compare fixes with the same workload.** Try `chunk` values of 32, 64 and 128 on the example. Which number would you report to a user who reads streamed text, and which to one who waits for a long summary?

### Starter
```python
def solve(requests, chunk):
    n = len(requests)
    left = [r[1] for r in requests]
    stamps = [[] for _ in requests]
    queue = sorted(range(n), key=lambda i: (requests[i][0], i))
    now = 0
    while any(len(stamps[i]) < requests[i][2] for i in range(n)):
        decoding = [i for i in range(n) if left[i] == 0 and len(stamps[i]) < requests[i][2]]
        waiting = [i for i in queue if requests[i][0] <= now and left[i] > 0]
        reads = {}
        if waiting:
            # The regression: one step swallows a whole prompt. Respect chunk.
            reads[waiting[0]] = left[waiting[0]]
        if not decoding and not reads:
            now = min(requests[i][0] for i in range(n) if left[i] > 0)
            continue
        now += 4 + len(decoding) + sum(reads.values())
        for i in decoding:
            stamps[i].append(now)
        for i, take in reads.items():
            left[i] -= take
            if left[i] == 0:
                stamps[i].append(now)
    ttft = [stamps[i][0] - requests[i][0] for i in range(n)]
    gaps = [max((b - a for a, b in zip(s, s[1:])), default=0) for s in stamps]
    return [ttft, gaps]
```

### Hints
- Keep `chunk == 0` as it is. Otherwise keep a running budget of `chunk` tokens and walk the waiting queue.
- Take `min(budget, left[i])` from each waiting prompt and stop when the budget reaches zero.
- Only the step that reads the last prompt token stamps the first output token.

### Solution
```python
def solve(requests, chunk):
    n = len(requests)
    left = [r[1] for r in requests]
    stamps = [[] for _ in requests]
    queue = sorted(range(n), key=lambda i: (requests[i][0], i))
    now = 0
    while any(len(stamps[i]) < requests[i][2] for i in range(n)):
        decoding = [i for i in range(n) if left[i] == 0 and len(stamps[i]) < requests[i][2]]
        waiting = [i for i in queue if requests[i][0] <= now and left[i] > 0]
        reads = {}
        if waiting and chunk == 0:
            reads[waiting[0]] = left[waiting[0]]
        elif waiting:
            budget = chunk
            for i in waiting:
                if budget == 0:
                    break
                reads[i] = min(budget, left[i])
                budget -= reads[i]
        if not decoding and not reads:
            now = min(requests[i][0] for i in range(n) if left[i] > 0)
            continue
        now += 4 + len(decoding) + sum(reads.values())
        for i in decoding:
            stamps[i].append(now)
        for i, take in reads.items():
            left[i] -= take
            if left[i] == 0:
                stamps[i].append(now)
    ttft = [stamps[i][0] - requests[i][0] for i in range(n)]
    gaps = [max((b - a for a, b in zip(s, s[1:])), default=0) for s in stamps]
    return [ttft, gaps]
```

### Tests
```python
solve([[0, 4, 6], [10, 400, 2]], 0) == [[8, 408], [405, 6]]  # the regression
solve([[0, 4, 6], [10, 400, 2]], 64) == [[8, 435], [69, 5]]  # chunked prefill
solve([[0, 8, 3], [0, 8, 3]], 16) == [[20, 20], [6, 6]]  # one chunk reads both prompts
solve([[5, 3, 2]], 2) == [[11], [5]]  # idle start, prompt split in two
solve([[0, 4, 6], [10, 400, 2]], 128) == [[8, 423], [133, 5]]  # bigger chunks
solve([[0, 2, 5], [3, 30, 1], [4, 30, 4], [40, 5, 2]], 10) == [[6, 48, 90, 64], [15, 0, 10, 6]]  # mixed traffic, late arrival
solve([[0, 2, 5], [3, 30, 1], [4, 30, 4], [40, 5, 2]], 25) == [[6, 63, 82, 46], [30, 0, 7, 7]]
solve([[0, 8, 3], [0, 8, 3]], 0) == [[12, 25], [13, 6]]  # unchunked queue
```

### Editorial
Without chunking, a decode step that also reads a prompt of P tokens takes P + 5 ticks, so every streaming request sees a gap that grows with the longest prompt in the queue. Chunking caps that gap at about `chunk + 4 + decoders` ticks. It is not free: the long prompt now pays the fixed step cost once per chunk and shares each step with decodes, so its time to first token rises from 408 to 435 ticks at `chunk=64`. Smaller chunks protect streaming more and delay long prompts more. Report both numbers, measured on the same arrival trace, whenever you compare schedulers. Real engines (vLLM, SGLang, TensorRT-LLM) add a per-step token budget, prefix caching and separate prefill and decode machines, but the trade-off you measured here is the one they tune. To go from simulation to hardware, run [the Triton merge](#/gym/flash-kernels/shard_merge_triton) with your shard sizes and label every number with the GPU it came from.

# Kernel lab · Put the versions side by side
Take the CPU exercises into the existing GPU graders and compare changes under the same workload.

## Design a fair FlashAttention benchmark
id: kernel_lab
minutes: 7
summary: Pick a workload, isolate one change and interpret a surprising result.
concepts: Triton, CUDA, FlashAttention, benchmarking

**Start with a question.** If one kernel finishes sooner, which change deserves credit? Pick one row below and keep the hardware, precision, shape and language fixed within it.

| Question | Start here | Compare with |
|---|---|---|
| Does splitting the work help? | [FA1](#/gym/flash-kernels/fa1) | [FA2](#/gym/flash-kernels/fa2) with the same normalization first |
| Can lookahead pay for itself? | [FA2](#/gym/flash-kernels/fa2) | [FA3](#/gym/flash-kernels/fa3) at the same tile size |
| Does a branch save enough work? | [FA3](#/gym/flash-kernels/fa3) | [FA4](#/gym/flash-kernels/fa4) with conditional rescaling |
| Does a different load path help? | [FP16 pointers](#/gym/flash-kernels/fp16_tiles) | [TMA](#/gym/flash-kernels/hopper) with two stages on the same card |
| Does splitting the work between warps help? | [TMA on B200](#/gym/flash-kernels/hopper) | [Warp specialization](#/gym/flash-kernels/blackwell) with three stages |

The first three comparisons use FP32 inputs of shape [8, 1024, 64] in Triton or CUDA. The last two use FP16 inputs of shape [8, 4096, 64] in Triton. Four times the sequence length creates **16 times as many score pairs**. Comparing raw milliseconds across those groups would mix hardware, precision and problem size.

#### Read a surprising result

In the example T4 runs, the FA2 Triton median was 4.5222 ms and the FA3 median was 5.5632 ms. Relative to FA2, the speedup is `4.5222 / 5.5632 ≈ 0.81×`. Equivalently, FA3 took about 23% longer. Extra live tiles can cost registers, and the Triton reference issues a masked lookahead on its last iteration. To test the second hypothesis, guard that final lookahead and benchmark again with everything else held fixed.

The CUDA medians were 7.7669 and 7.7763 ms, a difference of about 0.12%. Repeat close comparisons before drawing conclusions. The chart shows the best median recorded per exercise. Use **Runs** to compare specific edits, since the best time may belong to an older draft.

#### Run a controlled experiment

1. Write down your prediction. Record the GPU, language, input shape, data type, tile shape, stage count and the one change you plan to make.
2. Choose **Run on**. Editing is free. Every cloud run, submission or benchmark uses allowance. **Submit** checks correctness and saves progress. **Bench** checks correctness again before timing.
3. Record the median for each version. Divide the baseline time by the new time. Above 1× means faster. Check the generated instructions separately when your claim depends on a hardware feature.
4. Finish one sentence. “On ___ at shape ___, changing ___ moved the median from ___ to ___. To explain why, I would next check ___.”

#### Build the complete kernel

In the [forward exercise](#/gym/flash-kernels/forward), add the causal mask and save log-sum-exp. In [backward](#/gym/flash-kernels/backward), reconstruct probabilities and compute all three gradients. Each exercise has eight cases and a separate timing baseline. Plan about an hour per pass.

#### Shorter challenge · Repair a kernel

For a smaller debugging exercise, open [Triton causal attention](#/gym/triton/causal_attention) or [CUDA causal attention](#/gym/gpu/causal_attention). Choose **Load lab starter** in the Problem tab. In IDE view, copy the [Triton starter](/static/flash_attention.py) or [CUDA starter](/static/flash_attention.cu). Save any existing draft first.

Try one head with 33 rows of width 16. Set Q to ones and K and V to zeros, then set the last key and value to ones. Query 32 sees a final score of 4. Its output should be `exp(4) / (32 + exp(4)) ≈ 0.6305` in each feature. The broken kernel returns `1 / 33` because it fails to rescale the first 32 weights. The first 32 queries still pass. Repair both old sums, then check that causal row zero equals the first value.
