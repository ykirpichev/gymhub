# Algo gym · Refresher assignments

[Back to the course improvement report](quick-refresher.md) · Authoring guide for 105 problems in 21 tracks

**All three stages are implemented.** The [Algo library](../../gymhub/board/static/refresher-algo.js) covers 105 coding problems and their 21 lessons with 137 cards. For 56 problems the first card reviews a broader idea. **Show suggested method** opens the specific technique. Every card links to its lesson. Independent checks keep these controls hidden.

The [catalog test](../../tests/ui/check_quick_refresher.cjs) opens each problem and lesson, checks its lesson link and exercises the optional method reveal. Assignments live beside the cards in the library, [core topics](../../gymhub/board/static/refresher-algo-core.js) and [advanced topics](../../gymhub/board/static/refresher-algo-advanced.js). A new slug opens the topic index until an author adds a card assignment.

**Use this as an editor’s checklist.** Each heading names the current track. Each lesson supplies the broader topic a learner can safely start with. The middle column names what an author should make easy to find. It can point to a shared card or a comparison of two approaches. The last column suggests a question for the card or follow-up practice. It should never block access to the reference.

For a guided exercise that already names the technique, open on the specific card. If choosing the method is part of the challenge, show the broader topic and let the learner search or explicitly reveal a suggested method. A revealing question belongs behind the same action. For instance, a card about LRU eviction is appropriate for `prefix_cache` even though its title mentions a prefix.

## Coverage by stage

1. **21 pilot problems** in Graph basics (9), Hash maps, caches and tries (5), and String indexes (7). Start with the three sample cards in the report. A card per problem is unnecessary. Cover prerequisites and reuse a concept wherever possible.
2. **39 problems** in the nine remaining core tracks, from sorting through dynamic programming. Check the distinction between searching a sorted array and searching a feasible answer.
3. **45 problems** in the other nine deep dives. Reuse earlier cards as prerequisites, then add the specialized invariant or comparison for each family.

The questions below are suggestions for follow-up practice. Card titles and wording can differ from these authoring notes. Recheck which methods each prompt discloses when updating a course.

## Sorting and sweeping

Lesson `sweep_lesson` · Default topic **Intervals and event order** · Stage 2

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `merge_intervals` | Interval sweep | Do touching intervals overlap under this convention? |
| `gpu_busy_time` | Interval union | When two events overlap, which time is counted twice? |
| `meeting_rooms` | Concurrent intervals | Can a room be reused at the instant a meeting ends? |
| `peak_memory` | Weighted event sweep | How do simultaneous releases and allocations interact? |
| `count_inversions` | Merge counting | What does a sorted half let you count at once? |

## Two pointers and sliding windows

Lesson `windows_lesson` · Default topic **Window boundaries and monotonicity** · Stage 2

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `pair_budget` | Opposing pointers | Which comparisons become unnecessary after sorting? |
| `shortest_token_run` | Positive sliding sums | Would a negative value change what shrinking does? |
| `few_distinct_window` | Window frequencies | When does removing a value change the distinct count? |
| `cover_all_tags` | Minimum covering window | Does a repeated item satisfy a new requirement? |

## Prefix sums and difference arrays

Lesson `prefix_lesson` · Default topic **Cumulative totals and boundaries** · Stage 2

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `range_token_sums` | Prefix sums | What does the initial zero represent? |
| `runs_with_net_change` | Prefix frequencies | Why can several earlier prefixes have the same value? |
| `gpu_reservations` | Difference arrays | Where does the effect of an update stop? |
| `heatmap_sums` | 2D prefix sums | Which corner is subtracted twice? |

## Monotonic stacks and deques

Lesson `monotonic_lesson` · Default topic **Candidate order and expiry** · Stage 2

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `sliding_window_max` | Monotonic deque | Can an older smaller item ever win again? |
| `rolling_peak_latency` | Time-based monotonic deque | Which timestamps have actually expired? |
| `largest_rectangle` | Nearest smaller boundaries | How do equal heights affect the span? |
| `tensor_parallel_group` | Span of a minimum | Which positions can be the minimum of a contiguous group? |

## Binary search

Lesson `search_lesson` · Default topic **Ordered search and boundary conventions** · Stage 2

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `count_in_range` | Lower and upper bounds | What happens to duplicate endpoints? |
| `ship_capacity` | Monotone feasibility | Can adding capacity turn success into failure? |
| `pipeline_stages` | Partition feasibility | How does finding a bound differ from producing a split? |

## Heaps and streams

Lesson `heaps_lesson` · Default topic **Priority queues and ranking** · Stage 2

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `top_k_frequent` | Frequency ranking | Which tie rule defines the last place? |
| `trending_queries` | Bounded top-k heap | Which candidate should leave first when the heap fills? |
| `running_median` | Two heaps | What must hold between the largest low and smallest high value? |
| `running_percentile` | Order statistics | When does a nearest rank change as the stream grows? |

