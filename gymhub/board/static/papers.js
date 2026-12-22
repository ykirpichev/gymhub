"use strict";

// Paper paths: read one AI-infra paper fast, then prove it by building its key idea.
// Each step points at the exact pages of the paper, explains them in plain words (a reading aid,
// kept apart from the authors' own claims) and ends with a short local check. No model calls, no GPU
// and no server state are needed to read; progress stays in this browser. The last step links to
// graded exercises: CPU Python first, then a kernel benchmarked on a real GPU.
const paperPaths = (() => {
  const PDF = "https://arxiv.org/pdf/2205.14135";
  const page = n => `${PDF}#page=${n}`;

  const papers = {
    "flash-attention": {
      id: "flash-attention", topic: "ai-infra",
      title: "FlashAttention",
      full: "FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness",
      authors: "Dao, Fu, Ermon, Rudra and Ré · NeurIPS 2022",
      arxiv: "2205.14135",
      pdf: PDF,
      blurb: "Why exact attention can run faster despite doing more arithmetic. Try the short path or read the full explanation.",
      course: "flash-attention",
      steps: [
        {
          id: "problem",
          title: "The problem and the core idea",
          minutes: 10,
          read: [["Abstract and Section 1", 1], ["Figure 1", 2]],
          study: "memory_traffic",
          aid: `Attention for one head computes $\\mathrm{softmax}(QK^\\top)V$. For a sequence of $N$ tokens, the standard implementation writes two $N \\times N$ matrices, the scores $S$ and the probabilities $P$, to GPU main memory (HBM) and reads them back. HBM is large but slow. The on-chip SRAM is about ten times faster but tiny.

**The core idea:** never write $S$ or $P$ to HBM. Load blocks of $Q$, $K$ and $V$ into SRAM, finish all the work for those blocks there, and write only the output. The answer is exact, not an approximation. The trick that makes it possible is in step 2.

The paper calls this **IO-awareness**: count memory reads and writes, not just arithmetic.`,
          claims: [
            ["Figure 1 labels: SRAM about 19 TB/s (20 MB); HBM 1.5 TB/s (40 GB) on an A100.", 2],
            ["“FlashAttention … 7.6× speedup on the attention computation” on GPT-2 (Figure 1, right).", 2],
            ["Figure 2: standard attention 66.6 GFLOPs, 40.3 GB HBM traffic, 41.7 ms; FlashAttention 75.2 GFLOPs, 4.4 GB, 7.3 ms (GPT-2 medium, A100, forward + backward, batch 64, 16 heads, head size 64, length 1024).", 6],
          ],
          check: {
            kind: "choice",
            prompt: "In Figure 2, FlashAttention does **more** arithmetic (75.2 vs 66.6 GFLOPs) yet runs in 7.3 ms instead of 41.7 ms. What explains it?",
            choices: [
              ["It moves about 9× fewer bytes through HBM, and attention is limited by memory traffic, not arithmetic.", true],
              ["It approximates softmax, so the extra FLOPs are cheaper.", false],
              ["It skips keys with small scores.", false],
              ["It uses a larger batch than the baseline.", false],
            ],
            why: "40.3 GB vs 4.4 GB of HBM reads and writes. The result is exact and every key is used; the win comes from bytes, not FLOPs.",
          },
        },
        {
          id: "equation",
          title: "The key equation: merge blocks of softmax",
          minutes: 15,
          read: [["Section 3.1, softmax decomposition", 5], ["Algorithm 1, lines 9–13", 5]],
          study: "version_map",
          aid: `Softmax needs the whole row: every weight is divided by the sum over all keys. So how can a block of keys be finished on its own? Keep three running numbers per query row:

- $m$: the largest score seen so far (for numerical safety),
- $\\ell$: the sum of $e^{s - m}$ over the keys seen so far (the **mass**),
- $O$: the output so far, already divided by $\\ell$.

When a new block arrives with its own $\\tilde m$, $\\tilde\\ell$ and unnormalized $\\tilde P V$:

$$m_{\\text{new}} = \\max(m, \\tilde m), \\qquad \\ell_{\\text{new}} = e^{m - m_{\\text{new}}}\\,\\ell + e^{\\tilde m - m_{\\text{new}}}\\,\\tilde\\ell$$

$$O_{\\text{new}} = \\frac{e^{m - m_{\\text{new}}}\\,\\ell\\,O + e^{\\tilde m - m_{\\text{new}}}\\,\\tilde P V}{\\ell_{\\text{new}}}$$

This is lines 11 and 12 of Algorithm 1. In words: **the old output is one extra value whose weight is its mass, converted to the new maximum.** Try it below.`,
          lab: true,
          claims: [
            ["Theorem 1: Algorithm 1 returns exactly softmax(QKᵀ)V with O(N²d) FLOPs and O(N) extra memory.", 5],
          ],
          check: {
            kind: "number",
            prompt: "One row has seen keys with $m = 0$, $\\ell = 2$ and output $O = 4$. A new block holds one key with score $0$ and value $10$. What is $O_{\\text{new}}$?",
            answer: 6, tolerance: 0.01,
            why: "Masses 2 and 1 in the same units (both maxima are 0): (2 × 4 + 1 × 10) / 3 = 6. Averaging the two outputs would give 7.",
          },
        },
        {
          id: "backward",
          title: "Backward pass: recompute instead of store",
          minutes: 8,
          read: [["Section 3.1, “Recomputation”", 5], ["Appendix B.4, Algorithm 4 (full backward)", 21]],
          study: "backward",
          aid: `Training needs gradients, and the standard backward pass reads the stored $N \\times N$ matrix $P$. FlashAttention does not keep it. It stores only the output $O$ and the per-row statistics $m$ and $\\ell$, which take $O(N)$ memory. In the backward pass it reloads blocks of $Q$, $K$ and $V$, **recomputes** the scores and probabilities in SRAM, and uses them immediately.

That is more FLOPs than reading $P$ back, but far fewer HBM bytes. The same trade as the forward pass: arithmetic is cheap, memory traffic is not.`,
          claims: [
            ["Theorem 2: standard attention needs Θ(Nd + N²) HBM accesses; FlashAttention needs Θ(N²d²M⁻¹), where M is the SRAM size.", 6],
          ],
          check: {
            kind: "choice",
            prompt: "What does FlashAttention keep from the forward pass so it can run the backward pass?",
            choices: [
              ["The output O and the row statistics m and ℓ.", true],
              ["The full probability matrix P, compressed to FP16.", false],
              ["Nothing; it reruns the whole forward pass from scratch.", false],
              ["Only Q, K and V; it also discards O.", false],
            ],
            why: "O, m and ℓ are O(N) per head. With them, each block of P can be rebuilt exactly in SRAM: P = exp(S − m) / ℓ.",
          },
        },
        {
          id: "new",
          title: "What is actually new",
          minutes: 7,
          read: [["Section 1, related approaches", 1], ["Table 3, comparison with approximate attention", 8], ["Section 3.3, block-sparse FlashAttention", 6]],
          aid: `Before this paper, the main route to faster long-context attention was **approximation**: Linformer, Performer, Reformer, Linear and Local attention, Smyrf and others reduce FLOPs by changing what attention computes. The paper points out that many of them do not run faster in wall-clock time, because they still move a lot of memory.

What is new:

1. **IO-awareness as the design principle.** Optimize HBM reads and writes, and prove a bound on them (Theorem 2).
2. **Exact attention.** Same output as the standard algorithm, up to rounding, so no quality trade-off.
3. **Fused GPU kernels.** Forward and backward each combine operations. Backward recomputes the probabilities.
4. **Block-sparse FlashAttention** as an extension: skip whole blocks that a sparsity mask zeroes out.

Online softmax itself was known earlier (Milakov and Gimelshein, 2018; Rabe and Staats, 2021). The contribution is combining tiling, recomputation and IO analysis into a practical GPU kernel.`,
          claims: [
            ["BERT-large training 15% faster than the MLPerf 1.1 record (Table 1, 8× A100).", 7],
            ["GPT-2 training up to 3× faster than HuggingFace (Table 2).", 8],
            ["Long-range arena up to 2.4× faster (Table 3).", 8],
            ["First Transformers better than chance on Path-X (61.4%) and, with block-sparse, Path-256 (63.1%) (Table 6).", 9],
          ],
          check: {
            kind: "choice",
            prompt: "Why did many approximate attention methods fail to give real speedups, according to the paper?",
            choices: [
              ["They reduce FLOPs but not memory traffic, and attention time is dominated by memory access.", true],
              ["They were written in Python instead of CUDA.", false],
              ["They lose accuracy, so they need more training steps.", false],
              ["They only work for batch size 1.", false],
            ],
            why: "Section 1 argues they ignore IO. That is the gap the paper fills, without approximating anything.",
          },
        },
        {
          id: "recall",
          title: "Recall without notes",
          minutes: 5,
          recall: true,
          aid: `Close the paper. The steps above are folded away. This question uses numbers you have not seen, and the same idea at a larger scale: two GPUs each hold half of a long KV cache.`,
          check: {
            kind: "number",
            prompt: "For one query row, GPU A reports $m = 3$, $\\ell = 2$, output $5$. GPU B reports $m = 5$, $\\ell = 1$, output $1$. What is the merged output? (Two decimals.)",
            answer: 1 + 0.270670566 * 4 / 1.270670566, tolerance: 0.01,
            why: "In units of the global maximum 5, A's mass is 2·e^(3−5) ≈ 0.271 and B's is 1. Output = (0.271 × 5 + 1 × 1) / 1.271 ≈ 1.85. Averaging gives 3, which is badly wrong.",
          },
        },
      ],
      prove: [
        {slug: "shard_merge", gym: "flash-attention", title: "Merge attention across devices", detail: "Python · CPU-graded · 12 min. Hidden tests include uneven shards, empty devices and a case where averaging fails."},
        {slug: "normalized_row", gym: "flash-attention", title: "Recover the old numerator", detail: "Python · CPU-graded · 10 min. Algorithm 1 for one row, tile by tile."},
        {slug: "fa1", gym: "flash-kernels", title: "FA1 kernel on a real GPU", detail: "Triton or CUDA · GPU-graded · 20 min. Bench against dense PyTorch attention on a cloud T4 or your own GPU."},
      ],
    },
  };

  // Keep the same checks, source material and bookmarks when switching reading pace.
  const quickSteps = {
    problem: {
      minutes: 3, read: [["Figure 2, left panel", 6]],
      aid: "Start with the left panel. On the same GPT-2 workload, the faster implementation does more arithmetic. Trace what disappears from GPU main memory (HBM): the full score and probability matrices. Instead, each small block is used immediately in fast on-chip memory."
    },
    equation: {
      minutes: 7, read: [["Section 3.1, tiling", 4], ["Algorithm 1, lines 9–13", 5]],
      aid: "Each block reports a maximum m, mass ℓ = Σ exp(score − m), and normalized output O. Compare the blocks at the larger maximum M. Each block now weighs w = ℓ × exp(m − M). Multiply each O by its w, sum those products, then divide by the sum of the weights. Try equal masses first. Then change the score and see where the shortcut breaks."
    },
    backward: {
      minutes: 3, read: [["Section 3.1, recomputation", 5]],
      aid: "Training needs the probabilities again. Save each output and its row statistics m and ℓ. During backward, reconstruct each probability as exp(score − m) / ℓ from a small block of scores, use it for gradients, then discard it."
    },
    new: {
      minutes: 3, read: [["Section 1, alternatives", 1]],
      aid: "Online softmax already existed. This paper combines tiling, fusion and recomputation to reduce memory transfers while keeping dense attention exact up to rounding. Reducing arithmetic alone can leave the memory bottleneck intact."
    },
    recall: {minutes: 4}
  };

  function quickPath(paper) {
    return {...paper, quick:true, steps:paper.steps.map(step => ({
      ...step, ...quickSteps[step.id], claims:step.id === "problem" ? step.claims.slice(-1) : []
    }))};
  }
  const quickMinutes = quickPath(papers["flash-attention"]).steps.reduce((sum, step) => sum + step.minutes, 0);

  // Markdown and KaTeX come from a CDN. If they did not load, show the plain text.
  const text = source => typeof md === "function" && window.marked && window.DOMPurify ? md(source) : `<p>${esc(source)}</p>`;
  function storeKey(id) {
    // The old shared v1 records have no owner. Never assign them to the next account to sign in.
    const uid = !guestMode() && state.me?.user?.uid;
    return uid ? `gymhub:papers:v2:${encodeURIComponent(uid)}:${id}` : "gymhub:guest:v1:papers:" + id;
  }
  function load(id) {
    try { return JSON.parse(localStorage.getItem(storeKey(id))) || {done: []}; } catch { return {done: []}; }
  }
  function save(id, data) {
    try { localStorage.setItem(storeKey(id), JSON.stringify(data)); } catch {}
  }
  const guestMode = () => document.body.classList.contains("guest-mode");
  const base = () => guestMode() ? "/guest" : "";
  const studyHref = (paper, slug) => guestMode() ? `/study/${paper.course}#${slug}` : `#/gym/${paper.course}/study/${slug}`;
  const pathHref = id => `#/papers/${id}`;
  const pageOf = (paper, n) => `${paper.pdf}#page=${n}`;

  // The interactive part of step 2: the same two blocks merged two ways.
  function mergeLab() {
    return `<div class="paper-lab" data-lab>
      <p class="paper-lab-q"><b>Two blocks of one row.</b> Block 1: scores [0, 0], values [2, 6]. Block 2: score [<span data-s2>0</span>], value [10].</p>
      <div class="paper-check-actions">
        <button type="button" data-score="equal">Equal masses</button>
        <button type="button" data-score="0">Unequal sizes</button>
        <button type="button" data-score="four">Four votes</button>
        <button type="button" data-score="2">Late maximum</button>
      </div>
      <label class="paper-lab-slider">Block 2 score <input type="range" min="-2" max="3" step="any" value="0" aria-label="Block 2 score"></label>
      <div class="paper-lab-cols">
        <div class="paper-lab-bad"><b>Average the block outputs</b><span data-avg></span></div>
        <div class="paper-lab-good"><b>Rescale and merge (Algorithm 1)</b><span data-merge></span></div>
        <div><b>Full softmax over all 3 keys</b><span data-exact></span></div>
      </div>
      <div class="pl-math"><b>Follow the weights</b>
        <div class="pl-options" data-formula><button data-var="0">M · maximum</button>
          <button data-var="1">w · mass</button><button data-var="2">O · output</button></div>
        <output data-symbol aria-live="polite"></output></div>
      <p class="small" data-trace></p>
      <p class="muted small" data-note></p>
    </div>`;
  }
  function bindLab(root) {
    const lab = root.querySelector("[data-lab]");
    if (!lab) return;
    const input = lab.querySelector("input");
    const fmt = x => (Math.round(x * 1000) / 1000).toString();
    let symbol = 0;
    const update = (s2 = Number(input.value)) => {
      lab.querySelector("[data-s2]").textContent = s2 === Math.LN2 ? "ln 2" : s2 === Math.log(4) ? "ln 4" : fmt(s2);
      const o1 = 4, l1 = 2, m1 = 0;            // block 1: two scores of 0, values 2 and 6
      const m = Math.max(m1, s2);
      const w1 = l1 * Math.exp(m1 - m), w2 = Math.exp(s2 - m);
      const merged = (w1 * o1 + w2 * 10) / (w1 + w2);
      const e = [1, 1, Math.exp(s2)], exact = (e[0] * 2 + e[1] * 6 + e[2] * 10) / (e[0] + e[1] + e[2]);
      for (const b of lab.querySelectorAll("[data-var]")) b.setAttribute("aria-pressed",String(+b.dataset.var===symbol));
      lab.querySelector("[data-symbol]").textContent = [
        `M = max(0, ${fmt(s2)}) = ${fmt(m)}. Subtracting M from both scores keeps their weight ratio unchanged.`,
        `w₁ = 2 × exp(0 − M) = ${fmt(w1)}. w₂ = 1 × exp(${fmt(s2)} − M) = ${fmt(w2)}. These are the two masses on the same scale.`,
        `O = (w₁ × 4 + w₂ × 10) ÷ (w₁ + w₂) ≈ (${fmt(w1*4)} + ${fmt(w2*10)}) ÷ ${fmt(w1+w2)} ≈ ${fmt(merged)}.`
      ][symbol];
      lab.querySelector("[data-avg]").textContent = fmt((o1 + 10) / 2);
      lab.querySelector("[data-merge]").textContent = `${fmt(merged)}  (m = ${fmt(m)}, ℓ = ${fmt(w1 + w2)})`;
      lab.querySelector("[data-exact]").textContent = fmt(exact);
      lab.querySelector("[data-trace]").textContent = `Masses at m = ${fmt(m)}: ${fmt(w1)} and ${fmt(w2)}. Weighted sum ${fmt(w1 * o1 + w2 * 10)} ÷ total mass ${fmt(w1 + w2)} = ${fmt(merged)}.`;
      lab.querySelector("[data-note]").textContent = Math.abs((o1 + 10) / 2 - exact) < 1e-9
        ? "At this score the average happens to be right: both blocks carry the same mass. Move the slider."
        : `Averaging is off by ${fmt(Math.abs((o1 + 10) / 2 - exact))}. The merge weighs block 1 by its mass ${fmt(w1)} in units of the new maximum.`;
    };
    input.oninput = () => update();
    for (const b of lab.querySelectorAll("[data-var]")) b.onclick=()=>{symbol=+b.dataset.var;update();};
    for (const button of lab.querySelectorAll("[data-score]")) {
      button.onclick = () => {
        const score = button.dataset.score === "equal" ? Math.LN2 : button.dataset.score==="four" ? Math.log(4) : Number(button.dataset.score);
        input.value = score;
        update(score);
      };
    }
    update();
  }

  function recallLabel(result) {
    return ({correct:"Correct on the first prediction.", missed:"First prediction missed. Further attempts are practice.",
      revealed:"Answer revealed before a prediction. Try the next exercise independently."})[result] || "";
  }

  function checkHtml(step, data) {
    const c = step.check, answered = data.done.includes(step.id);
    const input = c.kind === "choice"
      ? `<div class="paper-choices" role="radiogroup">${c.choices.map(([text_], i) =>
          `<label><input type="radio" name="pc-${step.id}" value="${i}"> <span>${text(text_)}</span></label>`).join("")}</div>`
      : `<input class="paper-number" type="text" inputmode="decimal" aria-label="Your answer" autocomplete="off">`;
    return `<form class="paper-check" data-step="${step.id}">
      ${step.recall ? `<p class="small" data-recall>${esc(recallLabel(data.recall))}</p>` : ""}
      <div class="paper-check-q">${text(c.prompt)}</div>${input}
      <div class="paper-check-actions"><button class="button primary">Check</button>
        <button type="button" class="paper-reveal">Show the answer</button></div>
      <p class="paper-feedback" role="status" ${answered ? "" : "hidden"}>${answered ? "✓ " + esc(c.why) : ""}</p>
    </form>`;
  }

  function predictionHtml(prediction, pick) {
    const {prompt, options, correct, why} = prediction;
    const answered = pick !== undefined;
    const lead = pick === -1 ? "Reported outcome" : pick === correct ? "You predicted it" : "The authors found the opposite";
    return `<section class="paper-predict${answered ? " answered" : ""}">
      <span class="paper-tag">Predict the result · ungraded</span>
      <p><b>${esc(prompt)}</b></p>
      ${answered ? `<p tabindex="-1" role="status"><b>${lead} — ${esc(options[correct])}</b> ${esc(why)}</p>`
        : `<div>${options.map((option, i) => `<button type="button" data-pick="${i}">${esc(option)}</button>`).join("")}</div>
           <button type="button" class="paper-reveal" data-pick="-1">Go straight to the evidence</button>`}
    </section>`;
  }

  function optionalPrediction(lesson,prediction,pick) {
    return `<details class="pl-guess"><summary>${pick===undefined?"Predict the result":"Review prediction"}</summary>
      ${lesson.before ? `<p>${esc(lesson.before)}</p>` : ""}${predictionHtml(prediction,pick)}</details>`;
  }

  function stepHtml(paper, step, index, data, open) {
    const lesson = paperLessons.get(paper);
    const done = data.done.includes(step.id);
    const pick = data.predictions?.[step.id] ?? (done ? -1 : undefined);
    const reads = (step.read || []).map(([label, n]) => `<a href="${pageOf(paper, n)}" target="_blank" rel="noopener noreferrer">${esc(label)} · p. ${n} ↗</a>`).join("");
    const claims = (step.claims || []).length ? `<div class="paper-claims"><b>The authors claim</b> <span class="muted small">${esc(paper.claimsNote || "(their measurements, on A100 GPUs; not re-run by GymHub)")}</span>
      <ul>${step.claims.map(([text, n, quote]) => `<li>${esc(text)} <a href="${pageOf(paper, n)}" target="_blank" rel="noopener noreferrer">p. ${n}</a>${quote ? `<q class="paper-quote">${esc(quote)}</q>` : ""}</li>`).join("")}</ul></div>` : "";
    return `<details class="panel paper-step${done ? " done" : ""}" id="step-${step.id}" data-id="${step.id}" ${open ? "open" : ""}>
      <summary><span class="paper-num">${done ? "✓" : index + 1}</span><span class="paper-step-title"><b>${esc(step.title)}</b>
        <small>${step.minutes} min${done ? " · done" : data.skipped?.includes(step.id) ? " · skipped" : ""}</small></span>${studioIcon("chevron")}</summary>
      <div class="paper-step-body">
        ${step.prediction ? lesson ? optionalPrediction(lesson,step.prediction,pick) : predictionHtml(step.prediction,pick) : ""}
        <div class="paper-evidence" ${!lesson && step.prediction && pick === undefined ? "hidden" : ""}>
        ${reads ? `<div class="paper-read"><b>${studioIcon("book")} In the paper</b>${reads}</div>` : ""}
        ${step.aid ? `<div class="paper-aid"><span class="paper-tag">Reading aid · GymHub's explanation</span>${text(step.aid)}</div>` : ""}
        ${paperLessons.intro(paper,step)}
        ${step.expanded ? `<details class="pr-expand"><summary>Read the full explanation</summary><div class="paper-aid">${text(step.expanded)}</div></details>` : ""}
        ${paperReader.derivation(paper,step)}
        ${paper.guide?.figureStep === step.id ? paperReader.figure(paper) : ""}
        ${step.exercise ? `<aside class="pr-exercise"><b>${esc(step.exercise[1])} · ${step.exercise[0]} min</b><p>${esc(step.exercise[2])}</p></aside>` : ""}
        ${paperStudy.enabled(paper) ? paperLabs.html(paper,step.id) : ""}
        ${step.lab ? mergeLab() : ""}
        ${claims}
        ${checkHtml(step, data)}
        </div>
        <div class="paper-step-tools">
          ${paper.guide && !step.recall ? '<button class="small-button ghost" data-discuss-step>Discuss section</button><button class="small-button ghost" data-keep-step>Pin beside guide</button>' : ""}
          ${!done && !step.recall ? `<button class="small-button ghost" data-skip="${step.id}">Skip this step for now</button>` : ""}
        </div>
        ${step.study ? `<p class="small"><a href="${studyHref(paper, step.study)}">Go deeper in the study reader →</a></p>` : ""}
      </div>
    </details>`;
  }

  function proveHtml(paper, solved, hasMerge = false, week = null) {
    if (!(paper.prove || []).length) return nextHtml(paper);
    const exercises = [...paper.prove];
    if (hasMerge) exercises.splice(1, 0, {
      slug:"shard_merge_triton", title:"Merge shard summaries on one GPU",
      detail:"Triton · GPU-graded. Each simulated worker sends a local output and log-sum-exp. Handle empty shards and late maxima."
    });
    const guest = guestMode();
    return `<section class="panel paper-prove" id="prove">
      <div class="studio-head"><h2>${studioIcon("chip")} Prove it: build the key idea</h2></div>
      <p>Two workers send their local averages. Repair the Python starter so it handles unequal weights and empty workers.</p>
      ${guest ? `<a class="button primary" href="${flashJourney.link(true)}">${flashJourney.label(true)}</a>
        <p class="small">Choose <b>Keep my work</b> to bring your steps and notes into your account on this browser. You can also preview the exercise below.</p>` : ""}
      <p class="small">${flashJourney.status(week)}</p>
      <div class="paper-prove-list">${exercises.map(item => {
        const ok = solved.has(item.slug);
        const href = guest ? `/gyms/${flashCourse.runtime(paper.course,item.slug)}/${item.slug}` : `#/gym/${paper.course}/${item.slug}`;
        return `<a href="${href}" class="${ok ? "solved" : ""}"><span><b>${ok ? "✓ " : ""}${esc(item.title)}</b><small>${esc(item.detail)}</small></span>${studioIcon("arrow")}</a>`;
      }).join("")}</div>
      ${guest ? `<p class="muted small"><a data-paper-signin href="/?signin=1#/papers/${esc(paper.id)}/${paper.legacy ? "quick" : paper.mode}">Sign in and stay on this step</a></p>` : ""}
    </section>`;
  }

  async function exerciseStatus(paper) {
    const solved = new Set();
    if (!paper.course || guestMode() || typeof api !== "function") return {solved};
    const lists = await Promise.all([paper.course, "flash-kernels"].map(gym =>
      api(`/api/gyms/${encodeURIComponent(gym)}?view=progress`).catch(() => null)));
    for (const gym of lists)
      for (const [slug, entry] of Object.entries(gym?.progress?.exercises || {}))
        if (Object.values(entry?.langs || {}).some(lang => lang?.first_solved)) solved.add(slug);
    const hasMerge = lists[1]?.problems?.some(p => p.slug === "shard_merge_triton")
      && typeof flashCourse !== "undefined" && flashCourse.runtime(paper.course, "shard_merge_triton") === "flash-kernels";
    return {solved, hasMerge, week:lists[0]?.flash_week};
  }

  async function list() {
    if (typeof setCrumbs === "function") setCrumbs([]);
    document.title = "Papers · GymHub";
    view.innerHTML = `<div class="studio papers">
      <header class="studio-head">
        <div><h1>Paper library</h1>
          <p class="papers-lead">Skim in 3 minutes, understand the method in 15 or spend about 45 minutes on the full guide.</p></div>
        <button class="studio-link" aria-expanded="false" aria-controls="paper-import">${studioIcon("plus")} Open by link</button>
      </header>
      <div id="paper-import" hidden>${anyPaperHtml()}</div>
      ${paperStudy.library()}
      <div data-library><p role="status">Loading papers…</p></div>
      <div data-admin></div>
    </div>`;
    const toggle = view.querySelector('[aria-controls="paper-import"]');
    const panel = view.querySelector("#paper-import");
    toggle.onclick = () => {
      panel.hidden = !panel.hidden;
      toggle.setAttribute("aria-expanded", String(!panel.hidden));
      if (!panel.hidden) panel.querySelector("input, a").focus();
    };
    bindAnyPaper(view);
    const slot = view.querySelector("[data-library]");
    const cards = await library.cards();
    if (!slot.isConnected) return;
    const builtIn = Object.values(papers).map(p => ({
      ...p, steps: p.steps.length, minutes: p.steps.reduce((sum, step) => sum + step.minutes, 0)
    }));
    browse(slot, [...builtIn, ...(cards || [])]);
    if (!cards) {
      slot.insertAdjacentHTML("afterbegin", '<p role="alert">More papers could not load. <button class="small-button">Retry</button></p>');
      slot.querySelector("button").onclick = list;
    }
    const admin = view.querySelector("[data-admin]");
    if (admin && !guestMode() && typeof state === "object" && state.me?.user?.is_admin) paperAdmin.render(admin);
  }

  function browse(slot, cards) {
    const pageSize = 8;
    const counts = new Map();
    const entries = cards.map(card => {
      const topics = [...new Set(paperTopics(card))];
      if (!topics.length) topics.push("other");
      for (const topic of topics) counts.set(topic, (counts.get(topic) || 0) + 1);
      const {done = []} = load(card.id);
      const completed = Object.hasOwn(papers, card.id) ? papers[card.id].steps.filter(s => done.includes(s.id)).length
        : Math.min(done.length, card.steps);
      const progress = !completed ? "new" : completed === card.steps ? "done" : "started";
      const text = [card.full, card.title, "arXiv " + card.arxiv, card.blurb, ...topics.map(topicLabel)].join(" ").toLowerCase();
      // The Master path includes extra work on the method and results (paper-reader.js).
      const minutes = card.steps >= 4 ? Math.max(45, card.minutes || 0) : card.minutes;
      return {card, topics, completed, progress, text, minutes};
    });
    const topics = [...counts.keys()].sort((a,b) => topicLabel(a).localeCompare(topicLabel(b)));
    slot.innerHTML = `<div class="paper-filters" role="search" aria-label="Paper library">
        <label>${studioIcon("search")}<input type="search" placeholder="Search papers or arXiv ID" aria-label="Search papers"></label>
        <select aria-label="Filter by topic"><option value="">All topics</option>
          ${topics.map(t => `<option value="${esc(t)}">${esc(topicLabel(t))} (${counts.get(t)})</option>`).join("")}
        </select>
        <select aria-label="Filter by progress"><option value="">All progress</option>
          <option value="new">Not started</option><option value="started">In progress</option><option value="done">Completed</option>
        </select>
        <select aria-label="Sort papers"><option value="">Library order</option>
          <option value="time">Shortest first</option><option value="title">Title A–Z</option>
        </select>
      </div>
      <div class="paper-results">
        <span role="status"></span><button data-clear hidden>Clear filters</button>
        <label><input type="checkbox"> Show summaries</label>
      </div>
      <div class="panel paper-list">
        <div data-cards tabindex="-1"></div>
        <nav aria-label="Paper pages" hidden><button>Previous</button><span></span><button>Next</button></nav>
      </div>`;
    const search = slot.querySelector("input");
    const [topic, progress, sort] = slot.querySelectorAll("select");
    const summaries = slot.querySelector('[type="checkbox"]');
    const results = slot.querySelector("[data-cards]");
    const clear = slot.querySelector("[data-clear]");
    const pager = slot.querySelector("nav");
    const [prev, next] = pager.querySelectorAll("button");

    // Keep the selection on this history entry when returning from a paper.
    const saved = history.state?.paperList || {};
    search.value = saved.query || "";
    if (counts.has(saved.topic)) topic.value = saved.topic;
    progress.value = saved.progress || "";
    sort.value = saved.sort || "";
    summaries.checked = !!saved.summaries;
    let page = saved.page || 1;
    function update() {
      const query = search.value.trim().toLowerCase();
      const matches = entries.filter(e => (!topic.value || e.topics.includes(topic.value)) &&
        (!progress.value || e.progress === progress.value) && e.text.includes(query));
      if (sort.value === "time") matches.sort((a,b) => a.minutes - b.minutes);
      if (sort.value === "title") matches.sort((a,b) => a.card.title.localeCompare(b.card.title));
      const total = matches.length, pages = Math.ceil(total / pageSize);
      page = Math.max(1, Math.min(page, pages));
      const start = (page - 1) * pageSize;
      clear.hidden = !(query || topic.value || progress.value);
      slot.querySelector("[role=status]").textContent = !total ? "No papers match" :
        (pages > 1 ? `${start + 1}–${Math.min(start + pageSize, total)} of ` : "") + `${total} paper${total === 1 ? "" : "s"}`;
      results.innerHTML = matches.slice(start, start + pageSize).map(libraryCard).join("") ||
        '<p class="muted">Try a different search or clear the filters.</p>';
      results.classList.toggle("with-summaries", summaries.checked);
      pager.hidden = pages <= 1;
      pager.querySelector("span").textContent = `Page ${page} of ${pages}`;
      prev.disabled = page === 1;
      next.disabled = page >= pages;
      history.replaceState({...history.state, paperList: {page, query:search.value, topic:topic.value,
        progress:progress.value, sort:sort.value, summaries:summaries.checked}}, "");
    }
    function turn(target) {
      page = target;
      update();
      results.focus({preventScroll:true});
      slot.scrollIntoView({block:"start"});
    }
    prev.onclick = () => turn(page - 1);
    next.onclick = () => turn(page + 1);
    search.oninput = topic.onchange = progress.onchange = sort.onchange = () => {
      page = 1;
      update();
    };
    summaries.onchange = update;
    clear.onclick = () => {
      search.value = topic.value = progress.value = "";
      page = 1;
      update();
      search.focus();
    };
    update();
  }

  // "Read any paper": paste an arXiv or Hugging Face link; the board opens its path or drafts one on the spot.
  function anyPaperHtml() {
    if (guestMode()) return `<p class="small muted paper-any"><a href="/?signin=1#/papers">Sign in</a> to open any arXiv paper as a paper path.</p>`;
    return `<form class="panel paper-any" data-any>
      <label for="paper-any-link"><b>Read any paper</b> <span class="muted small">Paste an arXiv or Hugging Face paper link. If GymHub has no path for it yet, one is drafted from the PDF now (about a minute).</span></label>
      <div class="paper-any-row"><input id="paper-any-link" type="url" inputmode="url" placeholder="https://arxiv.org/abs/2205.14135" autocomplete="off" required>
        <button class="button primary">Open</button></div>
      <p class="small" role="status" data-any-status></p>
    </form>`;
  }

  function bindAnyPaper(root) {
    const form = root.querySelector("[data-any]");
    if (!form) return;
    form.onsubmit = async event => {
      event.preventDefault();
      const status = form.querySelector("[data-any-status]"), button = form.querySelector("button");
      button.disabled = true;
      status.textContent = "Looking for the paper…";
      const slow = setTimeout(() => { status.textContent = "Reading the PDF and drafting a path. This takes about a minute; claims are checked against the PDF before you see them."; }, 1200);
      try {
        const found = await api("/api/papers/read", {method: "POST", body: JSON.stringify({arxiv: form.querySelector("input").value})});
        location.hash = pathHref(found.id);
      } catch (error) {
        status.textContent = error.message;
      } finally {
        clearTimeout(slow);
        button.disabled = false;
      }
    };
  }

  function libraryCard({card, topics, completed, progress, minutes}) {
    const [primary, ...tags] = topics;
    const meta = [`arXiv ${card.arxiv}`, card.submitted, ...tags.map(topicLabel),
      card.course && "GPU build"].filter(Boolean);
    const steps = progress === "done" ? "Completed ✓" : completed ? `${completed} of ${card.steps} steps done` : `${card.steps} steps`;
    return `<a class="paper-card" href="${base()}${pathHref(esc(card.id))}">
      <span class="paper-card-body"><b>${esc(card.title)}</b>
        <small>${esc(meta.join(" · "))}
          ${card.status && card.status !== "published" ? ` · <strong class="paper-status">${esc(card.status)}</strong>` : ""}</small>
        ${card.blurb ? `<span class="paper-blurb">${esc(card.blurb)}</span>` : ""}</span>
      <span class="paper-topic" data-topic="${esc(primary)}">${esc(primary === "rsi" ? "RSI" : topicLabel(primary))}</span>
      <span class="paper-time"><span>${studioIcon("clock")}${card.steps >= 4 ? "3–" : ""}${esc(minutes)} min</span>
        <small class="${completed ? "paper-started" : ""}">${esc(steps)}</small></span>
      ${studioIcon("arrow")}</a>`;
  }

  const paperTopics = card => [card.topic, ...(card.tags || [])].filter(Boolean);
  const TOPICS = {rsi: "Recursive self-improvement (RSI)", harnesses: "Agent harnesses", reports: "Model training reports",
    "ai-infra": "AI infra", llm: "LLMs", agents: "Agents", robotics: "Robotics", vision: "Vision", audio: "Audio",
    medical: "Medical AI", evaluation: "Evaluation", other: "Research"};
  const topicLabel = topic => TOPICS[topic] || topic;

  // Papers an admin imported from arXiv (gymhub/board/papers.py): drafted by a model from the PDF, every quoted
  // claim checked against its page. Published ones are public; admins also open drafts.
  const library = (() => {
    const cache = new Map();
    async function get(url) {
      const response = await fetch(url, {credentials: "same-origin", headers: {"X-Gymhub": "1"}});
      if (!response.ok) throw new Error(response.status);
      return response.json();
    }
    return {
      async cards() {
        if (guestMode() && publicLibrary.data.papers) return publicLibrary.data.papers;
        try { return (await get("/api/guest/papers")).papers || []; } catch { return null; }
      },
      async path(id) {
        if (guestMode() && publicLibrary.data.paper?.id === id) return publicLibrary.data.paper;
        if (cache.has(id)) return cache.get(id);
        let found = null;
        try { found = await get(`/api/guest/papers/${encodeURIComponent(id)}`); } catch {}
        if (!found && !guestMode() && typeof api === "function") {
          try { found = await api(`/api/papers/${encodeURIComponent(id)}`); } catch {}
        }
        if (found && !found.status) cache.set(id, found);
        return found;
      },
      forget(id) { id ? cache.delete(id) : cache.clear(); },
      banner(paper) {
        if (!paper.drafted && !paper.status) return "";
        const fresh = paper.status === "fresh";
        const status = fresh ? `<b class="paper-status">Not reviewed yet</b> · drafted on request. `
          : paper.status && paper.status !== "published" ? `<b class="paper-status">${esc(paper.status)}</b> · only admins see this. ` : "";
        if (paper.drafted?.automatic) return `<p class="small paper-drafted">${status}AI-generated reading path. ${paper.drafted.verified ? "An automated review checked the page quotes and independently solved the exercises." : "Check the explanations against the original paper."} GymHub has not reproduced the research results.</p>`;
        return `<p class="small paper-drafted">${status}This path was drafted by a model from the PDF${fresh ? "" : " and reviewed before publishing"}. Each claim below is quoted word for word from the page it links to; the reading aids are explanations, so check them against the paper. ${guestMode() ? "" : "See a mistake? Select it and press Comment."}</p>`;
      },
    };
  })();

  // Admin: paste links (one paper, a list or a whole Hugging Face digest), draft them one by one, review, publish.
  const paperAdmin = (() => {
    async function render(root) {
      let data;
      try { data = await api("/api/admin/papers"); } catch (error) { root.innerHTML = `<p class="muted small">${esc(error.message)}</p>`; return; }
      const model = data.model ? `${esc(data.model.label || data.model.id)}` : "no model configured";
      root.innerHTML = `<section class="panel paper-admin">
        <h2>Add papers <small class="muted">admin</small></h2>
        <p class="small muted">Paste arXiv or Hugging Face paper links, or a whole daily digest. Each paper is fetched from arXiv and drafted by ${model} (about $0.10–0.40 each; ${data.drafted_today} of ${data.daily_limit} drafts used today). Claims whose quote is not on the cited page are dropped. Drafts stay private until you publish them.</p>
        <textarea rows="4" placeholder="https://huggingface.co/papers/2612.16318&#10;https://arxiv.org/abs/2205.14135" aria-label="Paper links"></textarea>
        <div class="paper-check-actions"><button class="button primary" data-go ${data.model ? "" : "disabled"}>Draft new papers</button></div>
        <ol class="paper-admin-progress" data-progress></ol>
        <table class="paper-admin-list"><thead><tr><th>Paper</th><th>Status</th><th>Checks</th><th></th></tr></thead>
          <tbody>${data.papers.map(row).join("") || `<tr><td colspan="4" class="muted">No imported papers yet.</td></tr>`}</tbody></table>
        <div data-editor></div>
      </section>`;
      root.querySelector("[data-go]").onclick = () => draftAll(root);
      for (const button of root.querySelectorAll("[data-act]")) button.onclick = () => act(root, button);
    }

    function row(p) {
      const r = p.report || {};
      const dropped = (r.claims_dropped || []).length + (r.links_dropped || []).length + (r.steps_dropped || []).length;
      return `<tr data-id="${esc(p.id)}"><td><a href="#/papers/${esc(p.id)}">${esc(p.title)}</a><br><small class="muted">arXiv ${esc(p.arxiv || "")}</small></td>
        <td>${esc(p.status)}${p.status === "draft" && r.review?.length ? `<br><strong>Needs review</strong><br>${r.review.map(esc).join("<br>")}` : ""}</td>
        <td><small>${r.claims_kept ?? "?"} claims kept, ${dropped} dropped${r.usd != null ? ` · $${Number(r.usd).toFixed(2)}` : ""}</small>${dropped ? `<details><summary class="small">What was dropped</summary><ul class="small">${
          [...(r.claims_dropped || []).map(d => `${d.step}: “${d.text}” (p. ${d.page}): ${d.why}`), ...(r.links_dropped || []).map(d => `${d.step}: link “${d.label}” p. ${d.page}`),
           ...(r.steps_dropped || []).map(d => `step ${d.step}: ${d.why}`)].map(t => `<li>${esc(t)}</li>`).join("")}</ul></details>` : ""}</td>
        <td class="paper-admin-actions">${p.status !== "published" ? `<button data-act="publish">Publish</button>` : `<button data-act="draft">Unpublish</button>`}
          ${p.status !== "hidden" ? `<button data-act="hide">Hide</button>` : ""}<button data-act="edit">Edit JSON</button><button data-act="redraft">Redraft</button></td></tr>`;
    }

    async function draftAll(root) {
      const text = root.querySelector("textarea").value;
      const progress = root.querySelector("[data-progress]");
      const button = root.querySelector("[data-go]");
      button.disabled = true;
      try {
        const found = (await api("/api/admin/papers/links", {method: "POST", body: JSON.stringify({text})})).papers;
        if (!found.length) { progress.innerHTML = `<li>No arXiv ids found in that text.</li>`; return; }
        progress.innerHTML = found.map(p => `<li data-arxiv="${esc(p.arxiv)}">${esc(p.arxiv)}: ${p.id ? "already imported" : "waiting"}</li>`).join("");
        for (const p of found.filter(p => !p.id)) {
          const line = progress.querySelector(`[data-arxiv="${CSS.escape(p.arxiv)}"]`);
          line.textContent = `${p.arxiv}: reading the PDF and drafting (about a minute)…`;
          try {
            const made = await api("/api/admin/papers/draft", {method: "POST", body: JSON.stringify({arxiv: p.arxiv})});
            line.innerHTML = `${esc(p.arxiv)}: drafted <a href="#/papers/${esc(made.id)}">${esc(made.title)}</a> (${made.report?.claims_kept ?? 0} claims kept)`;
          } catch (error) {
            line.textContent = `${p.arxiv}: ${error.message}`;
            if (/limit/.test(error.message)) break;
          }
        }
        const keep = progress.innerHTML;
        await render(root);
        root.querySelector("[data-progress]").innerHTML = keep;
      } catch (error) {
        progress.innerHTML = `<li>${esc(error.message)}</li>`;
      } finally {
        const again = root.querySelector("[data-go]");
        if (again) again.disabled = false;
      }
    }

    async function act(root, button) {
      const id = button.closest("tr").dataset.id;
      const action = button.dataset.act;
      button.disabled = true;
      try {
        if (action === "edit") return edit(root, id);
        if (action === "redraft") {
          const arxiv = button.closest("tr").querySelector("small").textContent.replace("arXiv ", "");
          button.textContent = "Drafting…";
          await api("/api/admin/papers/draft", {method: "POST", body: JSON.stringify({arxiv, replace: true})});
        } else {
          await api(`/api/admin/papers/${encodeURIComponent(id)}`, {method: "POST", body: JSON.stringify({action})});
        }
        library.forget(id);
        await render(root);
      } catch (error) {
        button.disabled = false;
        button.title = error.message;
        button.textContent = "Failed: " + error.message.slice(0, 60);
      }
    }

    async function edit(root, id) {
      const path = await api(`/api/admin/papers/${encodeURIComponent(id)}`);
      const {status, report, ...clean} = path;
      const slot = root.querySelector("[data-editor]");
      slot.innerHTML = `<h3>Edit ${esc(path.title)}</h3><p class="small muted">The JSON the reader shows. Saving does not re-run the PDF checks: if you change a quote, you vouch for it.</p>
        <textarea rows="18" class="paper-json" aria-label="Paper path JSON">${esc(JSON.stringify(clean, null, 2))}</textarea>
        <div class="paper-check-actions"><button class="button primary" data-save>Save</button><button data-cancel>Cancel</button><span class="small" data-msg></span></div>`;
      slot.querySelector("[data-cancel]").onclick = () => { slot.innerHTML = ""; render(root); };
      slot.querySelector("[data-save]").onclick = async () => {
        try {
          await api(`/api/admin/papers/${encodeURIComponent(id)}`, {method: "PUT", body: JSON.stringify({path: JSON.parse(slot.querySelector("textarea").value)})});
          library.forget(id);
          await render(root);
        } catch (error) { slot.querySelector("[data-msg]").textContent = error.message; }
      };
      slot.scrollIntoView({block: "start"});
    }

    return {render};
  })();

  function nextHtml(paper) {
    return `<section class="panel paper-prove" id="prove">
      <div class="studio-head"><h2>${studioIcon("book")} Next</h2></div>
      <p>Use the recall question to check whether you can apply the idea without notes.</p>
      <p><a href="${base()}#/papers">More papers →</a></p>
      <div data-related></div>
    </section>`;
  }

  async function render(parts, openingPick) {
    const id = parts[1];
    if (!id) return list();
    const here = location.hash;
    const original = papers[id] || await library.path(id);
    const paper = original && await paperReader.prepare(original, parts[2], quickPath);
    if (here !== location.hash) return;
    if (!paper) {
      view.innerHTML = `<section class="studio panel"><h2>Paper not found</h2><p><a href="#/papers">All papers →</a></p></section>`;
      return;
    }
    if (typeof setCrumbs === "function") setCrumbs([["Papers", "#/papers"], [paper.title, null]]);
    document.title = paper.title + " · Papers · GymHub";
    if (id === "flash-attention" && parts[2] === "pilot") return flashPilot.render(paper);
    const data = load(id);
    const picked = research.prediction(paper);
    const result = paper.steps.find(s => s.prediction);
    if (result && Number.isInteger(picked) && result.prediction.options[picked] && data.predictions?.[result.id] == null)
      data.predictions = {...data.predictions, [result.id]:picked};
    // Older guides predict before opening the PDF. Pilots teach the mechanism first.
    const lesson = paperLessons.get(paper);
    if (paper.prediction_first && result && !lesson) {
      if (openingPick !== undefined) data.predictions = {...data.predictions, [result.id]:openingPick};
      if (data.predictions?.[result.id] == null && !data.done.includes(result.id)) {
        view.innerHTML = `<div class="studio paper-path">
          <header class="paper-head">
            <small>Before you read · ${paper.steps.length} steps</small>
            <h1>${esc(paper.title)}</h1>
            <p class="muted">${esc(paper.blurb)}</p>
          </header>
          ${predictionHtml(result.prediction)}
          <p class="small muted">Choose an outcome or reveal the evidence to open the lesson and PDF.</p>
        </div>`;
        for (const button of view.querySelectorAll("[data-pick]")) {
          button.onclick = () => {
            const pick = Number(button.dataset.pick);
            const latest = load(id);
            latest.predictions = {...latest.predictions, [result.id]: pick};
            save(id, latest);
            if (pick >= 0) research.fromReader(paper, result, pick);
            render(parts, pick);
          };
        }
        return;
      }
    }
    const remaining = paper.steps.filter(s => !data.done.includes(s.id));
    const current = remaining.find(s => !data.skipped?.includes(s.id)) || remaining[0];
    const next = paper.steps.indexOf(current);
    const study = paperStudy.enabled(paper);
    const focus = study && parts[3] ? parts[3] : ["method","results"].includes(parts[2]) ? parts[2] : null;
    const requested = paper.steps.findIndex(s => s.id === focus);
    const done = paper.steps.filter(s => data.done.includes(s.id)).length;
    const minutes = paper.steps.reduce((sum, s) => sum + s.minutes, 0);
    const skim = paper.mode === "skim";
    const guide = paper.guide;
    const skimPrompt = skim && lesson && result && data.predictions?.[result.id]==null && !data.done.includes(result.id);
    const prediction = skimPrompt ? optionalPrediction(lesson,result.prediction) : "";
    // Keep an unreviewed or automatic draft's notice in sight. A reviewed one goes with the source details.
    const banner = library.banner(paper);
    const notice = !guide || paper.status || paper.drafted?.automatic;
    const progress = `<div class="paper-progress"><div style="width:${Math.round(100 * done / paper.steps.length)}%"></div></div>`;
    const hint = "Select any text here or in the PDF to highlight it, take a note or ask about it.";
    view.innerHTML = `<div class="studio paper-path${guide ? " pr-reader" : ""}">
      ${guide ? paperReader.viewer() + '<div class="pr-guide">' + paperWorkspace.nav(paper, skim ? "" : progress) : ""}
      <header class="paper-head">
        <small>${skim ? "Paper overview · about 3 min" : `Paper path · ${paper.steps.length} steps · about ${minutes} min${paper.prove ? ", then build it" : ""}`}</small>
        ${study ? `<div class="pr-title"><h1>${esc(paper.title)}</h1>${paperStudy.controls()}</div>` : `<h1>${esc(paper.title)}</h1>`}
        ${guide ? `<details><summary>Authors, source${banner && !notice ? " and how this guide was made" : ""}</summary>` : ""}
        <p class="muted">${esc(paper.full)} · ${esc(paper.authors)} · <a href="${paper.pdf}" target="_blank" rel="noopener noreferrer">PDF on arXiv ↗</a></p>
        ${guide ? (notice ? "" : banner) + "</details>" : ""}
        ${guide ? `<div class="pr-controls">${paperReader.modes(paper)}</div>` : ""}
        ${notice && !skim ? banner : ""}
        ${skim ? `<p class="small muted">${hint}</p>` : `
        ${guide ? "" : progress}
        <p class="small" role="status">${done === paper.steps.length ? (paper.prove ? "All reading steps done. Now prove it below." : "All steps done. Pick your next paper below.") : done ? `${done} of ${paper.steps.length} done. <a href="#step-${paper.steps[next].id}" data-resume>Continue with step ${next + 1} →</a>` : guide ? hint : guestMode() ? "Open the PDF next to this page. Your progress stays in this browser." : "Open the PDF next to this page. Select any sentence or formula here to ask the tutor why."}</p>`}
      </header>
      ${openingPick !== undefined && result && !(guide && openingPick === -1) ? predictionHtml(result.prediction, openingPick) : ""}
      ${guide ? paperReader.summary(paper,prediction) : ""}
      ${study && skim ? paperLabs.html(paper,"skim") : ""}
      ${skim ? "" : `${paper.steps.map((step, i) => stepHtml(paper, step, i, data, i === (requested < 0 ? next : requested))).join("")}
      ${lesson ? paperLessons.finish(paper) + paperWorkspace.html(paper) : ""}
      ${guide ? paperReader.outcome(paper) : ""}
      ${id === "flash-attention" ? flashPilot.link() : ""}
      ${proveHtml(paper, new Set())}
      ${done || data.skipped?.length ? `<p class="small muted"><button class="paper-reset">Start the path again</button></p>` : ""}`}
      ${guide ? "</div>" : ""}
    </div>`;
    if (guide) {
      const root = view.querySelector(".pr-reader");
      window.scrollTo(0,0);
      const viewer = paperReader.bind(root,paper);
      if (study) paperStudy.bind(root,paper,viewer,parts);
    }
    if (skimPrompt) {
      for (const button of view.querySelectorAll("[data-pick]")) button.onclick=()=>recordPrediction(result,button);
    }
    if (skim) return;
    if (openingPick !== undefined && requested < 0) view.querySelector(".paper-predict [role=status]")?.focus();
    if (requested >= 0) {
      view.querySelector(".paper-step[open]")?.scrollIntoView({block:"start"});
    }
    // Consume passage links once so advancing the guide won't reopen a note.
    if (requested >= 0 || parts[3]) parts = parts.slice(0,parts[3] ? 3 : 2);
    const related = view.querySelector("[data-related]");
    if (related && done === paper.steps.length) research.related(related, paper, guestMode());
    bindLab(view);
    if (!guestMode() && state.me && state.selectionScope) {
      // Fingerprint the published step, never the rendered DOM or a learner's answers.
      const pace = paper.quick || paper.mode === "understand" ? "quick" : "full";
      const options = paper.steps.map((step, i) => ({
        title: (i + 1) + ". " + step.title,
        activity: `paper/${paper.id}/${pace}/${step.id}`,
        version: (studySkills.fingerprint(JSON.stringify([paper.arxiv, step, step.lab && mergeLab()])) >>> 0).toString(16)
      }));
      state.selectionScope.reportOptions = () => {
        const open = view.querySelectorAll(".paper-step[open]");
        const index = open.length === 1 ? paper.steps.findIndex(s => s.id === open[0].dataset.id) : -1;
        return {options, index};
      };
    }
    function recordPrediction(step,button) {
      const el = button.closest(".paper-step, article.pr-summary");
      const pick = Number(button.dataset.pick);
      const latest = load(id);
      latest.predictions = {...latest.predictions, [step.id]: pick};
      if (pick >= 0) research.fromReader(paper, step, pick);
      save(id, latest);
      el.querySelector(".paper-predict").outerHTML = predictionHtml(step.prediction, pick);
      const evidence = el.querySelector(".paper-evidence");
      if (evidence) evidence.hidden = false;
      el.querySelector(".paper-predict [role=status]").focus();
    }
    for (const button of view.querySelectorAll("[data-pick]")) {
      const step = paper.steps.find(s=>s.id===button.closest(".paper-step").dataset.id);
      button.onclick = ()=>recordPrediction(step,button);
    }
    for (const button of view.querySelectorAll("[data-skip]")) {
      button.onclick = () => {
        const latest = load(id);
        latest.skipped = [...new Set([...(latest.skipped || []), button.dataset.skip])];
        save(id, latest);
        if (paper.guide) {
          const next = paper.steps.find(s=>!latest.done.includes(s.id) && !latest.skipped.includes(s.id));
          if (next) {
            button.disabled = true;
            button.closest(".paper-step").querySelector(".paper-step-title small").textContent += " · skipped";
            view.querySelector(".pr-reader").dispatchEvent(new CustomEvent("paperjump",{detail:next.id}));
            return;
          }
        }
        render(parts);
      };
    }
    view.querySelector("[data-resume]")?.addEventListener("click", event => {
      event.preventDefault();
      const el = view.querySelector(`#step-${paper.steps[next].id}`);
      el.open = true;
      el.scrollIntoView({block: "start"});
    });
    view.querySelector(".paper-reset")?.addEventListener("click", () => {
      view.querySelector(".pr-reader")?.dispatchEvent(new Event("paperreset"));
      save(id,{done:[]});
      render(parts);
    });
    for (const form of view.querySelectorAll(".paper-check")) bindCheck(paper, form, parts);
    const initial = view.querySelector("#prove");
    const {solved, hasMerge, week} = await exerciseStatus(paper);
    const slot = view.querySelector("#prove");
    if (slot && slot === initial && (solved.size || hasMerge || week)) slot.outerHTML = proveHtml(paper, solved, hasMerge, week);
  }

  function bindCheck(paper, form, parts) {
    const step = paper.steps.find(s => s.id === form.dataset.step);
    const c = step.check;
    const feedback = form.querySelector(".paper-feedback");
    const finish = (text, good) => {
      feedback.hidden = false;
      feedback.className = "paper-feedback " + (good ? "good" : "bad");
      feedback.textContent = text;
    };
    function recordFirst(outcome) {
      if (!step.recall) return;
      const latest = load(paper.id);
      if (latest.recall) return;
      latest.recall = outcome;
      save(paper.id, latest);
      form.querySelector("[data-recall]").textContent = recallLabel(outcome);
    }
    const markDone = () => {
      const data = load(paper.id);
      if (!data.done.includes(step.id)) data.done.push(step.id);
      if (data.skipped) data.skipped = data.skipped.filter(id => id !== step.id);
      save(paper.id, data);
      const el = form.closest(".paper-step");
      el.classList.add("done");
      el.querySelector("[data-skip]")?.remove();
      el.querySelector(".paper-num").textContent = "✓";
      el.querySelector(".paper-step-title small").textContent = step.minutes + " min · done";
      view.querySelector(".paper-progress div").style.width = Math.round(100 * data.done.length / paper.steps.length) + "%";
      const status = view.querySelector(".paper-head > [role=status]");
      status.textContent = data.done.length === paper.steps.length ?
        (paper.prove ? "All reading steps done. Now prove it below." : "All steps done. Pick your next paper below.") :
        `${data.done.length} of ${paper.steps.length} done.`;
      const related = view.querySelector("[data-related]");
      if (related && data.done.length === paper.steps.length) research.related(related, paper, guestMode());
      form.querySelector(".paper-next")?.remove();
      if (paper.id === "flash-attention" && paper.steps.every(s => data.done.includes(s.id))) {
        const guest = guestMode();
        form.insertAdjacentHTML("beforeend", `<a class="button primary paper-next" href="${flashJourney.link(guest)}">${flashJourney.label(guest)}</a>`);
        return;
      }
      const nextBtn = document.createElement("button");
      nextBtn.type = "button";
      nextBtn.className = "button paper-next";
      const index = paper.steps.indexOf(step);
      const following = paper.steps.slice(index + 1).find(s => !data.done.includes(s.id) && !data.skipped?.includes(s.id));
      const review = view.querySelector(".pl-review");
      nextBtn.textContent = !following && review ? "Explain it back →" : following ? `Next: ${following.title} →` : paper.prove ? "Prove it →" : "More papers →";
      nextBtn.onclick = () => {
        if (following) {
          if (paper.guide) {
            view.querySelector(".pr-reader").dispatchEvent(new CustomEvent("paperjump",{detail:following.id}));
          } else render(parts).then(() => {
            const target = view.querySelector(`#step-${following.id}`);
            if (target) { target.open = true; target.scrollIntoView({block: "start"}); }
          });
        } else if (review) {
          review.focus({preventScroll:true});
          review.scrollIntoView({block:"start"});
        } else view.querySelector("#prove")?.scrollIntoView({block: "start"});
      };
      form.append(nextBtn);
    };
    form.onsubmit = event => {
      event.preventDefault();
      if (c.kind === "choice") {
        const picked = form.querySelector("input:checked");
        if (!picked) return finish("Pick an answer first.", false);
        const right = c.choices[Number(picked.value)][1];
        recordFirst(right ? "correct" : "missed");
        if (right) { finish("✓ " + c.why, true); markDone(); }
        else finish("Not quite. " + (c.hint || "Reconsider the mechanism and try again."), false);
      } else {
        const raw = form.querySelector(".paper-number").value.trim().replace(",", ".");
        const value = Number(raw);
        if (!raw || Number.isNaN(value)) return finish("Enter a number.", false);
        recordFirst(Math.abs(value - c.answer) <= c.tolerance ? "correct" : "missed");
        if (Math.abs(value - c.answer) <= c.tolerance) { finish("✓ " + c.why, true); markDone(); }
        else finish(c.hint ? "Not yet. " + c.hint : "Not yet. Check the units and try again.", false);
      }
    };
    form.querySelector(".paper-reveal").onclick = () => {
      recordFirst("revealed");
      const answer = c.kind === "choice" ? c.choices.find(([, ok]) => ok)[0] : String(c.answer);
      finish(`Answer: ${answer.replace(/\*\*/g, "")}. ${c.why}`, true);
      markDone();
    };
  }

  // Home and landing: one card that leads to the first paper.
  function feature(visitor = false, week = null) {
    const paper = quickPath(papers["flash-attention"]);
    const data = load(paper.id);
    const done = paper.steps.filter(s => data.done.includes(s.id)).length;
    const href = (visitor ? "/guest" : "") + pathHref(paper.id) + "/quick";
    return `<section class="studio paper-feature" aria-labelledby="paper-feature-title">
      <div class="paper-feature-copy">
        <div class="story-label">${studioIcon("book")} Read a paper fast</div>
        <h2 id="paper-feature-title">FlashAttention · ${quickMinutes}-minute reading path</h2>
        <p>Predict when averaging fails. Repair a Python merge on CPU, then try a new coding problem a week later. The GPU lab is optional.</p>
      </div>
      <div class="paper-feature-steps">
        <ol>${paper.steps.map(s => `<li class="${data.done.includes(s.id) ? "done" : ""}"><b>${esc(s.title)}</b><span>${s.minutes} min</span></li>`).join("")}
          <li class="${week ? "done" : ""}"><span>12 min</span><b><a href="${flashJourney.link(visitor || guestMode())}">Merge on CPU</a></b></li>
          <li class="${week?.passed_at ? "done" : ""}"><b>Seven-day coding check</b></li></ol>
        <a class="button primary" href="${href}">${done ? `Continue · ${done} of ${paper.steps.length} done` : "Start reading"} ${studioIcon("arrow")}</a>
      </div>
    </section>`;
  }

  return {papers, render, feature, list, quickMinutes};
})();
