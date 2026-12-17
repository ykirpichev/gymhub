"use strict";

// Keep the graded identity of every exercise. Numbers always refer to the
// original syllabus, even when placement changes the recommended order.
const ml100 = (() => {
  const root = "#/ml100";
  const title = "GymHub ML 100";
  const keys = (gym, slugs) => slugs.split(" ").map(slug => gym + "/" + slug);
  const tensor = slugs => keys("pytorch-numpy", slugs);
  const theory = slugs => keys("ml-fundamentals", slugs);
  const code = slugs => keys("ml-coding", slugs);
  const llm = slugs => keys("llm-fundamentals", slugs);
  const modules = [
    {
      title: "Arrays & vectorization", lesson: "pytorch-numpy/broadcasting_lesson",
      goal: "A batch has one label per example, yet your calculation compares every prediction with every label. Trace the shapes and fix the mismatch.",
      keys: tensor("broadcast_shape_answer broadcast_bug view_or_copy transpose_strides view_vs_reshape einsum_match repeated_index_add gather_logprobs segment_sum pairwise_sq_dists"),
      prompt: "X has shape (6, 4). Which shape should its row means have so X − means centers each row?",
      options: ["(6,)", "(6, 1)", "(1, 4)"], answer: 1,
      why: "A singleton column repeats each of the six means across its own row."
    },
    {
      title: "Data & evaluation", lesson: "ml-fundamentals/evaluation_lesson",
      goal: "Your first classifier scores suspiciously well. Check who appears in both splits and whether the score hides rare mistakes.",
      keys: [...theory("ml_workflow_order spot_leakage"), ...code("dataset_split standardize_features categorical_preprocessing"),
        ...theory("precision_recall_calc imbalance_metrics kfold_practice"), ...code("binary_metrics_roc_auc multiclass_metrics")],
      prompt: "You want to predict outcomes for new customers. Each customer has several orders. How do you split the data?",
      options: ["Randomly by order", "By order value", "By customer ID"], answer: 2,
      why: "Keeping each customer in one split makes the test reflect performance on unseen people."
    },
    {
      title: "Classical models", lesson: "ml-fundamentals/linear_models_lesson",
      goal: "With a fair test in place, fit a simple baseline. Which mistakes would a tree or a nearest neighbor handle differently?",
      keys: [...theory("ols_objective gd_step"), ...code("linear_regression_gd"), ...theory("sigmoid_calc bce_calc"),
        ...code("logistic_regression_gd knn_classify kmeans"), ...theory("gini_calc"), ...code("decision_tree_split")],
      prompt: "A parameter is 2. Its loss gradient is −4. Where does a gradient descent step of size 0.1 move it?",
      options: ["2.4", "1.6", "−0.4"], answer: 0,
      why: "Subtract the scaled gradient. Here 2 − 0.1 × (−4) gives 2.4."
    },
    {
      title: "Gradients & autograd", lesson: "pytorch-numpy/autograd_lesson",
      goal: "A weight influences the same prediction twice. Follow both paths backward and check your gradient against a tiny change in that weight.",
      keys: [...tensor("chain_rule_value grad_accumulation no_grad_vs_detach used_twice_grad inplace_error"),
        ...code("backward_order unbroadcast_grad gradcheck_read scalar_autograd"), ...tensor("softmax_vjp")],
      prompt: "Two uses of the same weight contribute gradients of 3 and −1 to a summed loss. What gradient reaches the weight?",
      options: ["−1", "1", "2"], answer: 2,
      why: "Reverse mode adds the contributions from both paths, so the gradient is 3 + (−1)."
    },
    {
      title: "Training neural nets", lesson: "pytorch-numpy/training_loop_lesson",
      goal: "Put the gradients to work in a two-layer classifier. Trace one training step before letting the loop run on its own.",
      keys: [...theory("ff_param_count"), ...code("softmax_cross_entropy mlp_backprop"), ...tensor("training_step_order eval_mode"),
        ...code("adam_first_step adamw_steps clip_global_norm warmup_cosine mlp_training_loop")],
      prompt: "Which operation turns off standard PyTorch dropout for validation?",
      options: ["optimizer.zero_grad()", "model.eval()", "torch.no_grad()"], answer: 1,
      why: "Evaluation mode changes dropout behavior. Disabling gradient recording alone leaves dropout active."
    },
    {
      title: "Reliable experiments", lesson: "ml-fundamentals/experiments_lesson",
      goal: "The new classifier wins by a narrow margin. How certain is the improvement, and what would a missed case cost?",
      keys: theory("bias_variance_symptoms loss_curve_causes shift_types accuracy_interval paired_bootstrap ab_sample_size benjamini_hochberg ece_score temperature_fit cost_threshold"),
      prompt: "Two classifiers were tested on the same examples. How should you bootstrap their accuracy difference?",
      options: ["Resample the same example IDs for both", "Resample each classifier independently", "Resample only examples both missed"], answer: 0,
      why: "Paired resampling preserves which examples were easy or difficult for both classifiers."
    },
    {
      title: "Efficient training", lesson: "pytorch-numpy/ddp_lesson",
      goal: "Training is taking too long. Pack uneven batches, change precision and work out what a second GPU would have to share.",
      keys: tensor("steps_per_epoch worker_rng_bug pad_collate token_budget_batches fp16_max needs_scaler scaler_order effective_batch no_sync_choice ring_bytes"),
      prompt: "Four workers each process 8 distinct samples per microbatch. They accumulate 3 microbatches per update. What is the global batch size?",
      options: ["24", "32", "96"], answer: 2,
      why: "Each update combines 4 × 8 × 3 distinct samples."
    },
    {
      title: "Transformers", lesson: "llm-fundamentals/transformer_block_lesson",
      goal: "Move from predicting a label to predicting the next token. Build a GPT forward pass in NumPy and check what each position can see.",
      keys: [...llm("why_scale_sqrt_dk transformer_block_order"), ...code("mha_shapes causal_attention_mask scaled_dot_product_attention rope_apply attention_bugs decoder_block_np causal_lm_loss gpt_forward")],
      prompt: "A causal attention layer uses zero-based positions. Which keys may the query at position 2 attend to, with no padding?",
      options: ["0, 1", "0, 1, 2", "2 and all later positions"], answer: 1,
      why: "The current token and its history are visible. Later tokens would leak future information."
    },
    {
      title: "Retrieval & ranking", lesson: "ml-coding/retrieval_lesson",
      goal: "The model needs a fact from a document. Combine keyword and vector search, then find out which relevant documents slipped through.",
      keys: [...code("tfidf bm25_scores rag_retrieval"), ...llm("recall_at_five mrr_first_hit"), ...code("rank_fusion mmr_select ivf_search ann_recall"), ...llm("rag_failure_match")],
      prompt: "The first relevant result is ranked fourth. What is the reciprocal rank for this query?",
      options: ["0.25", "0.4", "4"], answer: 0,
      why: "Reciprocal rank is one divided by the rank of the first relevant result."
    },
    {
      title: "Production inference", lesson: "llm-fundamentals/serving_lesson",
      goal: "Your demo has a queue of users. Size the cache and the fleet, then explain how long the last person in line will wait.",
      keys: [...llm("serving_metrics prefill_vs_decode"), ...code("kv_cache"),
        ...llm("kv_capacity paged_kv_allocator continuous_batching batching_latency decode_step_time serving_parallelism_costs serving_fleet")],
      prompt: "A fixed-width KV cache holds 512 tokens per request. If the batch doubles at the same context length, how does total KV memory change without sharing?",
      options: ["It stays constant", "It quadruples", "It doubles"], answer: 2,
      why: "Every request needs its own keys and values. Doubling the requests doubles their storage."
    }
  ];

  // Each row is a short transfer question with its own explanation and
  // a related exercise (1-based position in the module) for follow-up.
  const recall = [
    [
      ["Add a (3, 1) column to a (1, 5) row. How many elements are in the result?", ["5", "15", "8"], 1, "The column expands across five columns and the row across three rows. The output is 3 × 5.", 1],
      ["A contiguous 2 × 5 array has element strides (5, 1). What are the strides of its transpose view?", ["(1, 5)", "(2, 1)", "(5, 1)"], 0, "A transpose exchanges the axes and their strides without moving the data.", 4],
      ["Predictions have shape (8, 1) and labels have shape (8,). How many differences does direct subtraction produce?", ["8", "16", "64"], 2, "Right alignment turns the labels into a row. Reshape the labels to (8, 1) to compare paired values.", 2],
      ["A segment receives values 2, 5 and −1. Its sum is 6. What does its mean reducer return?", ["2", "3", "6"], 0, "The divisor is the number of values assigned to the segment. Here 6 ÷ 3 gives 2.", 9]
    ],
    [
      ["A detector raised 40 alerts, of which 10 were false. What is its precision?", ["25%", "75%", "90%"], 1, "Thirty alerts were true positives. Precision is 30 divided by all 40 alerts.", 6],
      ["Before evaluating each cross-validation fold, where should you fit a feature scaler?", ["On every example", "On the held-out fold", "On that fold’s training partition"], 2, "Validation statistics would leak information into the transformation. Fit anew on each training partition.", 4],
      ["A classifier catches 18 of 24 actual positives and raises 30 alerts. What is recall?", ["75%", "60%", "80%"], 0, "Recall divides the 18 hits by the 24 actual positives. Dividing by alerts gives precision.", 6],
      ["A disease occurs in 1% of cases. A model always predicts negative. Which metric is zero?", ["Accuracy", "Positive-class recall", "Specificity"], 1, "Every positive is missed, even though 99% of predictions are correct.", 7]
    ],
    [
      ["A binary logistic model returns a logit of 0. What probability does sigmoid give?", ["0", "1", "0.5"], 2, "At zero, exp(−z) equals 1. The sigmoid is 1 divided by 2.", 4],
      ["A leaf contains four positives and four negatives. What is its Gini impurity?", ["0.5", "0", "1"], 0, "Subtract the sum of squared class fractions from 1. Here 1 − 0.25 − 0.25 = 0.5.", 9],
      ["A one-dimensional k-means cluster contains 1, 2 and 9. Where does the centroid move?", ["2", "4", "6"], 1, "The arithmetic mean minimizes squared distances. The three points sum to 12.", 8],
      ["For loss (w − 5)², start at w = 3. After one gradient descent step with rate 0.25, what is w?", ["2", "3.5", "4"], 2, "The derivative at 3 is −4, so subtracting a quarter of the gradient adds 1.", 2]
    ],
    [
      ["If y = (3x)², what is dy/dx at x = 2?", ["12", "36", "18"], 1, "The outer derivative is twice 6. Multiply by the inner derivative 3.", 1],
      ["A scalar bias is added to four outputs with upstream gradients 1, 2, 3 and 4. What is its gradient?", ["10", "2.5", "4"], 0, "Backpropagation through a broadcast sums every contribution to the shared scalar.", 7],
      ["You backpropagate two separate losses into the same parameter. Its gradients are 2 and 5. Nothing clears them. What is stored?", ["5", "3.5", "7"], 2, "Each backward pass adds to the existing gradient buffer.", 2],
      ["To check a derivative, you evaluate f(x + h) and f(x − h). What divides their difference?", ["h", "2h", "h²"], 1, "The centered difference spans an interval of length 2h.", 8]
    ],
    [
      ["A dense layer maps 4 inputs to 3 outputs with one bias per output. How many parameters are trainable?", ["15", "12", "16"], 0, "There are 12 weights and 3 biases.", 1],
      ["Which change stabilizes softmax for logits [999, 1000] while preserving probabilities?", ["Divide by 1000", "Subtract 1000 from both", "Clip both to 10"], 1, "A common shift cancels in the ratio. The largest exponent is now zero.", 2],
      ["A gradient has norm 12 and the clipping limit is 3. Which multiplier preserves direction and hits the limit?", ["4", "0.5", "0.25"], 2, "Scale all components by the same ratio, 3 divided by 12.", 8],
      ["Every example is duplicated in a deterministic batch. How does the gradient of its mean loss change?", ["It stays the same", "It doubles", "It halves"], 0, "Both the summed gradients and the number of examples double.", 10]
    ],
    [
      ["Training error falls while validation error steadily rises. What should you investigate first?", ["Underfitting", "Overfitting", "Consistent generalization"], 1, "The widening gap suggests the model is fitting training-specific patterns.", 1],
      ["A model assigns 0.8 confidence to 100 predictions, but only 60 are correct. What is the absolute calibration gap in this bin?", ["0.2", "0.6", "0.8"], 0, "Compare mean confidence to observed accuracy. The absolute difference is 0.8 − 0.6.", 8],
      ["What is the effect of increasing a positive temperature when scaling unequal logits before softmax?", ["It changes the top class", "It sharpens probabilities", "It flattens probabilities"], 2, "Dividing by a larger positive number reduces logit differences while preserving their order.", 9],
      ["With variance and power fixed, halving the detectable effect requires roughly how many samples?", ["Half as many", "Four times as many", "Twice as many"], 1, "The usual two-sample approximation scales with the inverse square of the effect.", 6]
    ],
    [
      ["A dataset has 103 examples. With batches of 16 and the partial batch dropped, how many steps are in one epoch?", ["6", "7", "16"], 0, "Six full batches consume 96 examples. The remaining seven are dropped.", 1],
      ["Sequences of lengths 2, 4 and 6 share a batch padded to the longest. How many padding tokens are added?", ["12", "4", "6"], 2, "The batch holds 18 tokens and contains 12 real ones.", 3],
      ["Why scale a loss before backpropagation in FP16 training?", ["To reduce the batch size", "To keep tiny gradients from underflowing", "To eliminate the optimizer"], 1, "Scaling lifts small gradients into range. Unscale before clipping and updating.", 6],
      ["With 8 workers and 4 accumulation steps, what local microbatch gives 256 distinct samples per update?", ["8", "32", "64"], 0, "Divide 256 by 8 workers and 4 microbatches per worker.", 8]
    ],
    [
      ["An attention head uses 64-dimensional keys. What is the standard divisor for its dot products?", ["64", "8", "4"], 1, "Scale by the square root of the key dimension to control score variance.", 1],
      ["Split a model width of 768 evenly across 12 heads. How wide is each head?", ["12", "48", "64"], 2, "Each head receives 768 ÷ 12 channels.", 3],
      ["For one unpadded causal attention head with 4 tokens including the diagonal, how many query-key pairs are visible?", ["10", "6", "16"], 0, "The visible prefix lengths sum to 1 + 2 + 3 + 4.", 4],
      ["To train next-token prediction on [A, B, C, D], which targets align with inputs [A, B, C]?", ["[A, B, C]", "[B, C, D]", "[D, C, B]"], 1, "Each position predicts the token one step ahead.", 9]
    ],
    [
      ["There are 8 relevant documents. A top-five list includes 2 of them. What is recall at five?", ["40%", "25%", "62.5%"], 1, "Recall divides by the total number of relevant documents, giving 2 ÷ 8.", 4],
      ["The first relevant hits are at ranks 1 and 4 for two queries. What is their mean reciprocal rank?", ["0.625", "0.4", "0.75"], 0, "Average the reciprocals. (1 + 0.25) ÷ 2 = 0.625.", 5],
      ["Approximate search returns 7 of the exact top 10 neighbors in its top 10. What is ANN recall at ten?", ["0.3", "1", "0.7"], 2, "The overlap contains seven of the ten exact neighbors.", 9],
      ["The right passage was retrieved and included in the prompt, but the answer contradicts it. What should you check first?", ["Index size", "Answer faithfulness", "Embedding width"], 1, "The evidence reached the model. Compare its claims with the supplied passage.", 10]
    ],
    [
      ["An endpoint receives a long prompt and takes too long to emit its first token. Which phase processes the prompt?", ["Prefill", "Decode only", "Sampling only"], 0, "Prefill processes the input tokens and builds the initial cache.", 2],
      ["With fixed precision and batch size, doubling the cached context length does what to KV storage?", ["Leaves it unchanged", "Quadruples it", "Doubles it"], 2, "Each additional token adds a fixed amount of key and value data.", 4],
      ["One request in a continuous batch finishes. What can the scheduler do at the next step?", ["Wait for the longest request", "Admit a waiting request", "Discard the other requests"], 1, "Continuous batching can reuse the freed slot while the other requests continue.", 6],
      ["Traffic requires 1,200 output tokens per second. Each replica sustains 500, with a 70% utilization target. How many replicas are needed?", ["4", "3", "2"], 0, "Each replica contributes 350 tokens per second at target utilization. Round 1,200 ÷ 350 up to 4.", 10]
    ]
  ];

  // Calendar dates let a review stay due on the intended local day across DST.
  const gaps = [1, 3, 7, 14];
  const recallKey = () => prefKey() + ":recall";
  function calendarDay(date = new Date()) {
    return Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) / 86400000;
  }
  function when(day, today) {
    if (day <= today) return "Due now";
    if (day === today + 1) return "Tomorrow";
    return new Date(day * 86400000).toLocaleDateString(undefined, {month:"short", day:"numeric", timeZone:"UTC"});
  }

  function reviews(data) {
    const today = calendarDay();
    let saved;
    try { saved = JSON.parse(localStorage.getItem(recallKey())); } catch {}
    const records = {};
    const missed = new Set(mistakeBook.entries().filter(x => x.kind === "Answer" && x.due != null && x.due <= Date.now())
      .map(x => x.route));
    const skills = data.sessions.map(mod => {
      const id = mod.keys[0];
      const rec = saved?.[id];
      if (Number.isInteger(rec?.stage) && rec.stage >= 0 && rec.stage <= gaps.length &&
          Number.isInteger(rec.day) && rec.day > 0 && rec.day < 100000 && typeof rec.ok === "boolean") {
        records[id] = {day:rec.day, stage:rec.stage, ok:rec.ok};
      }
      const last = records[id];
      const stage = last?.stage || 0;
      const first = Math.min(...mod.steps.filter(s => s.done).map(s => s.firstDay).filter(Number.isFinite));
      let date = null;
      if (Number.isFinite(first) && stage < gaps.length) {
        date = last ? last.day + (last.ok ? gaps[stage] : 1) : first + gaps[0];
      }
      const mistakes = mod.steps.filter(s => !s.missing && missed.has("#/gym/" + s.key));
      const priority = last?.ok === false ? 3 : mistakes.length ? 2 : mod.missed && !stage ? 1 : 0;
      return {mod, id, last, stage, date, mistakes, priority};
    });
    const due = skills.filter(s => s.date != null && s.date <= today)
      .sort((a,b) => b.priority - a.priority || a.date - b.date || a.mod.index - b.mod.index);
    const remaining = Math.max(0, 2 - Object.values(records).filter(r => r.day === today).length);
    return {skills, due, records, today, remaining, batch:due.slice(0, remaining)};
  }

  function skillPanel(data, board) {
    const {skills, due, today, batch, remaining} = reviews(data);
    const upcoming = skills.filter(s => s.date > today).sort((a,b) => a.date-b.date)[0];
    const first = batch[0];
    const headline = first ? first.mod.title : !remaining ? "Today’s two checks are done"
      : upcoming ? "Next check · " + when(upcoming.date,today) : "Skill profile";
    const detail = first ? (first.last?.ok === false ? "Revisit the concept you missed last time."
      : first.mistakes.length ? "You have a mistake to revisit here."
      : first.priority ? "This topic came up in placement." : "Recall what you practiced without opening your notes.")
      : !remaining && due.length ? "More topics are waiting for tomorrow." : upcoming ? upcoming.mod.title
      : data.done ? "You’re caught up on recall." : "Your first recall check opens the day after a graded solve.";
    const code = (board?.due || []).map(r => data.steps.find(s => s.key === r.gym + "/" + r.slug && s.kind === "code")).filter(Boolean);
    const errors = skills.flatMap(s => s.mistakes);
    if (!data.done && !errors.length && !code.length) return "";
    return `<section class="panel ml-recall" aria-label="Adaptive review">
      <div class="studio-head"><div><div class="studio-kicker">Adaptive review${due.length ? " · " + due.length + " due" : ""}</div>
      <h2>${esc(headline)}</h2><p>${esc(detail)}</p></div>
      ${first ? `<a class="button primary" href="${root}/review">Start review · ${batch.length} min →</a>` : ""}</div>
      <details><summary>${headline === "Skill profile" ? "View all ten modules" : "Skill profile"} · ${data.done}/100 solved</summary>
        <p>Each module has four recall checks. Start the day after your first solve, then return after 3, 7 and 14 days. Miss a check and retry tomorrow. Up to two checks a day.</p>
        ${skills.map(s => `<a class="ml-skill" href="${s.mod.href}">
          <b>${s.mod.title}</b><span>${s.mod.done}/10 solved</span><span>${s.stage}/4 recalled</span>
          <span>${s.stage === gaps.length ? "Cycle complete" : s.date == null ? "Awaiting first solve" :
            (s.last?.ok === false ? "Retry · " : "") + (s.date <= today && !remaining ? "Tomorrow" : when(s.date,today))}</span></a>`).join("")}
        <p>Recall results stay in this browser for your account. They don’t change graded progress or your next exercise.</p>
      </details>
      ${errors.length || code.length ? `<details><summary>Due exercises from your notebook and Home</summary>
        ${errors.map(s => `<a class="ml-retry" href="${s.href}">Retry · ${esc(s.title)}</a>`).join("")}
        ${code.map(s => `<a class="ml-retry" href="#/review/${s.key}">Solve from scratch · ${esc(s.title)}</a>`).join("")}
      </details>` : ""}
    </section>`;
  }

  function reviewSession(data) {
    setCrumbs([[title, root], ["Adaptive review", null]]);
    const owner = recallKey();
    const {batch, today} = reviews(data);
    function ask(i) {
      const item = batch[i];
      const {mod, stage} = item;
      const [prompt, options, answer, why, exercise] = recall[mod.index][stage];
      const practice = mod.steps[exercise-1];
      view.innerHTML = `<section class="studio ml-check panel ml-quiz">
        <div class="studio-head"><b>ML 100 · Adaptive review</b><a href="${root}">Review later</a></div>
        <progress aria-label="Checks answered" value="${i}" max="${batch.length}"></progress>
        <form><fieldset><legend tabindex="-1"><small>Check ${i+1} of ${batch.length} · ${mod.title}</small>${esc(prompt)}</legend>
          ${options.map((option,n) => `<label><input type="radio" name="answer" value="${n}" required>${esc(option)}</label>`).join("")}
        </fieldset><button class="primary">Check answer</button></form>
        <div role="status" tabindex="-1"></div>
      </section>`;
      const form = view.querySelector("form");
      form.querySelector("legend").focus();
      let submitted = false;
      form.onsubmit = event => {
        event.preventDefault();
        if (submitted || !form.isConnected || !form.querySelector(":checked")) return;
        submitted = true;
        const ok = Number(new FormData(form).get("answer")) === answer;
        view.querySelector(".ml-quiz progress").value = i+1;
        const labels = form.querySelectorAll("label");
        if (!ok) form.querySelector(":checked").closest("label").classList.add("ml-wrong");
        labels[answer].classList.add("ml-right");
        form.querySelector("fieldset").disabled = true;
        form.querySelector("button").hidden = true;
        const result = view.querySelector(".ml-quiz [role=status]");
        const current = reviews(data);
        const fresh = current.today === today && owner === recallKey() &&
          current.batch.some(s => s.id === item.id && s.stage === stage);
        const passed = stage + Number(ok);
        let note = "The review schedule changed. Reopen ML 100 to see what’s due.";
        let recorded = false;
        if (fresh) {
          current.records[item.id] = {day:today, ok, stage:passed};
          try {
            localStorage.setItem(owner, JSON.stringify(current.records));
            recorded = true;
            note = !ok ? "Retry tomorrow." : passed === gaps.length ? "Review cycle complete."
              : "Next check · " + when(today + gaps[passed],today);
          } catch { note = "Browser storage is unavailable. This result couldn’t be saved."; }
        }
        const more = recorded && i+1 < batch.length;
        result.innerHTML = `<h2>${ok ? "Correct" : "Review this step"}</h2>
          <p><b>${esc(options[answer])}</b> · ${esc(why)}</p><p>${esc(note)}</p>
          <div class="ml-actions">${more ? '<button class="primary">Next check →</button>' : `<a class="button primary" href="${root}">Back to ML 100 →</a>`}
          ${!ok && !practice.missing ? `<a href="${practice.href}">Practice · ${esc(practice.title)}</a>` : ""}</div>`;
        if (more) result.querySelector("button").onclick = () => ask(i+1);
        result.focus();
      };
      window.scrollTo(0,0);
    }
    ask(0);
  }

  const prefKey = () => state.guest ? "gymhub:guest:v1:ml100" : "gymhub:ml100:v1:" + state.me.user.uid;
  function preferences() {
    try {
      const saved = JSON.parse(localStorage.getItem(prefKey()));
      const answers = saved?.answers;
      const valid = Array.isArray(answers) && answers.length === modules.length &&
        answers.every((n,i) => Number.isInteger(n) && modules[i].options[n]);
      return {answers: valid ? answers : null, last: saved?.last};
    } catch { return {}; }
  }
  function save(prefs) {
    try { localStorage.setItem(prefKey(), JSON.stringify(prefs)); return true; }
    catch { return false; }
  }

  const ready = step => !step.done && !step.missing;
  function plan(gyms, prefs = preferences()) {
    const catalog = new Map();
    for (const gym of gyms) {
      for (const p of gym.problem_list || []) {
        if (!p.warmup) catalog.set(gym.id + "/" + p.slug, {gym, p});
      }
    }
    let number = 0;
    const sessions = modules.map((mod, index) => {
      const steps = mod.keys.map(key => {
        const {gym, p} = catalog.get(key) || {};
        const base = {key, number: ++number, module: index + 1};
        if (!p || p.kind === "lesson") return {...base, missing:true};
        return {...base, title:p.title, kind:p.kind || "code", minutes:Number(p.minutes) || 0,
          firstDay:Math.min(...Object.values(gym.progress?.exercises?.[p.slug]?.langs || {})
            .filter(lang => lang.first_solved).map(lang => calendarDay(new Date(lang.first_solved))).filter(Number.isFinite)),
          done:isSolved(gym, p.slug), href:root + "/" + key,
          offline:(!p.kind || p.kind === "code") && (gym.gradable === false || state.me?.can_run === false)};
      });
      return {...mod, index, href:root + "/module/" + (index+1), steps,
        lesson:catalog.has(mod.lesson) ? mod.lesson : null,
        missed: Boolean(prefs.answers && prefs.answers[index] !== mod.answer),
        done:steps.filter(s => s.done).length};
    });
    const order = [...sessions].sort((a,b) => Number(b.missed) - Number(a.missed));
    const steps = order.flatMap(m => m.steps);
    // Stay in a module the learner chose until they finish it, even if
    // placement originally recommended starting somewhere else.
    const last = steps.find(s => s.key === prefs.last && !s.missing);
    const previous = last && ready(last) ? last : null;
    const active = last && sessions[last.module-1];
    const next = previous || active?.steps.find(ready) || steps.find(ready);
    return {title, root, sessions, steps, order, unit:"Module", previous, next,
      done:steps.filter(s => s.done).length, missing:steps.filter(s => s.missing).length, prefs};
  }

  function currentPlan(gyms) {
    const prefs = preferences();
    if (!prefs.last) return null;
    const data = plan(gyms, prefs);
    return data.missing === data.steps.length ? null : {...data, recommendedStep:data.next};
  }

  function entry(gyms, {featured = false} = {}) {
    if (!gyms.some(g => g.id === "ml-coding")) return "";
    const data = plan(gyms);
    if (data.missing === data.steps.length) return "";
    if (featured) {
      const resume = data.done > 0 && data.next;
      const caption = resume ? `<strong>Next up</strong> ${esc(resume.title)}`
        : data.done === 100 ? "All 10 modules complete" : data.done ? "All available exercises solved"
        : "10 modules from NumPy to production inference";
      return `<section class="studio-feature studio-banner">
        <h2>${resume ? `<a class="ml-entry" href="${root}">${title}</a>` : title}</h2>
        <p>${caption}</p>
        <div class="studio-actions">
          ${resume ? `<a class="button" href="${resume.href}">Continue ${studioIcon("arrow")}</a>`
            : `<a class="ml-entry button" href="${root}">${data.done ? "Review course" : "Explore course"} ${studioIcon("arrow")}</a>`}
          <span class="studio-progress"><progress aria-label="ML 100 progress" value="${data.done}" max="100"></progress>
            ${data.done} of 100 solved</span>
        </div>
      </section>`;
    }
    const description = data.done === 100 ? "Review your work"
      : data.done && data.next ? "Next up · " + esc(data.next.title)
      : "10 modules from NumPy to production inference";
    return `<a class="ml-entry ml-compact panel" href="${root}"><span class="studio-mark">${studioIcon("nodes")}</span>
      <span><b>${title}</b><small>${description}</small></span>
      <span class="studio-progress"><progress aria-label="ML 100 progress" value="${data.done}" max="100"></progress>
        ${data.done} of 100 solved</span>${studioIcon("arrow")}</a>`;
  }

  // A private copy has its own checkmarks. Keep longer exercises intact.
  function privatePlan(gyms, index, minutes) {
    const mod = plan(gyms).sessions[index-1];
    const days = [];
    let spent = 0;
    for (const step of mod?.steps || []) {
      if (!ready(step)) continue;
      if (!days.length || spent + step.minutes > minutes) {
        days.push({title:step.title, goal:mod.goal, steps:[]});
        spent = 0;
      }
      days.at(-1).steps.push(step.key);
      spent += step.minutes;
    }
    return {title:"ML 100 · " + (mod?.title || "Study"), days};
  }

  function placement(gyms) {
    setCrumbs([[title, root], ["Placement", null]]);
    const answers = [];
    function ask(i) {
      const mod = modules[i];
      view.innerHTML = `<section class="studio ml-check panel">
        <div class="studio-head"><b>ML 100 · Placement</b><a href="${root}">Exit check</a></div>
        <progress aria-label="Questions answered" value="${i}" max="10"></progress>
        <form><fieldset><legend tabindex="-1"><small>Question ${i+1} of 10 · ${mod.title}</small>${mod.prompt}</legend>
        ${mod.options.map((text, j) => `<label><input type="radio" name="answer" required value="${j}" ${answers[i] === j ? "checked" : ""}>${text}</label>`).join("")}
        </fieldset><div class="studio-head"><button type="button" ${i ? "" : "disabled"}>Back</button>
        <button class="primary">${i === 9 ? "See my path" : "Next"} →</button></div></form>
        <p class="muted">This check sets your study order in this browser. Only graded exercises count toward 100.</p>
      </section>`;
      const form = view.querySelector("form");
      form.querySelector("legend").focus();
      form.querySelector('[type="button"]').onclick = () => ask(i-1);
      form.onsubmit = event => {
        event.preventDefault();
        answers[i] = Number(new FormData(form).get("answer"));
        if (i < modules.length-1) return ask(i+1);
        const prefs = {answers};
        const saved = save(prefs);
        const data = plan(gyms, prefs);
        if (saved) location.replace(root + "/results");
        else results(data, false);
      };
    }
    ask(0);
  }

  function results(data, saved = true) {
    const {order, next, prefs} = data;
    const missed = order.filter(m => m.missed).length;
    setCrumbs([[title, root], ["Placement results", null]]);
    view.innerHTML = `<section class="studio ml-check panel">
      <div class="studio-head"><b>ML 100 · Placement</b><a href="${root}/check">Retake check</a></div>
      <h1 tabindex="-1">${10-missed} of 10 correct</h1>
      <p>${missed ? "Start with the topics you missed, then complete the remaining modules." : "You answered every check correctly. Continue with graded practice."}
      Your existing solves still count.</p>
      ${!saved ? '<p class="notice">Browser storage is unavailable. This order will reset when you leave.</p>' : ""}
      <a class="button primary" href="${next?.href || root}">${next ? "Continue with " + esc(next.title) : "View curriculum"} →</a>
      ${order.map(m => `<details ${m.missed ? "open" : ""}><summary>${m.missed ? "Review" : "✓"} · ${m.title}</summary>
        <p>${m.prompt}</p><p>Your answer · ${m.options[prefs.answers[m.index]]}</p>
        <p><b>${m.options[m.answer]}</b> · ${m.why}</p><a href="${m.href}">Open module →</a></details>`).join("")}
      <p><a href="${root}">View curriculum</a></p></section>`;
    view.querySelector("h1").focus();
    window.scrollTo(0, 0);
  }

  function row(step, next) {
    const number = String(step.number).padStart(2, "0");
    if (step.missing) return `<div class="ml-row muted"><span>${number}</span>Unavailable on this board</div>`;
    return `<a href="${step.href}" class="ml-row ${step.done ? "solved" : next === step ? "up-next" : ""}">
      <span aria-label="${step.done ? "Solved" : "Exercise " + number}">${step.done ? "✓" : number}</span>
      <b>${esc(step.title)}</b><small>${step.kind === "code" ? "Code" : "Check"}</small>
      <small>${step.minutes} min</small></a>`;
  }

  function overview(data, index, board) {
    const {sessions, next, done, missing, prefs} = data;
    const mod = sessions[index-1] || sessions[(next?.module || 1)-1];
    const target = mod.steps.includes(next) ? next : mod.steps.find(ready);
    const remaining = mod.steps.filter(ready);
    const minutes = remaining.reduce((total,s) => total + s.minutes, 0);
    const recommended = next && sessions[next.module-1];
    const checked = Boolean(prefs.answers);
    setCrumbs([["Learn", "#/gyms"], [title, null]]);
    view.innerHTML = `<div class="studio ml-path">
      <header class="ml-hero">
        <div><div class="studio-kicker">Machine learning engineering</div>
          <h1>GymHub ML 100</h1>
          <p>${done === 100 ? "All 100 solved. If traffic doubled tomorrow, what would you measure before adding another GPU?"
            : "A model works on one example. Can you trust it with a thousand requests at once? Start with a batch of predictions, train a classifier and take a transformer from a notebook to a serving plan."}</p>
          <a href="${root}/${checked ? "results" : "check"}">${checked ? "View placement results" : "Find my starting point · 10 questions"} →</a>
        </div>
        <div class="ml-meter"><b>${done} <span>/ 100 solved</span></b>
          <div aria-hidden="true">${sessions.flatMap(m => m.steps).map(s => `<i class="${s.done ? "done" : s === next ? "next" : s.missing ? "missing" : ""}"></i>`).join("")}</div>
        </div>
      </header>
      ${missing ? `<p class="notice">${missing} of 100 exercises unavailable here. Missing exercises stay in the curriculum and are skipped in recommendations. <button id="ml-reload">Check again</button></p>` : ""}
      <a class="ml-week-entry" href="${weeklyRoot}">
        <b>Weekly challenge</b><span>Two checks and a Python task · New every Monday</span><strong>Open →</strong>
      </a>
      ${skillPanel(data, board)}
      <div class="ml-layout">
        <aside class="panel">
          <div class="studio-head"><h2>Curriculum</h2><small>${sessions.filter(m => m.done === 10).length} / 10 complete</small></div>
          <nav aria-label="ML 100 modules">${sessions.map(m => `<a href="${m.href}" ${mod === m ? 'aria-current="page"' : ""}>
            <span>${String(m.index+1).padStart(2,"0")}</span><b>${m.title}</b><small>${m.done === 10 ? "✓" : m.done + "/10"}</small></a>`).join("")}</nav>
          <select aria-label="Choose a module">${sessions.map(m => `<option value="${m.href}" ${mod === m ? "selected" : ""}>${m.index+1}. ${m.title} · ${m.done}/10</option>`).join("")}</select>
        </aside>
        <section class="panel ml-detail">
          <div class="ml-intro">
            <div class="studio-kicker">Module ${mod.index+1} ${mod.missed && target ? " · Placement review" : ""}
              · ${minutes ? minutes + " min left" : mod.done === 10 ? "Complete" : "Unavailable"}</div>
            <h2>${mod.title}</h2><p>${mod.goal}</p>
            <div class="ml-actions">${target ? `<a class="button primary" href="${target.href}">${target === data.previous ? "Resume" : mod.done ? "Continue" : "Start module"} →</a>`
              : next ? `<a class="button primary" href="${recommended.href}">Next · ${recommended.title} →</a>` : ""}
              ${mod.lesson ? `<a href="${root}/lesson/${mod.lesson}">Read lesson</a>` : ""}
              ${target && !state.guest ? '<button id="ml-private" aria-expanded="false">Study privately</button>' : ""}
            </div>
            <div class="ml-copy" hidden>
              <p>Make a private plan for the ${remaining.length} available unsolved exercises in this module. Longer tasks get their own day. Private checkmarks stay separate from graded solves.</p>
              <label>Daily target <select id="ml-pace">${[30,45,60,90].map(n => `<option value="${n}">${n} min</option>`).join("")}</select></label>
              <a id="ml-preview" href="#/plans/ml100/${mod.index+1}/30">Preview plan →</a>
            </div>
            ${remaining.some(s => s.offline) ? '<p class="notice">Code grading is unavailable. You can still answer questions or study privately. <a href="#/compute">Check compute</a></p>' : ""}
          </div>
          ${mod.steps.map(step => row(step, target)).join("")}
        </section>
      </div>
      <p class="prep-note">Solves carry over from the original courses. Placement and your resume point stay in this browser.
        <a href="${root}/shared">Manage shared solutions</a></p>
    </div>`;
    const picker = view.querySelector("aside select");
    picker.onchange = () => { location.hash = picker.value; };
    view.querySelector("#ml-reload")?.addEventListener("click", state.guest ? () => location.reload() : route);
    view.querySelector("#ml-private")?.addEventListener("click", event => {
      const copy = view.querySelector(".ml-copy");
      copy.hidden = !copy.hidden;
      event.currentTarget.setAttribute("aria-expanded", String(!copy.hidden));
    });
    view.querySelector("#ml-pace").onchange = event => {
      view.querySelector("#ml-preview").href = "#/plans/ml100/" + (mod.index+1) + "/" + event.target.value;
    };
  }

  function solutionsLink(step, week = "") {
    if (step?.kind !== "code") return "";
    return `<a href="${root}/solutions/${step.key}${week ? "/" + week : ""}">Community solutions</a>`;
  }

  const solutionAPI = "/api/ml100/solutions";

  function wireReports(panel, endpoint, others) {
    for (const form of panel.querySelectorAll(".ml-flag")) {
      form.onsubmit = async event => {
        event.preventDefault();
        const button = form.querySelector("button");
        const message = form.querySelector("[role=alert]");
        button.disabled = true;
        message.textContent = "";
        try {
          await api(endpoint + "/report", {method:"POST", body:JSON.stringify({
            publication:others[form.dataset.index].publication, reason:form.elements.reason.value
          })});
          // Preserve any unsent explanation in the separate publication form.
          const notice = document.createElement("p");
          notice.setAttribute("role", "status");
          notice.tabIndex = -1;
          notice.textContent = "Reported to the board admins. This version is hidden for you.";
          form.closest(".ml-approach").replaceWith(notice);
          notice.focus();
        } catch (error) {
          message.textContent = error.message;
          button.disabled = false;
        }
      };
    }
  }

  async function reportQueue(data, scope, message = "") {
    const endpoint = solutionAPI + "/reports";
    if (!state.me.user.is_admin) {
      view.innerHTML = `<section class="panel">Only board admins can review reports. <a href="${root}">Back to ML 100</a></section>`;
      return;
    }
    const rows = await api(endpoint);
    if (scope !== state.selectionScope) return;
    setCrumbs([["Admin", "#/admin"], ["Solution reports", null]]);
    view.innerHTML = `<section class="studio ml-community ml-moderate">
      <a href="#/admin">← Admin</a>
      <header class="studio-head"><h1>Reported solutions</h1><button id="ml-update-queue">Refresh</button></header>
      <p role="status">${esc(message)}</p>
      ${rows.length ? rows.map((row,i) => {
        const key = row.gym + "/" + row.slug;
        const step = data.steps.find(s => s.key === key);
        return `<article class="panel">
          <div class="studio-kicker">${row.count} ${row.count === 1 ? "report" : "reports"} · ${esc(ago(row.first_at))}</div>
          <h2>${esc(step?.title || key)}</h2>
          <p>${Object.entries(row.reasons).map(([reason,count]) => esc(reason) + " (" + count + ")").join(" · ")}</p>
          <button data-review="${i}">Review solution</button>
          <div class="ml-evidence"></div><span role="alert"></span>
        </article>`;
      }).join("") : '<p class="panel">No open solution reports.</p>'}
    </section>`;
    const panel = view.querySelector(".ml-moderate");
    panel.querySelector("#ml-update-queue").onclick = route;
    for (const button of panel.querySelectorAll("[data-review]")) {
      button.onclick = async () => {
        const item = rows[button.dataset.review];
        const base = endpoint + "/" + encodeURIComponent(item.publication);
        const box = button.closest("article");
        const evidence = box.querySelector(".ml-evidence");
        const error = box.querySelector("[role=alert]");
        button.disabled = true;
        error.textContent = "";
        try {
          const post = await api(base + "/review");
          if (!box.isConnected) return;
          button.remove();
          evidence.innerHTML = `${post.available ?
            `<h3>Reported version</h3><p>${esc(post.note)}</p><pre tabindex="0"><code>${esc(post.code)}</code></pre>
            <p>Hiding removes this version from the community feed. The author keeps their code and grade.</p>` :
            "<p>This version is no longer shared. You can close the reports.</p>"}
            <div class="ml-actions"><button data-decision="dismiss">Dismiss reports</button>
            ${post.available ? '<button data-decision="hide">Hide solution</button>' : ""}</div>`;
          for (const action of evidence.querySelectorAll("button")) {
            action.onclick = async () => {
              const choice = action.dataset.decision;
              const controls = evidence.querySelectorAll("button");
              controls.forEach(b => b.disabled = true);
              try {
                await api(base + "/resolve", {method:"POST", body:JSON.stringify({action:choice})});
                if (!box.isConnected) return;
                await reportQueue(data, scope, choice === "hide" ? "Solution hidden. Reports closed." : "Reports dismissed.");
              } catch (err) {
                error.textContent = err.message;
                controls.forEach(b => b.disabled = false);
              }
            };
          }
        } catch (err) {
          error.textContent = err.message;
          button.disabled = false;
        }
      };
    }
  }

  async function sharedSolutions(data, scope) {
    const rows = await api(solutionAPI);
    if (scope !== state.selectionScope) return;
    setCrumbs([[title, root], ["Shared solutions", null]]);
    view.innerHTML = `<section class="studio ml-community">
      <a href="${root}">← ML 100</a>
      <header><h1>Your shared solutions</h1></header>
      <p role="status">${rows.length ? "Stop sharing at any time. Your saved submissions stay in your account." :
        "You haven’t shared a solution. Open Community solutions on a Python exercise after you pass it."}</p>
      ${rows.map(({gym, slug, note, hidden}, i) => {
        const step = data.steps.find(s => s.key === gym + "/" + slug && !s.missing);
        return `<section class="panel"><h2>${step ? esc(step.title) : esc(gym + "/" + slug)}</h2>
          ${hidden ? '<p class="notice">Hidden by a board admin.</p>' : ""}
          <p>${esc(note)}</p><div class="ml-actions">${solutionsLink(step)}
          <button data-withdraw="${i}">Stop sharing</button></div></section>`;
      }).join("")}</section>`;
    const status = view.querySelector("[role=status]");
    for (const button of view.querySelectorAll("[data-withdraw]")) {
      button.onclick = async () => {
        const {gym,slug} = rows[button.dataset.withdraw];
        button.disabled = true;
        try {
          await api(solutionAPI + "/" + encodeURIComponent(gym) + "/" + encodeURIComponent(slug), {method:"DELETE"});
          button.closest(".panel").remove();
          status.textContent = "Sharing stopped. Your saved submission is unchanged.";
        } catch (error) {
          status.textContent = error.message;
          button.disabled = false;
        }
      };
    }
  }

  async function solutions(data, parts, scope) {
    const step = data.steps.find(s => !s.missing && s.kind === "code" && s.key === parts.slice(2,4).join("/"));
    if (!step) {
      view.innerHTML = `<div class="studio panel">Exercise unavailable. <a href="${root}">Back to ML 100</a></div>`;
      return;
    }
    const back = /^\d{4}-\d{2}-\d{2}$/.test(parts[4]) ? weeklyRoot + "/" + parts[4] + "/" + step.key : step.href;
    const endpoint = solutionAPI + "/" + step.key;
    setCrumbs([[title, root], [step.title, back], ["Community solutions", null]]);

    async function load(message = "") {
      let card;
      try {
        card = await api(endpoint);
      } catch (error) {
        if (scope !== state.selectionScope || error.status === 401) return;
        view.innerHTML = `<div class="studio panel"><p>${esc(error.message)}</p><a href="${back}">Back to exercise</a></div>`;
        return;
      }
      if (scope !== state.selectionScope) return;
      const {candidate, mine, shared, passed, others} = card;
      const code = text => `<pre tabindex="0"><code>${esc(text)}</code></pre>`;
      view.innerHTML = `<section class="studio ml-community">
        <a href="${back}">← ${esc(step.title)}</a>
        <header><div class="studio-kicker">ML 100 · Python</div><h1>Community solutions</h1></header>
        <p role="status">${esc(message)}</p>
        ${!passed ? `<section class="panel"><h2>Try it first</h2>
          <p>Pass the current Python tests for ${esc(step.title)} to compare approaches and share your own.</p>
          <a class="button" href="${back}">Open exercise →</a></section>` : ""}
        ${shared ? `<section class="panel"><h2>Your shared solution</h2>
          ${mine?.hidden ? '<p class="notice">An admin hid this version. You can withdraw it or share a revised solution.</p>' : ""}
          ${mine ? `<p>${esc(mine.note)}</p><details><summary>View shared code</summary>${code(mine.code)}</details>`
            : "<p>This solution is hidden because the passing submission is no longer current.</p>"}
          <button id="ml-withdraw">Stop sharing</button></section>` : ""}
        ${passed ? `<section class="panel"><h2>Recent approaches</h2>
          ${others.length ? others.map((other,i) => `<details class="ml-approach">
            <summary>Approach ${i+1} · ${esc(other.note)}</summary>${code(other.code)}
            <details class="ml-report"><summary>Report this approach</summary>
              <form class="ml-flag" data-index="${i}">
                <p>This will hide this version for you and send it to board admins for review.</p>
                <label>Reason <select name="reason" required><option value="">Choose a reason</option>
                  ${Object.entries(card.reasons).map(([id,label]) => `<option value="${esc(id)}">${esc(label)}</option>`).join("")}
                </select></label>
                <button>Send report</button><span role="alert"></span>
              </form>
            </details>
          </details>`).join("")
            : "<p>No other learners have shared a solution yet.</p>"}</section>
          ${candidate ? `<details class="panel ml-publish"><summary>${shared ? "Update your solution" : "Share your solution"}</summary>
            <p>Review your latest passing submission. Other learners who pass these tests can see this code and explanation. Your profile stays private. Remove personal details and secrets before sharing.</p>
            ${code(candidate.code)}
            <form><label>How does your solution work?
              <textarea required maxlength="600" rows="3" placeholder="Describe your approach and one tradeoff.">${esc(mine?.note || "")}</textarea>
            </label>
            <p>${shared ? "Publishing replaces your previous solution. " : ""}Later edits stay private until you share again.</p>
            <button class="primary">${shared ? "Replace shared solution" : "Publish solution"}</button>
            <span role="alert"></span></form></details>` : '<p>Your submission exceeds the 32,000 character sharing limit.</p>'}` : ""}
      </section>`;
      const panel = view.querySelector(".ml-community");
      wireReports(panel, endpoint, others);
      async function change(method, body, message) {
        const buttons = panel.querySelectorAll("button");
        buttons.forEach(b => b.disabled = true);
        try {
          await api(endpoint, {method, body:body && JSON.stringify(body)});
          if (scope === state.selectionScope) await load(message);
        } catch (error) {
          panel.querySelector(method === "POST" ? ".ml-publish [role=alert]" : "[role=status]").textContent = error.message;
          buttons.forEach(b => b.disabled = false);
        }
      }
      panel.querySelector("#ml-withdraw")?.addEventListener("click", () =>
        change("DELETE", null, "Sharing stopped. Your saved submission is unchanged."));
      panel.querySelector(".ml-publish form")?.addEventListener("submit", event => {
        event.preventDefault();
        const note = panel.querySelector("textarea").value.trim();
        if (!note) {
          panel.querySelector(".ml-publish [role=alert]").textContent = "Add an explanation first.";
          return;
        }
        change("POST", {job:candidate.job, note}, "Solution shared with learners who passed this exercise.");
      });
      window.scrollTo(0, 0);
    }
    await load();
  }

  const weeklyRoot = root + "/weekly";

  async function weekly(data, parts, scope) {
    let card;
    try {
      card = await api("/api/ml100/weekly" + (parts[2] ? "?week=" + encodeURIComponent(parts[2]) : ""));
    } catch (error) {
      if (scope !== state.selectionScope || error.status === 401) return;
      setCrumbs([[title, root], ["Weekly challenge", null]]);
      view.innerHTML = `<div class="studio panel"><h2>${error.status === 404 ? "Challenge unavailable" : "Couldn’t load this week’s results"}</h2>
        <p><a href="${weeklyRoot}">This week’s challenge</a> · <a href="${root}">Back to ML 100</a></p>
        <button type="button">Try again</button></div>`;
      view.querySelector("button").onclick = route;
      return;
    }
    if (scope !== state.selectionScope) return;
    const href = weeklyRoot + "/" + card.week;
    const tasks = card.steps.map(({key,status}, i) => {
      const step = data.steps.find(s => s.key === key);
      return {...step, status, number:i+1, missing:!step || step.missing, href:href + "/" + key};
    });
    const requested = parts.slice(3).join("/");
    const task = tasks.find(s => !s.missing && s.key === requested);
    const available = s => !s.missing && s.status !== "passed" && s.status !== "pending";
    if (task) {
      await renderProblem(...task.key.split("/"), false, true);
      if (scope !== state.selectionScope) return;
      setCrumbs([[title, root], [card.title, href], [task.title, null]]);
      const next = tasks.slice(task.number).find(s => !s.missing && (!card.active || available(s)));
      const bar = `<nav class="course-nav prep-bar" aria-label="Weekly challenge" data-step="${task.key}">
        <a href="${href}">← ${card.active ? "Weekly challenge" : "Practice"}</a>
        ${solutionsLink(task, card.week)}
        <span class="prep-position">Task ${task.number} of 3</span><span class="spacer"></span>
        <small class="prep-solved" role="status">${card.active && task.status === "passed" ? "✓ Complete" : ""}</small>
        <a class="button" href="${next?.href || href}">${next ? "Next task" : "View results"} →</a></nav>`;
      const page = view.querySelector(".question-page");
      (page || view).insertAdjacentHTML("afterbegin", bar);
      if (page) page.insertAdjacentHTML("beforeend", bar);
      window.scrollTo(0, 0);
      return;
    }

    const passed = tasks.filter(s => s.status === "passed").length;
    const complete = passed === tasks.length;
    const next = card.active && tasks.find(s => available(s) && !s.offline);
    const pending = tasks.some(s => s.status === "pending");
    const minutes = tasks.reduce((sum,s) => sum + (s.minutes || 0), 0);
    const date = day => new Date(day + "T00:00:00Z").toLocaleDateString("en-US",
      {month:"short", day:"numeric", year:"numeric", timeZone:"UTC"});
    const labels = {passed:"✓ Passed", retry:card.active ? "Retry" : "Attempted", open:card.active ? "Start →" : "Practice", pending:"Grading"};
    setCrumbs([[title, root], ["Weekly challenge", null]]);
    view.innerHTML = `<section class="studio ml-week">
      <div class="studio-head">
        <a href="${root}">← ML 100</a>
        <button id="ml-share">Copy challenge link</button>
      </div>
      <div role="status" id="ml-share-result"></div>
      <header class="ml-hero">
        <div><div class="studio-kicker">Weekly challenge · ${date(card.week)}</div>
          <h1>${esc(card.title)}</h1><p>${esc(card.brief)}</p>
          ${next ? `<a href="${next.href}">${passed ? "Continue" : "Start"} · ${esc(next.title)} →</a>`
            : !card.active ? `<a href="${weeklyRoot}">Open this week’s challenge →</a>` : ""}
        </div>
        <div class="ml-score"><b>${passed} / 3</b><span>${complete ? "Challenge complete" : card.active ? "Tasks passed" : "Final score"}</span></div>
      </header>
      <section class="panel">
        <div class="studio-head"><h2>${card.active ? "Your tasks" : "Practice again"}</h2>
          <span class="muted">${tasks.some(s => s.missing) ? "Partial catalog" : minutes + " min · 2 checks + Python"}</span></div>
        ${tasks.map(s => s.missing ? `<div class="ml-task muted">${s.number} · Unavailable on this board</div>` :
          `<a class="ml-task ${s.status}" href="${s.href}"><span>${s.status === "passed" ? "✓" : s.number}</span>
            <div><b>${esc(s.title)}</b><small>${s.kind === "code" ? "Python" : "Check"} · ${s.minutes} min</small></div>
            <strong>${s.offline && available(s) ? "View" : labels[s.status]}</strong></a>`).join("")}
        ${pending ? '<p role="status">Grading in progress. <button id="ml-refresh">Refresh results</button></p>' : ""}
        ${tasks.some(s => s.offline && available(s)) ? '<p>Code grading is unavailable. <a href="#/compute">Check compute</a></p>' : ""}
      </section>
      ${complete || !card.active ? `<section class="panel ml-debrief"><h2>Engineering debrief</h2><p>${esc(card.debrief)}</p></section>` : ""}
      <p class="muted">${card.active ? `Submit before ${date(card.ends)} at 00:00 UTC. Only passing submissions from this week count. Your regular ML 100 progress and Python workspace carry over.` :
        "This challenge has closed. Practice still counts toward ML 100. Your weekly score stays the same."}</p>
      ${card.previous ? `<a href="${weeklyRoot}/${card.previous}">← Previous challenge</a>` : ""}
    </section>`;
    view.querySelector("#ml-refresh")?.addEventListener("click", state.guest ? () => location.reload() : route);
    view.querySelector("#ml-share").onclick = async () => {
      const url = new URL(href, location.origin + location.pathname).href;
      const result = view.querySelector("#ml-share-result");
      try {
        await navigator.clipboard.writeText(url);
        result.textContent = "Challenge link copied.";
      } catch {
        result.innerHTML = '<input readonly aria-label="Challenge link">';
        const field = result.firstChild;
        field.value = url;
        field.select();
      }
    };
    window.scrollTo(0, 0);
  }

  async function render(parts) {
    const scope = state.selectionScope;
    const overviewRoute = !parts[1] || ["module","review"].includes(parts[1]);
    const {gyms, reviews:board} = state.guest ? publicLibrary.data : await api(overviewRoute ? "/api/home?view=home" : "/api/home?view=learn");
    if (scope !== state.selectionScope) return;
    const data = plan(gyms);
    if (parts[1] === "weekly") return weekly(data, parts, scope);
    if (parts[1] === "solutions") return solutions(data, parts, scope);
    if (parts[1] === "shared") return sharedSolutions(data, scope);
    if (parts[1] === "reports") return reportQueue(data, scope);
    if (parts[1] === "review" && reviews(data).batch.length) return reviewSession(data);
    if (parts[1] === "check") return placement(gyms);
    if (parts[1] === "results" && data.prefs.answers) return results(data);
    const lesson = parts[1] === "lesson";
    const key = parts.slice(lesson ? 2 : 1).join("/");
    const step = data.steps.find(s => s.key === key && !s.missing);
    const mod = lesson ? data.sessions.find(m => m.lesson === key) : step && data.sessions[step.module-1];
    if (!mod || state.guest) return overview(data, parts[1] === "module" ? Number(parts[2]) : null, board);

    const [gym,slug] = key.split("/");
    await renderProblem(gym, slug, false, true);
    if (scope !== state.selectionScope) return;
    if (step) {
      save({...data.prefs, last:key});
      studyPlans.rememberPlan(root, data.steps.indexOf(step));
    }
    setCrumbs([[title, root], [mod.title, mod.href], [step?.title || "Lesson", null]]);
    const after = mod.steps.slice(mod.steps.indexOf(step)+1).find(ready);
    const bar = `<nav class="course-nav prep-bar" aria-label="ML 100" data-step="${key}">
      <a href="${mod.href}">← ML 100 · Module ${mod.index+1}</a>
      ${solutionsLink(step)}
      <span class="prep-position">${lesson ? "Lesson" : "Exercise " + step.number + " of 100"}</span>
      <span class="spacer"></span><small class="prep-solved" role="status">${step?.done ? "✓ Complete" : ""}</small>
      <a class="button" href="${after?.href || root}">${after ? "Next exercise" : "View path"} →</a></nav>`;
    const page = view.querySelector(".question-page");
    (page || view).insertAdjacentHTML("afterbegin", bar);
    if (page) page.insertAdjacentHTML("beforeend", bar);
    window.scrollTo(0, 0);
  }

  return {render, entry, currentPlan, privatePlan, plan};
})();
