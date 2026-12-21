# Memory Systems · My design report

Record the command, prediction, result and explanation for each checkpoint. Mark each figure as measured in simulation or estimated using an assumed cost.

1. Show the bytes encoding −2 and the result stored at 12.
2. Reconstruct address 92 in two geometries. Include an illegal address test.
3. List the first four fill beats and identify the first hit.
4. Compare a trace where two ways help with one where LRU loses to FIFO.
5. Identify the cycle interval where RAM alone tells the wrong story.
6. Explain the cost of an extra pause for each transfer in conflict.
7. Attach the first incorrect BUS event for an intentionally swapped tag.
8. Reconcile the original and scheduled loops cycle by cycle.
9. Provide a failing mutation, restored run and multicore ownership timeline.
10. Attach measurements.csv and a design recommendation with one counterexample.

## Design review

Explain the ownership invariant, the stability rule on rejected cycles and the performance tradeoff. Separate what you tested in RTL from architectural alternatives in your models. Predict which design wins for a new workload before measuring it.
