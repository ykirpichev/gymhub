// These are hypothetical transfer problems. No values or answers inferred from a paper.
function problem(prompt, hint, answer, why) {
  return {kind:"number", prompt, hint, answer, tolerance:0.001, why};
}

export const topics = [
  {
    name:"Agent self-improvement", match:/\b(?:self improv\w*|self evol\w*|rsi|agent harness\w*)\b/,
    draft(n) {
      const leaked = n + 4, held = 6 + n;
      return problem(`An agent passed ${leaked + held} of ${leaked + 20} tests after updating its harness. All ${leaked} tests seen during tuning passed. What percentage of unseen tests passed?`,
        "Remove seen tests from both counts.", 5 * held,
        `${held} of the twenty held-out tests passed. Reporting the overall pass rate rewards tuning on the test set.`);
    }
  },
  {
    name:"Agent memory", match:/\b(?:agent\w* memor\w*|long term memor\w*|memory for (?:llm )?agents?|memory augmented)\b/,
    draft(n) {
      const found = n + 6;
      return problem(`An agent retrieves ${found} relevant and 4 irrelevant memories. It misses 6 relevant ones. What is recall as a percentage, rounded to one decimal place?`,
        "Which items belong in the set of all relevant memories?", Math.round(1000 * found / (found + 6)) / 10,
        `Recall is ${found} divided by ${found + 6}. Irrelevant retrievals affect precision, not recall.`);
    }
  },
  {
    name:"Multi-agent evaluation", match:/\b(?:multi agent\w*|agent collaboration|agent team\w*)\b/,
    draft(n) {
      return problem(`Two agents each solve ${n + 10} tasks on the same benchmark. They both solve ${n} of those tasks. With a perfect verifier choosing either answer, how many distinct tasks can the team solve?`,
        "Count a shared success once.", n + 20,
        `The agents have ${n} successes in common and ten unique successes each. A real verifier could still choose incorrectly.`);
    }
  },
  {
    name:"World models", match:/\bworld (?:action )?model\w*\b/,
    draft(n) {
      return problem(`A rollout has ${2*n + 1} steps. Each step adds 3 cm of bias in the same direction. A sensor corrects all drift immediately after step ${n}. What is the final error in cm?`,
        "Start accumulating again at the last correction.", 3*(n+1),
        `Only ${n+1} biased steps survive the reset. Bias accumulates linearly here because its direction is fixed.`);
    }
  },
  {
    name:"Attention memory", match:/\b(?:kv cache\w*|key value cach\w*|long context|sparse attention|linear attention|flashattention|memory efficient attention|delta softmax)\b/,
    draft(n) {
      const tokens = 1024 * n;
      return problem(`One layer caches ${tokens} tokens using 2 key/value heads shared by 8 query heads. Each head stores a 128-element key and a 128-element value per token at 2 bytes per element. How many MiB does the cache occupy?`,
        "Count stored heads and both vectors. One MiB is 1,048,576 bytes.", n,
        `Each token needs 2 × 2 × 128 × 2 = 1,024 bytes. Query heads share those bytes, giving ${n} MiB total.`);
    }
  },
  {
    name:"Mixture of experts", match:/\b(?:moe|mixture of expert\w*|expert routing)\b/,
    draft(n) {
      return problem(`A router sends each of ${10*n} tokens to two distinct experts. Four experts can accept ${4*n} assignments each. What is the minimum number of assignments dropped, even with perfect balancing?`,
        "Count assignments, then subtract total capacity.", 4*n,
        `There are ${20*n} assignments and ${16*n} slots. This counts dropped assignments, not necessarily lost tokens.`);
    }
  },
  {
    name:"Streaming inference", match:/\b(?:streaming|real time|full duplex|low latency|speculative decoding)\b/,
    draft(n) {
      return problem(`A streaming decoder emits its first token at 80 ms, then one every ${n} ms. When does token 21 arrive, in ms from the request?`,
        "Count the gaps after the first token.", 80 + 20*n,
        `Only 20 intervals follow token one. Total latency is 80 + 20 × ${n} ms.`);
    }
  },
  {
    name:"Robot manipulation", match:/\b(?:manipulation|vision language action|robot polic\w*|vla)\b/,
    draft(n) {
      return problem(`A robot succeeds on 9 of 10 easy grasps and ${n} of 20 hard grasps. Weighting both difficulty groups equally, what is its success percentage?`,
        "Compute each group's success rate separately.", (90 + 5*n)/2,
        `The two rates are 90% and ${5*n}%. Pooling attempts gives more weight to the larger group.`);
    }
  }
];
