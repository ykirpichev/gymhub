"use strict";

// A selection from the board's published courses. Grades, drafts and lesson marks all
// belong to the original exercise. Only the preferred pace and the clock live here.
const interviewPrep = (() => {
  const numpy = {
    title: "NumPy & regression",
    goal: "The interviewer hands you a table of examples. Talk through the shapes, then turn one update into vectorized NumPy code.",
    keys: ["ml-coding/ml_coding_round_lesson", "ml-coding/standardize_features", "ml-coding/linear_regression_gd", "ml-coding/kmeans"],
    ask: "Why fit the scaler on the training split alone?",
    check: "Using test statistics lets the test distribution influence training. Reuse the training mean and scale at inference. Test a constant column and a single training row.",
  };
  const classification = {
    title: "Classification & metrics",
    goal: "Now one class is rare. Train a binary classifier and show the interviewer which mistakes a high accuracy can hide.",
    keys: ["ml-coding/logistic_regression_gd", "ml-coding/binary_metrics_roc_auc"],
    ask: "If all the logits are large and positive, how can you still compute a finite loss?",
    check: "Compute each binary loss from the logit z and label y as max(z, 0) − y·z + log1p(exp(−|z|)). Even if sigmoid(z) rounds to 1, you avoid taking log(0).",
  };
  const gradients = {
    title: "Loss & backpropagation",
    goal: "Training breaks on a large input. Make the loss stable and prove that the gradient points where you expect.",
    keys: ["ml-coding/softmax_cross_entropy", "ml-coding/mlp_backprop", "ml-coding/gradcheck_read"],
    ask: "How would you catch a missing factor of 1/N in the gradient?",
    check: "Duplicate the batch. With a mean loss, the parameter gradients should stay the same. Compare one entry to a centered finite difference away from ReLU’s kink.",
  };
  const attention = {
    title: "LLMs & attention",
    goal: "A follow-up shifts to text. Trace one token through masked attention and explain what the next token can reuse.",
    keys: ["llm-fundamentals/transformer_block_lesson", "ml-coding/scaled_dot_product_attention", "ml-coding/attention_bugs",
      "llm-fundamentals/positions_kv_lesson", "ml-coding/kv_cache"],
    ask: "What still grows with context length when you cache keys and values?",
    check: "Decoding reuses earlier projections. A new query still attends to all visible keys and combines their values. Both the cache size and the work per query grow linearly with the visible context.",
  };
  const cuda = {
    title: "CUDA & memory access",
    goal: "Your code works, but the interviewer asks why it’s slow. Sketch a warp and use its addresses to explain the cost.",
    keys: ["cuda/model_lesson", "gpu-interview/vector_add_fill", "gpu-interview/syncthreads_in_branch",
      "gpu-interview/memory_patterns_lesson", "gpu-interview/warp_sectors", "gpu-interview/block_reduce_fill"],
    ask: "How do you handle the final partial block in a reduction?",
    check: "Give out-of-range threads the identity value, such as zero for a sum. Keep the block’s barriers unconditional and guard out-of-bounds loads and stores.",
  };
  const flash = {
    title: "FlashAttention",
    goal: "Bring attention back to the whiteboard. Can you compute a row in tiles and account for every byte you saved?",
    keys: ["gpu-interview/online_softmax", "llm-fundamentals/flashattention_io", "gpu-interview/flash_attention_tiles", "gpu-interview/explain_flash_attention"],
    ask: "Why is the answer unchanged when a later tile contains a larger score?",
    check: "Rescale both the previous weight sum and the weighted value sum by exp(old max − new max). All terms now share a scale that cancels in the final division. Floating-point rounding can still differ.",
  };
  const mock = {
    title: "Mock coding interview",
    goal: "It’s your turn to run the interview clock. Take 5 minutes to clarify shapes, 30 to code without hints and 10 to test and explain your training loop.",
    keys: ["ml-coding/mlp_training_loop"],
    ask: "Debrief after the mock",
    check: "Did you record the loss before each update, compute all gradients before changing any weights and evaluate the final model? Test zero steps, tied logits and a tiny batch. Explain the time and space cost aloud.",
  };
  const week = [numpy, classification, gradients, attention, cuda, flash, mock];
  const short = [
    {...gradients, title: "ML coding essentials", goal: "The interviewer wants a training step from scratch. Start with one batch, update the weights and trace the loss backward.",
      keys: ["ml-coding/standardize_features", "ml-coding/linear_regression_gd", "ml-coding/softmax_cross_entropy", "ml-coding/mlp_backprop"]},
    {...flash, title: "LLMs, CUDA & FlashAttention", goal: "The attention matrix won’t fit. Sketch the GPU work, then show in Python how to build the answer one tile at a time.",
      keys: ["llm-fundamentals/transformer_block_lesson", "ml-coding/scaled_dot_product_attention", "cuda/model_lesson",
        "gpu-interview/vector_add_fill", "gpu-interview/online_softmax", "llm-fundamentals/flashattention_io", "gpu-interview/flash_attention_tiles"]},
    mock,
  ];

  function preference() {
    return state.guest ? "gymhub:guest:v1:prep" : "gymhub:prep:" + state.me.user?.uid;
  }

  function pace() {
    try { return localStorage.getItem(preference()) === "short" ? "short" : "week"; }
    catch { return "week"; }
  }

  function plan(gyms, mode) {
    const schedule = mode === "short" ? short : week;
    const targets = new Set(schedule.flatMap(day => day.keys));
    const catalog = new Map();
    for (const gym of gyms) {
      for (const problem of gym.problem_list || []) {
        const key = gym.id + "/" + problem.slug;
        if (!targets.has(key)) continue;
        catalog.set(key, {
          key, href: "#/prep/" + mode + "/" + key, title: problem.title.replace(/^Lesson: /i, ""),
          kind: problem.kind || "code", minutes: Number(problem.minutes) || 0, done: isSolved(gym, problem.slug),
          offline: gym.gradable === false || state.me?.can_run === false,
        });
      }
    }
    const sessions = schedule.map(session => {
      const steps = session.keys.map(key => catalog.get(key)).filter(Boolean);
      return {...session, steps, minutes: steps.reduce((sum, step) => sum + step.minutes, 0),
        next: steps.find(step => !step.done), isMock: session === mock};
    }).filter(day => day.steps.length);
    const steps = sessions.flatMap(day => day.steps);
    return {sessions, steps, flashCourse: gyms.some(gym => gym.id === "flash-attention"),
      incomplete: steps.length < targets.size, done: steps.filter(step => step.done).length,
      next: sessions.find(day => day.next), root: "#/prep/" + mode};
  }

  function available(gyms) {
    return gyms.some(gym => gym.id === "ml-coding" && gym.problem_list?.some(p => p.slug === "standardize_features"));
  }

  function currentPlan(gyms) {
    let mode;
    try { mode = localStorage.getItem(preference()); } catch { return null; }
    if (!["week", "short"].includes(mode)) return null;
    const data = plan(gyms, mode);
    return data.steps.length ? {...data, title: "ML interview prep"} : null;
  }

  function entry(gyms, compact = false) {
    if (!available(gyms)) return "";
    const {sessions, steps, next, done, root} = plan(gyms, pace());
    const subtitle = done ? (next ? `Up next · ${esc(next.next.title)}` : "Plan complete · Revisit any session")
      : `Python & NumPy${sessions.some(day => day.keys.includes("gpu-interview/flash_attention_tiles")) ? " · LLMs · CUDA · FlashAttention" : ""}${sessions.some(day => day.isMock) ? " · 45-minute mock" : ""}`;
    return `<section class="panel prep-entry">
      ${compact ? `<span class="studio-mark blue">${studioIcon("layers")}</span>` : ""}
      <div><h2>ML interview prep</h2><p>${subtitle}</p></div>
      <a class="button" href="${root}">${done === steps.length ? "Review" : done ? "Resume" : "Open"} ${sessions.length}-day plan →</a>
    </section>`;
  }

  function dayLink(day, i, selected, root) {
    return `<a href="${root}/day/${i+1}" aria-label="Day ${i+1}, ${esc(day.title)}, ${day.minutes} minutes${day.next ? "" : ", complete"}" ${day === selected ? 'aria-current="page"' : ""}>
      <span class="prep-num ${day.next ? "" : "complete"}">${day.next ? String(i+1).padStart(2, "0") : "✓"}</span>
      <span>${esc(day.title)}</span><small>${day.minutes} min</small></a>`;
  }

  function stepLink(step, current) {
    const type = step.kind === "code" ? "Code" : step.kind === "lesson" ? "Lesson" : step.kind === "essay" ? "Explain" : "Check";
    return `<a href="${step.href}" class="prep-step ${step.done ? "complete" : ""}">
      <span class="prep-mark" aria-label="${step.done ? "Complete" : "Incomplete"}">${step.done ? "✓" : ""}</span>
      <span><small>${type}${step === current ? " · Up next" : ""}</small><b>${esc(step.title)}</b></span>
      <small>${step.minutes} min</small><span aria-hidden="true">→</span></a>`;
  }

  function overview(data, mode, index) {
    const {sessions, done, steps, next, root, incomplete} = data;
    const day = sessions[index] || next || sessions.at(-1);
    const selected = sessions.indexOf(day);
    const later = sessions.slice(selected + 1).find(other => other.next) || next;
    const target = day.next || later?.next || day.steps[0];
    let action = day.isMock ? "Open mock" : "Start session";
    if (!day.next) action = later ? "Continue plan" : "Review session";
    else if (day.steps.some(step => step.done)) action = "Resume session";
    const offline = day.steps.some(s => s.kind === "code" && s.offline);
    const privatePlan = Boolean(data.title);
    setCrumbs(privatePlan ? [["Plans", "#/plans"], [data.title, null]] : [["Learn", "#/gyms"], ["ML interview prep", null]]);
    view.innerHTML = `<div class="prep">
      <header><div><h1>${esc(data.title || "ML interview prep")}</h1>
        ${privatePlan ? "" : "<p>Imagine you have 45 minutes to turn a model into working code and explain every choice. Rehearse one part each day, then try the full mock without hints.</p>"}
        <p>${privatePlan ? "Private study · Saved in this browser · No submissions" : 'One session a day. No GPU needed. <a class="private-copy" href="#/plans/copy/' + mode + '">Study without submitting →</a>'}</p></div>
        ${privatePlan ? '<a class="button" href="#/plans">My plans</a>' :
          `<nav aria-label="Plan length">${[["week","7 days"],["short","3 days"]].map(([key,label]) =>
          `<a href="#/prep/${key}" ${mode === key ? 'aria-current="page"' : ""}>${label}</a>`).join("")}</nav>`}
      </header>
      ${incomplete ? '<p class="notice">Showing only the exercises published on this board. If the board just started, reload after the courses finish loading.</p>' : ""}
      <div class="prep-grid">
        <aside class="panel">
          <div class="prep-total"><b>${next ? "Your plan" : "Plan complete"}</b><small>${done} of ${steps.length} complete</small></div>
          <progress aria-label="Interview plan progress" value="${done}" max="${steps.length}"></progress>
          <nav aria-label="Daily sessions">${sessions.map((item, i) => dayLink(item, i, day, root)).join("")}</nav>
          <select aria-label="Choose a session">${sessions.map((item, i) =>
            `<option value="${root}/day/${i+1}" ${item === day ? "selected" : ""}>Day ${i+1} · ${esc(item.title)} ${item.next ? "" : "✓"}</option>`).join("")}</select>
        </aside>
        <section class="panel prep-detail">
          <div class="prep-head">
            <div class="eyebrow">Day ${selected+1} of ${sessions.length} &nbsp; · &nbsp; ${day.minutes} min ${day.next ? "" : " · Complete"}</div>
            <h2>${esc(day.title)}</h2><p>${esc(day.goal)}</p>
            <a class="button" href="${target.href}">${action} →</a>
          </div>
          ${offline ? '<p class="notice">Coding submissions need an available CPU runner. Lessons and questions are ready. <a href="#/compute">Compute</a></p>' : ""}
          ${day.steps.some(s => s.key === "gpu-interview/flash_attention_tiles") ? flashLab() : ""}
          ${day.steps.map(s => stepLink(s, day.next)).join("")}
          ${data.flashCourse && day.steps.some(s => s.key === "gpu-interview/flash_attention_tiles")
            ? '<p class="prep-note">Optional lab · <a href="#/gym/flash-attention">Practice FA1–FA4 in Python and Triton →</a></p>' : ""}
          ${day.ask ? `<details class="prep-prompt"><summary><small>Practice aloud</small>${esc(day.ask)}</summary><p>${esc(day.check)}</p></details>` : ""}
        </section>
      </div>
      <p class="prep-note">${privatePlan ? "Mark each step complete yourself. Your graded course progress stays separate." :
        "Use <b>Mark as read</b> for lessons and <b>Submit</b> for exercises. Both plans share your GymHub progress."}</p>
    </div>`;
    const picker = view.querySelector(".prep select");
    picker.onchange = () => { location.hash = picker.value; };
    wireFlashLab();
    return selected;
  }

  async function render(parts) {
    const hash = location.hash;
    const mode = ["week", "short"].includes(parts[1]) ? parts[1] : pace();
    const {gyms} = state.guest ? publicLibrary.data : await api("/api/home?view=learn");
    if (location.hash !== hash) return;
    const data = plan(gyms, mode);
    try { localStorage.setItem(preference(), mode); } catch {}
    if (!data.steps.length) {
      setCrumbs([["Learn", "#/gyms"], ["ML interview prep", null]]);
      view.innerHTML = `<section class="panel"><h2>ML interview prep</h2><p>The interview courses aren’t available yet. On a new local board the runner takes a few minutes to publish them.</p>
        <button type="button">Check again</button> <a class="button" href="#/gyms">Browse courses</a></section>`;
      view.querySelector("button").onclick = state.guest ? () => location.reload() : route;
      return;
    }
    const step = data.steps.find(s => s.href === hash);
    studyPlans.rememberPlan(data.root, step ? data.steps.indexOf(step) : undefined);
    if (!step || state.guest) {
      overview(data, mode, parts[2] === "day" ? Number(parts[3]) - 1 : -1);
      return;
    }
    const day = data.sessions.find(session => session.steps.includes(step));
    const dayNumber = data.sessions.indexOf(day) + 1;
    const dayHref = data.root + "/day/" + dayNumber;
    const i = day.steps.indexOf(step);
    const next = day.steps.slice(i + 1).find(s => !s.done) || day.steps.slice(0, i).find(s => !s.done);
    await renderProblem(parts[2], parts[3], false, true);
    if (location.hash !== hash) return;
    setCrumbs([["ML interview prep", data.root], [day.title, dayHref], [step.title, null]]);
    const page = view.querySelector(".question-page");
    const bar = `<nav class="course-nav prep-bar" aria-label="Interview session" data-step="${step.key}">
      <a href="${dayHref}">← Day ${dayNumber} plan</a>
      <span class="prep-position">Step ${i+1} of ${day.steps.length}</span>
      ${day.isMock ? '<button type="button" id="mock-clock">Start 45 min</button>' : ""}
      <span class="spacer"></span><small class="prep-solved" role="status">${step.done ? "✓ Complete" : ""}</small>
      <a class="button" href="${next?.href || data.root}">${next ? "Next step" : "View plan"} →</a></nav>`;
    (page || view).insertAdjacentHTML("afterbegin", bar);
    if (page) page.insertAdjacentHTML("beforeend", bar);
    if (day.isMock) wireClock(step);
    if (step.key === "gpu-interview/flash_attention_tiles") {
      view.querySelector("#tab-statement").insertAdjacentHTML("afterbegin", flashLab());
      wireFlashLab();
    }
    window.scrollTo(0, 0);
  }

  function passed(gym, slug) {
    for (const bar of view.querySelectorAll(".prep-bar")) {
      if (bar.dataset.step !== gym + "/" + slug) continue;
      bar.querySelector(".prep-solved").textContent = "✓ Complete";
      bar.querySelector(".button").classList.add("ready");
      bar.querySelector("#mock-clock")?.dispatchEvent(new Event("finish"));
    }
  }

  function wireClock(step) {
    const button = view.querySelector("#mock-clock");
    const key = preference() + ":" + step.key;
    let end = 0;
    try { end = Number(sessionStorage.getItem(key)) || 0; } catch {}
    function set(value) {
      end = value;
      try { sessionStorage.setItem(key, String(end)); } catch {}
      update();
    }
    function update() {
      const seconds = Math.ceil((end - Date.now()) / 1000);
      const time = Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
      button.textContent = !end ? "Start 45 min" : seconds > 0 ? time + " · Stop" : "Time’s up · Retry";
    }
    button.onclick = () => set(end > Date.now() ? 0 : Date.now() + 45 * 60000);
    button.addEventListener("finish", () => set(0));
    update();
    const timer = setInterval(update, 1000);
    state.disposers.push(() => clearInterval(timer));
  }

  // One query, six already-scaled scores, scalar V. Recompute from the start so
  // stepping backwards and changing the mask both produce the same trace.
  function flashLab() {
    return `<details class="prep-lab"><summary>Trace FlashAttention one tile at a time</summary>
      <p>For one query, each score is a scaled dot product with a key. Each value is a single number. Process two keys at a time and watch the weighted average change.</p>
      <div class="tile-row"></div>
      <div class="tile-controls"><button type="button" data-back>← Back</button>
        <button type="button" data-forward>Next tile →</button>
        <label><input type="checkbox"> Causal mask after key 3</label></div>
      <div class="tile-result" aria-live="polite"></div>
      <p>For every visible score s, add exp(s − m) to the weight sum and exp(s − m) × value to the weighted sum. Divide once at the end. In a full head the weighted sum is a vector.</p>
      <p>Dense attention still compares every query with every allowed key. Keeping tiles and running sums on chip avoids writing a full score matrix to GPU memory.
        <a href="https://arxiv.org/abs/2205.14135" target="_blank" rel="noopener">FlashAttention paper ↗</a></p>
    </details>`;
  }

  function wireFlashLab() {
    const lab = view.querySelector(".prep-lab");
    if (!lab) return;
    const scores = [1, 2, 4, 0, 3, 5], values = [6, 2, 1, 4, 7, 3];
    const back = lab.querySelector("[data-back]"), forward = lab.querySelector("[data-forward]");
    const mask = lab.querySelector("input");
    let tile = 1;
    function draw() {
      const limit = mask.checked ? 3 : scores.length;
      let max = -Infinity, sum = 0, acc = 0, note;
      for (let i = 0; i < tile * 2; i += 2) {
        const chunk = scores.slice(i, Math.min(i + 2, limit));
        if (!chunk.length) {
          note = "Every key in this tile is masked. Skip the tile and keep the previous state.";
          continue;
        }
        const next = Math.max(max, ...chunk);
        const scale = Math.exp(max - next);
        note = i === 0 ? "Start with the first tile’s maximum. Both sums start at zero."
          : next === max ? "The maximum stays the same. Add this tile’s contributions directly."
          : `The maximum rose from ${max} to ${next}. Multiply both old sums by exp(${max} − ${next}) ≈ ${scale.toFixed(3)} before adding this tile.`;
        max = next;
        sum *= scale;
        acc *= scale;
        chunk.forEach((score, j) => {
          const weight = Math.exp(score - max);
          sum += weight;
          acc += weight * values[i+j];
        });
      }
      back.disabled = tile === 1;
      forward.disabled = tile === 3;
      lab.querySelector(".tile-row").innerHTML = '<span>Key<br>Score<br>Value</span>' + scores.map((s, i) =>
        `<span class="${Math.floor(i/2)+1 === tile ? "current" : ""}">${i+1}<br>${i < limit ? s : "×"}<br>${i < limit ? values[i] : "×"}</span>`).join("");
      const weights = scores.slice(0, limit).map(s => Math.exp(s - Math.max(...scores.slice(0, limit))));
      const dense = weights.reduce((a,w,i) => a + w*values[i], 0) / weights.reduce((a,w) => a+w, 0);
      lab.querySelector(".tile-result").innerHTML = `<p><b>Tile ${tile} of 3.</b> ${note}</p>
        <div><span>Max m<b>${max}</b></span><span>Weight sum<b>${sum.toFixed(3)}</b></span>
          <span>Weighted sum<b>${acc.toFixed(3)}</b></span></div>
        <p>${tile === 3 ? "Final result" : "Average so far"} <b>${(acc/sum).toFixed(3)}</b> &nbsp; · &nbsp; Dense result <b>${dense.toFixed(3)}</b></p>`;
    }
    back.onclick = () => { tile--; draw(); };
    forward.onclick = () => { tile++; draw(); };
    mask.onchange = draw;
    draw();
  }

  function template(mode) {
    const days = (mode === "short" ? short : week).map(({title, goal, keys, ask, check}) =>
      ({title, goal, steps: keys, ask, check}));
    return {title: "ML interview prep · " + days.length + " days", days};
  }

  function focus(topic) {
    switch (topic) {
      case "mlcoding": return [...numpy.keys, ...classification.keys, ...gradients.keys, ...mock.keys];
      case "llm": return attention.keys;
      case "cuda": return cuda.keys;
      case "flashattention": return [flash.keys[0], flash.keys[2], flash.keys[1], flash.keys[3]];
      default: return [];
    }
  }

  return {available, entry, render, passed, template, focus, overview, flashLab, wireFlashLab, currentPlan};
})();
