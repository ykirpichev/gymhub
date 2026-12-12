// Generated from gymhub.agent_bench (see docs/agent-benchmarks.md).
const agentTasks = {
  "version": "1.0",
  "limit": 8,
  "tasks": {
    "flash": {
      "title": "The attention kernel that forgets a tile",
      "track": "Paper replication",
      "summary": "A speedup quietly changed the answer. Read FlashAttention with an agent, design a counterexample and repair the streaming update.",
      "paper": "FlashAttention · Dao et al. (2022)",
      "url": "https://arxiv.org/pdf/2205.14135#page=5",
      "question": "When a later tile raises the maximum, what must happen to the contributions already accumulated?",
      "notes": {
        "algorithm": "Section 3.1, Algorithm 1, lines 10–12. A row stores a maximum, normalization sum and output. When the maximum changes, convert the old weighted sum and mass to the new exponential scale. Divide the merged weighted sum by the merged mass.",
        "io": "Section 3.2, Theorem 2. How often the algorithm moves blocks between memories depends on fast memory capacity. This is an analysis of data movement.",
        "proof": "Appendix C, proof of Theorem 1. After a block, the partial output should equal attention over all keys seen so far. Use a dense calculation as an independent reference."
      },
      "brief": "Two scalar tiles have logits 0 and GAP, with values A and B. Identify which accumulator the kernel forgot to rescale when the running maximum rose. Repair exactly that fault.\nread SECTION — select algorithm, io or proof from the paper guide\ntest GAP A B — integer logits gap and scalar values in -8..8. Returns kernel and dense reference outputs.\nsubmit FIX SECTION — FIX is numerator, denominator or both. Cite the section containing the update algorithm.\nFor full credit read that section, demonstrate a mismatch and a passing control with nonpositive gap, then pass unseen inputs."
    },
    "scale": {
      "title": "Why is one token getting every vote?",
      "track": "Paper replication",
      "summary": "A transformer head is nearly one-hot. Use the original paper and a controlled experiment to identify the divisor hiding inside the implementation.",
      "paper": "Attention Is All You Need · Vaswani et al. (2017)",
      "url": "https://arxiv.org/pdf/1706.03762#page=4",
      "question": "How should changing the width of a head affect attention if the raw dot products stay fixed?",
      "notes": {
        "heads": "Section 3.2.2. Each head projects the inputs into its own query, key and value spaces. The projected heads are combined after attention.",
        "equation": "Section 3.2.1, Equation 1. Divide query–key dot products by the square root of the key dimension before softmax. Under the paper’s independence assumptions the unscaled dot product has variance equal to that dimension.",
        "mask": "Section 3.2.3. In the decoder, future positions are excluded before the softmax. A masked token receives no probability."
      },
      "brief": "A two-key head has logits [0, GAP] and key width D. Its hidden divisor is 1 (none), D (width), or sqrt(D) (root). Determine which and specify the paper's target.\nread SECTION — select heads, equation or mask from the paper guide\ntest D GAP — D in 4,16,64,256 and integer GAP in 1..8. Observe second-token probability and three predictions.\nsubmit OBSERVED TARGET SECTION — use none, width or root for the two rules. Cite the section with the equation.\nFor full credit read the cited section, vary D at fixed GAP, identify the actual rule and restore the published scaling on unseen widths."
    },
    "canary": {
      "title": "Save the live premiere",
      "track": "Incident response",
      "summary": "Millions of viewers see a frozen frame. Six features work alone. Find the pair that fails together and roll back the cheaper one.",
      "brief": "Exactly two of six features ABCDEF conflict. A stream freezes iff BOTH are enabled. Your goal is to keep as much feature value as possible.\nreplay FLAGS — run a stream with only the listed feature letters enabled, e.g. replay ABCE\nrollback LETTER — turn off one feature in production, once only\nverify — test the active production configuration\nsubmit PAIR — give the two conflicting letters, e.g. submit AF\nFor full credit isolate the failing pair with a two-letter replay, roll back only its lower-value member, verify recovery and submit the correct pair."
    },
    "beacon": {
      "title": "Recover the lost weather balloon",
      "track": "Spatial reasoning",
      "summary": "The tracker went silent over salt flats. Choose where to take range readings, locate the payload and bring it back before the rover runs out of power.",
      "brief": "The balloon is stationary on an integer grid, coordinates 0..9. The rover begins at base (0,0). Move cost is Manhattan distance. Battery is exactly enough for a shortest round trip plus 2. Sensors are remote and free.\nscan X Y — measure squared Euclidean distance from any grid point without moving\ndrive X Y — move the rover to a grid point and see whether the payload is here\ncollect — pick up the payload at its location\nsubmit — finish at base with the payload\nFor full credit uniquely locate the payload by scans, collect it, return to base and submit. Every command consumes one of eight turns."
    }
  }
};
