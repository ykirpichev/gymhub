"use strict";

// AI summaries keyed to the exact PDF revision. Locations come from PDF.js bookmarks.
const paperSummaries = {
  "2205.14135v2": [
    {
      "title": "1 Introduction",
      "page": 1,
      "top": 0.6515,
      "summary": "Longer sequences make attention expensive because every token compares with every other token. FlashAttention keeps those comparisons exact and speeds them up by moving less data between GPU memory and the processor.",
      "children": []
    },
    {
      "title": "2 Background",
      "page": 3,
      "top": 0.4357,
      "summary": "A GPU can finish the arithmetic for a block of scores before it can fetch the next block from main memory. Writing the full score table out and reading it back makes that gap costly.",
      "children": [
        {
          "title": "2.1 Hardware Performance",
          "page": 3,
          "top": 0.5218,
          "summary": "An A100 can move about 19 TB per second through its small on-chip memory and about 1.5 TB per second through main memory. Keeping frequently used values on chip can save time.",
          "children": []
        },
        {
          "title": "2.2 Standard Attention Implementation",
          "page": 4,
          "top": 0.1397,
          "summary": "Standard attention computes scores, normalizes each row and multiplies by the values. Separate GPU operations write two large intermediate tables to main memory and then read them back.",
          "children": []
        }
      ]
    },
    {
      "title": "3 FlashAttention: Algorithm, Analysis, and Extensions",
      "page": 4,
      "top": 0.5335,
      "summary": "FlashAttention computes a tile of scores, updates each row’s weighted average and discards the tile. Rescaling earlier contributions keeps the result exact even when a later tile contains a larger score.",
      "children": [
        {
          "title": "3.1 An Efficient Attention Algorithm With Tiling and Recomputation",
          "page": 4,
          "top": 0.6793,
          "summary": "Each row keeps a maximum, a weight sum and an output. The backward pass uses those saved statistics to reconstruct probabilities one tile at a time, avoiding a full table in memory.",
          "children": []
        },
        {
          "title": "3.2 Analysis: IO Complexity of FlashAttention",
          "page": 5,
          "top": 0.8363,
          "summary": "Larger on-chip memory lets the GPU reuse a tile across more queries. In the authors’ A100 example, total memory traffic falls from 40.3 GB to 4.4 GB even though the GPU does more arithmetic.",
          "children": []
        },
        {
          "title": "3.3 Extension: Block-Sparse FlashAttention",
          "page": 6,
          "top": 0.7749,
          "summary": "A sparse mask tells the kernel which blocks to skip. This saves more work, but the result now corresponds to the chosen sparse pattern.",
          "children": []
        }
      ]
    },
    {
      "title": "4 Experiments",
      "page": 7,
      "top": 0.3416,
      "summary": "Faster attention shortened training for BERT and GPT-2. On tasks that need distant context, the memory savings also let models process longer sequences and improve accuracy.",
      "children": [
        {
          "title": "4.1 Faster Models with FlashAttention",
          "page": 7,
          "top": 0.6752,
          "summary": "The authors measured full training runs. Speedups differ across models because attention accounts for a different share of total training time in each one.",
          "children": []
        },
        {
          "title": "4.2 Better Models with Longer Sequences",
          "page": 8,
          "top": 0.5856,
          "summary": "With more context, GPT-2 predicted text better and the classifier could use more of a long medical record. These gains depend on having useful information beyond the old context window.",
          "children": []
        },
        {
          "title": "4.3 Benchmarking Attention",
          "page": 9,
          "top": 0.7771,
          "summary": "The authors timed the attention operation and measured peak memory separately. Dense FlashAttention still does quadratic work, but its extra memory grows linearly with sequence length.",
          "children": []
        }
      ]
    },
    {
      "title": "5 Limitations and Future Directions",
      "page": 10,
      "top": 0.3692,
      "summary": "Each new attention variant can require a specialized CUDA kernel. The authors propose automating that work and extending the same analysis to other layers and communication between GPUs.",
      "children": []
    },
    {
      "title": "A Related Work",
      "page": 17,
      "top": 0.092,
      "summary": "The authors connect attention to decades of work on data locality. They explain why reducing arithmetic alone can leave a GPU waiting on memory.",
      "children": []
    },
    {
      "title": "B Algorithm Details",
      "page": 17,
      "top": 0.8026,
      "summary": "The appendix gives the forward and backward algorithms, including masking and dropout. It shows which values must survive between tiles and how to recover the rest during training.",
      "children": [
        {
          "title": "B.1 Memory-efficient forward pass",
          "page": 18,
          "top": 0.1394,
          "summary": "Each block computes its own softmax statistics. Expressing both blocks relative to the larger maximum lets their contributions add up to the same result as a single softmax.",
          "children": []
        },
        {
          "title": "B.2 Memory-efficient backward pass",
          "page": 18,
          "top": 0.5639,
          "summary": "A dot product of the output and its incoming gradient supplies a row correction. The kernel can then compute gradients using one reconstructed block of probabilities at a time.",
          "children": []
        },
        {
          "title": "B.3 FlashAttention: Forward Pass",
          "page": 19,
          "top": 0.5113,
          "summary": "The forward kernel loads key and value tiles, loops over queries and updates the output. It saves row statistics and the random generator state needed to reproduce dropout.",
          "children": []
        },
        {
          "title": "B.4 FlashAttention: Backward Pass",
          "page": 20,
          "top": 0.5241,
          "summary": "The backward kernel replays the same dropout mask and rebuilds probabilities from the saved statistics. It accumulates gradients for the queries, keys and values across tiles.",
          "children": []
        },
        {
          "title": "B.5 Comparison with Rabe and Staats",
          "page": 22,
          "top": 0.092,
          "summary": "Both approaches use tiling and recomputation. FlashAttention also chooses tile sizes around GPU memory capacity and fuses the operations into a single kernel.",
          "children": []
        }
      ]
    },
    {
      "title": "C Proofs",
      "page": 22,
      "top": 0.5266,
      "summary": "The proofs show that merging blocks preserves the full softmax result. Counting how often each tile enters and leaves on-chip memory gives the transfer costs for both passes.",
      "children": []
    },
    {
      "title": "D Extension Details",
      "page": 25,
      "top": 0.5622,
      "summary": "Skipping masked blocks reduces memory transfers, though the output still has to be written. The authors also consider distributing attention across GPUs and applying the idea to other operations.",
      "children": [
        {
          "title": "D.1 Block-sparse FlashAttention",
          "page": 25,
          "top": 0.5872,
          "summary": "The algorithm skips a tile whenever the block mask excludes it. At very high sparsity, writing the output accounts for a larger share of the remaining work.",
          "children": []
        },
        {
          "title": "D.2 Potential Extensions",
          "page": 25,
          "top": 0.8113,
          "summary": "The authors suggest accounting for communication between GPUs, reducing memory traffic in sparse layers and recomputing parts of kernel matrices when needed.",
          "children": []
        }
      ]
    },
    {
      "title": "E Full Experimental Results",
      "page": 26,
      "top": 0.3524,
      "summary": "Training settings and detailed benchmarks show how speed varies with hardware, sequence length and the baseline. The tables separate attention runtime from full training time.",
      "children": [
        {
          "title": "E.1 BERT",
          "page": 26,
          "top": 0.3886,
          "summary": "The authors document the BERT-large training recipe and the setup used for the time-to-train comparison.",
          "children": []
        },
        {
          "title": "E.2 GPT-2",
          "page": 26,
          "top": 0.5969,
          "summary": "GPT-2 validation curves closely track the baseline. This checks that the faster implementation preserves training behavior.",
          "children": []
        },
        {
          "title": "E.3 LRA details",
          "page": 27,
          "top": 0.4816,
          "summary": "The appendix records tuning and precision choices for Long Range Arena. When the authors could not reproduce a baseline, they used the stronger published result.",
          "children": []
        },
        {
          "title": "E.4 Comparison with Apex FMHA",
          "page": 27,
          "top": 0.8121,
          "summary": "The two kernels are close on short sequences. Recomputing probabilities helps the forward pass save memory but adds work to the backward pass.",
          "children": []
        },
        {
          "title": "E.5 Speedup On Different Hardware and Configurations",
          "page": 28,
          "top": 0.5062,
          "summary": "The speedup changes with GPU memory bandwidth and on-chip capacity. Fusing masking and dropout can save extra trips to main memory.",
          "children": []
        },
        {
          "title": "E.6 Full Benchmarking Results",
          "page": 30,
          "top": 0.6197,
          "summary": "The tables break down runtime and memory by sequence length and attention method. Compare entries at the same length to distinguish a faster run from a method that simply fits a larger input.",
          "children": []
        }
      ]
    }
  ],
  "2612.20507v1": [
    {
      "title": "Introduction",
      "page": 1,
      "top": 0.7672,
      "summary": "Different tokens can need different numbers of passes through a shared block. LoopServe schedules work after each pass so one slow token need not hold up the others.",
      "children": []
    },
    {
      "title": "Background",
      "page": 3,
      "top": 0.7453,
      "summary": "A looped language model reuses the same weights several times for a token. The serving system must track both the token position and the pass that produced each cached value.",
      "children": []
    },
    {
      "title": "Motivation",
      "page": 4,
      "top": 0.4881,
      "summary": "A scheduler that treats a token as one unit cannot reuse capacity as soon as a request exits its loop. Exposing the intermediate passes makes that idle time available to other requests.",
      "children": []
    },
    {
      "title": "LoopServe Design",
      "page": 6,
      "top": 0.8345,
      "summary": "LoopServe tracks each request’s progress, groups ready passes into batches and maps cache entries by token and loop step. A slot can be reassigned while the earlier request’s values remain available.",
      "children": []
    },
    {
      "title": "Implementation",
      "page": 10,
      "top": 0.7749,
      "summary": "A shared runtime handles scheduling and cache access. Each model supplies its own rules for when to continue, stop and reuse earlier state.",
      "children": []
    },
    {
      "title": "Evaluation",
      "page": 10,
      "top": 0.3826,
      "summary": "Across four models at matched latency, LoopServe handled twice the request rate of loop-sglang and 2.7 times that of patched vLLM on geometric average under the same adaptive criteria.",
      "children": []
    },
    {
      "title": "Related Work",
      "page": 13,
      "top": 0.5891,
      "summary": "Earlier systems address batching, scheduling and cache reuse separately. LoopServe combines those decisions at the boundary between two passes through the same block.",
      "children": []
    },
    {
      "title": "Conclusion",
      "page": 14,
      "top": 0.1605,
      "summary": "Making each pass schedulable lets multiple models share a serving system while preserving their own stopping and caching rules. The authors report less than 0.9% overhead.",
      "children": []
    }
  ]
};