## Greedy choices

Lesson `greedy_lesson` · Default topic **Local choices and exchange arguments** · Stage 2

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `most_jobs` | Interval scheduling | What future choices survive an earlier finish? |
| `fewest_hops` | Greedy reach by layers | When can a frontier be summarized by one endpoint? |
| `deadline_jobs` | Deadline scheduling | Which choices remain feasible at a deadline? |
| `weighted_completion` | Pairwise exchange | What changes if two neighboring jobs trade places? |
| `merge_cost` | Optimal merge pattern | How many times does a leaf contribute to the total cost? |

## Hash maps, caches and tries

Lesson `hashing_lesson` · Default topic **Dictionaries, caches and prefix lookup** · Stage 1

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `lru_cache` | LRU and linked lists | Which operations change recency? |
| `prefix_cache` | Weighted LRU | How does a token budget differ from an entry limit? |
| `prefix_suggestions` | Trie or sorted prefix range | Does reaching a prefix imply a complete word? |
| `autocomplete_ranked` | Ranked trie | Can alphabetical order alone determine a top result? |
| `bpe_train` | Pair frequencies and heaps | When is a cached pair count stale? |

## Recursion and backtracking

Lesson `backtracking_lesson` · Default topic **Choices, state and undo** · Stage 2

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `sweep_configs` | Backtracking | What state needs restoring between sibling branches? |
| `equal_shards` | Subset memoization | Which choices lead to the same remaining work? |
| `token_splits` | Enumerating decompositions | Is a cached failure different from a cached answer? |

## Graph basics

Lesson `graphs_lesson` · Default topic **Graph representation and traversal** · Stage 1

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `grid_shortest_path` | Breadth-first search (BFS) | What does one layer measure when every move costs one? |
| `dijkstra` | Dijkstra and a priority queue | What if an older distance is still in the heap? |
| `course_schedule` | Topological order | What does the incoming edge count represent? |
| `critical_path` | Longest paths in a DAG | Is any topological order itself a path? |
| `union_find` | Disjoint sets | How does a parent pointer differ from a component representative? |
| `percolation_step` | Incremental connectivity | How can a boundary be treated as a group? |
| `kruskal_mst` | Kruskal and disjoint sets | Which edge connects two components? |
| `prim_mst` | Prim and the cut property | How does the cheapest crossing edge differ from a shortest route? |
| `max_spacing_clusters` | Single-linkage clustering | Which edges cross the current clusters? |

## Dynamic programming

Lesson `dp_lesson` · Default topic **State, transitions and reconstruction** · Stage 2

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `edit_distance` | Sequence alignment | What does a row or column for an empty prefix mean? |
| `longest_increasing_subsequence` | Smallest tails and binary search | Do equal values extend a strictly increasing run? |
| `path_independent_set` | Path DP | How does taking a vertex constrain its neighbors? |
| `checkpoint_chain` | Monotone subsequence reconstruction | Can equal-length chains use different indices? |
| `knapsack` | Budget DP | Can the current item be reused by accident? |
| `optimal_bst` | Interval DP | How does choosing a root change the depth below it? |
| `tsp_tour` | Subset DP | Why is the visited set alone insufficient? |

## Deep dive · divide and conquer and randomized algorithms

Lesson `dc_lesson` · Default topic **Splitting and combining subproblems** · Stage 3

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `kth_smallest` | Randomized selection | What happens when many values equal the pivot? |
| `big_multiply` | Karatsuba multiplication | Which place value belongs to each partial product? |
| `closest_pair_2d` | Geometric divide and conquer | What could cross the dividing line? |
| `global_min_cut` | Graph contraction | What becomes of parallel edges after contraction? |

## Deep dive · shortest paths

Lesson `paths_lesson` · Default topic **Path costs, weights and cycles** · Stage 3

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `bellman_ford` | Repeated relaxation | Which negative cycles can affect this source? |
| `all_pairs_latency` | Floyd–Warshall | Which intermediate vertices are allowed at this stage? |
| `johnson_paths` | Reweighting with potentials | How does a path cost change at its endpoints? |
| `min_energy_seam` | Grid DAG and backtracking | Which earlier cells can reach the current cell? |

## Deep dive · depth-first search

Lesson `dfs_lesson` · Default topic **Traversal order and dependencies** · Stage 3

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `strongly_connected` | Strongly connected components | Does one-way reachability suffice? |
| `flag_constraints` | 2-SAT implications | When do implications make two choices inconsistent? |
| `single_points_of_failure` | DFS low links | Does a parallel edge provide an alternate way back? |
| `dag_path_count` | Topological DP | When are all contributions to a vertex known? |

