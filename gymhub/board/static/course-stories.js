"use strict";

// The course packages have independent release cycles. Anchor each chapter to an
// activity so a renamed or reordered track keeps its introduction.
const courseStories = {
  golang: {
    hook: "Learn Go by writing and testing functions that process slices, maps and channels.",
    journey: "Practice methods, interfaces and error handling in eight coding labs. In the final project, use a map to track bookings and cancellations.",
    reflect: "Which tests show that your Go code handles duplicate bookings and repeated cancellations without changing the seat count twice?",
    chapters: {
      crossing: "Trace a Go function call from its input parameter to its return value.",
      slice_loop: "Use range to find the first matching element in a slice. Check when two slices share the same underlying array.",
      pass_map: "Use a map to count unique IDs and distinguish a missing key from a stored zero.",
      ferry_methods: "Update a struct through a pointer receiver, handle errors and define an interface for interchangeable pricing rules.",
      channel: "Read from a channel until it closes and give the sending goroutine a way to stop early.",
      ledger_design: "Use a map to process booking events in order. Test that the running total always equals the sum of the active bookings.",
    },
  },
  rattle: {
    hook: "Learn Rattle by writing functions, proving contracts and building a log search tool that runs on two threads.",
    journey: "Each of the 58 coding exercises follows a runnable lesson. Trace the example, check your prediction and try a change. Use AnTT to prove contracts, then build a file importer, a TCP service and an async dispatcher.",
    reflect: "If the second worker finishes first, how does your search tool still produce the same file as a single pass over the log?",
    chapters: {
      first_program: "Follow a function call from its arguments to its return value, then unpack two numbers from a byte.",
      route_patterns: "Choose a route with match and stop a loop at the first alarm.",
      dock_contract: "Read a function signature and use the caller’s promise to prove that your arithmetic is safe.",
      byte_math: "Choose a library method based on what should happen when the sum exceeds 255.",
      collection_api: "Read an element safely and reduce several readings to one peak.",
      dock_borrow: "Use a mutable reference to update inventory and give the caller an accurate receipt.",
      text_results: "Decode UTF-8 and handle invalid numbers without losing a legitimate zero.",
      record_types: "Model parcels and commands with structs and enums, then use trait bounds in a generic helper.",
      progress_measure: "Identify what gets smaller in a loop or a recursive call.",
      trip_math: "Use division and remainder to plan trips and fill the last pallet.",
      iterator_tools: "Compose lazy iterator adapters and compare neighboring readings.",
      ordered_data: "Select a median, search for a boundary and rank a reading in a sorted copy.",
      map_set: "Choose a collection for lookup, nesting, arrival order or priority.",
      admission_policy: "Combine dispatch and admission in a controller that preserves capacity across shifts.",
      file_api: "Distinguish a missing journal from an empty one and write valid readings to a binary file.",
      datagrams: "Receive a UDP beacon and build a TCP service that replies only to complete requests.",
      thread_lifecycle: "Decide what each thread can own or borrow and combine independent results after a join.",
      shared_state: "Protect a complete update, publish an atomic maximum and shut down a channel.",
      merge_design: "Choose the information each worker sends and restore zone order after both workers finish.",
      async_control: "Poll a ready future, then trace a countdown across multiple suspensions.",
      retry_policy: "Fit retries into a time budget and resume a waiting task when its waker signals.",
      line_match: "Search a file on two threads and preserve the order of the matching lines.",
    },
  },
  python: {
    hook: "Learn Python and its standard library by writing the small tools a backend engineer writes every week.",
    journey: "Start with your first script, then control flow, collections, functions and classes. Add types and pattern matching, generators, the standard library, and data structures and algorithms. Parse text, recover a binary log and query SQLite. Then run work concurrently, test and debug it, and make it fast. Finish with a build tool that orders targets, skips what hasn't changed and runs the rest in parallel.",
    reflect: "Which of your solutions would still be correct and fast with a hundred times the input, and which test shows it?",
    chapters: {
      py_first: "Use functions, integers and f-strings to bill API calls and format byte counts.",
      py_strings: "Use loops, slicing and string methods to track a pool and parse duration strings.",
      py_collections: "Use lists, dicts, sets and sort keys to index documents, rank results and merge outage windows.",
      py_functions: "Use closures, dispatch tables and decorators to build a transform pipeline, retry failed calls and cache results for a while.",
      py_classes: "Use classes, ordering methods and context managers to sort versions, build a rate limiter and roll back failed transactions.",
      py_types: "Use type hints, match, dataclass fields and descriptors to decode webhooks, load typed configuration and validate settings.",
      py_generators: "Use generators and itertools to batch input, stop early and merge sorted log streams lazily.",
      py_stdlib: "Use Counter, defaultdict, heapq, bisect and Decimal to count, bucket, sessionize and split a bill exactly.",
      py_structures: "Use deque, heapq, bisect, OrderedDict and dynamic programming for sliding maxima, an LRU cache, a running median, routes and spelling suggestions.",
      py_parsing: "Use json, datetime, csv and re to flatten configs, count events across time zones and parse quoted fields and log lines.",
      py_files: "Use temporary files, seek, bytearray and struct to replace a file safely, show its last lines, split a stream and recover a damaged log.",
      py_sqlite: "Use parameters, transactions, upserts and joins to count visits and report the last good deploy.",
      py_concurrency: "Use threads, coroutines and futures to run a worker pool, crawl, hedge requests, share one call between many callers and batch requests.",
      py_testing: "Use modules, assert-based tests and a debugger to catch five broken implementations and fix five bugs in one report.",
      py_profiling: "Use a profiler and compact arrays to speed up a slow report and store a time series in little memory.",
      py_project: "Order a build graph, compute content keys to skip unchanged targets, and run the rest in parallel.",
    },
  },
  rust: {
    hook: "Learn Rust by writing programs with the standard library, from an integer calculator to a line search tool.",
    journey: "Start with expressions, ownership, strings and collections. Read compiler diagnostics, test a library through its public API and build a word counter. Implement your own iterators, macros and futures. Read binary data and coordinate workers through channels.",
    reflect: "How would you test a search that matches the last line of a file and then fails while flushing its output?",
    chapters: {
      rust_program: "Compile a small program, read its types and calculate with signed integers and floating-point numbers.",
      rust_branches: "Use boolean expressions and patterns to select a branch, then repeat work with ranges and loops.",
      ownership: "Follow a value through a move, edit part of an array by reference and resize a vector.",
      rust_text: "Build owned text, borrow substrings and distinguish byte offsets from character positions.",
      rust_structs: "Define types with named fields and variants. Make absence and failure explicit in a function signature.",
      rust_iterators: "Transform a sequence, count words and choose a collection by the operations you need.",
      rust_lifetimes: "Write functions over several types, return borrowed data and implement standard traits.",
      rust_modules: "Organize a small crate, test its public functions and handle file paths without splitting strings by hand.",
      rust_pointers: "Compare shared ownership with borrowing. Use scoped workers to read slices and channels to transfer owned values.",
      rust_reader: "Write a reusable text counter, test it with in-memory input and connect it to a file or standard input.",
      borrow_or_own: "Return text without unnecessary copies and move values out of a borrowed struct without leaving a hole.",
      closure_bounds: "Choose a closure bound and implement an iterator that yields borrowed pieces of its input.",
      range_queries: "Find boundaries in sorted data, ask a tree for neighboring keys and keep a bounded heap.",
      rust_conversions: "Define which conversions can fail and preserve the underlying error when you add context.",
      array_sizes: "Use the type system to enforce array dimensions and restrict which methods are available at each stage.",
      macro_syntax: "Read macro patterns, expand repetitions and test that an expression is evaluated exactly once.",
      byte_order: "Read and write fixed-width integers, seek inside a buffer and distinguish end of input from a truncated record.",
      rust_time: "Measure elapsed time, calculate deadlines and run a program with explicit arguments.",
      socket_addresses: "Parse numeric endpoints and exchange messages using the same Read and Write traits as files.",
      rust_channels: "Send results from several workers to one receiver, handle channel shutdown and count events across threads.",
      rust_await: "Follow an async function through suspension and resumption, then implement and test a Future with the standard library.",
      line_endings: "Build a command-line search program with numbered matches, bounded output buffering and tests for read and write failures.",
    },
  },
  cpp: {
    hook: "Learn C++ from your first program to modern, fast and safe code, by writing the parts of real services.",
    journey: "Start with syntax, types, control flow and functions. Build, test and debug with CMake and gdb. Work with strings, pointers and your own classes, then the standard containers and algorithms, graphs and other data structures, and advanced algorithms. Learn ownership, polymorphism, templates and iterators, files and time, exceptions, threads, atomics, thread pools and coroutines, bits and compile-time code, and what each standard from C++14 to C++26 added. Build a crash-safe key-value store, and finish with a price-time-priority order book.",
    reflect: "Which mistakes did the compiler catch, which needed a sanitizer, and which only a test with the right input?",
    chapters: {
      cpp_program: "Compile programs and use types, arithmetic, branches and loops to count pages, classify HTTP statuses and check card numbers.",
      cpp_basics: "Pass values and references to functions and validate ports.",
      cpp_headers: "Split a program into files, build and test it with CMake, write a test that catches eight planted bugs, and find a wrong average with a debugger.",
      cpp_strings: "Search, split and format std::string to format durations, read URL parameters and wrap text.",
      cpp_pointers: "Use arrays, pointers and strides to rotate a buffer and move tiles in a grid, and read a sanitizer report to fix an out-of-bounds write.",
      cpp_classes: "Write classes that keep an invariant and overload operators to build a rate limiter and order versions.",
      cpp_containers: "Use vector, unordered_map, priority_queue and list to dedupe ids, rank words, keep the top k and build an LRU cache. Hash your own types and fix a dangling reference.",
      cpp_algorithms: "Use standard algorithms, binary search, prefix sums and lambdas to filter, merge, rank and summarize.",
      cpp_graphs: "Use adjacency lists, BFS, union-find and Fenwick trees to count hops through a service mesh, track replica groups and sum counters that change.",
      cpp_dijkstra: "Use Dijkstra, topological sort, dynamic programming and binary search on the answer to route backups, plan deploys, price diffs and split a model into stages. Find a pattern in a log in linear time.",
      cpp_lifetimes: "Use RAII, smart pointers and move semantics to build a trie, own buffers, keep move-only orders in a ring buffer and write a vector with inline storage.",
      cpp_inheritance: "Use virtual functions, std::variant and std::function to evaluate alert rules, replay a ledger and build an event bus. Fix a missing virtual destructor.",
      cpp17_views: "Use optional, string_view and from_chars to parse integers and FIX messages without copying, and know when a view dangles.",
      cpp_templates: "Use templates, concepts, ranges and your own iterators to write a generic summary and max_by, turn any value into JSON, compute a rolling VWAP and batch rows.",
      cpp_files: "Read files and streams and use chrono to summarize a CSV log, read the end of a 16 GB log and split activity into sessions.",
      cpp_exceptions: "Throw and catch exceptions to reject a bad config, apply settings all or nothing, and return typed errors with std::expected.",
      cpp_scanner: "Build a small database: parse quoted commands, decode a damaged binary log, and keep the data in a file that survives crashes and stays small.",
      cpp20_workers: "Use threads, condition variables and atomics to build a blocking queue, count in parallel and pass ticks through a lock-free ring. Read a race report and fix the race.",
      cpp_futures: "Use futures, packaged tasks, stop tokens, semaphores and coroutines to build a thread pool, cap concurrent calls and write a lazy generator.",
      cpp_bits: "Use bit operations and constexpr to allocate slots from a bitmap and build a CRC-32 table at compile time. Give a request its own memory arena.",
      cpp14: "Use generic lambdas, fold expressions, if constexpr and operator<=> to format CSV rows from any arguments and order endpoints case-insensitively. Tour C++23.",
      cpp26_pack: "Use pack indexing and contracts on a new compiler, and check support feature by feature.",
      book_design: "Use map, list and an id index to match orders by price and time with O(log n) cancels.",
    },
  },
  "chip-design": {
    hook: "Design a digital counter from transistors and logic gates through registers and physical layout.",
    journey: "Model each stage, verify the counter in simulation and use timing and energy measurements to compare layouts.",
    reflect: "What should a saturating two-bit counter report after four pulses, and how would you verify it at the maximum clock rate?",
    chapters: {
      first_bit: "Encode a count in two bits and use voltage thresholds to check whether each bit can be read reliably.",
      inverter: "Trace a transistor switching in an inverter and calculate the delay and energy of each transition.",
      nand: "Combine logic gates to increment a counter and prevent it from wrapping at its maximum value.",
      clock_edges: "Store the count in a register and test the priority of reset and increment at a clock edge.",
      timing: "Check setup and hold times to determine whether the register captures each update reliably.",
      physical_design: "Compare layouts against timing and energy limits before choosing a design.",
    },
  },
  "digital-design": {
    hook: "Build and verify a pipelined eight-bit floating-point multiplier.",
    journey: "Encode operands, calculate the product and round it to the target format. Test that the pipeline preserves each result when the receiver pauses.",
    reflect: "How would you convince a reviewer that every product rounds correctly and every accepted pair produces exactly one result?",
    chapters: {
      first_product: "Decode an eight-bit floating-point value and determine which products the format can represent exactly.",
      partial_products: "Combine partial products and calculate the exponent of the result.",
      normalize: "Normalize the product, choose which bits to retain and apply the rounding rule to halfway cases.",
      pipeline_cut: "Split the multiplication into pipeline stages and compare throughput with latency.",
      handshake: "Trace the ready and valid signals to determine when a pipeline stage must hold its current value.",
      oracle: "Check all input pairs against a reference model, then test for lost or duplicated results under backpressure.",
    },
  },
  "memory-systems": {
    hook: "Model a memory hierarchy and connect a SystemVerilog cache to a RISC-V processor.",
    journey: "Start with byte-addressable memory in Python. Compare cache designs by tracing hits, misses, writebacks and pipeline stalls.",
    reflect: "Which measurement would make you choose a different cache, and what would your current tests miss?",
    chapters: {
      first_miss: "Trace CPU loads from RAM and implement byte-addressable memory in Python.",
      hierarchy: "Read a cell, open a DRAM row and route every legal address through your own decoder.",
      address_map: "Turn a block number into a hardware lookup. Verify a cache that can fetch and hold a complete line.",
      conflicts: "Measure how adding a second cache way changes conflict misses.",
      stored_sum: "Trace a store through the cache and verify that a dirty line reaches RAM on writeback.",
      amat: "Reconcile service time, pipeline clocks and bandwidth. Turn the Python model into a cycle trace.",
      handshake: "Translate a request into a sequence of clocked transfers and verify the controller with a supplied processor.",
      freeze: "Make the real pipeline wait, resume and retire exactly once. Compare its behavior with your model.",
      flush: "Test address translation, cache ownership and memory ordering by inspecting traces of individual accesses.",
      transactions: "Map simultaneous requests onto lines and banks. Use your own measurements to choose a design.",
    },
  },
  "computer-architecture": {
    hook: "Build a pipelined RISC-V processor and check its behavior against an instruction trace.",
    journey: "Decode instructions, implement a datapath and handle data hazards and branches. Compare the SystemVerilog implementation with the reference model cycle by cycle.",
    reflect: "Which instruction trace would reveal an incorrect intermediate result even if the final sum were correct?",
    chapters: {
      first_loop: "Trace changes to the program counter and registers after each instruction in a RISC-V loop.",
      formats: "Decode register numbers, constants and branch destinations from instruction words.",
      datapath: "Trace how the datapath selects operands, writes a result and updates the program counter.",
      pipeline: "Identify dependencies between overlapping instructions and decide when to forward a value or stall.",
      redirect: "A taken branch leaves younger instructions on the wrong path. Cancel their effects and find the first place the CPU diverges from your reference.",
      schedule: "Count the cycles spent waiting or recovering. Would a different instruction order save more time than a faster clock?",
      rtl_bridge: "Test the processor against a reference trace, inject a fault and identify the first incorrect cycle.",
    },
  },
  "distributed-gpu": {
    hook: "Learn how distributed PyTorch workers exchange data, synchronize gradients and split model computations.",
    journey: "Simulate communication on a CPU, then compare multi-process training and attention with a single-worker reference.",
    reflect: "If one worker gets fewer examples, which numbers still need to cross the network for everyone to agree with the single-worker result?",
    chapters: {
      dist_intro: "Split a batch between workers and use local counts to compute global accuracy.",
      dist_collectives: "Compare collective operations by tracking which ranks contribute values and which ranks receive results.",
      rank_groups: "Identify mismatched collective calls by tracing process groups and call order in Python.",
      gradient_study: "Weight gradients by sample count so uneven batches give the same update as a single worker.",
      model_study: "Split a layer across workers and combine the partial outputs for a single token.",
      process_basics: "Initialize a PyTorch process group and run collectives using each process’s local data.",
      dist_training_study: "Trace gradient synchronization and identify where communication can overlap computation.",
      dist_layout: "Shard vocabulary and optimizer state across workers and identify which results require communication.",
      dist_link_study: "Which would you change first, the algorithm, the rank placement or the bucket size? Use timings and memory budgets to test your choice.",
      dist_attention_study: "One query needs keys from every worker. Pass blocks around a ring and check the result and its gradients against a single calculation.",
      dist_transformer_study: "Build a decoder, train on text and measure the cost of each update. Can a new group of workers recover your model after an interrupted save?",
      torchrun_lab: "Launch a process per worker with torchrun and compare each rank’s result with a reference.",
    },
  },
  "flash-attention": {
    hook: "Compute attention in tiles and track the memory saved by avoiding a full matrix of scores.",
    journey: "Implement online softmax in Python and compare how FlashAttention versions schedule work, rescale results and move data.",
    reflect: "A late tile contains the largest score. What must change about the work you’ve already done, and what can you keep?",
    chapters: {
      attention_basics: "Calculate one attention row by hand and measure how score storage grows with sequence length.",
      version_map: "Update a running softmax when a new tile contains a larger maximum score.",
      tile_bounds: "Assign query rows to programs and mask the final partial tile.",
      overlap_dependency: "Identify which operations on adjacent tiles can overlap without breaking data dependencies.",
      scale_boundary: "Determine when skipping a rescaling step changes the accumulated attention result.",
      kernel_lab: "Put the versions side by side. Predict which change will matter on a particular GPU before comparing timings.",
      fp16_tiles: "Keep the inputs fixed and change the schedule. Does the same choice pay off on Hopper and Blackwell?",
      kv_shard_cost: "Estimate memory use and network traffic per token when the key-value cache is split across workers.",
      shard_merge_triton: "Merge attention results from multiple GPUs using each shard’s normalization statistics.",
    },
  },
  "flash-kernels": {
    hook: "Implement and benchmark tiled attention kernels in Triton or CUDA.",
    journey: "Design a compact record of each row, reconstruct tiles in Triton or CUDA and benchmark the trade between recomputing values and moving them through memory.",
    reflect: "Which values would you save for the backward pass, and how would you measure whether that choice paid off?",
    chapters: {
      forward: "Save the row statistics needed to reconstruct attention weights during the backward pass.",
      fa1: "With a reference result in hand, change one part of the forward schedule at a time and watch the timings.",
      fp16_tiles: "Move the same inputs onto different GPUs. Which scheduling decisions survive the change in hardware?",
      shard_merge_triton: "Merge partial attention results from multiple GPUs and compare them with full-sequence attention.",
    },
  },
  "quantum-computing": {
    hook: "Simulate quantum circuits, predict measurement outcomes and evaluate claims of computational speedup.",
    journey: "Work from qubits and interference to error correction and phase estimation. Use a molecular energy calculation to compare quantum and classical methods.",
    reflect: "What is the strongest claim the measurements support, and which assumption about errors or the classical comparison could overturn it?",
    chapters: {
      quantum_start: "Compare two molecular configurations with a simple energy model and test the calculation in a quantum circuit simulator.",
      quantum_intro: "Compare two-qubit measurement correlations in different bases to test for entanglement.",
      symplectic_checks: "The device reports an error syndrome. How much can a decoder infer about what went wrong without reading the encoded state?",
      phase_kickback: "Use interference to estimate a phase and calculate how often the estimate falls outside a tolerance.",
      two_level_model: "Turn phase into energy for a two-level system. Could two different energies have left the same measurement record?",
      block_encoding: "Estimate the gate count for a quantum chemistry calculation and evaluate the proposed speedup.",
      first_shot: "Compare predicted single-qubit probabilities with frequencies from repeated measurements.",
      interference: "Changing a sign can leave the first measurement unchanged. Add another gate and see when the difference becomes visible.",
      bell_pair: "Design a measurement that distinguishes an entangled pair from two bits of shared randomness.",
      grover_search: "Hide one marked string among four. Use interference to favor it and see what happens if you keep going for another round.",
      error_checks: "An unexpected outcome appears. Decide whether more samples would settle the question or the circuit itself needs attention.",
      time_to_answer: "Include failed runs and retries when comparing the time required to reach a target confidence level.",
    },
  },
  "usaaio-round-1": {
    hook: "Prepare for USAAIO Round 1 with Python, NumPy, probability and introductory machine learning.",
    journey: "Work through a calculation in Colab, implement a classifier and trace how a neural network turns pixels into scores.",
    reflect: "How would you reproduce a misclassification and isolate whether the error came from the data, the code or the model?",
    chapters: {
      start_here: "Write a reproducible Colab solution that connects a formula, an implementation and a prediction.",
      math_lesson: "Before trusting a cell’s output, work through a small calculation by hand. Which quantities control the prediction?",
      coding_lesson: "Convert tabular examples into NumPy arrays and check that each prediction aligns with its label.",
      ml_lesson: "Choose a data split and an evaluation metric for comparing two classifiers.",
      torch_lesson: "Let the model learn from its errors. Follow one batch through PyTorch and identify the numbers that change after an update.",
      network_lesson: "Open up the network and trace a mistake backward. Which weights contributed to it?",
      cnn_lesson: "Apply a convolution filter to an image and trace how local features contribute to a prediction.",
    },
  },
  "usaaio-round-2": {
    hook: "Prepare for USAAIO Round 2 by evaluating experiments and implementing models for text, graphs and images.",
    journey: "Establish a reproducible baseline, trace gradients through a training step and compare models using metrics suited to the task.",
    reflect: "What would you record so a second team could reproduce the result and challenge your explanation for the gain?",
    chapters: {
      audit: "Check that the data split, metric and training procedure support a reproducible comparison.",
      ridge: "Fit a regression baseline and measure how regularization affects its predictions.",
      backward: "If the result changes during training, trace a single update and look for the first gradient that surprises you.",
      attention: "Trace how attention weights or graph neighbors affect a single prediction.",
      tokens: "Compare tokenizations of the same sentence and trace how token IDs map to embeddings.",
      boxes: "Define a match between predicted and reference bounding boxes before calculating detection scores.",
      latent: "Compare generative models by their training objectives and evaluate more than one generated sample.",
    },
  },
  algo: {
    hook: "Choose data structures and algorithms by comparing their running time, memory use and accuracy.",
    journey: "Start with interval sweeps and sliding windows. Practice graph algorithms, dynamic programming and range queries, then estimate statistics from streams.",
    reflect: "Which results can you compute exactly in one pass over a stream, and when would you trade accuracy for lower memory use?",
    chapters: {
      sweep_lesson: "Sort interval endpoints and sweep through them to measure overlap without comparing every pair.",
      windows_lesson: "Maintain a sliding window by updating its state as elements enter and leave.",
      prefix_lesson: "Precompute prefix sums to answer repeated range queries efficiently.",
      monotonic_lesson: "Use a monotonic deque to keep track of candidates for a sliding maximum.",
      search_lesson: "Use binary search on a feasibility condition to find the minimum capacity that meets a deadline.",
      heaps_lesson: "Maintain a top-k set or a running percentile with heaps as new values arrive.",
      greedy_lesson: "Choose a greedy scheduling rule and prove why its first choice preserves an optimal solution.",
      hashing_lesson: "Use hashing for fast lookups and implement cache eviction and prefix reuse.",
      backtracking_lesson: "Explore candidate solutions recursively and prune partial assignments that cannot lead to a valid solution.",
      graphs_lesson: "Represent dependencies as a graph and use traversals to find paths or valid schedules.",
      dp_lesson: "Define a state and recurrence, then reuse solutions to overlapping subproblems.",
      dc_lesson: "Use partitioning to select an element by rank and analyze the work in each recursive step.",
      paths_lesson: "Compare shortest-path algorithms and check how negative edge weights affect correctness.",
      dfs_lesson: "Use depth-first search to identify strongly connected components and bridges.",
      flows_lesson: "Use augmenting paths to improve a matching by revising earlier assignments.",
      trees_lesson: "Preprocess a tree to answer ancestor and path queries efficiently.",
      ranges_lesson: "Build an index that supports both range queries and updates to individual values.",
      strings_lesson: "Compare indexing a collection of patterns with indexing the text to be searched.",
      adv_strings_lesson: "Repeated fragments give away structure. Reuse earlier character comparisons to find periods, palindromes and common substrings.",
      adv_techniques_lesson: "Decompose tree paths into ranges and reorder offline queries to reuse computations.",
      sketches_lesson: "Use a streaming sketch to estimate statistics in one pass and compare memory use with accuracy.",
    },
  },
  consensus: {
    hook: "Study how Raft reaches agreement through quorums, leader elections and log replication.",
    journey: "Simulate lost messages, split votes and leader changes, then check which committed writes must survive recovery.",
    reflect: "Which evidence lets a recovering node reject an obsolete history? Could every client still explain its results with one sequence of operations?",
    chapters: {
      faults_lesson: "Use quorum overlap to reason about agreement when a node may be slow, disconnected or offline.",
      election_lesson: "Trace a split vote and test how election timeouts allow a Raft cluster to choose a leader.",
      log_lesson: "Reconcile divergent logs after a leader change and verify that committed entries survive.",
    },
  },
  slo: {
    hook: "Measure tail latency and test how queues, retries and batching affect service-level objectives.",
    journey: "Trace a request across multiple services, control overload and schedule language model inference against latency targets.",
    reflect: "If the slowest requests got faster because you rejected more traffic, would you call that a recovery? Which numbers would settle it?",
    chapters: {
      tail_lesson: "Calculate how waiting for several parallel requests affects the probability of a slow response.",
      overload_lesson: "Model retry amplification and compare backoff with admission control under overload.",
      serving_lesson: "Schedule prompt processing and token generation in batches while meeting latency targets.",
    },
  },
  terminal: {
    last: "batch_scheduler",
    hook: "Practice diagnosing failures, fixing bugs and verifying changes in a terminal.",
    journey: "Analyze logs, reproduce a failing case, review a patch and calculate latency metrics from raw data.",
    reflect: "What command, failing case and recovery signal would you leave for the next person on call?",
    chapters: {
      log_report: "Extract the required metrics from an access log with a repeatable shell command.",
      fix_rate_limiter: "Write a failing case that reproduces a rate-limiting bug, then verify the fix.",
      review_batching_pr: "Review a batching change for edge cases and identify an input that exposes a defect.",
      fleet_latency_p99: "Calculate the fleet-wide 99th percentile from the underlying latency data.",
      kv_cache_planner: "Estimate key-value cache capacity and check memory limits against the workload.",
    },
  },
  teams: {
    last: "gateway_retry_storm",
    hook: "Practice coordinating changes across modules and testing their combined behavior.",
    journey: "Divide a debugging task, agree on interface requirements and verify the integrated fix with an end-to-end test.",
    reflect: "Which failure could slip through every local test? Describe the shared check you’d ask the team to keep.",
    chapters: {
      inference_slo: "Trace an inference request across service boundaries to identify which steps contribute to missed deadlines.",
      prefix_cache_serving: "Check that workers reuse the correct cached prefixes and preserve serving behavior across interruptions.",
    },
  },
  "terminal-bench": {
    last: "tb_multi_source_data_merger",
    hook: "Solve offline terminal tasks in data recovery, programming and data integration.",
    journey: "Derive checks from each task’s requirements and verify your output in a fresh workspace.",
    reflect: "Which result looked convincing first, and what independent check could have proved it wrong?",
    chapters: {
      tb_sqlite_db_truncate: "Recover records from a truncated SQLite database and check the recovered data for completeness.",
    },
  },
  "pytorch-numpy": {
    hook: "Learn NumPy array operations and PyTorch tensor programming, from indexing and strides to distributed training.",
    journey: "Predict shapes and memory sharing, trace gradients through a training step and measure the effects of precision and compilation.",
    reflect: "Two training runs disagree after a change in layout, precision or worker count. Which intermediate values would you compare first?",
    chapters: {
      arrays_lesson: "Use shape and strides to locate an element in memory and determine whether a transpose shares its storage.",
      broadcasting_lesson: "Align array dimensions by hand to predict the shape of a broadcast operation.",
      indexing_lesson: "Trace advanced indexing and check how repeated destination indices affect an update.",
      autograd_lesson: "Follow a computation graph backward and add the gradient contributions from each path.",
      training_loop_lesson: "Trace one batch through prediction, loss calculation, backpropagation and a parameter update.",
      numerics_lesson: "Compare rounding error and runtime for alternative tensor expressions.",
      idioms_lesson: "Use indexing and reductions to build row histograms, locate sequence boundaries and compute masked statistics.",
      autograd_internals_lesson: "Open the backward engine. Decide what it must remember from the forward pass and what it can afford to recompute.",
      mixed_precision_lesson: "Trace how floating-point precision affects small gradients and parameter updates.",
      compile_lesson: "Identify which changes in a batch invalidate compiler assumptions and trigger recompilation.",
      data_loading_lesson: "Inspect how data workers sample and assemble batches and check for duplicated examples.",
      token_project: "Train a token classifier on uneven batches, check the update against a full batch and reproduce the next step after a restart.",
      ddp_lesson: "Split the batch across devices. When can workers start sharing gradients, and how much communication can another calculation hide?",
    },
  },
  "ml-fundamentals": {
    hook: "Train, evaluate and compare models, and know how far to trust the result.",
    journey: "Run a short program in every lesson, then write the lab behind it: features without the future, alert thresholds, boosted splits, calibration, A/B tests and a training loop with six bugs.",
    reflect: "What would make you withdraw your recommendation even if the classifier still had the best test score?",
    chapters: {
      what_learning_means: "Compare models on validation data, put an error bar on the comparison and keep one set of rows for the final score.",
      linear_models_lesson: "Fit rent, broken sensors and churn. The loss and the penalty decide which mistakes the model works to avoid.",
      evaluation_lesson: "Turn scores into actions. A review team has limited time, and every missed fraud has a price.",
      leakage_lesson: "Get 97% accuracy on random labels, find out why, then build features that use only what was known at the time.",
      trees_optimization_lesson: "Score splits the way XGBoost does, including the rows with missing values.",
      unsupervised_lesson: "Cluster customers, decode a day of GPS and find delivery hotspots without a single label.",
      statistics_lesson: "Check whether 90% confidence means right nine times out of ten, and repair it when it does not.",
      experiments_lesson: "Decide whether a better score or click rate is real, and get more certainty from the same users.",
      dynamics_lesson: "Predict when training diverges, find six bugs in a training loop and estimate how large a batch is worth it.",
      deep_learning_lesson: "Backpropagate by hand once, then see what normalization, architecture and extra parameters change.",
      decision_report_lesson: "Take raw scores to a recommendation with a threshold, a saving in dollars and an interval.",
      breadth_round_lesson: "Practice short, layered answers to the questions a breadth round asks.",
    },
  },
  "ml-coding": {
    hook: "Implement machine learning algorithms in Python and NumPy for coding interviews.",
    journey: "Derive a small example by hand, implement the calculation and test its edge cases. Combine these operations in a decoder, a training loop and a search engine.",
    reflect: "Which tiny example would you run first to catch a wrong axis, a leaked label or an unstable calculation in the finished system?",
    chapters: {
      ml_coding_round_lesson: "Predict the output shape, compute a loss and verify a parameter update on one example.",
      ml_coding_data_lesson: "Check the data split, preprocessing and evaluation metric for leakage or bias.",
      ml_coding_lm_lesson: "Implement attention and align each token prediction with its target position.",
      ml_coding_genai_lesson: "Implement operations used to adapt pretrained models to a task or preference.",
      ml_coding_agents_lesson: "Validate tool arguments and define when an agent should stop retrying a failed action.",
      autograd_lesson: "Go underneath the training API. Reconstruct the backward pass and check the gradient against a small numerical change.",
      transformer_np_lesson: "Assemble a decoder in NumPy and verify that causal masking prevents access to future tokens.",
      retrieval_lesson: "Compare which documents each retrieval and ranking step selects for a query.",
      ml_capstone_lesson: "Bring the pieces together. Trace a complete prediction, update or search request and test where one component hands its result to the next.",
    },
  },
  "ml-system-design": {
    hook: "Practice designing and evaluating ML systems for recommendations, search and language model applications.",
    journey: "Translate requirements into metrics, estimate capacity and defend choices about data, serving and rollout in a design interview.",
    reflect: "How would you decide whether to launch a new ranking model if watch time improved but user retention fell?",
    chapters: {
      mlsd_round_lesson: "Turn a product requirement into a prediction task, a measurable objective and a set of constraints.",
      mlsd_numbers_lesson: "Size the traffic, storage and time available per request. Which designs can you rule out before drawing them?",
      mlsd_data_lesson: "Work backward from the prediction to the training example. Make sure every feature could have existed when the viewer opened the app.",
      mlsd_ranking_lesson: "Select candidates for ranking under a latency budget and estimate how many items the ranker can score.",
      mlsd_eval_lesson: "Design a rollout that tests whether an offline improvement in ranking also improves user outcomes.",
      mlsd_llm_serving_lesson: "Estimate the latency and cost of serving a chat response as prompt and output lengths change.",
      mlsd_rag_lesson: "Trace a document through ingestion, retrieval and generation to diagnose an incorrect citation.",
      worked_video_feed: "Compare the requirements and architectures of a recommendation feed and a chat service.",
      recsys_deep_lesson: "Evaluate retrieval and exploration strategies for recommending items with no interaction history.",
      search_ads_lesson: "Balance query relevance and advertiser incentives when ranking search results.",
      streaming_lesson: "Handle late events in streaming features and reproduce the same feature values during training.",
      experiments_deep_lesson: "Choose an experimental unit and analysis method when recommendations affect multiple participants.",
      production_deep_lesson: "Demand spikes and a dependency slows down. Decide what the service can simplify while protecting users and controlling cost.",
      capstone_mlsd_lesson: "Take your design through review. Build a small recommender, estimate capacity and find the weakest assumption in a proposed system.",
      mlsd_checklist_lesson: "Rehearse clarifying questions and summarize the design choices and assumptions that matter most.",
    },
  },
  "llm-fundamentals": {
    hook: "Study how transformers process tokens, how training changes model behavior and how inference systems serve requests.",
    journey: "Estimate compute and memory requirements, compare adaptation methods and evaluate retrieval and generation quality.",
    reflect: "What evidence would separate a failure to retrieve the document from a failure to use it? How much time can your fix add to each reply?",
    chapters: {
      transformer_block_lesson: "Trace a token through normalization, attention and the feed-forward layers of a transformer block.",
      positions_kv_lesson: "Track token positions and calculate the memory required to cache keys and values across decoding steps.",
      moe_tokens_scaling_lesson: "Estimate training work from token counts and the number of active experts per token.",
      post_training_lesson: "Compare training signals from demonstrations, preferences and verifiable outcomes.",
      peft_lesson: "Choose which parameters to update during fine-tuning and estimate the memory required.",
      inference_decoding_lesson: "Hold the weights fixed and ask again. Explore how the prompt, precision and token choices alter the answer.",
      llm_evaluation_lesson: "Evaluate retrieval and generation separately to locate the source of an unsupported answer.",
      multimodal_lesson: "Trace how image features enter a language model and compare image understanding with image generation.",
      llm_arithmetic_lesson: "Put numbers behind the design. Estimate the training time, memory and cost of one more token.",
      distributed_lesson: "Partition training work across GPUs and identify the data that workers need to exchange.",
      serving_lesson: "Requests arrive together. Track the queue and cache to explain why one user waits longer for the first word.",
      inference_code_lesson: "Build small pieces of the serving engine so you can test a decoding or batching decision on a concrete request.",
      rl_lesson: "Compute how different rewards for candidate responses affect the training update.",
      systems_eval_lesson: "Give the assistant tools and documents. Follow a failed task far enough to separate a search error from a bad action.",
      diffusion_lesson: "Revisit images through the training objective. Trace how a model learns to recover structure from a noisy input.",
      llm_design_lesson: "Plan a model’s training budget, adaptation strategy, serving capacity and evaluation procedure.",
    },
  },
  llm: {
    hook: "Implement transformer layers, attention and decoding in PyTorch and benchmark them on a GPU.",
    journey: "Compare outputs with a reference, cache intermediate values between tokens and measure the effect on runtime.",
    reflect: "For a long conversation, which intermediate values would you reuse, and which benchmark would tell you if the change helped?",
    chapters: {
      llm_blocks_lesson: "Trace tensor shapes through normalization and gating and identify intermediate memory transfers.",
      llm_attention_lesson: "Implement attention and cache keys and values for reuse in subsequent decoding steps.",
      llm_decoding_lesson: "Many continuations are possible. Filter or verify candidate tokens, then trace how rewards for whole replies can influence later training.",
    },
  },
  "gpu-interview": {
    hook: "Practice explaining GPU execution, estimating kernel performance and diagnosing bottlenecks in interviews.",
    journey: "Trace a warp, calculate memory traffic and test a performance hypothesis before tackling a training or inference design question.",
    reflect: "Give a one-minute diagnosis of a slow kernel. Which measurement would make you abandon your first explanation?",
    chapters: {
      how_interviews_work: "Plan how to present a coding solution and support a performance estimate in a GPU interview.",
      execution_model_lesson: "Trace neighboring threads through a branch to identify warp divergence.",
      memory_patterns_lesson: "Draw the addresses accessed by a warp and calculate the resulting memory traffic.",
      roofline_lesson: "Use those bytes and operations to set a lower bound on runtime. How much room for improvement does the reported timing leave?",
      block_reduce_fill: "Turn the estimate into an algorithm. Simulate how threads combine partial results before you suggest a faster kernel.",
      precision_lesson: "Compare memory savings with rounding error when converting to a lower-precision format.",
      parallelism_lesson: "Estimate per-device training memory and communication costs for a distributed model.",
      serving_lesson: "Separate the cost of processing a prompt from the cost of generating each new token.",
      deep_dive_lesson: "Defend a kernel optimization with profiler measurements and explain how to test your diagnosis.",
    },
  },
  cuda: {
    hook: "Learn CUDA programming through thread indexing, memory access, synchronization and performance analysis.",
    journey: "Write kernels, estimate their runtime and use profiling tools to test optimizations on real workloads.",
    reflect: "Which change actually shortened the workload? Point to the timing, the correctness check and the new bottleneck.",
    chapters: {
      model_lesson: "Compute a global thread index and check bounds when the input length is not a multiple of the block size.",
      execution_lesson: "Trace how threads in a warp execute divergent branches.",
      memory_lesson: "Map thread addresses to memory transactions to evaluate coalescing.",
      shared_lesson: "Stage a tile in shared memory and check its access pattern for bank conflicts.",
      patterns_lesson: "Coordinate contributions from multiple threads in a reduction, a scan and a histogram.",
      performance_lesson: "Predict the time from the work and bytes involved. Compare the estimate with a profile and account for the gap.",
      architectures_lesson: "Compare tile shapes and numerical formats for matrix operations on different GPU architectures.",
      libraries_lesson: "Check whether an existing CUDA library operation supports the required data layout.",
      capstone_lesson: "Take a first pass at tuning a whole kernel. Choose a baseline, change one thing and explain the result.",
      access_lesson: "Analyze alignment, caching and shared memory access to explain unexpected memory traffic.",
      warp_lesson: "Let the lanes exchange values directly. Work out which threads are still participating when the group reaches the exchange.",
      scale_lesson: "Combine block-level scans into a prefix sum over a large array.",
      gemm_lesson: "Choose matrix tiles by balancing work per thread against register and shared memory use.",
      hopper_lesson: "Synchronize asynchronous data transfers and matrix operations so that each stage uses a complete tile.",
      async_lesson: "Trace which memory transfers and kernels can overlap on one or more devices.",
      tuning_lesson: "Use a profiler counter to predict and measure the effect of a specific kernel change.",
      toolchain_lesson: "Inspect compiler output and check a kernel for memory errors and data races.",
      libcode_lesson: "Call the libraries from code. Follow the workspace, layout and precision choices that determine whether the comparison is fair.",
      projects_lesson: "Take softmax, LayerNorm and attention from an initial implementation to a result you can compare against a baseline.",
      nsys_lesson: "Collect a timeline on your own GPU. Follow one slow stretch from the host program down to a kernel.",
      rubin_lesson: "Check binary compatibility, numerical precision and resource sharing when moving workloads to Rubin.",
      batch_lesson: "Repeated requests follow similar steps. Batch copies and replay a pipeline while keeping each request’s dependencies intact.",
      tile_peers: "Follow the last pieces of a decoder request across GPUs. Identify which exchange or selection step keeps the final answer waiting.",
    },
  },
  gpu: {
    hook: "Write, test and benchmark CUDA kernels for vector operations, matrix products and attention.",
    journey: "Start with one thread per element, then use shared memory and reductions to coordinate work across a block.",
    reflect: "Compare vector addition with attention. Who owns an output in each kernel, and where did cooperation save memory traffic?",
    chapters: {
      playground: "Use the worked example to check the toolchain, then write your own indexing and bounds checks for a vector of any length.",
      gelu: "Compare elementwise activation kernels with gathers from noncontiguous input rows.",
      conv1d: "Nearby outputs share inputs. Rearrange the loads and see when neighboring threads can reuse what was just fetched.",
      transpose: "Use a shared-memory tile to coalesce accesses during a transpose and apply tiling to convolution and matrix multiplication.",
      reduction: "Many inputs now contribute to one result. Coordinate the threads so each contribution arrives exactly once.",
      row_softmax: "Calculate row statistics and measure the cost of extra memory reads in normalization and loss kernels.",
      gemm_fp16: "Test how input and accumulator precision affect the accuracy of a matrix product.",
      spmv_csr: "Sparse rows have uneven lengths. Decide how the lanes of a warp can share one row without wasting most of their time.",
      top_k: "Some outputs depend on rank. Follow values and their indices as neighboring blocks select, merge and sort them.",
      moe_matmul: "Group matrix products by expert and schedule them for uneven token counts.",
      attention: "Combine tiling and row reductions in attention. Add a causal boundary and change precision without losing the reference result.",
    },
  },
  triton: {
    hook: "Write Triton kernels for elementwise operations, matrix multiplication and attention.",
    journey: "Compare performance with torch.compile and measure whether fusing operations reduces memory traffic.",
    reflect: "Which fused operation reduced memory traffic, and how did you verify the effect on runtime?",
    chapters: {
      programs_lesson: "Map each Triton program to a block of elements and mask unused positions in the final block.",
      rows_lesson: "Let a program own an entire row. How many times does it need to read each value to normalize the row?",
      dot_lesson: "Choose tile dimensions and accumulation precision for a matrix product.",
      attention_lesson: "Combine the dot product with a running normalization. Keep future tokens out of the result even at the edge of a tile.",
      fusion_lesson: "Look for an intermediate array the compiled baseline still writes to memory. Fuse the work and see whether the saved trip shows up in the timing.",
    },
  },
};

