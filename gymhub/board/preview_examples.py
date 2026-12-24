"""Short public readings for course previews. These use independent examples, never member data.

Keys are (course, activity). The first paragraph can stand alone as a description when
the published outline has none. A reading never makes an unpublished activity visible.
"""

EXAMPLES = {
    ("cuda", "setmaxnreg_budget"): (
        "Track how a CUDA thread block shares its register budget between the warpgroups that "
        "load tiles and those that multiply them.\n\n"
        "Suppose two equally sized groups start with 96 registers per thread. If every loader "
        "returns 32, the compute group can budget 128 per thread. With twice as many compute "
        "threads, the same donation buys only 16 extra registers per recipient."
    ),
    ("cuda", "stage_budget"): (
        "Estimate how many GEMM pipeline stages can share a CUDA block’s memory by sizing both "
        "input tiles and reserving space for other data.\n\n"
        "A 64 × 16 tile and a 16 × 32 tile contain 1,536 values together. At two bytes each, "
        "one stage takes 3 KiB before padding. A 14 KiB budget fits four stages. Reserving "
        "3 KiB for scratch space brings that down to three."
    ),
    ("cuda", "e4m3_max"): (
        "Read an FP8 E4M3 bit pattern by separating its sign, biased exponent and three fraction bits. "
        "Check which patterns the format reserves.\n\n"
        "For example, `0 1000 010` has a positive sign, an exponent of 8 − 7 and a significand "
        "of 1 + 2/8. The value is 2.5. At the upper end of the range, check for a reserved "
        "NaN encoding before applying the same arithmetic."
    ),
    ("cuda", "radix_traffic"): (
        "Estimate memory traffic for a GPU radix sort by following the keys through each digit pass.\n\n"
        "With 16-bit keys and four bits per digit, the sort makes four passes. A buffer of "
        "1,000 keys holds 2,000 bytes. A pass that reads the buffer twice and writes it once "
        "moves 6,000 bytes, before counting any histogram storage."
    ),
    ("cuda", "project_softmax"): (
        "Compare a multi-pass row softmax with a fused GPU kernel and check how the row width "
        "changes memory traffic.\n\n"
        "For a row of 256 floats, writing an intermediate exponential array and reading it back "
        "moves 2 KiB. Keeping it on chip can save that trip. Benchmark wider rows too, since "
        "the extra live values can force registers to spill."
    ),
    ("cuda", "roofline_from_counters"): (
        "Turn profiler counters into a roofline point by comparing arithmetic intensity and "
        "measured throughput with the hardware limits.\n\n"
        "A kernel doing 12 million operations on 3 MB of traffic has an intensity of 4 FLOP/byte. "
        "At 500 GB/s the memory ceiling is 2 TFLOP/s. Compare this with the compute ceiling "
        "before judging the measured rate."
    ),
    ("cuda", "float4_misaligned"): (
        "Count the 32-byte memory sectors a warp touches when the requested byte range starts "
        "partway through a sector.\n\n"
        "Four adjacent 16-byte vectors cover 64 bytes. A range starting at byte 0 fits in two "
        "sectors. Shift the start to byte 16 and the final byte is 79, in a third sector. "
        "In real CUDA code, also respect the 16-byte alignment required by `float4`."
    ),
    ("usaaio-round-2", "position_essay"): (
        "Compare absolute and relative position information in attention by moving a pair of "
        "tokens together and observing which features change.\n\n"
        "Two tokens at positions 3 and 7 are four steps apart. Insert a prefix of length five "
        "and their positions become 8 and 12. A model using only their relative gap sees the "
        "same distance. Consider when the distance to the start of the sequence also matters."
    ),
    ("usaaio-round-2", "guided_noise"): (
        "Follow classifier-free guidance through a DDIM sampling step and distinguish the "
        "predicted noise from the reconstructed clean signal.\n\n"
        "If the unconditional prediction is 1 and the conditional prediction is 3, a guidance "
        "scale of 1.5 moves the estimate to 4. That estimate is still noise. To reconstruct "
        "the signal, account for the noise weight at the current step before changing levels."
    ),
    ("quantum-computing", "leading_failure"): (
        "Identify the first nonzero term in a logical failure probability when a quantum code "
        "corrects every single-site error.\n\n"
        "For three independent sites, one particular pair failing while the third stays healthy "
        "has probability `p²(1 − p)`. There are three pairs. To turn such a count into a logical "
        "error rate, check which patterns the decoder actually miscorrects."
    ),
    ("quantum-computing", "optimal_recovery"): (
        "Compare recovery strategies for the five-qubit code by grouping physical errors by "
        "syndrome and logical effect under independent and correlated noise.\n\n"
        "Suppose one syndrome has three possible causes. Two equivalent errors have conditional "
        "probabilities 0.3 and 0.25, while a different logical effect has probability 0.45. "
        "The most likely individual cause and the most likely group lead to different decisions."
    ),
    ("cpp", "top_k_latency"): (
        "Use a bounded C++ priority queue to keep the slowest requests in a stream without "
        "storing every latency.\n\n"
        "For two slots holding 18 and 31 ms, a 12 ms request changes nothing. A 24 ms request "
        "displaces 18. The smallest retained value is the admission threshold, even though "
        "the final report lists the slowest request first."
    ),
    ("python", "invert_index"): (
        "Build a Python inverted index that maps each word to the documents where it appears. "
        "Use sets to handle repeated words.\n\n"
        "If document 4 contains “red red kite” and document 9 contains “red bike”, a search "
        "for “red” should find documents 4 and 9 once each. Intersect that set with the one "
        "for “kite” to answer a two-word query."
    ),
    ("cpp", "cpp_format"): (
        "In `std::format(\"{:>7.2f}\", 3.5)`, precision gives you `3.50` and the field width "
        "adds three leading spaces. Try a number with more than seven characters. The field "
        "grows to accommodate it."
    ),
    ("cpp", "cpp_moves"): (
        "Imagine a buffer that owns a heap allocation. A deep copy allocates another buffer "
        "and copies its bytes. A move can transfer the pointer and length, leaving the source "
        "safe to destroy. Calling `std::move` alone only changes how an expression binds."
    ),
    ("cpp", "typed_amounts"): (
        "Consider `Quantity<Metres>` and `Quantity<Seconds>` backed by the same numeric type. "
        "An addition operator that takes two quantities with one shared unit parameter accepts "
        "two lengths. A length and a time would require two different deductions for that parameter."
    ),
    ("cpp", "cpp_lifetime"): (
        "A string can own a heap buffer while the string object itself lives in a local scope. "
        "Returning a `std::string_view` into that buffer leaves the caller with a dangling view "
        "when the local string is destroyed. Returning an owning string keeps the text alive."
    ),
    ("cpp", "cpp_binary_log"): (
        "A length prefix of `03 00` in little-endian order announces three payload bytes. "
        "If the file ends after two, the reader has found a partial record. A complete record "
        "with one altered byte needs a separate integrity check."
    ),
    ("python", "py_git"): (
        "Try making the first commit from a clean directory. Create a virtual environment, "
        "add its directory to `.gitignore` and stage the source file. Check `git diff --cached` "
        "to see exactly what another developer will receive."
    ),
    ("rust", "read_records"): (
        "A four-byte header might arrive in chunks of one and three bytes. Both reads succeed. "
        "If the stream ends after the first byte, the header is truncated. If it ends before "
        "any byte of the next header arrives, the previous record can still be complete."
    ),
    ("rust", "list_reverse"): (
        "Picture two chains, an unprocessed list `A → B → C` and an empty result. After moving "
        "A, the remaining list must still own B and C. Taking the next link out of a node "
        "before attaching it to the result preserves that ownership."
    ),
    ("rust", "segment_tree"): (
        "The paths `src/lib/io` and `src/lib/net` share two edges. In a vector-backed tree "
        "they can reuse the same node for `lib`. The next lookup happens among its children, "
        "so a separate `tests/io` path stays distinct."
    ),
    ("rust", "gen_arena"): (
        "A handle refers to slot 5 at generation 2. Remove its value and reuse slot 5 for a new "
        "object at generation 3. The old handle still points inside the vector, so bounds checks "
        "alone cannot distinguish the two objects."
    ),
    ("rust", "retry_delays"): (
        "Consider delays of 50, 100 and 200 ms capped at 120 ms each. With a total budget of "
        "250 ms, the first two waits consume 150 ms. The next capped wait needs 120 ms and "
        "only 100 ms remain. Check the budget before scheduling another retry."
    ),
    ("rattle", "stack_check"): (
        "Open loads A and B in that order. Closing A first violates nesting even if B closes "
        "later and the event counts balance. A stack records which load must close next. "
        "Check for unfinished loads at the end of the stream too."
    ),
    ("ml-coding", "linear_svm"): (
        "Consider two examples with signed margins 0.4 and 1.3. Their hinge losses are 0.6 and "
        "0. Only the first contributes a data gradient, but the mean still divides by both "
        "examples. The weight penalty adds its own gradient."
    ),
    ("ml-coding", "knn_classify"): (
        "Suppose three points lie at distances 1, 2 and 2 from a query. With two neighbors, "
        "the tie at the cutoff can change which labels enter the vote. Resolve equal distances "
        "before applying a separate rule for equal vote counts."
    ),
    ("algo", "distance_sums"): (
        "Move the root across an edge toward a subtree of two nodes in a seven-node tree. "
        "Those two nodes become one step closer and the other five become one step farther. "
        "The distance sum rises by three, without another traversal from the new root."
    ),
}