## Deep dive · flows and matchings

Lesson `flows_lesson` · Default topic **Capacity, residual edges and matching** · Stage 3

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `max_flow` | Residual network and Dinic | What can a reverse edge undo? |
| `min_cut` | Residual reachability | Which vertices are still reachable after the flow stops? |
| `gpu_job_matching` | Bipartite matching | Can reassigning one job enable a larger matching? |
| `min_worker_chains` | DAG path cover | What constraints apply to predecessors and successors? |

## Deep dive · trees

Lesson `trees_lesson` · Default topic **Roots, ancestors and paths** · Stage 3

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `lca_queries` | Binary lifting | How can two depths be aligned? |
| `bottleneck_paths` | Maximum spanning forest | How does the weakest edge limit a route? |
| `second_best_mst` | Tree edge exchange | What if swapping edges produces another tie? |
| `distance_sums` | Rerooting DP | Which vertices get closer when the root moves one edge? |

## Deep dive · range data structures

Lesson `ranges_lesson` · Default topic **Query types, updates and versions** · Stage 3

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `shard_load_fenwick` | Fenwick tree | Which block does a tree entry summarize? |
| `window_peak_sparse_table` | Sparse table | Can two overlapping blocks be combined safely? |
| `gpu_calendar_lazy` | Lazy segment tree | How does a uniform increment change a sum versus a maximum? |
| `window_percentile_persistent` | Persistent segment tree | What is shared between adjacent versions? |
| `token_editor_treap` | Implicit treap | How is a position recovered from subtree sizes? |
| `nearest_neighbors_2d` | k-d tree | What bound would rule out an entire region? |

## Deep dive · string indexes

Lesson `strings_lesson` · Default topic **Patterns, text and substring indexes** · Stage 1

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `blocklist_aho_corasick` | Aho–Corasick | Can several patterns finish at one position? |
| `prompt_suffix_trie` | Suffix trie | How can different starts share the same path? |
| `suffix_array_lcp` | Suffix array and Kasai | What does the common prefix of adjacent suffixes measure? |
| `corpus_repeats` | Suffix array applications | Which prefixes were already represented by a neighbor? |
| `memorized_span_automaton` | Suffix automaton | What does following a suffix link change? |
| `inverse_bwt` | Burrows–Wheeler and LF mapping | How are equal symbols paired across columns? |
| `log_pattern_match` | NFA simulation | Which states can be reached without consuming a character? |

## Deep dive · advanced strings

Lesson `adv_strings_lesson` · Default topic **Matching and reusing prefix information** · Stage 3

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `shortest_period` | Prefix function and borders | Does a candidate period tile the entire string? |
| `prefix_matches` | Z-function | Which prefix does each value refer to? |
| `palindrome_spans` | Manacher and mirrored centers | Where is the center of an even-length palindrome? |
| `substring_lcp` | Rolling comparisons and binary search | Is a matching fingerprint a guarantee of equality? |
| `longest_common_substring` | Generalized suffix tree | Can a match cross a text boundary? |

## Deep dive · advanced techniques

Lesson `adv_techniques_lesson` · Default topic **Choosing a representation and query order** · Stage 3

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `latency_convolution` | Discrete convolution | Which pairs of input indices contribute to one output? |
| `path_max_hld` | Heavy-light decomposition | How does a tree path split into intervals? |
| `close_pairs_centroid` | Centroid decomposition | Which paths pass through the chosen separator? |
| `cheapest_replication_flow` | Minimum-cost flow | What cost reverses a previous choice? |
| `job_assignment` | Hungarian algorithm | Which assignments satisfy both sides of the matching? |
| `cheapest_plan_lichao` | Li Chao tree | Where can two candidate lines exchange order? |
| `repeated_tokens_mo` | Mo’s algorithm | What changes as just one endpoint moves? |

## Deep dive · streaming and sketches

Lesson `sketches_lesson` · Default topic **Streaming summaries and approximation** · Stage 3

| Problem | Suggested reference | Question to check understanding |
| --- | --- | --- |
| `reservoir_shard_sample` | Reservoir sampling | What inclusion probability should each item have so far? |
| `bloom_seen_urls` | Bloom filter | Which type of membership error is possible? |
| `heavy_hitters_misra_gries` | Misra–Gries | How does a surviving counter differ from an exact frequency? |
| `count_min_tokens` | Count-min sketch | In an insert-only stream, which way do shared counters bias estimates? |
| `hll_distinct_users` | HyperLogLog | What should a duplicate do to a register? |
| `consistent_hash_ring` | Ring successor and virtual nodes | What happens at the end of the ring? |
| `minhash_near_duplicates` | MinHash and banding | How does set overlap differ from raw match count? |
