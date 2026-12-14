"""Triton practice starter for triton/causal_attention. Intentionally wrong across tiles.

Copy into the exercise editor or save a copy locally and run from the GymHub checkout:
    GPU_GYM_ROOT=gyms/triton gpu-gym test causal_attention --file my_attention.py
Replace test with bench after it passes. Keep separate copies of each variant.
"""

import triton
import triton.language as tl


@triton.jit
def _causal(Q, K, V, O, N, D, scale,
            BM: tl.constexpr, BN: tl.constexpr, BD: tl.constexpr):
    first = tl.program_id(0) * BM
    base = tl.program_id(1) * N * D
    i = first + tl.arange(0, BM)
    d = tl.arange(0, BD)
    offsets = base + i[:, None] * D + d[None, :]
    valid = (i[:, None] < N) & (d[None, :] < D)
    q = tl.load(Q + offsets, mask=valid, other=0.0)

    m = tl.full((BM,), -float("inf"), tl.float32)
    z = tl.zeros((BM,), tl.float32)
    acc = tl.zeros((BM, BD), tl.float32)
    for start in range(0, tl.minimum(first + BM, N), BN):
        j = start + tl.arange(0, BN)
        kv = base + j[:, None] * D + d[None, :]
        mask = (j[:, None] < N) & (d[None, :] < D)
        k = tl.load(K + kv, mask=mask, other=0.0)
        v = tl.load(V + kv, mask=mask, other=0.0)
        s = tl.dot(q, tl.trans(k), input_precision="ieee") * scale
        visible = (j[None, :] < N) & (j[None, :] <= i[:, None])
        s = tl.where(visible, s, -float("inf"))

        new_m = tl.maximum(m, tl.max(s, axis=1))
        p = tl.exp(s - new_m[:, None])
        # TODO (FA2): these old sums are in the wrong units when the peak rises.
        # Fix both updates. Then try keeping a normalized answer (FA1) or
        # changing the shift only when the peak rises by more than 2 (FA4).
        z = z + tl.sum(p, axis=1)
        acc = acc + tl.dot(p, v, input_precision="ieee")
        m = new_m

    tl.store(O + offsets, acc / z[:, None], mask=valid)


def solve(Q, K, V, O, H, L, d):
    # FP32, contiguous [heads, length, width]. Small heads still need dot tiles.
    bm, bn = 32, 32
    bd = max(16, triton.next_power_of_2(d))
    grid = (triton.cdiv(L, bm), H)
    _causal[grid](Q, K, V, O, L, d, d ** -0.5, bm, bn, bd, num_stages=2)
