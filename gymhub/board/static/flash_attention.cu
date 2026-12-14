// FlashAttention practice for gpu/causal_attention. One warp owns a query.
// The starter deliberately mixes softmax scales when a larger score arrives.
// Fix the two updates below, then try normalizing after each key.
#include <cuda_runtime.h>
#include <math.h>

__global__ void causal(const float* Q, const float* K, const float* V,
                       float* O, int length, int d) {
    int row = blockIdx.x * 4 + threadIdx.x / 32;
    if (row >= length) return;
    int lane = threadIdx.x % 32;
    int base = blockIdx.y * length * d;
    int q = base + row * d;
    float scale = rsqrtf(float(d));
    float m = -INFINITY, z = 0.0f;
    float acc[4] = {};  // d <= 128, at most four columns per lane
    for (int j = 0; j <= row; ++j) {
        int kv = base + j * d;
        float dot = 0;
        for (int col = lane; col < d; col += 32)
            dot += Q[q + col] * K[kv + col];
        for (int step = 16; step > 0; step /= 2)
            dot += __shfl_xor_sync(0xffffffff, dot, step);
        float score = dot * scale;
        float next = fmaxf(m, score);
        float p = expf(score - next);
        // TODO: express both old sums relative to next before adding p.
        z += p;
        for (int col = lane; col < d; col += 32)
            acc[col / 32] += p * V[kv + col];
        m = next;
    }
    for (int col = lane; col < d; col += 32)
        O[q + col] = acc[col / 32] / z;
}

extern "C" void solve(const float* Q, const float* K, const float* V,
                      float* O, int H, int L, int d) {
    causal<<<dim3((L + 3) / 4, H), 128>>>(Q, K, V, O, L, d);
    cudaDeviceSynchronize();
}