// A guest catalog or an earlier package may omit the introductory lesson.
// Use a surviving exercise only when the chapter has no lesson anchor.
const alternateOpenings = {
  "computer-architecture": {cpu_project:"rtl_bridge"},
  "distributed-gpu": {rank_basics:"dist_collectives", weighted_gradient:"gradient_study",
    row_parallel:"model_study", dist_ddp:"dist_training_study"},
  "flash-attention": {query_tile:"tile_bounds", overlap_tiles:"overlap_dependency", conditional_rescale:"scale_boundary"},
  "quantum-computing": {certify_bell:"quantum_intro"},
};

// Resolve chapters against the full outline before applying level, activity or
// hardware filters. The exercise that opens a chapter can itself be filtered out.
function courseStory(gym, problems = gym.problem_list || gym.steps || []) {
  if (gym.forked_from || !Object.hasOwn(courseStories, gym.id)) return null;
  const story = courseStories[gym.id];
  const chapters = new Map();
  for (const item of problems) {
    const source = item.sharedLab ? courseStories["distributed-gpu"] : story;
    const name = item.sharedChapter || item.track;
    const alternate = alternateOpenings[item.sharedLab ? "distributed-gpu" : gym.id]?.[item.slug];
    if (Object.hasOwn(source.chapters, item.slug)) {
      chapters.set(name, source.chapters[item.slug]);
    } else if (!chapters.has(name) && Object.hasOwn(source.chapters, alternate)) {
      chapters.set(name, source.chapters[alternate]);
    }
  }
  // An unrelated upload can have the same id as a bundled course.
  return chapters.size ? {...story, chapters} : null;
}

