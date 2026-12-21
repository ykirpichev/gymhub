---
id: flash-kernels
title: FlashAttention from scratch
runtime: gpu_gym
langs: triton, cuda
publish: upload
gpu: true
order: 0.61
prerequisites: flash-attention
medals: silver 0.67, gold 1
---

Write a complete tiled self-attention forward and backward pass. Pick Triton or CUDA in the editor, then try the other language on the same tests. Both support full and causal attention. Explore the math in your browser before spending GPU time. For a shorter path, [optimize one forward pass in four steps](#/gym/flash-kernels/fa1).

- [FlashAttention](https://arxiv.org/pdf/2205.14135): Tiling and recomputation.
- [FlashAttention-2](https://arxiv.org/pdf/2307.08691): Query ownership, unnormalized output and the backward pass.
- [Triton fused attention](https://triton-lang.org/main/getting-started/tutorials/06-fused-attention.html): Compare your design after solving.
- [FlashAttention-3](https://arxiv.org/abs/2407.08608) for asynchronous scheduling on Hopper.
- [FlashAttention-4](https://arxiv.org/abs/2603.05451) for conditional rescaling on Blackwell.

# Forward and backward
Design the interface between two kernels. Save one number per row in forward so backward can reconstruct any tile.

## Forward · Stream the keys
id: forward
difficulty: hard
minutes: 60
summary: Write the full grid, masked tile loop and online softmax. Return both output and log-sum-exp.
concepts: FlashAttention, Triton, CUDA, online softmax, tiling

**Build the whole kernel.** Choose Triton or CUDA above the editor. Start with the function signature and write the launch, addressing, tile reductions and stores. If you want a smaller first step, [repair the two missing updates](#/gym/flash-attention/kernel_lab).

#### Predict before coding

Try a late maximum. If the second tile has a much larger score, what should happen to the old numerator? Change tile width and check that the final answer stays fixed.

```widget
flash-attention
```

#### Contract

`solve(Q, K, V, O, LSE, B, H, N, D, causal)` writes both outputs in place. All tensors are contiguous FP32. There is no dropout or bias.

| Argument | Shape | Role |
|---|---|---|
| Q, K, V | [B, H, N, D] | Query, key and value |
| O | [B, H, N, D] | Output |
| LSE | [B, H, N] | Natural log of each row's softmax denominator |
| B, H, N, D | integers | Batches, heads, sequence length, head width |
| causal | 0 or 1 | 0 sees every key. 1 sees keys j ≤ i. |

For each batch and head, `S = Q @ K.T / sqrt(D)`. Exclude masked keys before any reduction. Write `LSE[i] = log(sum_j exp(S[i,j]))` and `O[i] = sum_j exp(S[i,j] - LSE[i]) V[j]`. Use a stable algorithm with FP32 running state. Implement the computation in your kernel. Avoid library attention calls and global N × N intermediates. The grader checks the numerical outputs. Inspect memory traffic separately.

**Example.** Set Q and K to zero and every column of V to [2, 6, 10]. With full attention each output is 6 and every LSE is log(3). With causal attention the outputs are 2, 4, 6 and the LSEs are 0, log(2), log(3).

#### Milestones

1. Start with one token. O must equal V. LSE still depends on the scaled score.
2. Make full attention work with a partial tile. Padding a key with zeros still creates a score, so exclude it explicitly.
3. Add the causal diagonal and skip entirely future tiles. Check that one head never reads the next.
4. Run the late-maximum case and verify both outputs. Then use **Submit** to save a pass and **Bench** to compare against dense FP32 PyTorch. Choose **Cloud T4 (Modal)** in **Run on** when available. Each cloud job consumes allowance. The interactive trace runs locally.

The tests cover D = 16, 32, 64 and lengths 1 through 257, including nonmultiples of 32. Tolerances are 0.0002 absolute and relative. Bench uses [2, 4, 1024, 64] with full attention. Try a different tile size, change nothing else and compare medians on the same GPU. Then [build backward](#/gym/flash-kernels/backward) or [compare four forward schedules](#/gym/flash-kernels/fa1).

### Hints
- Flatten batch and head into g. The first element of row i is at `(g*N + i)*D`, and its log-sum-exp is at `g*N + i`.
- Triton can own a block of rows per program. For CUDA try four warps per block, each owning a query. Let all threads load a shared K/V tile and reach the barriers, even for a short final block.
- Store a maximum m, shifted sum z and numerator a. When the maximum increases to t, multiply both old sums by `exp(m - t)` before adding contributions computed at t.
- Store `a/z` and `m + log(z)`. Triton FP32 dot products can use `input_precision="ieee"` for consistent accuracy. If you use exp2, convert the saved log to natural units.

### Starter
```triton
import triton
import triton.language as tl


@triton.jit
def forward(Q, K, V, O, LSE, N, D: tl.constexpr, CAUSAL: tl.constexpr,
            BM: tl.constexpr, BN: tl.constexpr):
    # TODO: own query rows, stream K/V, and write O and LSE.
    pass


def solve(Q, K, V, O, LSE, B, H, N, D, causal):
    # TODO: choose the grid, tile sizes and launch parameters.
    pass
```
```cuda
#include <cuda_runtime.h>
#include <math.h>

// TODO: implement a tiled kernel for both masks.

extern "C" void solve(const float* Q, const float* K, const float* V,
                      float* O, float* LSE, int B, int H, int N, int D, int causal) {
    // TODO: launch the kernel.
}
```

### Solution
```triton
import triton
import triton.language as tl


@triton.jit
def forward(Q, K, V, O, LSE, N, D: tl.constexpr, CAUSAL: tl.constexpr,
            BM: tl.constexpr, BN: tl.constexpr):
    base = tl.program_id(1) * N
    first = tl.program_id(0) * BM
    i = first + tl.arange(0, BM)
    d = tl.arange(0, D)
    ix = (base + i[:, None]) * D + d[None, :]
    q = tl.load(Q + ix, i[:, None] < N, 0.)
    m = tl.full((BM,), -float("inf"), tl.float32)
    z = tl.zeros((BM,), tl.float32)
    a = tl.zeros((BM, D), tl.float32)
    end = tl.minimum(first + BM, N) if CAUSAL else N
    for start in range(0, end, BN):
        j = start + tl.arange(0, BN)
        jx = (base + j[:, None]) * D + d[None, :]
        k = tl.load(K + jx, j[:, None] < N, 0.)
        v = tl.load(V + jx, j[:, None] < N, 0.)
        s = tl.dot(q, tl.trans(k), input_precision="ieee") * (D ** -0.5)
        s = tl.where(j[None, :] < N, s, -float("inf"))
        if CAUSAL:
            s = tl.where(j[None, :] <= i[:, None], s, -float("inf"))
        t = tl.maximum(m, tl.max(s, 1))
        alpha = tl.exp(m - t)
        p = tl.exp(s - t[:, None])
        z = z * alpha + tl.sum(p, 1)
        a = a * alpha[:, None] + tl.dot(p, v, input_precision="ieee")
        m = t
    tl.store(O + ix, a / z[:, None], i[:, None] < N)
    tl.store(LSE + base + i, m + tl.log(z), i < N)


def solve(Q, K, V, O, LSE, B, H, N, D, causal):
    forward[(triton.cdiv(N, 32), B * H)](Q, K, V, O, LSE, N, D, causal, 32, 32, num_stages=2)
```
```cuda
#include <cuda_runtime.h>
#include <math.h>

__global__ void forward(const float* Q, const float* K, const float* V,
                        float* O, float* LSE, int N, int D, int causal) {
    __shared__ float keys[16][64], vals[16][64];
    int base = blockIdx.y * N, lane = threadIdx.x % 32;
    int first = blockIdx.x * 4, i = first + threadIdx.x / 32;
    int offset = (base + i) * D;
    float a[2] = {}, q[2] = {}, m = -INFINITY, z = 0;
    if (i < N)
        for (int c = lane; c < D; c += 32) q[c / 32] = Q[offset + c];
    int end = causal ? min(N, first + 4) : N;
    for (int start = 0; start < end; start += 16) {
        int count = min(16, end - start);
        for (int t = threadIdx.x; t < count * D; t += blockDim.x) {
            int g = (base + start) * D + t;
            keys[t / D][t % D] = K[g];
            vals[t / D][t % D] = V[g];
        }
        __syncthreads();
        if (i < N) {
            for (int j = 0; j < count && (!causal || start + j <= i); ++j) {
                float s = 0;
                for (int c = lane; c < D; c += 32) s += q[c / 32] * keys[j][c];
                for (int r = 16; r; r /= 2) s += __shfl_xor_sync(0xffffffff, s, r);
                s *= rsqrtf(float(D));
                float t = fmaxf(m, s), alpha = expf(m - t), p = expf(s - t);
                z = z * alpha + p;
                for (int c = lane; c < D; c += 32)
                    a[c / 32] = a[c / 32] * alpha + p * vals[j][c];
                m = t;
            }
        }
        __syncthreads();
    }
    if (i < N) {
        for (int c = lane; c < D; c += 32) O[offset + c] = a[c / 32] / z;
        if (lane == 0) LSE[base + i] = m + logf(z);
    }
}

extern "C" void solve(const float* Q, const float* K, const float* V,
                      float* O, float* LSE, int B, int H, int N, int D, int causal) {
    forward<<<dim3((N + 3) / 4, B * H), 128>>>(Q, K, V, O, LSE, N, D, causal);
}
```

### Files
```python file=problem.py
import torch
from gpu_gym.inputs import cuda_empty, cuda_rand
from gpu_gym.spec import Param, Problem


def dense(q, k, v, causal):
    scores = (q @ k.transpose(-2, -1)) * (q.shape[-1] ** -0.5)
    if causal:
        mask = torch.ones(scores.shape[-2:], device=q.device, dtype=torch.bool).triu(1)
        scores.masked_fill_(mask, -torch.inf)
    return scores.softmax(-1) @ v, scores.logsumexp(-1)


def reference(Q, K, V, O, LSE, B, H, N, D, causal):
    out, lse = dense(Q.double(), K.double(), V.double(), causal)
    O.copy_(out)
    LSE.copy_(lse)


def baseline(Q, K, V, O, LSE, B, H, N, D, causal):
    out, lse = dense(Q, K, V, causal)
    O.copy_(out)
    LSE.copy_(lse)


def case(B, H, N, D, causal, seed, name):
    shape = (B, H, N, D)
    q, k, v = [cuda_rand(*shape, seed=seed+t, low=-1.5, high=1.5) for t in range(3)]
    if name == "ties":
        q.zero_()
    if name == "late peak":
        q.fill_(1)
        k.fill_(-1)
        k[:, :, -1].fill_(20)
    return dict(_name=name, Q=q, K=k, V=v, O=cuda_empty(*shape), LSE=cuda_empty(B, H, N),
                B=B, H=H, N=N, D=D, causal=causal)


def cases():
    return [
        case(1, 1, 1, 16, 0, 1, "single token"),
        case(1, 1, 3, 16, 1, 4, "ties"),
        case(1, 2, 17, 32, 0, 7, "full tail"),
        case(2, 3, 32, 64, 1, 10, "batch offsets"),
        case(1, 2, 65, 64, 0, 13, "late peak"),
        case(2, 1, 97, 16, 1, 16, "partial diagonal"),
        case(2, 2, 257, 32, 0, 19, "multiple tiles"),
        case(1, 2, 193, 64, 1, 22, "causal tail"),
    ]


def build():
    return Problem(slug="forward", title="Forward · Stream the keys", difficulty="hard",
                   summary="Tiled self-attention with saved log-sum-exp.", atol=2e-4, rtol=2e-4,
                   params=[Param(x, "tensor", output=x in ("O", "LSE")) for x in ("Q","K","V","O","LSE")]
                          + [Param(x, "int") for x in ("B","H","N","D","causal")],
                   reference=reference, baseline=baseline, baseline_name="dense PyTorch",
                   functional_cases=cases, performance_case=lambda seed: case(2,4,1024,64,0,seed,"bench"),
                   flops=lambda c: 4*c["B"]*c["H"]*c["N"]**2*c["D"])
```

### Editorial
Hold a query tile for the entire program. Stream K and V past it, reducing over keys within each row. A row maximum changes the units of every previous term. Rescale the numerator and denominator together, then divide once. The saved LSE gives the absolute normalizer for backward. Only one tile of scores needs to be live. Time grows quadratically in N and saved row state grows linearly.

## Backward · Reconstruct the probabilities
id: backward
difficulty: hard
minutes: 90
summary: Compute dQ, dK and dV with recomputation, no saved probability matrix and no write races.
concepts: FlashAttention, gradients, recomputation, CUDA, Triton

**Write the full backward pass.** The grader supplies correct O and LSE from [forward](#/gym/flash-kernels/forward), so you can debug gradients independently. Choose either language in the editor.

#### Trace one row

If you increase one score, softmax gives that key a larger share and takes weight away from the others. With scalar upstream gradient 1, increasing a score helps the output exactly when its value exceeds the current average. The score gradient is `P × (V − O)`. A masked key has P = 0.

Use the [opening example](#/gym/flash-attention/attention_basics). With values [2, 6, 10], weights [¼, ¼, ½] and output 7, the three gradients are [−1.25, −0.25, 1.5]. They sum to zero because adding a constant to every score leaves softmax unchanged.

**Predict the sign** for each outlined key in the six-key example below. Try Q0 with a causal mask. Why is even the visible key’s score gradient zero?

```widget
flash-attention mode=backward
```

#### Contract

`solve(Q, K, V, O, LSE, dO, dQ, dK, dV, B, H, N, D, causal)` writes **all three** output gradients. Every tensor is contiguous FP32 of shape [B, H, N, D] except LSE, which is [B, H, N] in natural-log units. The integer mask flag is 0 for full attention or 1 for causal attention. Treat all inputs as read-only. Output buffers start uninitialized.

Implement the derivatives of `O = softmax(Q @ K.T / sqrt(D)) @ V` given the upstream gradient dO. Use tiled recomputation. Do not call autograd, library attention or materialize an N × N tensor. For each batch and head use these identities, with `scale = 1 / sqrt(D)`.

| Quantity | Formula |
|---|---|
| P[i,j] | exp(scale · dot(Q[i], K[j]) − LSE[i]) for visible keys, zero otherwise |
| delta[i] | dot(O[i], dO[i]) |
| dS[i,j] | P[i,j] · (dot(dO[i], V[j]) − delta[i]) |
| dQ | scale · dS @ K |
| dK | scale · dS.T @ Q |
| dV | P.T @ dO |

#### Why delta works

For vector values, first project each value onto dO. Its contribution is `dot(dO[i], V[j])`. The weighted average of those contributions is `dot(dO[i], Σ P[i,j] V[j]) = dot(dO[i], O[i])`. That is delta. Computing one dot product per row saves a separate reduction over all the keys.

#### Milestones

1. Start with dV. With one token, dV equals dO, while dQ and dK are zero. With tied scores and full attention, dV is the mean upstream gradient repeated for every key.
2. Implement dQ for one query tile. Check the scale on the chain rule. With constant V, changing Q or K cannot change O.
3. Assign a single writer to every dK and dV element. For a key j, which query rows i contribute in causal mode?
4. Check all three outputs using **Run**, save a passing **Submit**, then **Bench**. Try the other language on the same GPU. Cloud runs use your allowance. A pass checks the numbers, so verify the memory bound separately.

Checks cover different batches, masks, tails, signed dO, a late maximum and widths 16, 32 and 64. Tolerances are 0.0005 absolute and relative. Bench measures just backward with precomputed O and LSE at [2, 4, 1024, 64], full attention, against dense FP32 PyTorch. Reported FLOPs count the five logical matrix products. A two-pass solution recomputes some work.

### Hints
- Recover a tile of P by subtracting the saved LSE for each **query**. Use a negative-infinity score for a masked pair before exponentiating.
- The scalar delta saves a reduction over all keys. Compute it once per query when possible. dV has no extra scale factor.
- Launch one grid over query tiles to write dQ, then one over key tiles to write dK and dV. Recompute P in both to avoid atomics. Keep global i and j in the mask even if the second loop swaps the tile order.
- Padded rows in a final query tile must contribute zero to dK and dV. Loading zero for an invalid query still gives a finite score.

### Starter
```triton
import triton
import triton.language as tl


@triton.jit
def backward(Q, K, V, O, LSE, dO, dQ, dK, dV, N,
             D: tl.constexpr, CAUSAL: tl.constexpr, TILE: tl.constexpr):
    # TODO: reconstruct a probability tile and reduce into owned gradients.
    pass


def solve(Q, K, V, O, LSE, dO, dQ, dK, dV, B, H, N, D, causal):
    # TODO: choose ownership and launch one or more kernels.
    pass
```
```cuda
#include <cuda_runtime.h>
#include <math.h>

// TODO: assign query and key tiles so that gradient writes cannot race.

extern "C" void solve(const float* Q, const float* K, const float* V,
                      const float* O, const float* LSE, const float* dO,
                      float* dQ, float* dK, float* dV,
                      int B, int H, int N, int D, int causal) {
    // TODO: launch your kernel(s).
}
```

### Solution
```triton
import triton
import triton.language as tl


@triton.jit
def backward(Q, K, V, O, LSE, dO, dQ, dK, dV, N,
             D: tl.constexpr, CAUSAL: tl.constexpr, TILE: tl.constexpr, QUERY: tl.constexpr):
    base = tl.program_id(1) * N
    lane = tl.arange(0, TILE)
    owner = tl.program_id(0) * TILE + lane
    d = tl.arange(0, D)
    ix = (base + owner[:, None]) * D + d[None, :]
    scale = D ** -0.5
    a = tl.zeros((TILE, D), tl.float32)
    b = tl.zeros((TILE, D), tl.float32)
    if QUERY:
        q = tl.load(Q + ix, owner[:, None] < N, 0.)
        grad = tl.load(dO + ix, owner[:, None] < N, 0.)
        o = tl.load(O + ix, owner[:, None] < N, 0.)
        delta = tl.sum(grad * o, 1)
        lse = tl.load(LSE + base + owner, owner < N, 0.)
    else:
        k = tl.load(K + ix, owner[:, None] < N, 0.)
        v = tl.load(V + ix, owner[:, None] < N, 0.)
    for start in range(0, N, TILE):
        other = start + lane
        jx = (base + other[:, None]) * D + d[None, :]
        if QUERY:
            i, j = owner, other
            k = tl.load(K + jx, j[:, None] < N, 0.)
            v = tl.load(V + jx, j[:, None] < N, 0.)
        else:
            i, j = other, owner
            q = tl.load(Q + jx, i[:, None] < N, 0.)
            grad = tl.load(dO + jx, i[:, None] < N, 0.)
            o = tl.load(O + jx, i[:, None] < N, 0.)
            delta = tl.sum(grad * o, 1)
            lse = tl.load(LSE + base + i, i < N, 0.)
        s = tl.dot(q, tl.trans(k), input_precision="ieee") * scale
        valid = (i[:, None] < N) & (j[None, :] < N)
        if CAUSAL:
            valid = valid & (j[None, :] <= i[:, None])
        p = tl.exp(tl.where(valid, s - lse[:, None], -float("inf")))
        dp = tl.dot(grad, tl.trans(v), input_precision="ieee")
        ds = p * (dp - delta[:, None])
        if QUERY:
            a += tl.dot(ds, k, input_precision="ieee")
        else:
            a += tl.dot(tl.trans(ds), q, input_precision="ieee")
            b += tl.dot(tl.trans(p), grad, input_precision="ieee")
    if QUERY:
        tl.store(dQ + ix, a * scale, owner[:, None] < N)
    else:
        tl.store(dK + ix, a * scale, owner[:, None] < N)
        tl.store(dV + ix, b, owner[:, None] < N)


def solve(Q, K, V, O, LSE, dO, dQ, dK, dV, B, H, N, D, causal):
    grid = (triton.cdiv(N, 16), B * H)
    for query in (True, False):
        backward[grid](Q, K, V, O, LSE, dO, dQ, dK, dV, N, D, causal, 16, query, num_stages=1)
```
```cuda
#include <cuda_runtime.h>
#include <math.h>

__device__ float sum_warp(float x) {
    for (int r = 16; r; r /= 2) x += __shfl_xor_sync(0xffffffff, x, r);
    return x;
}

// One warp owns either one dQ row or a pair of dK and dV rows.
template<bool Query>
__global__ void backward(const float* Q, const float* K, const float* V, const float* O,
                         const float* LSE, const float* dO, float* dQ, float* dK, float* dV,
                         int N, int D, int causal) {
    int row = blockIdx.x * 4 + threadIdx.x / 32, lane = threadIdx.x % 32;
    if (row >= N) return;
    int base = blockIdx.y * N;
    int begin = causal && !Query ? row : 0;
    int end = causal && Query ? row + 1 : N;
    float a[2] = {}, b[2] = {}, scale = rsqrtf(float(D));
    for (int t = begin; t < end; ++t) {
        int i = base + (Query ? row : t);
        int j = base + (Query ? t : row);
        float s = 0, dp = 0, delta = 0;
        for (int c = lane; c < D; c += 32) {
            s += Q[i*D+c] * K[j*D+c];
            dp += dO[i*D+c] * V[j*D+c];
            delta += dO[i*D+c] * O[i*D+c];
        }
        float p = expf(sum_warp(s) * scale - LSE[i]);
        float ds = p * (sum_warp(dp) - sum_warp(delta));
        for (int c = lane; c < D; c += 32) {
            a[c / 32] += ds * (Query ? K[j*D+c] : Q[i*D+c]);
            if (!Query) b[c / 32] += p * dO[i*D+c];
        }
    }
    for (int c = lane; c < D; c += 32) {
        int pos = (base + row) * D + c;
        if (Query) dQ[pos] = a[c / 32] * scale;
        else {
            dK[pos] = a[c / 32] * scale;
            dV[pos] = b[c / 32];
        }
    }
}

extern "C" void solve(const float* Q, const float* K, const float* V,
                      const float* O, const float* LSE, const float* dO,
                      float* dQ, float* dK, float* dV,
                      int B, int H, int N, int D, int causal) {
    dim3 grid((N + 3) / 4, B * H);
    backward<true><<<grid, 128>>>(Q, K, V, O, LSE, dO, dQ, dK, dV, N, D, causal);
    backward<false><<<grid, 128>>>(Q, K, V, O, LSE, dO, dQ, dK, dV, N, D, causal);
}
```

### Files
```python file=problem.py
import torch
from gpu_gym.inputs import cuda_empty, cuda_rand
from gpu_gym.spec import Param, Problem


def scores(q, k, causal):
    s = (q @ k.transpose(-2, -1)) * (q.shape[-1] ** -0.5)
    if causal:
        s.masked_fill_(torch.ones(s.shape[-2:], device=q.device, dtype=torch.bool).triu(1), -torch.inf)
    return s


def reference(Q, K, V, O, LSE, dO, dQ, dK, dV, B, H, N, D, causal):
    q, k, v, grad = Q.double(), K.double(), V.double(), dO.double()
    p = scores(q, k, causal).softmax(-1)
    dp = grad @ v.transpose(-2, -1)
    ds = p * (dp - (dp * p).sum(-1, keepdim=True))
    dQ.copy_((ds @ k) * (D ** -0.5))
    dK.copy_((ds.transpose(-2, -1) @ q) * (D ** -0.5))
    dV.copy_(p.transpose(-2, -1) @ grad)


def baseline(Q, K, V, O, LSE, dO, dQ, dK, dV, B, H, N, D, causal):
    p = (scores(Q, K, causal) - LSE.unsqueeze(-1)).exp()
    ds = p * (dO @ V.transpose(-2, -1) - (O * dO).sum(-1, keepdim=True))
    dQ.copy_((ds @ K) * (D ** -0.5))
    dK.copy_((ds.transpose(-2, -1) @ Q) * (D ** -0.5))
    dV.copy_(p.transpose(-2, -1) @ dO)


def case(B, H, N, D, causal, seed, name):
    shape = (B, H, N, D)
    q, k, v, do = [cuda_rand(*shape, seed=seed+t, low=-1.5, high=1.5) for t in range(4)]
    if name == "constant values":
        v.fill_(2)
    if name == "ties":
        q.zero_()
    if name == "late peak":
        q.fill_(1)
        k.fill_(-1)
        k[:, :, -1].fill_(20)
    if name == "isolated first row":
        do[:, :, 1:].zero_()
    s = scores(q, k, causal)
    return dict(_name=name, Q=q, K=k, V=v, O=s.softmax(-1) @ v, LSE=s.logsumexp(-1), dO=do,
                dQ=cuda_empty(*shape), dK=cuda_empty(*shape), dV=cuda_empty(*shape),
                B=B, H=H, N=N, D=D, causal=causal)


def cases():
    return [
        case(1, 1, 1, 16, 1, 1, "single token"),
        case(1, 2, 7, 32, 0, 5, "ties"),
        case(1, 1, 17, 16, 1, 9, "isolated first row"),
        case(2, 2, 32, 64, 0, 13, "constant values"),
        case(1, 3, 33, 16, 0, 17, "late peak"),
        case(2, 3, 65, 32, 1, 21, "partial diagonal"),
        case(2, 2, 129, 64, 0, 25, "full tail"),
        case(1, 2, 257, 64, 1, 29, "multiple tiles"),
    ]


def build():
    return Problem(slug="backward", title="Backward · Reconstruct the probabilities", difficulty="hard",
                   summary="Recompute tiles to get dQ, dK and dV.", atol=5e-4, rtol=5e-4,
                   params=[Param(x, "tensor", output=x in ("dQ","dK","dV"))
                           for x in ("Q","K","V","O","LSE","dO","dQ","dK","dV")]
                          + [Param(x, "int") for x in ("B","H","N","D","causal")],
                   reference=reference, baseline=baseline, baseline_name="dense PyTorch",
                   functional_cases=cases, performance_case=lambda seed: case(2,4,1024,64,0,seed,"bench"),
                   flops=lambda c: 10*c["B"]*c["H"]*c["N"]**2*c["D"])
```

### Editorial
Since `O = P @ V`, the dot product of O and dO in one row equals the weighted mean of that row's dP. Subtract it before multiplying by P. This removes the need for a full-row probability buffer. One query-owned pass writes dQ, then a key-owned pass streams across queries to write dK and dV. Each output has a single writer. Repeating score and dP products costs compute but avoids racing stores and a quadratic workspace.

**One last experiment.** Time the same sequence in both languages. Cache delta once per row or skip fully masked blocks, change only one of those two things, and repeat. Explain which step became cheaper and whether its savings appear in the median.

# Optimize one forward pass
Compare normalization, query parallelism and lookahead with separate starters and benchmarks on a fixed FP32 workload.

## FA1 · Normalize every tile
id: fa1
difficulty: hard
minutes: 20
summary: Build a stable running average and measure a baseline.
concepts: FlashAttention, FA1, optimization, Triton, CUDA

**First checkpoint.** One program or block owns a whole group of queries. Keep the output normalized after **each** key tile. The starter handles addresses, score scaling and padding. It currently throws away earlier tiles.

1. Trace the [three-key example](#/gym/flash-attention/version_map) below. The first tile ends with mass 2 and average 4. When the maximum reaches log(2), what does the old mass become? Toggle “Neither” to see the error from forgetting the correction.
2. Fill in the TODO in your language. Keep the running maximum, shifted mass and normalized average in registers. CUDA lanes each update two features.
3. **Run** the tail cases. **Submit** a passing solution, then **Bench** it. Pick Cloud T4 (Modal) under Run on if available. Every cloud job consumes allowance. The comparison above uses your personal best median. Choose **Example · T4** to explore a measured run without using your allowance.
4. At eight groups, how many blocks does the grid launch? Predict what happens when you [split query tiles in FA2](#/gym/flash-kernels/fa2).

```widget
flash-attention mode=merge
```

**Watch the variable name.** The trace uses a for the numerator. The FA1 starter reuses `a` in Triton and `a0, a1` in CUDA for the normalized output. Multiply by the old mass to recover the numerator. In FA2 you can keep it unnormalized throughout.

#### Shared benchmark contract

`solve(Q, K, V, O, G, N)` writes O in place. Each tensor is contiguous FP32 [G, N, 64]. G flattens batch and heads. Compute full, unmasked `softmax(Q @ K.T / 8) @ V` independently per group. Stream tiles without storing the N × N matrix or calling library attention. Eight numerical checks cover ties, a late maximum, group offsets and tails through N = 257. Absolute and relative tolerance are 0.0002.

Bench uses **[8, 1024, 64]** and the same dense PyTorch baseline for all four stages. Keep language and GPU fixed. Repeat close races because timing varies. The grader verifies numerical results. It cannot verify your schedule or memory use.

### Hints
- At the new maximum t, the old mass weighs z × exp(m − t). Save it before overwriting z.
- Recover the old weighted sum by multiplying the stored average by the shifted old mass. Add the weighted values from this tile and divide by the new total mass.

### Starter
```triton
import triton
import triton.language as tl


@triton.jit
def scores(q, K, base, N, start, BN: tl.constexpr):
    j = start + tl.arange(0, BN)
    k = tl.load(K + (base + j[:, None]) * 64 + tl.arange(0, 64)[None, :], j[:, None] < N, 0.)
    s = tl.dot(q, tl.trans(k), input_precision="ieee") * 0.125
    return tl.where(j[None, :] < N, s, -float("inf"))


@triton.jit
def attention(Q, K, V, O, N, BM: tl.constexpr, BN: tl.constexpr):
    base = tl.program_id(1) * N
    d = tl.arange(0, 64)
    for first in range(0, N, BM):
        i = first + tl.arange(0, BM)
        ix = (base + i[:, None]) * 64 + d[None, :]
        q = tl.load(Q + ix, i[:, None] < N, 0.)
        m = tl.full((BM,), -float("inf"), tl.float32)
        z = tl.zeros((BM,), tl.float32)
        a = tl.zeros((BM, 64), tl.float32)
        for start in range(0, N, BN):
            s = scores(q, K, base, N, start, BN)
            j = start + tl.arange(0, BN)
            v = tl.load(V + (base + j[:, None]) * 64 + d[None, :], j[:, None] < N, 0.)
            t = tl.maximum(m, tl.max(s, 1))
            alpha = tl.exp(m - t)
            p = tl.exp(s - t[:, None])
            tile = tl.dot(p, v, input_precision="ieee")
            # TODO: recover the old weighted numerator from a and z.
            # Shift both sums to t, add the new tile and normalize a.
            a = tile
            m = t
        tl.store(O + ix, a, i[:, None] < N)


def solve(Q, K, V, O, G, N):
    attention[(1, G)](Q, K, V, O, N, 32, 32, num_stages=2)
```
```cuda
#include <cuda_runtime.h>
#include <math.h>

constexpr int TILE = 8;

// Each lane holds two features. Share each score across the warp.
__device__ __forceinline__ void scores(float *s, const float *K, int start, int N,
                                       int lane, float q0, float q1) {
    #pragma unroll
    for (int r = 0; r < TILE; ++r) {
        int j = start + r;
        float x = -INFINITY;
        if (j < N) {
            x = q0 * K[j * 64 + lane] + q1 * K[j * 64 + lane + 32];
            for (int d = 16; d; d /= 2) x += __shfl_xor_sync(0xffffffff, x, d);
            x *= 0.125f;
        }
        s[r] = x;
    }
}

__global__ void attention(const float *Q, const float *K, const float *V, float *O, int N) {
    int lane = threadIdx.x % 32, warp = threadIdx.x / 32;
    int base = blockIdx.y * N * 64;
    K += base;
    V += base;
    for (int i = warp; i < N; i += 4) {
        int ix = base + i * 64 + lane;
        float q0 = Q[ix], q1 = Q[ix + 32], m = -INFINITY, z = 0, a0 = 0, a1 = 0;
        float s[TILE];
        for (int start = 0; start < N; start += TILE) {
            scores(s, K, start, N, lane, q0, q1);
            float t = m;
            for (int r = 0; r < TILE; ++r) t = fmaxf(t, s[r]);
            float alpha = expf(m - t), sum = 0, b0 = 0, b1 = 0;
            #pragma unroll
            for (int r = 0; r < TILE; ++r) {
                int j = start + r;
                if (j < N) {
                    float p = expf(s[r] - t);
                    sum += p;
                    b0 += p * V[j * 64 + lane];
                    b1 += p * V[j * 64 + lane + 32];
                }
            }
            // TODO: use the old normalized output and shifted mass.
            // Update z and normalize both components after each tile.
            a0 = b0;
            a1 = b1;
            m = t;
        }
        O[ix] = a0;
        O[ix + 32] = a1;
    }
}

extern "C" void solve(const float *Q, const float *K, const float *V, float *O, int G, int N) {
    attention<<<dim3(1, G), 128>>>(Q, K, V, O, N);
}
```

### Solution
```triton
import triton
import triton.language as tl


@triton.jit
def scores(q, K, base, N, start, BN: tl.constexpr):
    j = start + tl.arange(0, BN)
    k = tl.load(K + (base + j[:, None]) * 64 + tl.arange(0, 64)[None, :], j[:, None] < N, 0.)
    s = tl.dot(q, tl.trans(k), input_precision="ieee") * 0.125
    return tl.where(j[None, :] < N, s, -float("inf"))


@triton.jit
def attention(Q, K, V, O, N, BM: tl.constexpr, BN: tl.constexpr):
    base = tl.program_id(1) * N
    d = tl.arange(0, 64)
    for first in range(0, N, BM):
        i = first + tl.arange(0, BM)
        ix = (base + i[:, None]) * 64 + d[None, :]
        q = tl.load(Q + ix, i[:, None] < N, 0.)
        m = tl.full((BM,), -float("inf"), tl.float32)
        z = tl.zeros((BM,), tl.float32)
        a = tl.zeros((BM, 64), tl.float32)
        for start in range(0, N, BN):
            s = scores(q, K, base, N, start, BN)
            j = start + tl.arange(0, BN)
            v = tl.load(V + (base + j[:, None]) * 64 + d[None, :], j[:, None] < N, 0.)
            t = tl.maximum(m, tl.max(s, 1))
            alpha = tl.exp(m - t)
            p = tl.exp(s - t[:, None])
            tile = tl.dot(p, v, input_precision="ieee")
            old = z * alpha
            z = old + tl.sum(p, 1)
            a = (a * old[:, None] + tile) / z[:, None]
            m = t
        tl.store(O + ix, a, i[:, None] < N)


def solve(Q, K, V, O, G, N):
    attention[(1, G)](Q, K, V, O, N, 32, 32, num_stages=2)
```
```cuda
#include <cuda_runtime.h>
#include <math.h>

constexpr int TILE = 8;

// Each lane holds two features. Share each score across the warp.
__device__ __forceinline__ void scores(float *s, const float *K, int start, int N,
                                       int lane, float q0, float q1) {
    #pragma unroll
    for (int r = 0; r < TILE; ++r) {
        int j = start + r;
        float x = -INFINITY;
        if (j < N) {
            x = q0 * K[j * 64 + lane] + q1 * K[j * 64 + lane + 32];
            for (int d = 16; d; d /= 2) x += __shfl_xor_sync(0xffffffff, x, d);
            x *= 0.125f;
        }
        s[r] = x;
    }
}

__global__ void attention(const float *Q, const float *K, const float *V, float *O, int N) {
    int lane = threadIdx.x % 32, warp = threadIdx.x / 32;
    int base = blockIdx.y * N * 64;
    K += base;
    V += base;
    for (int i = warp; i < N; i += 4) {
        int ix = base + i * 64 + lane;
        float q0 = Q[ix], q1 = Q[ix + 32], m = -INFINITY, z = 0, a0 = 0, a1 = 0;
        float s[TILE];
        for (int start = 0; start < N; start += TILE) {
            scores(s, K, start, N, lane, q0, q1);
            float t = m;
            for (int r = 0; r < TILE; ++r) t = fmaxf(t, s[r]);
            float alpha = expf(m - t), sum = 0, b0 = 0, b1 = 0;
            #pragma unroll
            for (int r = 0; r < TILE; ++r) {
                int j = start + r;
                if (j < N) {
                    float p = expf(s[r] - t);
                    sum += p;
                    b0 += p * V[j * 64 + lane];
                    b1 += p * V[j * 64 + lane + 32];
                }
            }
            float old = z * alpha;
            z = old + sum;
            a0 = (a0 * old + b0) / z;
            a1 = (a1 * old + b1) / z;
            m = t;
        }
        O[ix] = a0;
        O[ix + 32] = a1;
    }
}

extern "C" void solve(const float *Q, const float *K, const float *V, float *O, int G, int N) {
    attention<<<dim3(1, G), 128>>>(Q, K, V, O, N);
}
```

### Files
```python file=problem.py
from pathlib import Path

import torch
from gpu_gym.inputs import cuda_empty, cuda_rand
from gpu_gym.spec import Param, Problem


def dense(q, k, v):
    return ((q @ k.transpose(-1, -2)) * 0.125).softmax(-1) @ v


def reference(Q, K, V, O, G, N):
    O.copy_(dense(Q.double(), K.double(), V.double()))


def baseline(Q, K, V, O, G, N):
    O.copy_(dense(Q, K, V))


def case(g, n, seed, name):
    shape = (g, n, 64)
    q, k, v = [cuda_rand(*shape, seed=seed+i, low=-1.5, high=1.5) for i in range(3)]
    if name == "ties":
        k.zero_()
    if name == "late maximum":
        q.fill_(1)
        k.fill_(-1)
        k[:, -1].fill_(20)
    if name == "last value":
        q.zero_()
        v.zero_()
        v[:, -1].fill_(n)
    return dict(_name=name, Q=q, K=k, V=v, O=cuda_empty(*shape), G=g, N=n)


def cases():
    return [case(1, 1, 1, "one key"), case(2, 7, 5, "ties"),
            case(1, 32, 9, "exact tile"), case(2, 33, 13, "late maximum"),
            case(3, 65, 17, "last value"), case(2, 96, 21, "three tiles"),
            case(4, 129, 25, "group offsets"), case(1, 257, 29, "long tail")]


def build():
    slug = Path(__file__).parent.name
    return Problem(slug=slug, title=slug.upper() + " forward", difficulty="hard",
                   summary="Optimize full attention for 64-wide heads.", atol=2e-4, rtol=2e-4,
                   params=[Param(x, "tensor", output=x == "O") for x in ("Q", "K", "V", "O")]
                          + [Param(x, "int") for x in ("G", "N")],
                   reference=reference, baseline=baseline, baseline_name="dense PyTorch",
                   functional_cases=cases, performance_case=lambda seed: case(8, 1024, seed, "bench"),
                   flops=lambda c: 4*c["G"]*c["N"]**2*64)
```

### Editorial
For the example, the final answer is (8 exp(−2) + 10) / (2 exp(−2) + 1). Every update reconstructs the numerator and divides the whole output vector. This starting schedule intentionally exposes just eight independent groups. It isolates the normalized recurrence from FA1 with a simplified loop order.

## FA2 · Split queries and divide once
id: fa2
difficulty: hard
minutes: 25
summary: Expose more parallel work and remove per-tile divisions.
concepts: FlashAttention, FA2, optimization, Triton, CUDA

**Second checkpoint.** [FA1](#/gym/flash-kernels/fa1) launched one block per group. Here each block owns disjoint query rows and streams all keys. Keep a weighted sum until the final store.

1. Complete the grid in `solve`. The starter already maps block x to the first query row. Triton owns 32 rows per program. CUDA owns four rows per block.
2. Accumulate an **unnormalized** numerator. An increased maximum still changes its scale. Check that division happens once per output feature, outside the loop.
3. For a controlled experiment, first try only splitting the grid with the FA1 recurrence. Record that median in Runs. Then switch to delayed division. Keep tile sizes and precision fixed.
4. **Submit** and **Bench** on the same device and in the same language as FA1. Compare the medians above. Which change helped more? Continue to [FA3 lookahead](#/gym/flash-kernels/fa3).

**Grid check.** With 8 groups and 1,024 queries, the old grid launches 8 blocks. Triton now launches 8 × 32 = 256 programs. CUDA launches 8 × 256 = 2,048 blocks. These counts describe available work. The number that actually runs at once also depends on the device, registers and shared memory.

The comparison keeps the best median for this stage. If the intermediate experiment wins, inspect Runs to see the timing of each submission.

#### Shared benchmark contract

`solve(Q, K, V, O, G, N)` writes O in place. Each tensor is contiguous FP32 [G, N, 64]. G flattens batch and heads. Compute full, unmasked `softmax(Q @ K.T / 8) @ V` independently per group. Stream tiles without storing the N × N matrix or calling library attention. Eight numerical checks cover ties, a late maximum, group offsets and tails through N = 257. Absolute and relative tolerance are 0.0002.

Bench uses **[8, 1024, 64]** and the same dense PyTorch baseline for all four stages. Keep language and GPU fixed. Repeat close races because timing varies. The grader verifies numerical results. It cannot verify your schedule or memory use.

### Hints
- Use ceil(N / rows per block) on the x axis. The y axis still indexes G groups.
- At each iteration, multiply the previous numerator by alpha before adding the new weighted values. The denominator is already updated by the starter.

### Starter
```triton
import triton
import triton.language as tl


@triton.jit
def scores(q, K, base, N, start, BN: tl.constexpr):
    j = start + tl.arange(0, BN)
    k = tl.load(K + (base + j[:, None]) * 64 + tl.arange(0, 64)[None, :], j[:, None] < N, 0.)
    s = tl.dot(q, tl.trans(k), input_precision="ieee") * 0.125
    return tl.where(j[None, :] < N, s, -float("inf"))


@triton.jit
def attention(Q, K, V, O, N, BM: tl.constexpr, BN: tl.constexpr):
    base = tl.program_id(1) * N
    d = tl.arange(0, 64)
    first = tl.program_id(0) * BM
    i = first + tl.arange(0, BM)
    ix = (base + i[:, None]) * 64 + d[None, :]
    q = tl.load(Q + ix, i[:, None] < N, 0.)
    m = tl.full((BM,), -float("inf"), tl.float32)
    z = tl.zeros((BM,), tl.float32)
    a = tl.zeros((BM, 64), tl.float32)
    for start in range(0, N, BN):
        s = scores(q, K, base, N, start, BN)
        j = start + tl.arange(0, BN)
        v = tl.load(V + (base + j[:, None]) * 64 + d[None, :], j[:, None] < N, 0.)
        t = tl.maximum(m, tl.max(s, 1))
        alpha = tl.exp(m - t)
        p = tl.exp(s - t[:, None])
        tile = tl.dot(p, v, input_precision="ieee")
        z = z * alpha + tl.sum(p, 1)
        # TODO: combine the old unnormalized numerator with tile.
        a = tile
        m = t
    tl.store(O + ix, a / z[:, None], i[:, None] < N)


def solve(Q, K, V, O, G, N):
    # TODO: launch one program per query tile instead of just one per group.
    attention[(1, G)](Q, K, V, O, N, 32, 32, num_stages=2)
```
```cuda
#include <cuda_runtime.h>
#include <math.h>

constexpr int TILE = 8;

// Each lane holds two features. Share each score across the warp.
__device__ __forceinline__ void scores(float *s, const float *K, int start, int N,
                                       int lane, float q0, float q1) {
    #pragma unroll
    for (int r = 0; r < TILE; ++r) {
        int j = start + r;
        float x = -INFINITY;
        if (j < N) {
            x = q0 * K[j * 64 + lane] + q1 * K[j * 64 + lane + 32];
            for (int d = 16; d; d /= 2) x += __shfl_xor_sync(0xffffffff, x, d);
            x *= 0.125f;
        }
        s[r] = x;
    }
}

__global__ void attention(const float *Q, const float *K, const float *V, float *O, int N) {
    int lane = threadIdx.x % 32, warp = threadIdx.x / 32;
    int base = blockIdx.y * N * 64;
    K += base;
    V += base;
    int i = 4 * blockIdx.x + warp;
    if (i >= N) return;
    int ix = base + i * 64 + lane;
    float q0 = Q[ix], q1 = Q[ix + 32], m = -INFINITY, z = 0, a0 = 0, a1 = 0;
    float s[TILE];
    for (int start = 0; start < N; start += TILE) {
        scores(s, K, start, N, lane, q0, q1);
        float t = m;
        for (int r = 0; r < TILE; ++r) t = fmaxf(t, s[r]);
        float alpha = expf(m - t), sum = 0, b0 = 0, b1 = 0;
        #pragma unroll
        for (int r = 0; r < TILE; ++r) {
            int j = start + r;
            if (j < N) {
                float p = expf(s[r] - t);
                sum += p;
                b0 += p * V[j * 64 + lane];
                b1 += p * V[j * 64 + lane + 32];
            }
        }
        z = z * alpha + sum;
        // TODO: rescale and accumulate both numerator components.
        a0 = b0;
        a1 = b1;
        m = t;
    }
    O[ix] = a0 / z;
    O[ix + 32] = a1 / z;
}

extern "C" void solve(const float *Q, const float *K, const float *V, float *O, int G, int N) {
    // TODO: launch enough blocks for all groups of four queries.
    attention<<<dim3(1, G), 128>>>(Q, K, V, O, N);
}
```

### Solution
```triton
import triton
import triton.language as tl


@triton.jit
def scores(q, K, base, N, start, BN: tl.constexpr):
    j = start + tl.arange(0, BN)
    k = tl.load(K + (base + j[:, None]) * 64 + tl.arange(0, 64)[None, :], j[:, None] < N, 0.)
    s = tl.dot(q, tl.trans(k), input_precision="ieee") * 0.125
    return tl.where(j[None, :] < N, s, -float("inf"))


@triton.jit
def attention(Q, K, V, O, N, BM: tl.constexpr, BN: tl.constexpr):
    base = tl.program_id(1) * N
    d = tl.arange(0, 64)
    first = tl.program_id(0) * BM
    i = first + tl.arange(0, BM)
    ix = (base + i[:, None]) * 64 + d[None, :]
    q = tl.load(Q + ix, i[:, None] < N, 0.)
    m = tl.full((BM,), -float("inf"), tl.float32)
    z = tl.zeros((BM,), tl.float32)
    a = tl.zeros((BM, 64), tl.float32)
    for start in range(0, N, BN):
        s = scores(q, K, base, N, start, BN)
        j = start + tl.arange(0, BN)
        v = tl.load(V + (base + j[:, None]) * 64 + d[None, :], j[:, None] < N, 0.)
        t = tl.maximum(m, tl.max(s, 1))
        alpha = tl.exp(m - t)
        p = tl.exp(s - t[:, None])
        tile = tl.dot(p, v, input_precision="ieee")
        z = z * alpha + tl.sum(p, 1)
        a = a * alpha[:, None] + tile
        m = t
    tl.store(O + ix, a / z[:, None], i[:, None] < N)


def solve(Q, K, V, O, G, N):
    attention[(triton.cdiv(N, 32), G)](Q, K, V, O, N, 32, 32, num_stages=2)
```
```cuda
#include <cuda_runtime.h>
#include <math.h>

constexpr int TILE = 8;

// Each lane holds two features. Share each score across the warp.
__device__ __forceinline__ void scores(float *s, const float *K, int start, int N,
                                       int lane, float q0, float q1) {
    #pragma unroll
    for (int r = 0; r < TILE; ++r) {
        int j = start + r;
        float x = -INFINITY;
        if (j < N) {
            x = q0 * K[j * 64 + lane] + q1 * K[j * 64 + lane + 32];
            for (int d = 16; d; d /= 2) x += __shfl_xor_sync(0xffffffff, x, d);
            x *= 0.125f;
        }
        s[r] = x;
    }
}

__global__ void attention(const float *Q, const float *K, const float *V, float *O, int N) {
    int lane = threadIdx.x % 32, warp = threadIdx.x / 32;
    int base = blockIdx.y * N * 64;
    K += base;
    V += base;
    int i = 4 * blockIdx.x + warp;
    if (i >= N) return;
    int ix = base + i * 64 + lane;
    float q0 = Q[ix], q1 = Q[ix + 32], m = -INFINITY, z = 0, a0 = 0, a1 = 0;
    float s[TILE];
    for (int start = 0; start < N; start += TILE) {
        scores(s, K, start, N, lane, q0, q1);
        float t = m;
        for (int r = 0; r < TILE; ++r) t = fmaxf(t, s[r]);
        float alpha = expf(m - t), sum = 0, b0 = 0, b1 = 0;
        #pragma unroll
        for (int r = 0; r < TILE; ++r) {
            int j = start + r;
            if (j < N) {
                float p = expf(s[r] - t);
                sum += p;
                b0 += p * V[j * 64 + lane];
                b1 += p * V[j * 64 + lane + 32];
            }
        }
        z = z * alpha + sum;
        a0 = a0 * alpha + b0;
        a1 = a1 * alpha + b1;
        m = t;
    }
    O[ix] = a0 / z;
    O[ix + 32] = a1 / z;
}

extern "C" void solve(const float *Q, const float *K, const float *V, float *O, int G, int N) {
    attention<<<dim3((N + 3) / 4, G), 128>>>(Q, K, V, O, N);
}
```

### Files
```python file=problem.py
from pathlib import Path

import torch
from gpu_gym.inputs import cuda_empty, cuda_rand
from gpu_gym.spec import Param, Problem


def dense(q, k, v):
    return ((q @ k.transpose(-1, -2)) * 0.125).softmax(-1) @ v


def reference(Q, K, V, O, G, N):
    O.copy_(dense(Q.double(), K.double(), V.double()))


def baseline(Q, K, V, O, G, N):
    O.copy_(dense(Q, K, V))


def case(g, n, seed, name):
    shape = (g, n, 64)
    q, k, v = [cuda_rand(*shape, seed=seed+i, low=-1.5, high=1.5) for i in range(3)]
    if name == "ties":
        k.zero_()
    if name == "late maximum":
        q.fill_(1)
        k.fill_(-1)
        k[:, -1].fill_(20)
    if name == "last value":
        q.zero_()
        v.zero_()
        v[:, -1].fill_(n)
    return dict(_name=name, Q=q, K=k, V=v, O=cuda_empty(*shape), G=g, N=n)


def cases():
    return [case(1, 1, 1, "one key"), case(2, 7, 5, "ties"),
            case(1, 32, 9, "exact tile"), case(2, 33, 13, "late maximum"),
            case(3, 65, 17, "last value"), case(2, 96, 21, "three tiles"),
            case(4, 129, 25, "group offsets"), case(1, 257, 29, "long tail")]


def build():
    slug = Path(__file__).parent.name
    return Problem(slug=slug, title=slug.upper() + " forward", difficulty="hard",
                   summary="Optimize full attention for 64-wide heads.", atol=2e-4, rtol=2e-4,
                   params=[Param(x, "tensor", output=x == "O") for x in ("Q", "K", "V", "O")]
                          + [Param(x, "int") for x in ("G", "N")],
                   reference=reference, baseline=baseline, baseline_name="dense PyTorch",
                   functional_cases=cases, performance_case=lambda seed: case(8, 1024, seed, "bench"),
                   flops=lambda c: 4*c["G"]*c["N"]**2*64)
```

### Editorial
Splitting query rows increases the grid from 8 blocks to 256 in Triton or 2048 in CUDA at N = 1024. Each output has one writer. The numerator and denominator use the same moving maximum, so their common scale cancels at the end.

## FA3 · Pipeline the next score tile
id: fa3
difficulty: hard
minutes: 30
summary: Move independent QK work ahead of softmax and measure the tradeoff.
concepts: FlashAttention, FA3, optimization, Triton, CUDA

**Third checkpoint.** Start with [FA2](#/gym/flash-kernels/fa2) arithmetic. The starter preloads the first score tile and accidentally reuses it forever. Build a two-stage pipeline inspired by [FlashAttention-3](https://arxiv.org/abs/2407.08608).

1. **Prime** the first scores once. This part is provided.
2. **Look ahead** before reducing the current scores. Compute QK for the next tile into a second buffer. Use masked loads or guard the final prefetch. Do not overwrite the tile you are consuming.
3. **Consume and rotate.** Combine current scores with current V, update the online state, then move the next scores into place. The last tile must contribute exactly once. When N = 1 there is nothing to prefetch.
4. **Submit** and **Bench**. Compare with FA2. Hold the grid and tile shape fixed first. Then try a smaller tile. Can you reduce register pressure enough to win back time?

**Trace a boundary.** At N = 33 the Triton kernel has one full tile and a final tile containing just key 32. The first iteration scores key 32 ahead of time but consumes values 0–31. The second iteration consumes V[32]. If V[32] is the only nonzero value and every score is equal, each output feature should be V[32] divided by 33.

**Why it might lose.** Keeping two score tiles live can cost extra registers. This portable exercise studies scheduling on the same GPU, including a T4. Full Hopper FA3 also uses asynchronous Tensor Core operations, TMA and warp specialization. Source order alone cannot establish overlap. [Simulate the dependencies](#/gym/flash-attention/overlap_tiles) and use a profiler to test your hypothesis.

Next, [try FA4 conditional rescaling](#/gym/flash-kernels/fa4). Ready for the full contract? [Add causal masking and LSE](#/gym/flash-kernels/forward) or [reconstruct gradients](#/gym/flash-kernels/backward).

#### Shared benchmark contract

`solve(Q, K, V, O, G, N)` writes O in place. Each tensor is contiguous FP32 [G, N, 64]. G flattens batch and heads. Compute full, unmasked `softmax(Q @ K.T / 8) @ V` independently per group. Stream tiles without storing the N × N matrix or calling library attention. Eight numerical checks cover ties, a late maximum, group offsets and tails through N = 257. Absolute and relative tolerance are 0.0002.

Bench uses **[8, 1024, 64]** and the same dense PyTorch baseline for all four stages. Keep language and GPU fixed. Repeat close races because timing varies. The grader verifies numerical results. It cannot verify your schedule or memory use.

### Hints
- Next scores depend on Q and the next K, never on the running maximum or denominator. The next softmax does depend on the current update.
- Triton can call scores with start + BN because it masks out-of-range keys. CUDA can guard both production and rotation with start + TILE < N.
- If the last-value test fails, trace which score and V tile are paired at each step. If only the late maximum fails, check that the next scores actually become current.

### Starter
```triton
import triton
import triton.language as tl


@triton.jit
def scores(q, K, base, N, start, BN: tl.constexpr):
    j = start + tl.arange(0, BN)
    k = tl.load(K + (base + j[:, None]) * 64 + tl.arange(0, 64)[None, :], j[:, None] < N, 0.)
    s = tl.dot(q, tl.trans(k), input_precision="ieee") * 0.125
    return tl.where(j[None, :] < N, s, -float("inf"))


@triton.jit
def attention(Q, K, V, O, N, BM: tl.constexpr, BN: tl.constexpr):
    base = tl.program_id(1) * N
    d = tl.arange(0, 64)
    first = tl.program_id(0) * BM
    i = first + tl.arange(0, BM)
    ix = (base + i[:, None]) * 64 + d[None, :]
    q = tl.load(Q + ix, i[:, None] < N, 0.)
    m = tl.full((BM,), -float("inf"), tl.float32)
    z = tl.zeros((BM,), tl.float32)
    a = tl.zeros((BM, 64), tl.float32)
    s = scores(q, K, base, N, 0, BN)
    for start in range(0, N, BN):
        # TODO: form the next score tile before reducing s.
        # Mask the speculative tail and rotate buffers after consuming s.
        j = start + tl.arange(0, BN)
        v = tl.load(V + (base + j[:, None]) * 64 + d[None, :], j[:, None] < N, 0.)
        t = tl.maximum(m, tl.max(s, 1))
        alpha = tl.exp(m - t)
        p = tl.exp(s - t[:, None])
        tile = tl.dot(p, v, input_precision="ieee")
        z = z * alpha + tl.sum(p, 1)
        a = a * alpha[:, None] + tile
        m = t
    tl.store(O + ix, a / z[:, None], i[:, None] < N)


def solve(Q, K, V, O, G, N):
    attention[(triton.cdiv(N, 32), G)](Q, K, V, O, N, 32, 32, num_stages=2)
```
```cuda
#include <cuda_runtime.h>
#include <math.h>

constexpr int TILE = 8;

// Each lane holds two features. Share each score across the warp.
__device__ __forceinline__ void scores(float *s, const float *K, int start, int N,
                                       int lane, float q0, float q1) {
    #pragma unroll
    for (int r = 0; r < TILE; ++r) {
        int j = start + r;
        float x = -INFINITY;
        if (j < N) {
            x = q0 * K[j * 64 + lane] + q1 * K[j * 64 + lane + 32];
            for (int d = 16; d; d /= 2) x += __shfl_xor_sync(0xffffffff, x, d);
            x *= 0.125f;
        }
        s[r] = x;
    }
}

__global__ void attention(const float *Q, const float *K, const float *V, float *O, int N) {
    int lane = threadIdx.x % 32, warp = threadIdx.x / 32;
    int base = blockIdx.y * N * 64;
    K += base;
    V += base;
    int i = 4 * blockIdx.x + warp;
    if (i >= N) return;
    int ix = base + i * 64 + lane;
    float q0 = Q[ix], q1 = Q[ix + 32], m = -INFINITY, z = 0, a0 = 0, a1 = 0;
    float s[TILE];
    scores(s, K, 0, N, lane, q0, q1);
    for (int start = 0; start < N; start += TILE) {
        // TODO: produce next scores in a separate buffer before reducing s.
        // Rotate buffers at the bottom of the loop. Guard the final prefetch.
        float t = m;
        for (int r = 0; r < TILE; ++r) t = fmaxf(t, s[r]);
        float alpha = expf(m - t), sum = 0, b0 = 0, b1 = 0;
        #pragma unroll
        for (int r = 0; r < TILE; ++r) {
            int j = start + r;
            if (j < N) {
                float p = expf(s[r] - t);
                sum += p;
                b0 += p * V[j * 64 + lane];
                b1 += p * V[j * 64 + lane + 32];
            }
        }
        z = z * alpha + sum;
        a0 = a0 * alpha + b0;
        a1 = a1 * alpha + b1;
        m = t;
    }
    O[ix] = a0 / z;
    O[ix + 32] = a1 / z;
}

extern "C" void solve(const float *Q, const float *K, const float *V, float *O, int G, int N) {
    attention<<<dim3((N + 3) / 4, G), 128>>>(Q, K, V, O, N);
}
```

### Solution
```triton
import triton
import triton.language as tl


@triton.jit
def scores(q, K, base, N, start, BN: tl.constexpr):
    j = start + tl.arange(0, BN)
    k = tl.load(K + (base + j[:, None]) * 64 + tl.arange(0, 64)[None, :], j[:, None] < N, 0.)
    s = tl.dot(q, tl.trans(k), input_precision="ieee") * 0.125
    return tl.where(j[None, :] < N, s, -float("inf"))


@triton.jit
def attention(Q, K, V, O, N, BM: tl.constexpr, BN: tl.constexpr):
    base = tl.program_id(1) * N
    d = tl.arange(0, 64)
    first = tl.program_id(0) * BM
    i = first + tl.arange(0, BM)
    ix = (base + i[:, None]) * 64 + d[None, :]
    q = tl.load(Q + ix, i[:, None] < N, 0.)
    m = tl.full((BM,), -float("inf"), tl.float32)
    z = tl.zeros((BM,), tl.float32)
    a = tl.zeros((BM, 64), tl.float32)
    s = scores(q, K, base, N, 0, BN)
    for start in range(0, N, BN):
        upcoming = scores(q, K, base, N, start + BN, BN)
        j = start + tl.arange(0, BN)
        v = tl.load(V + (base + j[:, None]) * 64 + d[None, :], j[:, None] < N, 0.)
        t = tl.maximum(m, tl.max(s, 1))
        alpha = tl.exp(m - t)
        p = tl.exp(s - t[:, None])
        tile = tl.dot(p, v, input_precision="ieee")
        z = z * alpha + tl.sum(p, 1)
        a = a * alpha[:, None] + tile
        m = t
        s = upcoming
    tl.store(O + ix, a / z[:, None], i[:, None] < N)


def solve(Q, K, V, O, G, N):
    attention[(triton.cdiv(N, 32), G)](Q, K, V, O, N, 32, 32, num_stages=2)
```
```cuda
#include <cuda_runtime.h>
#include <math.h>

constexpr int TILE = 8;

// Each lane holds two features. Share each score across the warp.
__device__ __forceinline__ void scores(float *s, const float *K, int start, int N,
                                       int lane, float q0, float q1) {
    #pragma unroll
    for (int r = 0; r < TILE; ++r) {
        int j = start + r;
        float x = -INFINITY;
        if (j < N) {
            x = q0 * K[j * 64 + lane] + q1 * K[j * 64 + lane + 32];
            for (int d = 16; d; d /= 2) x += __shfl_xor_sync(0xffffffff, x, d);
            x *= 0.125f;
        }
        s[r] = x;
    }
}

__global__ void attention(const float *Q, const float *K, const float *V, float *O, int N) {
    int lane = threadIdx.x % 32, warp = threadIdx.x / 32;
    int base = blockIdx.y * N * 64;
    K += base;
    V += base;
    int i = 4 * blockIdx.x + warp;
    if (i >= N) return;
    int ix = base + i * 64 + lane;
    float q0 = Q[ix], q1 = Q[ix + 32], m = -INFINITY, z = 0, a0 = 0, a1 = 0;
    float s[TILE];
    scores(s, K, 0, N, lane, q0, q1);
    for (int start = 0; start < N; start += TILE) {
        float upcoming[TILE];
        if (start + TILE < N) scores(upcoming, K, start + TILE, N, lane, q0, q1);
        float t = m;
        for (int r = 0; r < TILE; ++r) t = fmaxf(t, s[r]);
        float alpha = expf(m - t), sum = 0, b0 = 0, b1 = 0;
        #pragma unroll
        for (int r = 0; r < TILE; ++r) {
            int j = start + r;
            if (j < N) {
                float p = expf(s[r] - t);
                sum += p;
                b0 += p * V[j * 64 + lane];
                b1 += p * V[j * 64 + lane + 32];
            }
        }
        z = z * alpha + sum;
        a0 = a0 * alpha + b0;
        a1 = a1 * alpha + b1;
        m = t;
        if (start + TILE < N) {
            #pragma unroll
            for (int r = 0; r < TILE; ++r) s[r] = upcoming[r];
        }
    }
    O[ix] = a0 / z;
    O[ix + 32] = a1 / z;
}

extern "C" void solve(const float *Q, const float *K, const float *V, float *O, int G, int N) {
    attention<<<dim3((N + 3) / 4, G), 128>>>(Q, K, V, O, N);
}
```

### Files
```python file=problem.py
from pathlib import Path

import torch
from gpu_gym.inputs import cuda_empty, cuda_rand
from gpu_gym.spec import Param, Problem


def dense(q, k, v):
    return ((q @ k.transpose(-1, -2)) * 0.125).softmax(-1) @ v


def reference(Q, K, V, O, G, N):
    O.copy_(dense(Q.double(), K.double(), V.double()))


def baseline(Q, K, V, O, G, N):
    O.copy_(dense(Q, K, V))


def case(g, n, seed, name):
    shape = (g, n, 64)
    q, k, v = [cuda_rand(*shape, seed=seed+i, low=-1.5, high=1.5) for i in range(3)]
    if name == "ties":
        k.zero_()
    if name == "late maximum":
        q.fill_(1)
        k.fill_(-1)
        k[:, -1].fill_(20)
    if name == "last value":
        q.zero_()
        v.zero_()
        v[:, -1].fill_(n)
    return dict(_name=name, Q=q, K=k, V=v, O=cuda_empty(*shape), G=g, N=n)


def cases():
    return [case(1, 1, 1, "one key"), case(2, 7, 5, "ties"),
            case(1, 32, 9, "exact tile"), case(2, 33, 13, "late maximum"),
            case(3, 65, 17, "last value"), case(2, 96, 21, "three tiles"),
            case(4, 129, 25, "group offsets"), case(1, 257, 29, "long tail")]


def build():
    slug = Path(__file__).parent.name
    return Problem(slug=slug, title=slug.upper() + " forward", difficulty="hard",
                   summary="Optimize full attention for 64-wide heads.", atol=2e-4, rtol=2e-4,
                   params=[Param(x, "tensor", output=x == "O") for x in ("Q", "K", "V", "O")]
                          + [Param(x, "int") for x in ("G", "N")],
                   reference=reference, baseline=baseline, baseline_name="dense PyTorch",
                   functional_cases=cases, performance_case=lambda seed: case(8, 1024, seed, "bench"),
                   flops=lambda c: 4*c["G"]*c["N"]**2*64)
```

### Editorial
The pipeline primes S₀, then produces Sₜ₊₁ while consuming Sₜ and Vₜ. The final iteration drains the pipeline. The reference uses masked lookahead in Triton and a guarded prefetch in CUDA. Only measurement can tell whether the compiler scheduled enough independent work to recover the extra cost.

## FA4 · Skip unnecessary rescales
id: fa4
difficulty: hard
minutes: 30
summary: Keep an older softmax shift when it is safe and check whether skipping vector multiplies helps.
concepts: FA4, online softmax, Triton, CUDA, conditional rescaling

**Fourth checkpoint.** Keep the [FA3 lookahead](#/gym/flash-kernels/fa3) and change how you merge a tile. Each query carries a 64-component weighted sum. When a new maximum appears, rescaling this entire vector can cost more than updating a single scalar. Can some rows safely keep their old scale?

The [FA4 paper, section 3.1.4](https://arxiv.org/pdf/2603.05451) allows a small gap between the stored shift and the running maximum. This exercise uses FP32, natural exponentials and a teaching threshold of 2. It isolates that idea on a T4. It does not reproduce the paper's Blackwell instruction schedule or low-precision kernels.

#### First, predict the expensive steps

Set the threshold to 2. A peak of 8 following a shift of 6 is exactly on the boundary. Does the next peak of 9 trigger a rescale? Compare with threshold zero.

```widget
flash-attention mode=rescale
```

#### Implement the update

1. Start with the provided two-stage loop. The broken starter changes the shift on every tile and leaves the previous sums untouched. The [Python exercise](#/gym/flash-attention/conditional_rescale) gives you a trace to debug against.
2. Compute the current row's peak, ignoring padding. Initialize the shift from the first valid tile. Thereafter move it only when `peak - m > 2`. Test the gap against the **stored shift**.
3. If you move, multiply the existing mass and weighted vector by `exp(old_shift - peak)`. If you stay, leave both intact. Always compute new weights relative to the chosen shift. Weights up to `exp(2)` are expected.
4. In CUDA each warp owns one query. In Triton different rows can disagree. Use a per-row mask and try skipping the whole rescale when no row needs it. Keep the final divide and lookahead unchanged.
5. **Submit**, then **Bench** against FA3 on the same GPU. A rescale count for one row can overstate the savings for a whole program. With 32 rows, even one row that needs a new shift can trigger the vector path. Use a profiler to check whether the multiply was skipped.

Next, [switch to FP16 on H100 or B200](#/gym/flash-attention/fp16_tiles), or [design a benchmark without running a GPU](#/gym/flash-attention/kernel_lab).

#### Shared benchmark contract

`solve(Q, K, V, O, G, N)` writes O in place. Each tensor is contiguous FP32 [G, N, 64]. G flattens batch and heads. Compute full, unmasked `softmax(Q @ K.T / 8) @ V` independently per group. Stream tiles without storing the N × N matrix or calling library attention. Eight numerical checks cover ties, a late maximum, group offsets and tails through N = 257. Absolute and relative tolerance are 0.0002.

Bench uses **[8, 1024, 64]** and the same dense PyTorch baseline for all four stages. Keep language and GPU fixed. Repeat close races because timing varies. The grader verifies numerical results. It cannot verify your schedule or memory use.

### Hints
- Use the saved shift even when the latest tile maximum is smaller. An initial shift of negative infinity guarantees that the first finite peak replaces it.
- In Triton choose each row's next shift with `tl.where`. Reduce the integer move mask with `tl.max` to decide whether any row moved. For rows that stay put the rescale factor is one.
- In CUDA the shuffle reduction makes the score identical across all lanes of a warp. Save the old shift until you have corrected both features in each lane and the shared normalization statistic.
- The late-maximum case deliberately makes raw FP32 exponentials overflow. Never exponentiate that peak before subtracting the chosen shift.

### Starter
```triton
import triton
import triton.language as tl


@triton.jit
def scores(q, K, base, N, start, BN: tl.constexpr):
    j = start + tl.arange(0, BN)
    k = tl.load(K + (base + j[:, None]) * 64 + tl.arange(0, 64)[None, :], j[:, None] < N, 0.)
    s = tl.dot(q, tl.trans(k), input_precision="ieee") * 0.125
    return tl.where(j[None, :] < N, s, -float("inf"))


@triton.jit
def attention(Q, K, V, O, N, BM: tl.constexpr, BN: tl.constexpr):
    base = tl.program_id(1) * N
    d = tl.arange(0, 64)
    first = tl.program_id(0) * BM
    i = first + tl.arange(0, BM)
    ix = (base + i[:, None]) * 64 + d[None, :]
    q = tl.load(Q + ix, i[:, None] < N, 0.)
    m = tl.full((BM,), -float("inf"), tl.float32)
    z = tl.zeros((BM,), tl.float32)
    a = tl.zeros((BM, 64), tl.float32)
    s = scores(q, K, base, N, 0, BN)
    for start in range(0, N, BN):
        upcoming = scores(q, K, base, N, start + BN, BN)
        j = start + tl.arange(0, BN)
        v = tl.load(V + (base + j[:, None]) * 64 + d[None, :], j[:, None] < N, 0.)
        peak = tl.max(s, 1)
        # TODO: keep the old shift unless the gap exceeds 2.
        # When the shift changes, repair the old mass and numerator.
        # Skip the vector work when every row keeps its shift.
        t = peak
        p = tl.exp(s - t[:, None])
        tile = tl.dot(p, v, input_precision="ieee")
        z = z + tl.sum(p, 1)
        a = a + tile
        m = t
        s = upcoming
    tl.store(O + ix, a / z[:, None], i[:, None] < N)


def solve(Q, K, V, O, G, N):
    attention[(triton.cdiv(N, 32), G)](Q, K, V, O, N, 32, 32, num_stages=2)
```
```cuda
#include <cuda_runtime.h>
#include <math.h>

constexpr int TILE = 8;

// Each lane holds two features. Share each score across the warp.
__device__ __forceinline__ void scores(float *s, const float *K, int start, int N,
                                       int lane, float q0, float q1) {
    #pragma unroll
    for (int r = 0; r < TILE; ++r) {
        int j = start + r;
        float x = -INFINITY;
        if (j < N) {
            x = q0 * K[j * 64 + lane] + q1 * K[j * 64 + lane + 32];
            for (int d = 16; d; d /= 2) x += __shfl_xor_sync(0xffffffff, x, d);
            x *= 0.125f;
        }
        s[r] = x;
    }
}

__global__ void attention(const float *Q, const float *K, const float *V, float *O, int N) {
    int lane = threadIdx.x % 32, warp = threadIdx.x / 32;
    int base = blockIdx.y * N * 64;
    K += base;
    V += base;
    int i = 4 * blockIdx.x + warp;
    if (i >= N) return;
    int ix = base + i * 64 + lane;
    float q0 = Q[ix], q1 = Q[ix + 32], m = -INFINITY, z = 0, a0 = 0, a1 = 0;
    float s[TILE];
    scores(s, K, 0, N, lane, q0, q1);
    for (int start = 0; start < N; start += TILE) {
        float upcoming[TILE];
        if (start + TILE < N) scores(upcoming, K, start + TILE, N, lane, q0, q1);
        float peak = -INFINITY;
        for (int r = 0; r < TILE; ++r) peak = fmaxf(peak, s[r]);
        // TODO: use a warp-uniform branch on the gap from the stored shift.
        // Repair z, a0 and a1 before moving m.
        m = peak;
        float sum = 0, b0 = 0, b1 = 0;
        #pragma unroll
        for (int r = 0; r < TILE; ++r) {
            int j = start + r;
            if (j < N) {
                float p = expf(s[r] - m);
                sum += p;
                b0 += p * V[j * 64 + lane];
                b1 += p * V[j * 64 + lane + 32];
            }
        }
        z += sum;
        a0 += b0;
        a1 += b1;
        if (start + TILE < N) {
            #pragma unroll
            for (int r = 0; r < TILE; ++r) s[r] = upcoming[r];
        }
    }
    O[ix] = a0 / z;
    O[ix + 32] = a1 / z;
}

extern "C" void solve(const float *Q, const float *K, const float *V, float *O, int G, int N) {
    attention<<<dim3((N + 3) / 4, G), 128>>>(Q, K, V, O, N);
}
```

### Solution
```triton
import triton
import triton.language as tl


@triton.jit
def scores(q, K, base, N, start, BN: tl.constexpr):
    j = start + tl.arange(0, BN)
    k = tl.load(K + (base + j[:, None]) * 64 + tl.arange(0, 64)[None, :], j[:, None] < N, 0.)
    s = tl.dot(q, tl.trans(k), input_precision="ieee") * 0.125
    return tl.where(j[None, :] < N, s, -float("inf"))


@triton.jit
def attention(Q, K, V, O, N, BM: tl.constexpr, BN: tl.constexpr):
    base = tl.program_id(1) * N
    d = tl.arange(0, 64)
    first = tl.program_id(0) * BM
    i = first + tl.arange(0, BM)
    ix = (base + i[:, None]) * 64 + d[None, :]
    q = tl.load(Q + ix, i[:, None] < N, 0.)
    m = tl.full((BM,), -float("inf"), tl.float32)
    z = tl.zeros((BM,), tl.float32)
    a = tl.zeros((BM, 64), tl.float32)
    s = scores(q, K, base, N, 0, BN)
    for start in range(0, N, BN):
        upcoming = scores(q, K, base, N, start + BN, BN)
        j = start + tl.arange(0, BN)
        v = tl.load(V + (base + j[:, None]) * 64 + d[None, :], j[:, None] < N, 0.)
        peak = tl.max(s, 1)
        move = peak - m > 2.0
        t = tl.where(move, peak, m)
        if tl.max(move.to(tl.int32), 0) != 0:
            alpha = tl.exp(m - t)
            z = z * alpha
            a = a * alpha[:, None]
        p = tl.exp(s - t[:, None])
        tile = tl.dot(p, v, input_precision="ieee")
        z = z + tl.sum(p, 1)
        a = a + tile
        m = t
        s = upcoming
    tl.store(O + ix, a / z[:, None], i[:, None] < N)


def solve(Q, K, V, O, G, N):
    attention[(triton.cdiv(N, 32), G)](Q, K, V, O, N, 32, 32, num_stages=2)
```
```cuda
#include <cuda_runtime.h>
#include <math.h>

constexpr int TILE = 8;

// Each lane holds two features. Share each score across the warp.
__device__ __forceinline__ void scores(float *s, const float *K, int start, int N,
                                       int lane, float q0, float q1) {
    #pragma unroll
    for (int r = 0; r < TILE; ++r) {
        int j = start + r;
        float x = -INFINITY;
        if (j < N) {
            x = q0 * K[j * 64 + lane] + q1 * K[j * 64 + lane + 32];
            for (int d = 16; d; d /= 2) x += __shfl_xor_sync(0xffffffff, x, d);
            x *= 0.125f;
        }
        s[r] = x;
    }
}

__global__ void attention(const float *Q, const float *K, const float *V, float *O, int N) {
    int lane = threadIdx.x % 32, warp = threadIdx.x / 32;
    int base = blockIdx.y * N * 64;
    K += base;
    V += base;
    int i = 4 * blockIdx.x + warp;
    if (i >= N) return;
    int ix = base + i * 64 + lane;
    float q0 = Q[ix], q1 = Q[ix + 32], m = -INFINITY, z = 0, a0 = 0, a1 = 0;
    float s[TILE];
    scores(s, K, 0, N, lane, q0, q1);
    for (int start = 0; start < N; start += TILE) {
        float upcoming[TILE];
        if (start + TILE < N) scores(upcoming, K, start + TILE, N, lane, q0, q1);
        float peak = -INFINITY;
        for (int r = 0; r < TILE; ++r) peak = fmaxf(peak, s[r]);
        if (peak - m > 2.0f) {
            float alpha = expf(m - peak);
            z *= alpha;
            a0 *= alpha;
            a1 *= alpha;
            m = peak;
        }
        float sum = 0, b0 = 0, b1 = 0;
        #pragma unroll
        for (int r = 0; r < TILE; ++r) {
            int j = start + r;
            if (j < N) {
                float p = expf(s[r] - m);
                sum += p;
                b0 += p * V[j * 64 + lane];
                b1 += p * V[j * 64 + lane + 32];
            }
        }
        z += sum;
        a0 += b0;
        a1 += b1;
        if (start + TILE < N) {
            #pragma unroll
            for (int r = 0; r < TILE; ++r) s[r] = upcoming[r];
        }
    }
    O[ix] = a0 / z;
    O[ix + 32] = a1 / z;
}

extern "C" void solve(const float *Q, const float *K, const float *V, float *O, int G, int N) {
    attention<<<dim3((N + 3) / 4, G), 128>>>(Q, K, V, O, N);
}
```

### Files
```python file=problem.py
from pathlib import Path

import torch
from gpu_gym.inputs import cuda_empty, cuda_rand
from gpu_gym.spec import Param, Problem


def dense(q, k, v):
    return ((q @ k.transpose(-1, -2)) * 0.125).softmax(-1) @ v


def reference(Q, K, V, O, G, N):
    O.copy_(dense(Q.double(), K.double(), V.double()))


def baseline(Q, K, V, O, G, N):
    O.copy_(dense(Q, K, V))


def case(g, n, seed, name):
    shape = (g, n, 64)
    q, k, v = [cuda_rand(*shape, seed=seed+i, low=-1.5, high=1.5) for i in range(3)]
    if name == "ties":
        k.zero_()
    if name == "late maximum":
        q.fill_(1)
        k.fill_(-1)
        k[:, -1].fill_(20)
    if name == "last value":
        q.zero_()
        v.zero_()
        v[:, -1].fill_(n)
    return dict(_name=name, Q=q, K=k, V=v, O=cuda_empty(*shape), G=g, N=n)


def cases():
    return [case(1, 1, 1, "one key"), case(2, 7, 5, "ties"),
            case(1, 32, 9, "exact tile"), case(2, 33, 13, "late maximum"),
            case(3, 65, 17, "last value"), case(2, 96, 21, "three tiles"),
            case(4, 129, 25, "group offsets"), case(1, 257, 29, "long tail")]


def build():
    slug = Path(__file__).parent.name
    return Problem(slug=slug, title=slug.upper() + " forward", difficulty="hard",
                   summary="Optimize full attention for 64-wide heads.", atol=2e-4, rtol=2e-4,
                   params=[Param(x, "tensor", output=x == "O") for x in ("Q", "K", "V", "O")]
                          + [Param(x, "int") for x in ("G", "N")],
                   reference=reference, baseline=baseline, baseline_name="dense PyTorch",
                   functional_cases=cases, performance_case=lambda seed: case(8, 1024, seed, "bench"),
                   flops=lambda c: 4*c["G"]*c["N"]**2*64)
```

### Editorial
For one row, the state at shift m is `z = Σ exp(s − m)` and `a = Σ exp(s − m) v`. Both have the common factor `exp(−m)`, which cancels in `a / z`. Changing the shift requires changing both old sums by exactly the same factor. Leaving the shift in place needs no correction. The reference keeps the gap bounded and skips the entire vector update when possible.

The CUDA decision is per warp. The Triton reference branches once per program and computes row-specific factors if any row moves. Compare a batch of nearly equal scores with a steadily increasing sequence. Even if one query rarely moves, a program containing many queries can still enter the rescale branch often.

Finish with the [full forward](#/gym/flash-kernels/forward) and [backward](#/gym/flash-kernels/backward) kernels.

# Hardware lab
Compare three Triton schedules on matching GPUs and inputs. The earlier T4 exercises isolate ideas from the papers. These labs use FP16 Tensor Core operands with FP32 running state.

## FP16 · Build a Tensor Core baseline
id: fp16_tiles
difficulty: hard
minutes: 35
summary: Feed two matrix products with FP16 operands while retaining FP32 softmax state.
concepts: FlashAttention, Triton, FP16, Tensor Cores

**Goal.** Build a pointer-based control kernel for the next two experiments. Use the same H100 or B200 throughout a comparison. Start here even if you already solved the FP32 version.

#### Why the T4 result can change

The [T4 comparison](#/gym/flash-attention/kernel_lab) times FP32 teaching kernels. Triton FA3 keeps an extra tile live and issues a masked final lookahead. FA4 adds a branch. Their extra work can outweigh the savings on that workload. Those timings tell us little about how Hopper or Blackwell will handle a different data type and schedule.

#### Two products, two precisions

For one program, M = 128 query rows, B = 64 keys per tile and D = 64 features. Each of the two products multiplies FP16 operands and accumulates in FP32.

| Step | Input shapes | Result |
|---|---|---|
| Score the keys | Q [128, 64] × Kᵀ [64, 64] | 128 × 64 scores |
| Update softmax | One row at a time | 128 maxima and 128 sums in FP32 |
| Mix the values | p [128, 64] × V [64, 64] | 128 × 64 numerator in FP32 |

**A silent shape bug.** K and Kᵀ are both square here. Forgetting the transpose can compile and still give incorrect scores. Each output column needs one key’s features, so each dot product uses a row of K.

#### Your experiment

1. Fill the score product. The starter uses `exp2`, so convert the scaled scores to base two using `exp(x) = 2^(x · log₂(e))`. A raw dot product of 8 should give a scaled score of 1 in natural units, or about 1.4427 in base two.
2. Round the unnormalized weights p to FP16 only for the product with V. Retain the unrounded p for the sum z. Add the product to the rescaled FP32 numerator and divide once at the end.
3. **Bench** using two pipeline stages. Save this run’s median and its PTX instruction summary. A pointer kernel may already use accelerated matrix instructions. Next, [change how K and V arrive](#/gym/flash-attention/hopper).

#### Contract and measurement

`solve(Q, K, V, O, G, N)` writes full, noncausal attention into O. All four tensors are contiguous FP16 [G, N, 64]. Each group is independent. N is a positive multiple of 128. Compute `softmax(Q @ K.T / 8) @ V` in tiles. Avoid a global N × N tensor. Submit checks six cases against a dense FP32 oracle with absolute and relative tolerances of 0.002. The grader checks values. Inspect compiler output separately to verify your optimization.

Choose a GPU explicitly in **Run on**. Each cloud action uses allowance. **Bench** checks correctness and times [8, 4096, 64] against PyTorch scaled dot product attention. CUDA events measure elapsed time on the GPU stream. Host work such as setting up descriptors can leave that stream idle. Compare runs from the same GPU. The portable path on other architectures checks the math only.

### Hints
- Transpose K inside tl.dot. Multiply the scores by log₂(e) / 8.
- The third argument to tl.dot is the accumulator. Supply the old numerator multiplied by alpha.

### Starter
```triton
import torch
import triton
import triton.language as tl


@triton.jit
def attend(Q, K, V, O, N, M: tl.constexpr, B: tl.constexpr,
           TMA: tl.constexpr, WS: tl.constexpr):
    base = tl.program_id(1) * N
    row = base + tl.program_id(0) * M
    d = tl.arange(0, 64)
    offsets = (row + tl.arange(0, M))[:, None] * 64 + d[None, :]
    q = tl.load(Q + offsets)
    peak = tl.full((M,), -float("inf"), tl.float32)
    z = tl.zeros((M,), tl.float32)
    acc = tl.zeros((M, 64), tl.float32)
    for start in tl.range(0, N, B, warp_specialize=WS):
        ix = (base + start + tl.arange(0, B))[:, None] * 64 + d[None, :]
        k = tl.load(K + ix)
        v = tl.load(V + ix)
        scores = tl.zeros((M, B), tl.float32)  # TODO: scaled QK product in base 2
        new_peak = tl.maximum(peak, tl.max(scores, 1))
        p = tl.exp2(scores - new_peak[:, None])
        alpha = tl.exp2(peak - new_peak)
        z = z * alpha + tl.sum(p, 1)
        acc = acc * alpha[:, None]  # TODO: add this tile’s weighted values with tl.dot
        peak = new_peak
    tl.store(O + offsets, (acc / z[:, None]).to(tl.float16))


reported = set()


def solve(Q, K, V, O, G, N):
    major, _ = torch.cuda.get_device_capability()
    tma = False
    ws = False
    m, b = (128, 64) if major in (9, 10) else (64, 32)
    kernel = attend[(N // m, G)](Q, K, V, O, N, m, b, tma, ws,
                               num_warps=4, num_stages=3 if tma else 2)

    if N not in reported:
        reported.add(N)
        ops = ("cp.async.bulk.tensor", "wgmma.mma_async", "tcgen05.mma", "tcgen05.alloc", "mma.sync")
        print(torch.cuda.get_device_name(), "PTX:", [op for op in ops if op in kernel.asm["ptx"]],
              "specialized IR:", "warp_specialize" in kernel.asm["ttgir"])
```

### Solution
```triton
import torch
import triton
import triton.language as tl


@triton.jit
def attend(Q, K, V, O, N, M: tl.constexpr, B: tl.constexpr,
           TMA: tl.constexpr, WS: tl.constexpr):
    base = tl.program_id(1) * N
    row = base + tl.program_id(0) * M
    d = tl.arange(0, 64)
    offsets = (row + tl.arange(0, M))[:, None] * 64 + d[None, :]
    q = tl.load(Q + offsets)
    peak = tl.full((M,), -float("inf"), tl.float32)
    z = tl.zeros((M,), tl.float32)
    acc = tl.zeros((M, 64), tl.float32)
    for start in tl.range(0, N, B, warp_specialize=WS):
        ix = (base + start + tl.arange(0, B))[:, None] * 64 + d[None, :]
        k = tl.load(K + ix)
        v = tl.load(V + ix)
        scores = tl.dot(q, tl.trans(k)) * (1.44269504089 / 8.0)
        new_peak = tl.maximum(peak, tl.max(scores, 1))
        p = tl.exp2(scores - new_peak[:, None])
        alpha = tl.exp2(peak - new_peak)
        z = z * alpha + tl.sum(p, 1)
        acc = tl.dot(p.to(tl.float16), v, acc * alpha[:, None])
        peak = new_peak
    tl.store(O + offsets, (acc / z[:, None]).to(tl.float16))


reported = set()


def solve(Q, K, V, O, G, N):
    major, _ = torch.cuda.get_device_capability()
    tma = False
    ws = False
    m, b = (128, 64) if major in (9, 10) else (64, 32)
    kernel = attend[(N // m, G)](Q, K, V, O, N, m, b, tma, ws,
                               num_warps=4, num_stages=3 if tma else 2)

    if N not in reported:
        reported.add(N)
        ops = ("cp.async.bulk.tensor", "wgmma.mma_async", "tcgen05.mma", "tcgen05.alloc", "mma.sync")
        print(torch.cuda.get_device_name(), "PTX:", [op for op in ops if op in kernel.asm["ptx"]],
              "specialized IR:", "warp_specialize" in kernel.asm["ttgir"])
```

### Files
```python file=problem.py
from pathlib import Path

import torch
from gpu_gym.inputs import cuda_empty, cuda_rand
from gpu_gym.spec import Param, Problem


def reference(Q, K, V, O, G, N):
    # Bound the oracle's peak memory at long sequence lengths.
    for i in range(G):
        scores = Q[i].float() @ K[i].float().T * 0.125
        O[i].copy_(scores.softmax(-1) @ V[i].float())


def baseline(Q, K, V, O, G, N):
    O.copy_(torch.nn.functional.scaled_dot_product_attention(Q, K, V))


def case(g, n, seed, name):
    shape = (g, n, 64)
    q, k, v = [cuda_rand(*shape, seed=seed+i, low=-1.5, high=1.5, dtype=torch.float16) for i in range(3)]
    if name == "uniform":
        q.zero_()
    if name == "late peak":
        q.fill_(1)
        k.fill_(-1)
        k[:, -1].fill_(20)
    if name == "last tile":
        k.zero_()
        v.zero_()
        v[:, -64:].fill_(4)
    return dict(_name=name, Q=q, K=k, V=v, O=cuda_empty(*shape, dtype=torch.float16), G=g, N=n)


def cases():
    return [case(1, 128, 1, "one query block"), case(2, 256, 5, "uniform"),
            case(3, 384, 9, "late peak"), case(1, 512, 13, "last tile"),
            case(4, 640, 17, "group offsets"), case(2, 1024, 21, "long pipeline")]


def build():
    slug = Path(__file__).parent.name
    return Problem(slug=slug, title=slug.title() + " attention", difficulty="hard",
                   summary="Run full attention with half-precision operands.", atol=0.002, rtol=0.002,
                   params=[Param(x, "tensor", output=x == "O", dtype="float16") for x in ("Q", "K", "V", "O")]
                          + [Param(x, "int") for x in ("G", "N")],
                   reference=reference, baseline=baseline, baseline_name="PyTorch SDPA",
                   functional_cases=cases, performance_case=lambda seed: case(8, 4096, seed, "bench"),
                   flops=lambda c: 4*c["G"]*c["N"]**2*64)
```

### Editorial
The first product uses FP16 Q and K and gives FP32 scores. The second product multiplies the rounded tile weights by V and adds the rescaled FP32 accumulator. The final division uses the unrounded denominator. Expect small differences from dense attention. Never compare this timing directly with the FP32 T4 chart.

## Hopper · Stream K and V with TMA
id: hopper
difficulty: hard
minutes: 35
summary: Build tensor descriptors and feed a pipelined attention loop on H100.
concepts: FlashAttention, Triton, FP16, Tensor Cores

**Goal.** Compare two ways to fetch the same K/V tile while keeping the math unchanged. Begin with a passing [FP16 pointer kernel](#/gym/flash-attention/fp16_tiles) on H100. You can also run both on B200 to prepare for the next exercise.

#### What changes on Hopper?

In the pointer loop, threads form addresses for individual elements. The Tensor Memory Accelerator (TMA) can transfer a rectangular tile into shared memory from a descriptor and a starting coordinate. Four warps can then cooperate on a matrix product using Hopper’s asynchronous warp-group instructions (WGMMA). A compiler can schedule a transfer for a later tile while work on an earlier tile is still in flight.

**Work out an address first.** Let G = 3, N = 384, group index = 2 and start = 64. Flattening the groups gives 1,152 rows. The first row is `2 × 384 + 64 = 832`. Load rows 832–895 of both K and V. The descriptor takes coordinates [832, 0]. Multiplying 832 by 64 again would give an element offset instead of a row.

#### Implement the transfer

1. In `solve`, flatten K and V to [G·N, 64]. Describe each tensor using strides in elements and a [B, 64] block. Leave Q and O as pointers.
2. Replace the zero tiles in the TMA branch with loads at the coordinates above, generalized to any group. Keep the pointer fallback for other devices.
3. Restore the weighted value product on both paths. A failure on “group offsets” suggests that the program is reading a different group’s keys or values.

#### Separate data movement from pipeline depth

| Trial | Load path | num_stages | Compare |
|---|---|---|---|
| A | FP16 pointers | 2 | Record the control |
| B | TMA | 2 | B versus A changes the load path |
| C | TMA | 3 | C versus B changes buffering |

The TMA starter defaults to **three** stages. Set `num_stages=2` for trial B first. Keep the tile shape, GPU and warp count fixed. Use **Runs** to find the individual measurements. The chart retains only the best median per exercise.

Look for `cp.async.bulk.tensor` in the compiler’s PTX text and `wgmma.mma_async` on Hopper. A match shows that the compiler emitted an instruction. A profiler can tell you how much work overlapped. [FA3](https://arxiv.org/abs/2407.08608) also interleaves products with softmax. This lab focuses on transfers.

For the [Blackwell experiment](#/gym/flash-attention/blackwell), repeat trial C on B200. Use that B200 result as your control.

#### Contract and measurement

`solve(Q, K, V, O, G, N)` writes full, noncausal attention into O. All four tensors are contiguous FP16 [G, N, 64]. Each group is independent. N is a positive multiple of 128. Compute `softmax(Q @ K.T / 8) @ V` in tiles. Avoid a global N × N tensor. Submit checks six cases against a dense FP32 oracle with absolute and relative tolerances of 0.002. The grader checks values. Inspect compiler output separately to verify your optimization.

Choose a GPU explicitly in **Run on**. Each cloud action uses allowance. **Bench** checks correctness and times [8, 4096, 64] against PyTorch scaled dot product attention. CUDA events measure elapsed time on the GPU stream. Host work such as setting up descriptors can leave that stream idle. Compare runs from the same GPU. The portable path on other architectures checks the math only.

### Hints
- Use TensorDescriptor(x.view(G*N, 64), [G*N, 64], [64, 1], [b, 64]) for each tensor.
- K.load([base + start, 0]) returns B rows. V starts at the same coordinates.
- Add p.to(tl.float16) @ v to the rescaled numerator.

### Starter
```triton
import torch
import triton
import triton.language as tl


@triton.jit
def attend(Q, K, V, O, N, M: tl.constexpr, B: tl.constexpr,
           TMA: tl.constexpr, WS: tl.constexpr):
    base = tl.program_id(1) * N
    row = base + tl.program_id(0) * M
    d = tl.arange(0, 64)
    offsets = (row + tl.arange(0, M))[:, None] * 64 + d[None, :]
    q = tl.load(Q + offsets)
    peak = tl.full((M,), -float("inf"), tl.float32)
    z = tl.zeros((M,), tl.float32)
    acc = tl.zeros((M, 64), tl.float32)
    for start in tl.range(0, N, B, warp_specialize=WS):
        if TMA:
            k = tl.zeros((B, 64), tl.float16)  # TODO: load K
            v = tl.zeros((B, 64), tl.float16)  # TODO: load V
        else:
            ix = (base + start + tl.arange(0, B))[:, None] * 64 + d[None, :]
            k = tl.load(K + ix)
            v = tl.load(V + ix)
        scores = tl.dot(q, tl.trans(k)) * (1.44269504089 / 8.0)
        new_peak = tl.maximum(peak, tl.max(scores, 1))
        p = tl.exp2(scores - new_peak[:, None])
        alpha = tl.exp2(peak - new_peak)
        z = z * alpha + tl.sum(p, 1)
        acc = acc * alpha[:, None]  # TODO: add this tile’s weighted values with tl.dot
        peak = new_peak
    tl.store(O + offsets, (acc / z[:, None]).to(tl.float16))


reported = set()


def solve(Q, K, V, O, G, N):
    major, _ = torch.cuda.get_device_capability()
    tma = major in (9, 10)
    ws = False
    m, b = (128, 64) if major in (9, 10) else (64, 32)
    if tma:
        from triton.tools.tensor_descriptor import TensorDescriptor
        pass  # TODO: replace K and V pointers with descriptors
    kernel = attend[(N // m, G)](Q, K, V, O, N, m, b, tma, ws,
                               num_warps=4, num_stages=3 if tma else 2)

    if N not in reported:
        reported.add(N)
        ops = ("cp.async.bulk.tensor", "wgmma.mma_async", "tcgen05.mma", "tcgen05.alloc", "mma.sync")
        print(torch.cuda.get_device_name(), "PTX:", [op for op in ops if op in kernel.asm["ptx"]],
              "specialized IR:", "warp_specialize" in kernel.asm["ttgir"])
```

### Solution
```triton
import torch
import triton
import triton.language as tl


@triton.jit
def attend(Q, K, V, O, N, M: tl.constexpr, B: tl.constexpr,
           TMA: tl.constexpr, WS: tl.constexpr):
    base = tl.program_id(1) * N
    row = base + tl.program_id(0) * M
    d = tl.arange(0, 64)
    offsets = (row + tl.arange(0, M))[:, None] * 64 + d[None, :]
    q = tl.load(Q + offsets)
    peak = tl.full((M,), -float("inf"), tl.float32)
    z = tl.zeros((M,), tl.float32)
    acc = tl.zeros((M, 64), tl.float32)
    for start in tl.range(0, N, B, warp_specialize=WS):
        if TMA:
            k = K.load([base + start, 0])
            v = V.load([base + start, 0])
        else:
            ix = (base + start + tl.arange(0, B))[:, None] * 64 + d[None, :]
            k = tl.load(K + ix)
            v = tl.load(V + ix)
        scores = tl.dot(q, tl.trans(k)) * (1.44269504089 / 8.0)
        new_peak = tl.maximum(peak, tl.max(scores, 1))
        p = tl.exp2(scores - new_peak[:, None])
        alpha = tl.exp2(peak - new_peak)
        z = z * alpha + tl.sum(p, 1)
        acc = tl.dot(p.to(tl.float16), v, acc * alpha[:, None])
        peak = new_peak
    tl.store(O + offsets, (acc / z[:, None]).to(tl.float16))


reported = set()


def solve(Q, K, V, O, G, N):
    major, _ = torch.cuda.get_device_capability()
    tma = major in (9, 10)
    ws = False
    m, b = (128, 64) if major in (9, 10) else (64, 32)
    if tma:
        from triton.tools.tensor_descriptor import TensorDescriptor
        K, V = [TensorDescriptor(x.view(G * N, 64), [G * N, 64], [64, 1], [b, 64])
                for x in (K, V)]
    kernel = attend[(N // m, G)](Q, K, V, O, N, m, b, tma, ws,
                               num_warps=4, num_stages=3 if tma else 2)

    if N not in reported:
        reported.add(N)
        ops = ("cp.async.bulk.tensor", "wgmma.mma_async", "tcgen05.mma", "tcgen05.alloc", "mma.sync")
        print(torch.cuda.get_device_name(), "PTX:", [op for op in ops if op in kernel.asm["ptx"]],
              "specialized IR:", "warp_specialize" in kernel.asm["ttgir"])
```

### Files
```python file=problem.py
from pathlib import Path

import torch
from gpu_gym.inputs import cuda_empty, cuda_rand
from gpu_gym.spec import Param, Problem


def reference(Q, K, V, O, G, N):
    # Bound the oracle's peak memory at long sequence lengths.
    for i in range(G):
        scores = Q[i].float() @ K[i].float().T * 0.125
        O[i].copy_(scores.softmax(-1) @ V[i].float())


def baseline(Q, K, V, O, G, N):
    O.copy_(torch.nn.functional.scaled_dot_product_attention(Q, K, V))


def case(g, n, seed, name):
    shape = (g, n, 64)
    q, k, v = [cuda_rand(*shape, seed=seed+i, low=-1.5, high=1.5, dtype=torch.float16) for i in range(3)]
    if name == "uniform":
        q.zero_()
    if name == "late peak":
        q.fill_(1)
        k.fill_(-1)
        k[:, -1].fill_(20)
    if name == "last tile":
        k.zero_()
        v.zero_()
        v[:, -64:].fill_(4)
    return dict(_name=name, Q=q, K=k, V=v, O=cuda_empty(*shape, dtype=torch.float16), G=g, N=n)


def cases():
    return [case(1, 128, 1, "one query block"), case(2, 256, 5, "uniform"),
            case(3, 384, 9, "late peak"), case(1, 512, 13, "last tile"),
            case(4, 640, 17, "group offsets"), case(2, 1024, 21, "long pipeline")]


def build():
    slug = Path(__file__).parent.name
    return Problem(slug=slug, title=slug.title() + " attention", difficulty="hard",
                   summary="Run full attention with half-precision operands.", atol=0.002, rtol=0.002,
                   params=[Param(x, "tensor", output=x == "O", dtype="float16") for x in ("Q", "K", "V", "O")]
                          + [Param(x, "int") for x in ("G", "N")],
                   reference=reference, baseline=baseline, baseline_name="PyTorch SDPA",
                   functional_cases=cases, performance_case=lambda seed: case(8, 4096, seed, "bench"),
                   flops=lambda c: 4*c["G"]*c["N"]**2*64)
```

### Editorial
The descriptor addresses the entire flattened tensor, so the first coordinate is g·N + start. Omitting g·N silently mixes heads. The compiler can stage loads into shared memory ahead of the dot products. More stages consume more shared memory. A slower median is possible, particularly because the timed solve constructs descriptors. Use the printed instruction list to distinguish emitted instructions from requested options.

## Blackwell · Specialize the warp pipeline
id: blackwell
difficulty: hard
minutes: 35
summary: Split memory and compute work on B200 and check for fifth-generation Tensor Core instructions.
concepts: FlashAttention, Triton, FP16, Tensor Cores

**Goal.** Test whether giving different warps different jobs improves the [three-stage TMA kernel](#/gym/flash-attention/hopper) on B200. Use the same card for both measurements.

#### Follow a tile through Blackwell

| Operation | Resource | What must be ready? |
|---|---|---|
| Fetch the next K and V tiles | TMA transfers to shared memory | Tile addresses and free buffers |
| Compute QKᵀ | Fifth-generation Tensor Cores | Q and K |
| Reduce and exponentiate | General-purpose execution units | Scores for this row |
| Accumulate pV | Tensor Cores | Unnormalized weights, V and the corrected accumulator |

Blackwell’s Tensor Memory (TMEM) can hold matrix accumulators. Shared memory holds the incoming tiles. While one group of warps fetches more operands, another can issue products or work on softmax. Waiting for data and coordinating access to buffers can also cost time.

#### Run a paired experiment

1. **Restore correctness first.** Leave specialization off. Restore the denominator and the weighted product, multiplying both old sums by the same correction. Verify that the “uniform” case returns the average of all values. Forgetting the previous mass produces a denominator for just the last tile.
2. **Record the control.** Bench on B200 with a 128 × 64 score tile, three stages and `num_warps=4`. Save the time and compiler output from Runs.
3. **Change only specialization.** Set WS for compute capability 10.x and pass it to `tl.range`. Keep the same launch settings. Triton may create additional warps internally. Benchmark again and compare the two specific runs.

#### What counts as evidence?

- `cp.async.bulk.tensor` indicates a tensor transfer. Look for `tcgen05.mma` and `tcgen05.alloc` as evidence of Blackwell matrix instructions and TMEM allocation. They may appear in **both** runs.
- The starter checks Triton GPU IR for a warp-specialization marker. If the flag compiles but the marker is absent, report specialization as **unconfirmed**. If the compiler rejects this loop, keep the working control and record the diagnostic. [Triton documents limits on which loops can be specialized](https://triton-lang.org/main/python-api/generated/triton.language.range.html).
- If the marker appears and timing regresses, try more or fewer stages in a separate experiment. A numerical pass establishes correctness only for the tested inputs.

[FA4](https://arxiv.org/abs/2603.05451) also targets softmax throughput. Revisit [conditional rescaling](#/gym/flash-attention/conditional_rescale) to see why reducing vector work can matter even when the matrix engine is fast.

#### Contract and measurement

`solve(Q, K, V, O, G, N)` writes full, noncausal attention into O. All four tensors are contiguous FP16 [G, N, 64]. Each group is independent. N is a positive multiple of 128. Compute `softmax(Q @ K.T / 8) @ V` in tiles. Avoid a global N × N tensor. Submit checks six cases against a dense FP32 oracle with absolute and relative tolerances of 0.002. The grader checks values. Inspect compiler output separately to verify your optimization.

Choose a GPU explicitly in **Run on**. Each cloud action uses allowance. **Bench** checks correctness and times [8, 4096, 64] against PyTorch scaled dot product attention. CUDA events measure elapsed time on the GPU stream. Host work such as setting up descriptors can leave that stream idle. Compare runs from the same GPU. The portable path on other architectures checks the math only.

### Hints
- tl.range accepts warp_specialize as a compile-time keyword. Keep the regular loop available on other GPUs.
- Rescale the old denominator before adding tl.sum(p, 1).
- Pass the FP32 accumulator to tl.dot after multiplying it by alpha[:, None].

### Starter
```triton
import torch
import triton
import triton.language as tl


@triton.jit
def attend(Q, K, V, O, N, M: tl.constexpr, B: tl.constexpr,
           TMA: tl.constexpr, WS: tl.constexpr):
    base = tl.program_id(1) * N
    row = base + tl.program_id(0) * M
    d = tl.arange(0, 64)
    offsets = (row + tl.arange(0, M))[:, None] * 64 + d[None, :]
    q = tl.load(Q + offsets)
    peak = tl.full((M,), -float("inf"), tl.float32)
    z = tl.zeros((M,), tl.float32)
    acc = tl.zeros((M, 64), tl.float32)
    # TODO: pass WS to the loop after measuring the unspecialized control.
    for start in tl.range(0, N, B, warp_specialize=False):
        if TMA:
            k = K.load([base + start, 0])
            v = V.load([base + start, 0])
        else:
            ix = (base + start + tl.arange(0, B))[:, None] * 64 + d[None, :]
            k = tl.load(K + ix)
            v = tl.load(V + ix)
        scores = tl.dot(q, tl.trans(k)) * (1.44269504089 / 8.0)
        new_peak = tl.maximum(peak, tl.max(scores, 1))
        p = tl.exp2(scores - new_peak[:, None])
        alpha = tl.exp2(peak - new_peak)
        z = tl.sum(p, 1)  # TODO: merge old mass
        acc = acc * alpha[:, None]  # TODO: add this tile’s weighted values with tl.dot
        peak = new_peak
    tl.store(O + offsets, (acc / z[:, None]).to(tl.float16))


reported = set()


def solve(Q, K, V, O, G, N):
    major, _ = torch.cuda.get_device_capability()
    tma = major in (9, 10)
    ws = False  # TODO: enable on Blackwell
    m, b = (128, 64) if major in (9, 10) else (64, 32)
    if tma:
        from triton.tools.tensor_descriptor import TensorDescriptor
        K, V = [TensorDescriptor(x.view(G * N, 64), [G * N, 64], [64, 1], [b, 64])
                for x in (K, V)]
    kernel = attend[(N // m, G)](Q, K, V, O, N, m, b, tma, ws,
                               num_warps=4, num_stages=3 if tma else 2)

    if N not in reported:
        reported.add(N)
        ops = ("cp.async.bulk.tensor", "wgmma.mma_async", "tcgen05.mma", "tcgen05.alloc", "mma.sync")
        print(torch.cuda.get_device_name(), "PTX:", [op for op in ops if op in kernel.asm["ptx"]],
              "specialized IR:", "warp_specialize" in kernel.asm["ttgir"])
```

### Solution
```triton
import torch
import triton
import triton.language as tl


@triton.jit
def attend(Q, K, V, O, N, M: tl.constexpr, B: tl.constexpr,
           TMA: tl.constexpr, WS: tl.constexpr):
    base = tl.program_id(1) * N
    row = base + tl.program_id(0) * M
    d = tl.arange(0, 64)
    offsets = (row + tl.arange(0, M))[:, None] * 64 + d[None, :]
    q = tl.load(Q + offsets)
    peak = tl.full((M,), -float("inf"), tl.float32)
    z = tl.zeros((M,), tl.float32)
    acc = tl.zeros((M, 64), tl.float32)
    for start in tl.range(0, N, B, warp_specialize=WS):
        if TMA:
            k = K.load([base + start, 0])
            v = V.load([base + start, 0])
        else:
            ix = (base + start + tl.arange(0, B))[:, None] * 64 + d[None, :]
            k = tl.load(K + ix)
            v = tl.load(V + ix)
        scores = tl.dot(q, tl.trans(k)) * (1.44269504089 / 8.0)
        new_peak = tl.maximum(peak, tl.max(scores, 1))
        p = tl.exp2(scores - new_peak[:, None])
        alpha = tl.exp2(peak - new_peak)
        z = z * alpha + tl.sum(p, 1)
        acc = tl.dot(p.to(tl.float16), v, acc * alpha[:, None])
        peak = new_peak
    tl.store(O + offsets, (acc / z[:, None]).to(tl.float16))


reported = set()


def solve(Q, K, V, O, G, N):
    major, _ = torch.cuda.get_device_capability()
    tma = major in (9, 10)
    ws = major == 10
    m, b = (128, 64) if major in (9, 10) else (64, 32)
    if tma:
        from triton.tools.tensor_descriptor import TensorDescriptor
        K, V = [TensorDescriptor(x.view(G * N, 64), [G * N, 64], [64, 1], [b, 64])
                for x in (K, V)]
    kernel = attend[(N // m, G)](Q, K, V, O, N, m, b, tma, ws,
                               num_warps=4, num_stages=3 if tma else 2)

    if N not in reported:
        reported.add(N)
        ops = ("cp.async.bulk.tensor", "wgmma.mma_async", "tcgen05.mma", "tcgen05.alloc", "mma.sync")
        print(torch.cuda.get_device_name(), "PTX:", [op for op in ops if op in kernel.asm["ptx"]],
              "specialized IR:", "warp_specialize" in kernel.asm["ttgir"])
```

### Files
```python file=problem.py
from pathlib import Path

import torch
from gpu_gym.inputs import cuda_empty, cuda_rand
from gpu_gym.spec import Param, Problem


def reference(Q, K, V, O, G, N):
    # Bound the oracle's peak memory at long sequence lengths.
    for i in range(G):
        scores = Q[i].float() @ K[i].float().T * 0.125
        O[i].copy_(scores.softmax(-1) @ V[i].float())


def baseline(Q, K, V, O, G, N):
    O.copy_(torch.nn.functional.scaled_dot_product_attention(Q, K, V))


def case(g, n, seed, name):
    shape = (g, n, 64)
    q, k, v = [cuda_rand(*shape, seed=seed+i, low=-1.5, high=1.5, dtype=torch.float16) for i in range(3)]
    if name == "uniform":
        q.zero_()
    if name == "late peak":
        q.fill_(1)
        k.fill_(-1)
        k[:, -1].fill_(20)
    if name == "last tile":
        k.zero_()
        v.zero_()
        v[:, -64:].fill_(4)
    return dict(_name=name, Q=q, K=k, V=v, O=cuda_empty(*shape, dtype=torch.float16), G=g, N=n)


def cases():
    return [case(1, 128, 1, "one query block"), case(2, 256, 5, "uniform"),
            case(3, 384, 9, "late peak"), case(1, 512, 13, "last tile"),
            case(4, 640, 17, "group offsets"), case(2, 1024, 21, "long pipeline")]


def build():
    slug = Path(__file__).parent.name
    return Problem(slug=slug, title=slug.title() + " attention", difficulty="hard",
                   summary="Run full attention with half-precision operands.", atol=0.002, rtol=0.002,
                   params=[Param(x, "tensor", output=x == "O", dtype="float16") for x in ("Q", "K", "V", "O")]
                          + [Param(x, "int") for x in ("G", "N")],
                   reference=reference, baseline=baseline, baseline_name="PyTorch SDPA",
                   functional_cases=cases, performance_case=lambda seed: case(8, 4096, seed, "bench"),
                   flops=lambda c: 4*c["G"]*c["N"]**2*64)
```

### Editorial
Triton decides how to partition eligible loops. A flag alone cannot prove that the compiler split the work. Inspect the GPU IR and PTX together. TMEM is distinct from shared memory, where TMA deposits operands. The dot product still needs a correctly rescaled accumulator at each step. Benchmark against the TMA-only kernel on B200 before changing the number of stages.

# Distributed inference
Combine independent attention results for one query without transferring every key and value.

## Merge attention across shards
id: shard_merge_triton
difficulty: medium
minutes: 20
summary: Finish a Triton kernel that combines partial attention outputs from a partitioned KV cache.
concepts: FlashAttention, distributed inference, log-sum-exp, KV cache, Triton

**Two workers, one query.** Each worker holds part of the KV cache. Worker A returns 2 and worker B returns 10. Would you return 6? Try the same two outputs with different scores. Which information was missing?

```widget
flash-attention mode=shards
```

**Try it without a GPU.** Start with equal scores. Give B three times the weight of A, then mask B. Make a prediction before changing the merge rule. The browser compares your choice with attention over all visible keys. The trace follows one feature.

#### What crosses the network?

For each query, shard s sends its local attention output vector and **one scalar** LSE[s], the natural logarithm of the sum of exponentiated scores over its visible keys. A larger sum means the shard has more influence. The output vector alone loses that information. If your CPU version returns a maximum m and a shifted sum ℓ, a nonempty shard sends LSE = m + ln(ℓ). An empty shard sends negative infinity.

Reuse the idea from [merging two tiles](#/gym/flash-attention/version_map). Each shard has already normalized its output. Combine the local averages in proportion to their original weight sums. Adding the same constant to every finite LSE must leave the result unchanged.

#### Your kernel

Complete the two TODOs in the Triton starter. One program handles a single row. The provided code loads the summaries, pads both dimensions, finds a safe shift and stores the result. The starter gives every nonempty shard one vote.

`solve(Local, LSE, O, R, S, D)` receives contiguous FP32 tensors. Write O in place.

| Tensor | Shape | Contents |
|---|---|---|
| Local | [R, S, D] | Local normalized outputs. Empty shards may contain arbitrary finite values. |
| LSE | [R, S] | Finite log weight sum or negative infinity for an empty shard |
| O | [R, D] | One merged output vector per row |

R is the number of independent query rows, S is 1–32 shards and D is 1–128 features. Ignore empty shards. If all shards are empty, write zeros. Handle partial blocks and large positive or negative log weights without overflow.

**Test your reasoning.** A has a single value 2, B a single value 10. With scores 0 and ln(3), the weights are 1/4 and 3/4. The result is 8. Would your answer change if both scores increased by 1,000?

**Submit** checks the merge on a single GPU using simulated shard summaries. The absolute and relative tolerances are 0.0002. **Bench** compares just this reduction with PyTorch for 4,096 rows, 8 shards and 64 features. Neither run measures communication or launches a distributed cluster. Check the selected GPU and allowance before submitting.

### Hints
- Use the maximum finite log weight as the common shift before calling tl.exp. The starter substitutes zero for the maximum on empty rows.
- Multiply each shard vector by its shifted weight. Reduce the shard dimension and divide by the sum of shifted weights. Keep the safe denominator for a fully masked row.

### Starter
```triton
import triton
import triton.language as tl


@triton.jit
def merge(Local, LSE, O, S, D, BS: tl.constexpr, BD: tl.constexpr):
    row = tl.program_id(0)
    s = tl.arange(0, BS)
    d = tl.arange(0, BD)
    index = row * S + s
    log_z = tl.load(LSE + index, mask=s < S, other=-float("inf"))
    values = tl.load(Local + index[:, None] * D + d[None, :],
                     mask=(s[:, None] < S) & (d[None, :] < D), other=0.0)
    peak = tl.max(log_z, axis=0)
    shift = tl.where(peak == -float("inf"), 0.0, peak)
    # TODO 1: Replace equal votes with stable weights based on log_z and shift.
    weights = tl.where(log_z == -float("inf"), 0.0, 1.0)
    total = tl.sum(weights, axis=0)
    # TODO 2: Weight each shard vector before reducing over shards.
    acc = tl.sum(tl.where(weights[:, None] > 0, values, 0.0), axis=0)
    result = acc / tl.where(total > 0, total, 1.0)
    tl.store(O + row * D + d, result, mask=d < D)


def solve(Local, LSE, O, R, S, D):
    merge[(R,)](Local, LSE, O, S, D, triton.next_power_of_2(S), triton.next_power_of_2(D))
```

### Solution
```triton
import triton
import triton.language as tl


@triton.jit
def merge(Local, LSE, O, S, D, BS: tl.constexpr, BD: tl.constexpr):
    row = tl.program_id(0)
    s = tl.arange(0, BS)
    d = tl.arange(0, BD)
    index = row * S + s
    log_z = tl.load(LSE + index, mask=s < S, other=-float("inf"))
    values = tl.load(Local + index[:, None] * D + d[None, :],
                     mask=(s[:, None] < S) & (d[None, :] < D), other=0.0)
    peak = tl.max(log_z, axis=0)
    shift = tl.where(peak == -float("inf"), 0.0, peak)
    weights = tl.exp(log_z - shift)
    total = tl.sum(weights, axis=0)
    acc = tl.sum(weights[:, None] * values, axis=0)
    result = acc / tl.where(total > 0, total, 1.0)
    tl.store(O + row * D + d, result, mask=d < D)


def solve(Local, LSE, O, R, S, D):
    merge[(R,)](Local, LSE, O, S, D, triton.next_power_of_2(S), triton.next_power_of_2(D))
```

### Files
```python file=problem.py
import torch

from gpu_gym.inputs import cuda_empty, cuda_rand
from gpu_gym.spec import Param, Problem


def reference(Local, LSE, O, R, S, D):
    # An all-masked row has no probability distribution. Its output is defined as zero.
    weights = torch.softmax(LSE.double(), dim=1).nan_to_num(nan=0.0)
    O.copy_((weights.unsqueeze(-1) * Local.double()).sum(dim=1))


def baseline(Local, LSE, O, R, S, D):
    weights = torch.softmax(LSE, dim=1).nan_to_num(nan=0.0)
    O.copy_((weights.unsqueeze(-1) * Local).sum(dim=1))


def case(name, rows, shards, width, seed):
    local = cuda_rand(rows, shards, width, seed=seed, low=-4, high=4)
    logs = cuda_rand(rows, shards, seed=seed+1, low=-6, high=6)
    if name == "equal weights":
        logs.zero_()
    elif name == "unequal weights":
        logs[:, 0] = 0
        logs[:, 1] = 1.38629436
        local[:, 0] = 3
        local[:, 1] = -2
    elif name == "uneven partitions":
        # Equal scores within each shard. Distinct key counts determine the log weights.
        logs = logs.abs().floor().add_(1).log_()
    elif name == "empty and masked":
        logs[:, 1::2] = -torch.inf
        logs[0] = -torch.inf
        logs[1, :-1] = -torch.inf
        local[logs.isneginf()] = 97
    elif name == "late maximum":
        logs[:, -1] = 1000
    elif name == "common offsets":
        logs[::2] += 1000
        logs[1::2] -= 1000
    return dict(_name=name, Local=local, LSE=logs, O=cuda_empty(rows, width), R=rows, S=shards, D=width)


def cases():
    return [case("one shard", 3, 1, 1, 10), case("equal weights", 5, 4, 32, 11),
            case("unequal weights", 1, 2, 3, 12), case("uneven partitions", 7, 5, 17, 13),
            case("empty and masked", 13, 7, 63, 14), case("late maximum", 9, 3, 64, 15),
            case("common offsets", 11, 13, 95, 16), case("full block", 33, 32, 128, 17)]


def build():
    return Problem(slug="shard_merge_triton", title="Merge attention across shards", difficulty="medium",
                   summary="Reduce normalized shard outputs using their log weight sums.",
                   atol=2e-4, rtol=2e-4,
                   params=[Param("Local", "tensor"), Param("LSE", "tensor"), Param("O", "tensor", output=True),
                           Param("R", "int"), Param("S", "int"), Param("D", "int")],
                   reference=reference, baseline=baseline, baseline_name="PyTorch shard merge",
                   functional_cases=cases, performance_case=lambda seed: case("bench", 4096, 8, 64, seed),
                   traffic_bytes=lambda c: 4*c["R"]*(c["S"]*(c["D"]+1)+c["D"]))
```

### Editorial
Let Zs be the sum of exponentiated scores for shard s. Multiplying its local output by Zs reconstructs its contribution to the global numerator. Divide their sum by the sum of all Zs. A plain mean silently assumes equal Zs, even when the shards contain different numbers of keys.

In FP32, reconstructing Zs directly can overflow. Subtract the largest log weight before exponentiating. This scales both numerator and denominator by the same factor. Empty shards receive zero weight. If the entire row is empty, shifting by zero avoids subtracting two infinities and dividing by one leaves the zero numerator unchanged.
