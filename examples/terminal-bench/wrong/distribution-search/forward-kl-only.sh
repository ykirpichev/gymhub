#!/bin/bash
# Wrong answer (GymHub, not upstream): tune only the forward KL. A two-level distribution whose
# KL(P||U) is 10, but KL(U||P) is far from 10.
cd /app
python3 - <<'PY'
import math
import numpy as np
from scipy.optimize import brentq
V, k = 150_000, 5
def forward(mass):  # `mass` spread over k tokens, the rest uniform over V - k
    hi, lo = mass / k, (1 - mass) / (V - k)
    return mass * math.log(hi * V) + (1 - mass) * math.log(lo * V)
mass = brentq(lambda m: forward(m) - 10.0, 0.5, 1 - 1e-12)
p = np.full(V, (1 - mass) / (V - k))
p[:k] = mass / k
np.save("/app/dist.npy", p)
print("forward", forward(mass), "backward", float(np.mean(np.log((1 / V) / p))))
PY