// A deep link, Resume or Next problem may skip the opening lesson. Introduce
// the chapter on entry, then let the exercises within it flow uninterrupted.
function storyMoment(story, items, index, previousSlug) {
  const item = items[index];
  if (!story || !item) return {before:"", after:""};
  const chapter = p => p?.sharedChapter || p?.track;
  const previous = items.find(p => p.slug === previousSlug);
  // Catalog copy describes the whole course. On a lesson, show only its
  // chapter objective, including when a learner enters via a direct link.
  const opening = !index || !previous || chapter(item) !== chapter(previous)
    ? story.chapters.get(chapter(item)) : "";
  return {
    before: opening ? `<p class="chapter-opening">${esc(opening)}</p>` : "",
    after: index === items.length - 1 ? storyReflection(story) : "",
  };
}

function storyReflection(story) {
  return `<aside class="course-reflection"><b>Looking back</b><p>${esc(story.reflect)}</p></aside>`;
}

// Repository tasks open directly from Learn, without a course outline.
function repositoryStory(gym, slug) {
  const story = courseStories[gym];
  if (!Object.hasOwn(courseStories, gym) || !story.last) return {before:"", after:""};
  const intro = Object.hasOwn(story.chapters, slug) ? story.chapters[slug] : "";
  return {
    before: intro ? `<p class="chapter-opening">${esc(intro)}</p>` : "",
    after: story.last === slug ? storyReflection(story) : "",
  };
}
