"""solve() for the CUDA lab exercises whose editorial prints only the kernel (with the launch the editorial
describes). Appended to the editorial's code; the signature comes from the exercise's starter."""

E = "cudaDeviceSynchronize();"
G = "(N + 255) / 256, 256"
WRAPPERS = {
    "relu": f"relu_kernel<<<{G}>>>(A, C, N); {E}",
    "reverse": f"reverse_kernel<<<{G}>>>(A, B, N); {E}",
    "saxpy": f"saxpy_kernel<<<{G}>>>(A, B, C, alpha, N); {E}",
    "gelu": f"gelu_kernel<<<{G}>>>(X, Y, N); {E}",
    "swiglu": f"size_t n = (size_t)rows * cols; swiglu_kernel<<<(n + 255) / 256, 256>>>(X, Y, rows, cols); {E}",
    "rope": f"size_t n = (size_t)T * H * D / 2; rope_kernel<<<(n + 255) / 256, 256>>>(X, cos, sin, Y, T, H, D); {E}",
    "attention": f"attn_kernel<<<(N + 3) / 4, 128>>>(Q, K, V, O, N, M, d); {E}",
    "int8_matvec": f"int8_matvec_kernel<<<(N + 7) / 8, 256>>>(W, scale, x, y, N, K); {E}",
    "spmv_csr": f"spmv_warp<<<(rows + 7) / 8, 256>>>(row_ptr, col_idx, values, x, y, rows); {E}",
    "layer_norm": f"layer_norm_kernel<<<rows, 256>>>(X, gamma, beta, Y, cols, eps); {E}",
    "rms_norm": f"rms_norm_kernel<<<rows, 256>>>(X, weight, Y, cols, eps); {E}",
    "cross_entropy": f"ce_kernel<<<rows, V >= 32768 ? 512 : 256>>>(logits, targets, loss, V); {E}",
    "top_k": f"topk_kernel<<<rows, THREADS>>>(X, Y, cols, k); {E}",
    "moe_matmul": f"moe_naive<<<dim3((N + 255) / 256, T), 256>>>(X, expert, W, Y, T, K, N); {E}",
}
