"use strict";

// The course packages have independent release cycles. Anchor each chapter to an
// activity so a renamed or reordered track keeps its introduction.
const courseStories = {
  golang: {
    hook: "The ferry is nearly full. Can the ticket desk accept the next group without overselling a single seat?",
    journey: "Calculate fares, track passes and process a stream of boarding requests. Bring the pieces together in a Go booking ledger.",
    reflect: "Which sequence of cancellations and repeated requests would convince you that the manifest is correct?",
    chapters: {
      crossing: "The ticket desk needs a reliable price. Start by turning passenger counts into cents.",
      slice_loop: "Sailings fill up at different times. Scan the queue and decide when a change should be visible to another clerk.",
      pass_map: "A pass may be scanned twice. Use its ID to decide whether a passenger is already on board.",
      ferry_methods: "The crew must board a whole group or leave everyone waiting. Decide which operations can change the ferry.",
      channel: "The gate sends one update at a time. Find a way for the reader and writer to agree that the day is over.",
      ledger_design: "Reconcile the remaining seats with the active reservations after every event.",
    },
  },
  python: {
    hook: "A neighborhood cinema needs to sell the last seat exactly once, even when an order arrives twice.",
    journey: "Start with a ticket price, read a booking file and build a Python ledger that handles cancellations and repeat requests.",
    reflect: "Which sequence of bookings would reveal a mistake that a single successful sale could hide?",
    chapters: {
      first_ticket: "Work in cents. What value should the caller get back for two tickets?",
      queue_list: "One group is too large. Can you still seat the people waiting behind them?",
      read_line: "A partner sent a messy file. Keep the good orders while skipping the broken lines.",
      sales_dict: "The manager wants totals by show, and the door staff need to recognize duplicate scans.",
      scan_stream: "The scanner sends one ticket at a time. Group the scans and test what happens at the end of the night.",
      ledger: "A cancellation can free seats for the next group. Check that the room’s capacity never changes.",
    },
  },
  rust: {
    hook: "A freezer sends temperatures in short bursts. Can you keep a reliable record while discarding each batch as soon as you finish reading it?",
    journey: "Borrow slices, decode input, build a reusable alarm and give a Rust monitor just enough memory to recognize an ongoing incident.",
    reflect: "If the same readings arrive in different batches, how can you show that the monitor still finds the same incidents?",
    chapters: {
      first_reading: "Start with four readings. Who owns them, and which functions need permission to change them?",
      rust_option: "Zero is a real temperature. Give missing and malformed packets their own representations.",
      rust_traits: "Two rooms use different alarm limits. Reuse the loop, and decide which data a worker can safely borrow.",
      log_design: "Record one event per incident, then keep the detector alive as batches come and go.",
    },
  },
  cpp: {
    hook: "You inherited a C++11 freezer monitor. Which parts would you change as you move to each new standard?",
    journey: "Upgrade the monitor one standard at a time, from C++14 callbacks to C++26 fixed-capacity storage.",
    reflect: "Which mistakes did the compiler catch, which needed a test, and what would you check before switching the log to C++26?",
    chapters: {
      cpp_baseline: "Trace a range loop and identify which values it copies before you change the design.",
      cpp14_ownership: "A callback might run long after its creator returns. Follow the configuration into a C++14 closure.",
      cpp17_optional: "An offline sensor just reported −1. Use C++17 to make the difference between a value and an absent reading visible.",
      cpp20_concepts: "Give the monitor an interface for new alarm policies, then ask for just the first three alerts.",
      cpp23_expected: "Choose a different recovery action for each failure and carry the reason back to the caller.",
      cpp26_pack: "Your compiler and standard library can support different pieces of C++26. Test the feature you want to use.",
      log_design: "You have four slots left. Record the start of each incident, then account for what did not fit.",
    },
  },
  "chip-design": {
    hook: "A fourth box rolls past the sensor. With only two wires for the count, a busy conveyor could suddenly look empty.",
    journey: "Design a counter that keeps the right signal on those wires. Follow a pulse from a transistor to a clocked register, then decide which layout you’d send to the factory.",
    reflect: "A batch of four boxes arrives at the fastest allowed rate. What should the controller read, and what evidence says it will?",
    chapters: {
      first_bit: "Before counting boxes, agree on what the two wires mean. How far can a voltage drift before the controller reads the wrong bit?",
      inverter: "A voltage takes time to change. Follow the charge through a switch and work out what each transition costs.",
      nand: "Combine the switches into gates. The tricky case comes when another pulse arrives and the counter is already full.",
      clock_edges: "Give the counter a memory. When reset and a new box arrive together, the test bench needs to know which wins.",
      timing: "The logic works on paper. Can the new count reach the register in time without disturbing the value it just captured?",
      physical_design: "Two layouts can count the same boxes and draw different amounts of power. Use the timing and energy limits to make the release decision.",
    },
  },
  "digital-design": {
    hook: "A GPU lane reports that 1.25 squared is 1.5. Did the multiplier fail, or is that the best answer eight bits can hold?",
    journey: "Build the multiplier from its bit patterns up. Once the arithmetic works, send a stream of numbers through the pipeline and catch the result that disappears when the receiver pauses.",
    reflect: "How would you convince a reviewer that every product rounds correctly and every accepted pair produces exactly one result?",
    chapters: {
      first_product: "Locate 1.25 and its neighbors in the eight-bit format. Which products can you represent exactly?",
      partial_products: "Open the multiplier. Build the integer product one partial sum at a time and leave room for the exponent.",
      normalize: "The exact product has too many bits. Decide which ones to keep and what to do when the answer falls exactly halfway.",
      pipeline_cut: "A correct answer arrives too slowly for the next batch. Find a place to split the work and measure the cost of the extra cycle.",
      handshake: "The next unit pauses with results still in flight. Trace which value each stage must hold until the receiver is ready.",
      oracle: "Compare all input pairs with an independent model, then look for a lost or duplicated result that a multiplication test would miss.",
    },
  },
  "memory-systems": {
    hook: "A weather station needs to add three readings. Its CPU can do the arithmetic in a few ticks. How long does it spend waiting for the numbers?",
    journey: "Build one memory system over ten chapters. Test your ideas in the simulator, write a Python model and connect your SystemVerilog cache to a running RISC-V CPU.",
    reflect: "Which measurement would make you choose a different cache, and what would your current tests miss?",
    chapters: {
      first_miss: "Follow three temperature readings from RAM through the CPU. Build byte-addressable memory in Python.",
      hierarchy: "Read a cell, open a DRAM row and route every legal address through your own decoder.",
      address_map: "Turn a block number into a hardware lookup. Verify a cache that can fetch and hold a complete line.",
      conflicts: "Give competing blocks a second home and test whether the extra choice helps.",
      stored_sum: "Follow the result of a store until the last dirty word is safely back in RAM.",
      amat: "Reconcile service time, pipeline clocks and bandwidth. Turn the Python model into a cycle trace.",
      handshake: "Translate a request into a sequence of clocked transfers and verify the controller with a supplied processor.",
      freeze: "Make the real pipeline wait, resume and retire exactly once. Compare its behavior with your model.",
      flush: "Reason about translation, ownership and ordering. Catch a defect that hides behind a correct final register.",
      transactions: "Map simultaneous requests onto lines and banks. Use your own measurements to choose a design.",
    },
  },
  "computer-architecture": {
    hook: "A sensor records three temperature changes, 3, −2 and 7. You know the sum. How would you build the CPU that computes it?",
    journey: "Trace the loop in RISC-V, wire up one instruction and overlap five stages of work. Use the original loop to check what your SystemVerilog processor does on every cycle.",
    reflect: "If the processor returned the right sum for the wrong reason, which trace or test would expose it?",
    chapters: {
      first_loop: "Write down what a programmer should see after each instruction. This record will be the reference for your hardware.",
      formats: "The CPU sees bits where you see a loop. Recover the register numbers, constants and branch destinations from each word.",
      datapath: "Follow one word through the machine. Which values should reach the arithmetic unit, the register file and the next instruction address?",
      pipeline: "Start a new instruction before the last one finishes. The next addition needs a value that may still be moving through the pipeline.",
      redirect: "A taken branch leaves younger instructions on the wrong path. Cancel their effects and find the first place the CPU diverges from your reference.",
      schedule: "Count the cycles spent waiting or recovering. Would a different instruction order save more time than a faster clock?",
      rtl_bridge: "Build the processor, inject a fault and bring the first failing trace to a design review. Account for both the sum and the time it took.",
    },
  },
  "distributed-gpu": {
    hook: "Two workers check eight images. Each knows its own score, but someone has to report one accuracy for the whole batch.",
    journey: "Follow the numbers the workers exchange. Then replace counts with gradients and attention tiles, and check that a distributed PyTorch run agrees with one worker. You can practice on CPU.",
    reflect: "If one worker gets fewer examples, which numbers still need to cross the network for everyone to agree with the single-worker result?",
    chapters: {
      dist_intro: "Split the images and cover half the table. What can one worker honestly say about the whole batch?",
      dist_collectives: "Both workers have a count. Compare three ways to share it and watch who gets the answer.",
      rank_groups: "One worker calls the wrong group. Reconstruct the calls in Python to find the mismatch before anyone waits forever.",
      gradient_study: "Replace the counts with gradients. An uneven split can quietly give one example more influence than another.",
      model_study: "This time the layer itself is too big. Follow one token as different workers contribute pieces of its output.",
      process_basics: "Take away the list of everyone’s inputs. Rebuild the calculation in PyTorch with each process looking only at its own data.",
      dist_training_study: "A shared gradient is one part of a training step. Trace how the workers update the model while the next messages are still in flight.",
      dist_layout: "Memory is tight again. Keep part of the vocabulary and optimizer on each worker and decide which totals everyone needs.",
      dist_link_study: "Which would you change first, the algorithm, the rank placement or the bucket size? Use timings and memory budgets to test your choice.",
      dist_attention_study: "One query needs keys from every worker. Pass blocks around a ring and check the result and its gradients against a single calculation.",
      dist_transformer_study: "Build a decoder, train on text and measure the cost of each update. Can a new group of workers recover your model after an interrupted save?",
      torchrun_lab: "Ready to try another machine? Launch a process per worker and collect evidence that every rank agrees with the reference.",
    },
  },
  "flash-attention": {
    hook: "An attention row ends in one weighted average. Why spend GPU memory writing out every score along the way?",
    journey: "Follow a query as the keys arrive a tile at a time. Rebuild the answer in Python and compare the choices behind FA1 through FA4.",
    reflect: "A late tile contains the largest score. What must change about the work you’ve already done, and what can you keep?",
    chapters: {
      attention_basics: "Start with one query and a handful of keys. Double the sequence length and watch what happens to the space for scores.",
      version_map: "A new tile upsets the old weights. Keep a running answer that you can repair when a larger score arrives.",
      tile_bounds: "Many queries are waiting for that same loop. Give each program its own rows and check the last, partly filled tile.",
      overlap_dependency: "While one tile waits for softmax, which parts of the next tile could already be running?",
      scale_boundary: "Rescaling the accumulated answer takes time. Find the boundary where skipping that work changes the result.",
      kernel_lab: "Put the versions side by side. Predict which change will matter on a particular GPU before comparing timings.",
      fp16_tiles: "Keep the inputs fixed and change the schedule. Does the same choice pay off on Hopper and Blackwell?",
      kv_shard_cost: "A long chat no longer fits on one GPU. Split its memory across workers and count what crosses the network for every new token.",
      shard_merge_triton: "Different GPUs now hold pieces of the same row. Combine their partial answers and check that each piece still carries the right weight.",
    },
  },
  "flash-kernels": {
    hook: "Your forward pass has thrown away the attention matrix. Now the backward pass needs those weights again.",
    journey: "Design a compact record of each row, reconstruct tiles in Triton or CUDA and benchmark the trade between recomputing values and moving them through memory.",
    reflect: "Which values would you save for the backward pass, and how would you measure whether that choice paid off?",
    chapters: {
      forward: "First decide what one row must leave behind. The backward kernel will have to reconstruct the weights from that evidence.",
      fa1: "With a reference result in hand, change one part of the forward schedule at a time and watch the timings.",
      fp16_tiles: "Move the same inputs onto different GPUs. Which scheduling decisions survive the change in hardware?",
      shard_merge_triton: "Your tiles now live on separate devices. Merge the partial results and compare them with attention on the full sequence.",
    },
  },
  "quantum-computing": {
    hook: "Ordinary computers already help chemists predict how molecules behave. When could a quantum computer do better?",
    journey: "Compare two molecular shapes in an eight-lesson introduction. Then learn to measure energy, correct errors and evaluate a published speedup claim.",
    reflect: "What is the strongest claim the measurements support, and which assumption about errors or the classical comparison could overturn it?",
    chapters: {
      quantum_start: "Start with a problem small enough to solve by hand. By the end of Unit 0, you’ll have tested your solution in a quantum circuit simulator.",
      quantum_intro: "With one qubit we studied the odds of a single outcome. With two, we can also ask how often the outcomes agree.",
      symplectic_checks: "The device reports an error syndrome. How much can a decoder infer about what went wrong without reading the encoded state?",
      phase_kickback: "With errors in mind, turn a hidden phase into a pattern of outcomes. Work out how often the estimate lands far from the truth.",
      two_level_model: "Turn phase into energy for a two-level system. Could two different energies have left the same measurement record?",
      block_encoding: "Scale up to the chemistry proposal. Translate the algorithm into a gate budget and give the authors your verdict.",
      first_shot: "Start the review with one qubit. Compare the probabilities on paper with the counts from repeated measurements.",
      interference: "Changing a sign can leave the first measurement unchanged. Add another gate and see when the difference becomes visible.",
      bell_pair: "Now bring back the second detector. Design an experiment that distinguishes an entangled pair from a shared random bit.",
      grover_search: "Hide one marked string among four. Use interference to favor it and see what happens if you keep going for another round.",
      error_checks: "An unexpected outcome appears. Decide whether more samples would settle the question or the circuit itself needs attention.",
      time_to_answer: "Return to the speedup claim. Count failed runs and retries, then compare the time each method needs for a dependable answer.",
    },
  },
  "usaaio-round-1": {
    hook: "A classmate opens your notebook and asks why the model chose that label. Can they follow the prediction from the first cell?",
    journey: "Explain a calculation in Colab, turn it into Python and follow a small classifier from pixels to scores. Use Basics for guided examples, Advanced for timed practice or Expert for longer problems.",
    reflect: "Pick one image your model gets wrong. What could a classmate rerun to tell whether the mistake came from the data, the code or the model?",
    chapters: {
      start_here: "Leave a record someone else can follow. Put the formula, the code and the prediction together in a notebook.",
      math_lesson: "Before trusting a cell’s output, work through a small calculation by hand. Which quantities control the prediction?",
      coding_lesson: "One example is easy to check. Turn a table of examples into NumPy arrays and keep each prediction lined up with its label.",
      ml_lesson: "Two classifiers disagree. Choose a fair split and a score that captures the mistakes you care about.",
      torch_lesson: "Let the model learn from its errors. Follow one batch through PyTorch and identify the numbers that change after an update.",
      network_lesson: "Open up the network and trace a mistake backward. Which weights contributed to it?",
      cnn_lesson: "Return to the image. Slide a filter over the pixels and explain how local patterns become a class prediction.",
    },
  },
  "usaaio-round-2": {
    hook: "A teammate announces a new best score. When you rerun the notebook, the gain disappears. Which result belongs in your report?",
    journey: "Audit the experiment, trace an update and test increasingly complex models on text, graphs and images. Practice the reasoning in Basics, work against the clock in Advanced or defend a design in Expert.",
    reflect: "What would you record so a second team could reproduce the result and challenge your explanation for the gain?",
    chapters: {
      audit: "Start with the evidence behind the score. What would another student need to repeat the run fairly?",
      ridge: "Build a small baseline you can check by hand. Ask what the extra complexity of a new model buys you.",
      backward: "If the result changes during training, trace a single update and look for the first gradient that surprises you.",
      attention: "A prediction now depends on relationships. Follow which tokens or neighboring nodes influence one output.",
      tokens: "The same sentence can reach a model as different sequences of IDs. Trace that choice through embedding and adaptation.",
      boxes: "A model names the right object but draws the wrong box. Decide what counts as a match before comparing scores.",
      latent: "A generated sample looks convincing. Compare how the models made it and choose evidence that goes beyond one good example.",
    },
  },
  algo: {
    hook: "Your GPU trace says a ten-second job spent fifteen seconds on the GPU. Which intervals did the report count twice?",
    journey: "Start by untangling overlapping events. As the trace grows into a stream, learn when to sort, what to keep in memory and how to answer questions when the whole log no longer fits.",
    reflect: "If the trace grew a thousandfold, which answers would you still compute exactly? How would you explain the error in the others?",
    chapters: {
      sweep_lesson: "Draw the busy intervals on one timeline. Find an order that lets you spot overlap without comparing every pair.",
      windows_lesson: "Now a question concerns only a stretch of the trace. Can you move its two boundaries without starting over?",
      prefix_lesson: "People keep asking about different time ranges. Decide what to total once so each new query takes less work.",
      monotonic_lesson: "A rolling peak is harder to maintain than a sum. When the highest value expires, which earlier candidates still matter?",
      search_lesson: "Instead of measuring a fixed capacity, find the smallest one that keeps a pipeline on schedule.",
      heaps_lesson: "Events arrive faster than you can sort the log. Keep the busiest queries or a moving percentile within reach.",
      greedy_lesson: "A slot opens on a busy machine. Decide which job gets it and prove that a different first choice couldn’t improve the schedule.",
      hashing_lesson: "Requests repeat. Build a cache that can find an old answer, evict it or reuse the beginning of a longer prompt.",
      backtracking_lesson: "A convenient first choice can leave a shard impossible to fill. Explore alternatives and learn when to abandon a partial plan.",
      graphs_lesson: "Some jobs depend on others. Draw those dependencies and use the graph to find a route, a schedule or a cheaper network.",
      dp_lesson: "Different choices keep leading back to the same smaller problem. Give that problem a name and reuse its answer.",
      dc_lesson: "What if you only need the item at one rank? Split the input and count how much work you can avoid.",
      paths_lesson: "Some links now carry credits as well as costs. Revisit shortest paths when a later detour can improve an earlier estimate.",
      dfs_lesson: "A dependency cycle stalls the schedule. Trace a depth-first walk to find groups that depend on each other and links whose loss splits the network.",
      flows_lesson: "Several jobs want the same GPU. See how undoing an earlier assignment can make room for one more job.",
      trees_lesson: "Once the network is a tree, every pair has a unique route. Prepare for repeated questions about ancestors and bottlenecks.",
      ranges_lesson: "The old totals go stale whenever a shard changes. Build an index that can absorb updates between queries.",
      strings_lesson: "The log now contains text. Decide whether to index the patterns you’re looking for or the stream you’re searching.",
      adv_strings_lesson: "Repeated fragments give away structure. Reuse earlier character comparisons to find periods, palindromes and common substrings.",
      adv_techniques_lesson: "Combine the tools when a single index falls short. Split a tree path into ranges or rearrange queries to reuse the previous answer.",
      sketches_lesson: "The full log no longer fits. Take one pass over the stream and decide how much accuracy you can afford to trade for space.",
    },
  },
  consensus: {
    hook: "A client gets confirmation that a write succeeded. Then the leader disappears. Can its replacement forget that write?",
    journey: "Take a five-node cluster through lost messages and split votes. Repair a Raft election, replicate the log and inspect the history a client would see after recovery.",
    reflect: "Which evidence lets a recovering node reject an obsolete history? Could every client still explain its results with one sequence of operations?",
    chapters: {
      faults_lesson: "Start with the silence after a missed reply. What can the remaining nodes establish together when they can’t tell a pause from a crash?",
      election_lesson: "Two candidates ask for votes. Trace a split election and repair the rules that let the cluster choose a leader again.",
      log_lesson: "The old leader returns with a different log. Reconcile the entries, then check the promises the cluster made to its clients.",
    },
  },
  slo: {
    hook: "The dashboard shows a healthy average. Customers are still timing out, and every retry adds another request to the queue.",
    journey: "Reconstruct the slowest requests, break a retry storm and schedule a language model under load. Judge each change by how many people get an answer before their deadline.",
    reflect: "If the slowest requests got faster because you rejected more traffic, would you call that a recovery? Which numbers would settle it?",
    chapters: {
      tail_lesson: "Follow a request that waits for several services. See how an occasional delay in one place can become a common experience for users.",
      overload_lesson: "The original slowdown has passed, yet the queue keeps growing. Test when to retry and when to turn work away.",
      serving_lesson: "A long prompt arrives while other users are reading a reply. Share the next batch without leaving those readers waiting.",
    },
  },
  terminal: {
    last: "batch_scheduler",
    hook: "You take the on-call shift with a shell, a repository and a report of failing requests. Where would you look first?",
    journey: "Start with the access log. Across a series of incidents, reproduce a bug, review a proposed fix and decide whether the dashboard can tell you when the service has recovered.",
    reflect: "What command, failing case and recovery signal would you leave for the next person on call?",
    chapters: {
      log_report: "The first handoff needs three facts from a noisy log. Make the report easy for the next shift to run again.",
      fix_rate_limiter: "The log tells you something broke. Shrink the failure to a repeatable case and track it into the code.",
      review_batching_pr: "A teammate has a patch ready. Read the change from the perspective of a request that takes an unusual path.",
      fleet_latency_p99: "The fix appears to work. Reconstruct the metric from the underlying data before announcing a recovery.",
      kv_cache_planner: "Take the same habits to an AI service. Check what happens when memory runs low, events arrive in fragments or a training run stops.",
    },
  },
  teams: {
    last: "gateway_retry_storm",
    hook: "Four teammates can each fix their module and still leave the service broken. Who checks what happens between the fixes?",
    journey: "Start with an inference server missing its deadline. Divide the investigation, agree on what each part owes the others and bring the patches together for a system test.",
    reflect: "Which failure could slip through every local test? Describe the shared check you’d ask the team to keep.",
    chapters: {
      inference_slo: "Begin with the symptom everyone can see. Split the work on serving, replication or checkout, then replay a case that crosses module boundaries.",
      prefix_cache_serving: "Now a cache, a restart or a failover can affect several workers. Agree on what must survive the interruption before splitting up the fixes.",
    },
  },
  "terminal-bench": {
    last: "tb_multi_source_data_merger",
    hook: "A recovered table looks intact. A program prints the right number. How do you know either result will hold up to a second check?",
    journey: "Work through seven offline benchmark cases. For each one, decide how to verify your own result in a fresh workspace before submitting it.",
    reflect: "Which result looked convincing first, and what independent check could have proved it wrong?",
    chapters: {
      tb_sqlite_db_truncate: "Start by recovering records from a truncated file. Apply that same care to the next cases, from checking a program in two languages to reconciling conflicting records.",
    },
  },
  "pytorch-numpy": {
    hook: "You transpose an array, change one value and discover that the original changed too. What else is your training code sharing?",
    journey: "Follow a number from a NumPy buffer through a PyTorch training step. Then track what happens to its gradient as you change precision, compile the code and split a batch across workers.",
    prompts: {
      offset_leak: "A padding value slips past the filter. Can an invalid label still produce a valid bin?",
      idiom_shapes: "Two arrays have the same shape. Do they also share a buffer?",
      idiom_select: "Select a single column per example. Which axis survives when there is only one example?",
      inverse_rank: "A sort tells you who came first. How can each runner find their own place?",
      idiom_groups: "A handful of groups have very large IDs. How many counters will you actually need?",
      padded_votes: "Two votes for the same class arrive beside a missing one. Where should their weights go?",
      idiom_scans: "Several windows share most of their samples. Which sums could you reuse?",
      packed_sums: "Two sequence boundaries coincide. How can you keep the empty sequence in the result?",
      idiom_products: "Which axes should a matrix product sum over, and which should survive?",
      idiom_masks: "Every element in a row is padding. What should the reduction return?",
      token_loss: "A padded batch changes the loss even though its extra tokens contribute zero. Check the denominator.",
      idiom_gradients: "Where would you place the mean if you wanted to keep each example’s gradient?",
      idiom_match: "Start with the shape of the answer. Does each output represent a row, a group or a window?",
    },
    reflect: "Two training runs disagree after a change in layout, precision or worker count. Which intermediate values would you compare first?",
    chapters: {
      arrays_lesson: "Trace a single element through a transpose. Its coordinates change, but where do its bytes live?",
      broadcasting_lesson: "A single expression now combines several arrays. Predict which axes line up before a silent shape error spreads across the batch.",
      indexing_lesson: "Different examples select different rows. Follow the result when two indices point to the same destination.",
      autograd_lesson: "Run the calculation backward. How does a value used in two places receive credit for both paths?",
      training_loop_lesson: "A gradient only matters if the right parameter changes. Follow one batch from prediction to the next set of weights.",
      numerics_lesson: "A shorter expression looks faster and its answer is close. Check the rounding error and the clock before accepting either conclusion.",
      token_project: "A batching change reverses the training update. Use five sequences to track down the error and reproduce your next step after a restart.",
      idioms_lesson: "Two photos get votes for the same class. How can you count both with one histogram while keeping the results separate?",
      autograd_internals_lesson: "Open the backward engine. Decide what it must remember from the forward pass and what it can afford to recompute.",
      mixed_precision_lesson: "Smaller numbers save space, but a tiny update can vanish. Trace the update all the way into the stored weight.",
      compile_lesson: "The second batch runs quickly and the third stalls. Find which change in the input made the compiler reconsider its work.",
      data_loading_lesson: "A faster training step can expose an empty queue. Inspect how workers sample and assemble batches without silently duplicating examples.",
      ddp_lesson: "Split the batch across devices. When can workers start sharing gradients, and how much communication can another calculation hide?",
    },
  },
  "ml-fundamentals": {
    hook: "A classifier wins on yesterday’s test set. Before you put it in front of users, how would you find out what it actually learned?",
    journey: "Start with the examples and the cost of a mistake. Compare model families, investigate a misleading score and defend a decision threshold in a mock interview.",
    reflect: "What would make you withdraw your recommendation even if the classifier still had the best test score?",
    chapters: {
      what_learning_means: "Decide what the examples reveal and what the model should predict when it meets a new case.",
      linear_models_lesson: "Fit a simple rule first. Changing the loss changes which mistakes the model works hardest to avoid.",
      trees_optimization_lesson: "A straight boundary leaves a pattern in the errors. Try splitting the data and compare how different methods improve a fit.",
      evaluation_lesson: "The models trade missed cases for false alarms. Choose a measure and a split that make that trade visible.",
      unsupervised_lesson: "Now remove the labels. What structure can you still discover, and what would it take to give the groups meaning?",
      generalization_lesson: "A model excels on familiar examples and stumbles on new ones. Look for clues in both the fit and the way the data was collected.",
      deep_learning_lesson: "Let the model learn its own features. Count the parameters and trace how an error changes an early layer.",
      statistics_lesson: "Two examples look similar under one distance and far apart under another. Make the assumptions behind your comparison explicit.",
      dynamics_lesson: "The loss starts jumping between updates. Use the shape of the objective to reason about the size of each step.",
      probability_lesson: "The classifier says it’s 90% sure. Group predictions with similar scores and check how often that confidence holds up.",
      experiments_lesson: "A new version wins by a fraction of a point. Estimate how much of that lead could come from the particular examples you tested.",
      boosting_lesson: "On tabular data, a collection of trees is a serious contender. Examine how it corrects mistakes and what feature importance can tell you.",
      deep_theory_lesson: "Ask which patterns the network is built to recognize. That choice can determine how well it learns from a small sample.",
      breadth_round_lesson: "Bring the classifier to an interview. Explain your threshold, the evidence behind it and the failure you’d monitor after launch.",
    },
  },
  "ml-coding": {
    hook: "The interviewer gives you a blank Python file and a familiar loss function. Suddenly the library call has to become working code.",
    journey: "Check a tiny example by hand, translate it into NumPy and test the cases that break a first draft. Use those pieces to build a decoder, a training loop and a search engine.",
    reflect: "Which tiny example would you run first to catch a wrong axis, a leaked label or an unstable calculation in the finished system?",
    chapters: {
      ml_coding_round_lesson: "Write down the shape of the answer before the first line of code. Use it to check the loss and the update for a single example.",
      ml_coding_data_lesson: "The model runs. Now make sure the split, preprocessing and metric haven’t quietly given it an unfair advantage.",
      ml_coding_lm_lesson: "Swap the feature table for text. Follow tokens through attention and keep each prediction aligned with the right position.",
      ml_coding_genai_lesson: "A pretrained model is available. Implement the smaller calculations that steer it toward a new task or preference.",
      ml_coding_agents_lesson: "A model response becomes an action. Validate its arguments and decide when the loop has to stop trying.",
      autograd_lesson: "Go underneath the training API. Reconstruct the backward pass and check the gradient against a small numerical change.",
      transformer_np_lesson: "Assemble the decoder one array at a time. A shape can look right even when a token sees the future.",
      retrieval_lesson: "Give the system a collection to search. Compare which documents survive each scoring and ranking step.",
      ml_capstone_lesson: "Bring the pieces together. Trace a complete prediction, update or search request and test where one component hands its result to the next.",
    },
  },
  "ml-system-design": {
    hook: "“Design a video feed.” The interviewer puts down the marker. Before you draw a single box, what should a good recommendation do?",
    journey: "Turn a vague product goal into a prediction and a budget. Follow a request through ranking, serving and measurement, then defend a launch decision when the interviewer changes the constraints.",
    reflect: "If watch time rose while returning viewers fell, what would you investigate before expanding the rollout?",
    chapters: {
      mlsd_round_lesson: "Start with a viewer and a decision. Ask enough questions to turn “better” into something the team can measure.",
      mlsd_numbers_lesson: "Size the traffic, storage and time available per request. Which designs can you rule out before drawing them?",
      mlsd_data_lesson: "Work backward from the prediction to the training example. Make sure every feature could have existed when the viewer opened the app.",
      mlsd_ranking_lesson: "You can score only a fraction of the catalog in time. Decide which candidates deserve a closer look.",
      mlsd_eval_lesson: "A new ranker wins offline. Plan a rollout that would reveal whether it actually helps viewers.",
      mlsd_llm_serving_lesson: "Change the product to a chat service. The answer now arrives a token at a time, and the cost depends on how long the conversation lasts.",
      mlsd_rag_lesson: "The assistant needs up-to-date evidence. Trace a document from ingestion to the answer and decide how to locate a bad citation.",
      worked_video_feed: "Return to the whiteboard. Compare a complete feed design with a chat service, then tackle a new prompt on your own.",
      recsys_deep_lesson: "A new creator has no viewing history. Follow how retrieval and exploration decide whether anyone sees their first video.",
      search_ads_lesson: "A search query gives you a stronger clue about intent. Balance relevance with the incentives that enter when results include ads.",
      streaming_lesson: "A click reaches the system late. Decide what the live feature should contain and how to recreate it during training.",
      experiments_deep_lesson: "One person’s recommendation changes someone else’s opportunities. Reconsider how to assign and analyze an experiment.",
      production_deep_lesson: "Demand spikes and a dependency slows down. Decide what the service can simplify while protecting users and controlling cost.",
      capstone_mlsd_lesson: "Take your design through review. Build a small recommender, estimate capacity and find the weakest assumption in a proposed system.",
      mlsd_checklist_lesson: "Rehearse your first question and your last minute. Leave the interviewer with a decision and the evidence that could change it.",
    },
  },
  "llm-fundamentals": {
    hook: "Your assistant finishes a sentence fluently, cites the wrong document and takes longer with each reply. Where do you start?",
    journey: "Follow one token through a transformer, then look at how training, memory and retrieval shape the answer. Use those choices to plan and evaluate a model you could serve within a budget.",
    reflect: "What evidence would separate a failure to retrieve the document from a failure to use it? How much time can your fix add to each reply?",
    chapters: {
      transformer_block_lesson: "Follow one token into a transformer block and identify the point where information from another token can change it.",
      positions_kv_lesson: "The next word arrives. What information about earlier positions can the model reuse, and how much memory will it occupy?",
      moe_tokens_scaling_lesson: "The model grows. Count the tokens it sees and the experts it calls to find out how much work each example creates.",
      post_training_lesson: "Finishing a sentence and helping a user are different goals. Compare what the model can learn from demonstrations, preferences and verifiable results.",
      peft_lesson: "A new domain calls for adaptation on a small budget. Work out which weights need room to change.",
      inference_decoding_lesson: "Hold the weights fixed and ask again. Explore how the prompt, precision and token choices alter the answer.",
      llm_evaluation_lesson: "The answer sounds convincing. Check whether the right document was retrieved and whether the response actually used it.",
      multimodal_lesson: "A user attaches a picture. Follow how visual information reaches a language model and how generating an image changes the task.",
      llm_arithmetic_lesson: "Put numbers behind the design. Estimate the training time, memory and cost of one more token.",
      distributed_lesson: "One GPU can’t hold the whole training run. Decide which work to split and which results the workers must exchange.",
      serving_lesson: "Requests arrive together. Track the queue and cache to explain why one user waits longer for the first word.",
      inference_code_lesson: "Build small pieces of the serving engine so you can test a decoding or batching decision on a concrete request.",
      rl_lesson: "Two possible replies receive different rewards. Trace how the training objective turns that comparison into an update.",
      systems_eval_lesson: "Give the assistant tools and documents. Follow a failed task far enough to separate a search error from a bad action.",
      diffusion_lesson: "Revisit images through the training objective. Trace how a model learns to recover structure from a noisy input.",
      llm_design_lesson: "Return to the assistant. Allocate a training budget, plan the serving fleet and choose how to adapt and evaluate the system.",
    },
  },
  llm: {
    hook: "A language model owes the reader one more word. How much work does your GPU repeat for every token it produces?",
    journey: "Implement the layers in PyTorch, carry attention state between steps and turn scores into a reply. Compare your GPU timings with a reference while keeping the outputs correct.",
    reflect: "For a long conversation, which intermediate values would you reuse, and which benchmark would tell you if the change helped?",
    chapters: {
      llm_blocks_lesson: "Start inside a layer. Follow a batch through normalization and gating, looking for intermediate arrays that cost another trip to memory.",
      llm_attention_lesson: "The next token needs context from the last hundred. Build attention and a cache so earlier keys and values are ready when it arrives.",
      llm_decoding_lesson: "Many continuations are possible. Filter or verify candidate tokens, then trace how rewards for whole replies can influence later training.",
    },
  },
  "gpu-interview": {
    hook: "“This kernel is slow.” Your interviewer slides over a timing and waits. What can you infer before you see a profiler?",
    journey: "Trace a warp, estimate a runtime and test a bottleneck hypothesis on paper or in Python. Carry that reasoning into a mock interview about training and serving large models.",
    reflect: "Give a one-minute diagnosis of a slow kernel. Which measurement would make you abandon your first explanation?",
    chapters: {
      how_interviews_work: "Listen for the question behind the prompt. Plan how to show your reasoning in a coding round and in a performance discussion.",
      execution_model_lesson: "Put one thread on the whiteboard. Follow its neighbors through a branch and explain which work the GPU can run together.",
      memory_patterns_lesson: "The arithmetic looks cheap. Draw the addresses touched by a warp and count what the memory system has to move.",
      roofline_lesson: "Use those bytes and operations to set a lower bound on runtime. How much room for improvement does the reported timing leave?",
      block_reduce_fill: "Turn the estimate into an algorithm. Simulate how threads combine partial results before you suggest a faster kernel.",
      precision_lesson: "The interviewer offers smaller numbers. Calculate the memory saved and identify a value that could lose important information.",
      parallelism_lesson: "The model no longer fits on one device. Budget the training state and account for time spent waiting on other GPUs.",
      serving_lesson: "Now the customer is waiting for a reply. Separate the cost of reading a long prompt from the cost of each new token.",
      deep_dive_lesson: "Put the timing back on the table. Talk through a kernel, defend your choice of tools and invite a follow-up that could test your diagnosis.",
    },
  },
  cuda: {
    hook: "A million pixels need the same calculation. How do you give each GPU thread the right pixel and keep the rest of the chip busy?",
    journey: "Write a first CUDA kernel, follow its memory accesses and predict where it will stall. Work up to matrix multiplication and attention, then use a profile to decide what to change next.",
    reflect: "Which change actually shortened the workload? Point to the timing, the correctness check and the new bottleneck.",
    chapters: {
      model_lesson: "Give every output an owner. Check the last block carefully when the image doesn’t divide evenly among the threads.",
      execution_lesson: "Your threads have work, but they travel in warps. Follow what happens when neighboring pixels take different branches.",
      memory_lesson: "The threads want their inputs at once. Draw their addresses and count how many pieces of memory the GPU must fetch.",
      shared_lesson: "Neighbors keep reading the same values. Stage a tile close to the threads and check whether they can read it without getting in each other’s way.",
      patterns_lesson: "Some outputs need contributions from many threads. Build a reduction, a scan and a histogram around that shared responsibility.",
      performance_lesson: "Predict the time from the work and bytes involved. Compare the estimate with a profile and account for the gap.",
      architectures_lesson: "A matrix operation can take a different route through the chip. Decide how to shape the tiles and represent their values.",
      libraries_lesson: "Check the library shelf before writing the next kernel. Which existing operation can use your data layout directly?",
      capstone_lesson: "Take a first pass at tuning a whole kernel. Choose a baseline, change one thing and explain the result.",
      access_lesson: "A load still costs more than expected. Follow it through alignment, caches and shared memory to find the extra traffic.",
      warp_lesson: "Let the lanes exchange values directly. Work out which threads are still participating when the group reaches the exchange.",
      scale_lesson: "A scan fits neatly in one block. Find out how to connect the blocks when the input grows to millions of entries.",
      gemm_lesson: "Return to matrix multiplication. Decide how much work each thread should keep and how much space remains for the next tile.",
      hopper_lesson: "Different groups can move data and multiply tiles at the same time. Make sure nobody reads a tile too early or overwrites it too soon.",
      async_lesson: "Zoom out to the whole application. Trace which copies and kernels can overlap, first on one device and then across several.",
      tuning_lesson: "Pick a suspicious profiler counter. Turn it into a specific change and a prediction you can check.",
      toolchain_lesson: "If the timing still makes little sense, inspect what the compiler emitted and look for memory errors or races.",
      libcode_lesson: "Call the libraries from code. Follow the workspace, layout and precision choices that determine whether the comparison is fair.",
      projects_lesson: "Take softmax, LayerNorm and attention from an initial implementation to a result you can compare against a baseline.",
      nsys_lesson: "Collect a timeline on your own GPU. Follow one slow stretch from the host program down to a kernel.",
      rubin_lesson: "A move to Rubin raises fresh questions. Check what the binary can run, how the numbers change and who else is sharing the device.",
      batch_lesson: "Repeated requests follow similar steps. Batch copies and replay a pipeline while keeping each request’s dependencies intact.",
      tile_peers: "Follow the last pieces of a decoder request across GPUs. Identify which exchange or selection step keeps the final answer waiting.",
    },
  },
  gpu: {
    hook: "The example adds two vectors correctly. Your job is to find out how far that simple division of work can take a real GPU.",
    journey: "Write CUDA kernels, check their results and time them. Start with one thread per output and finish with many threads cooperating on a single attention row.",
    reflect: "Compare vector addition with attention. Who owns an output in each kernel, and where did cooperation save memory traffic?",
    chapters: {
      playground: "Use the worked example to check the toolchain, then write your own indexing and bounds checks for a vector of any length.",
      gelu: "Keep the same launch idea while the work changes. Compare evaluating a function with gathering values from scattered rows.",
      conv1d: "Nearby outputs share inputs. Rearrange the loads and see when neighboring threads can reuse what was just fetched.",
      transpose: "A transpose turns convenient reads into awkward writes. Try a shared tile, then reuse the technique for convolution and matrix multiplication.",
      reduction: "Many inputs now contribute to one result. Coordinate the threads so each contribution arrives exactly once.",
      row_softmax: "A whole row needs the same statistic. Measure the cost of reading it again during normalization or loss calculation.",
      gemm_fp16: "Try smaller inputs for a matrix product. Check how the precision of the accumulated sum affects the answer.",
      spmv_csr: "Sparse rows have uneven lengths. Decide how the lanes of a warp can share one row without wasting most of their time.",
      top_k: "Some outputs depend on rank. Follow values and their indices as neighboring blocks select, merge and sort them.",
      moe_matmul: "Tokens now choose different experts. Organize many uneven matrix products into work the GPU can schedule together.",
      attention: "Combine tiling and row reductions in attention. Add a causal boundary and change precision without losing the reference result.",
    },
  },
  triton: {
    hook: "The compiler already gives you a working GPU kernel. Can you find a case where writing your own is worth the effort?",
    journey: "Race a Triton program against torch.compile. Begin with a vector, move through matrix multiplication and attention, and look for a pair of operations that can share a single pass through memory.",
    reflect: "Where did the handwritten kernel earn its keep? Show a fair timing and account for the memory traffic behind the difference.",
    chapters: {
      programs_lesson: "Give each program a block of values. Check the last partial block before trusting the first benchmark.",
      rows_lesson: "Let a program own an entire row. How many times does it need to read each value to normalize the row?",
      dot_lesson: "A matrix product reuses values in two directions. Choose tiles for the dot product and check what precision the result needs.",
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
  const intro = story.prompts && Object.hasOwn(story.prompts, item.slug)
    ? story.prompts[item.slug] : story.chapters.get(chapter(item));
  const start = !index || (!previous && index === 1 && items[0].warmup);
  const opening = start ? story.hook + " " + (intro || story.journey)
    : chapter(item) !== chapter(previous) ? intro : "";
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
  const intro = Object.keys(story.chapters)[0] === slug ? story.hook + " " + story.journey
    : Object.hasOwn(story.chapters, slug) ? story.chapters[slug] : "";
  return {
    before: intro ? `<p class="chapter-opening">${esc(intro)}</p>` : "",
    after: story.last === slug ? storyReflection(story) : "",
  };
}
