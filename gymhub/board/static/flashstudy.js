"use strict";

// Shared by the signed-in course and the self-contained, read-only edition.
// Only the course supplies progress, grading controls and exercise links.
const flashStudy = (() => {
  const chapters = [
    ["attention_basics", "Attention", "memory_check"],
    ["memory_traffic", "Memory", "memory_check"],
    ["version_map", "FA1", "normalized_row"],
    ["tile_bounds", "FA2"],
    ["overlap_tiles", "FA3"],
    ["conditional_rescale", "FA4"],
    ["kernel_lab", "Benchmarks", "fa1"],
    ["fp16_tiles", "FP16"],
    ["hopper", "H100"],
    ["blackwell", "B200"],
    ["backward", "Gradients"],
  ];
  const notes = {
    tile_bounds: "Try a smaller block first. If queries 0 and 1 share a program and a tile holds three keys, load the tile once. Row 0 uses just key 0, while row 1 also uses key 1. Both rows mask key 2. Which row determines the last tile to load?",
    overlap_tiles: "The next score product needs only the queries and the next keys. It can start while softmax works on the current scores. The current weighted sum has to wait for its probabilities and for the matrix unit to become free.",
    conditional_rescale: "With τ = 2, a peak of 8 is exactly two above the initial shift of 6. Keep 6. When 9 arrives, compare it with 6 again. The gap is now three, so both old sums shrink by exp(6 − 9). What would happen if you compared 9 with 8 instead?",
  };

  // Verbatim excerpts from the paper abstracts. The figures are teaching examples.
  const papers = {
    version_map: ["FlashAttention", "Dao et al.", "2205.14135",
      "an IO-aware exact attention algorithm that uses tiling to reduce the number of memory reads/writes"],
    tile_bounds: ["FlashAttention-2", "Dao", "2307.08691",
      "parallelize the attention computation, even for a single head, across different thread blocks to increase occupancy"],
    overlap_tiles: ["FlashAttention-3", "Shah et al.", "2407.08608",
      "interleave block-wise matmul and softmax operations"],
    conditional_rescale: ["FlashAttention-4", "Zadouri et al.", "2603.05451",
      "software-emulated exponential and conditional softmax rescaling that reduces non-matmul operations"],
  };

  // Each example has two states and a textual equivalent of the visual result.
  const examples = {
    attention_basics: ["How much does each word contribute?", ["Three keys", "Hide “slept”"], hidden => {
      const terms = hidden ? [1, 3, 0] : [0.5, 1.5, 5];
      return [bars(["The", "cat", "slept"], terms, 5),
        hidden ? "½ × 2 + ½ × 6 = 4. The visible keys split all the weight."
          : "¼ × 2 + ¼ × 6 + ½ × 10 = 7. Each bar shows weight × value."];
    }],
    version_map: ["How can two tiles give the same answer?", ["First tile", "Merge the next tile"], merged => {
      return [bars(["Old mass", "New mass"], merged ? [1, 1] : [2, 0], 2),
        merged ? "The peak rises from 0 to log(2). Multiply the old mass by ½. Now the old average 4 and the new value 10 have equal mass, so the output is 7."
          : "Two scores of 0 each contribute a mass of 1. Their values are 2 and 6, so the running average is 4. Predict what happens when the next score is log(2)."];
    }],
    tile_bounds: ["Who owns each query row?", ["One program", "Split rows"], split => {
      const rows = Array.from({length: 6}, (_, q) => {
        const owner = split ? Math.floor(q / 2) : 0;
        return `<div class="fs-row"><b>Q${q}</b>${Array.from({length:6}, (_, k) =>
          `<span class="${k <= q ? 'fs-owner-' + owner : ''}">${k <= q ? 'ABC'[owner] : '·'}</span>`).join("")}</div>`;
      });
      return [`<div class="fs-matrix" aria-hidden="true"><div class="fs-row"><b></b>${[0,1,2,3,4,5].map(k => `<b>K${k}</b>`).join("")}</div>${rows.join("")}</div>`,
        split ? "A owns Q0–1, B owns Q2–3 and C owns Q4–5. The three programs can run independently. They still visit the same 21 allowed pairs."
          : "A owns all six queries. Letters show the 21 allowed query–key pairs. Dots hide future tokens. Can you divide this work without splitting a row?"];
    }],
    overlap_tiles: ["When can the first PV start?", ["Serial", "Look ahead"], overlap => {
      // Two tiles, QK = 4, softmax = 3, PV = 2. Both rows use the same 18-tick axis.
      const lane = (name, blocks) => `<div class="fs-lane"><b>${name}</b>${blocks.map(([label,start,end,color]) =>
        `<span class="fs-owner-${color}" style="grid-column:${start+1} / ${end+1}">${label}</span>`).join("")}</div>`;
      return [`<div class="fs-timing" aria-hidden="true">${lane("Matrix products", [
        ["QK₀",0,4,0], ["PV₀",overlap ? 8 : 7,overlap ? 10 : 9,2],
        ["QK₁",overlap ? 4 : 9,overlap ? 8 : 13,0], ["PV₁",overlap ? 13 : 16,overlap ? 15 : 18,2],
      ])}${lane("Softmax", [["S₀",4,7,1],["S₁",overlap ? 10 : 13,overlap ? 13 : 16,1]])}
        <div class="fs-axis"><span>0</span><span>6</span><span>12</span><span>18</span></div></div>`,
        overlap ? "QK₁ runs from tick 4 to 8 while S₀ finishes at 7. PV₀ waits until 8, yet the whole schedule finishes at 15. Three ticks saved."
          : "Each tile takes 4 ticks for QK, 3 for softmax and 2 for PV. PV₀ starts at 7. Both tiles finish in 18 ticks. Where is the matrix unit idle?"];
    }],
    conditional_rescale: ["Which peak moves the shift?", ["τ = 0", "τ = 2"], threshold => {
      const shifts = threshold ? [6,6,9] : [6,8,9];
      return [`<div class="fs-shifts">${[6,8,9].map((peak,i) =>
        `<div><span>Peak ${peak}</span><b>Shift ${shifts[i]}</b><span class="fs-owner-${i === 0 ? 0 : shifts[i] === shifts[i-1] ? 1 : 2}">${i === 0 ? "Start" : shifts[i] === shifts[i-1] ? "Keep" : "Rescale"}</span></div>`).join("")}</div>`,
        threshold ? "One rescale. The gap at 8 equals τ, so keep 6. The next gap is 9 − 6 = 3, which exceeds τ."
          : "Two rescales. Every strictly higher peak moves the shift. How many moves can you save by tolerating a gap of two?"];
    }],
  };

  function bars(names, values, max) {
    return names.map((name, i) => `<div class="fs-bar"><span>${name}</span>
      <div><i class="fs-owner-${i}" style="width:${100 * values[i] / max}%"></i></div><b>${values[i]}</b></div>`).join("");
  }

  function illustrate(host, slug) {
    if (!examples[slug]) return;
    const [title, choices, draw] = examples[slug];
    const paper = papers[slug];
    const figure = document.createElement("figure");
    figure.className = "fs-example";
    figure.innerHTML = `<figcaption>${title}</figcaption>
      <div class="fs-choice">${choices.map(text => `<button type="button">${text}</button>`).join("")}</div>
      <div class="fs-picture"></div><p aria-live="polite"></p>
      ${paper ? `<blockquote>“${paper[3]}”<cite><a href="https://arxiv.org/abs/${paper[2]}" target="_blank" rel="noopener noreferrer">${paper[1]}, ${paper[0]} · Abstract ↗</a></cite></blockquote>` : ""}`;
    const buttons = figure.querySelectorAll("button");
    function select(index) {
      const [picture, text] = draw(index);
      figure.querySelector(".fs-picture").innerHTML = picture;
      figure.querySelector("p").textContent = text;
      buttons.forEach((button, i) => button.setAttribute("aria-pressed", String(index === i)));
    }
    buttons.forEach((button, i) => button.onclick = () => select(i));
    select(0);
    const body = host.querySelector(".markdown");
    // Start with the motivation, then let the reader try the example before the exercise.
    const intro = slug === "attention_basics" ? body.querySelector("table:nth-of-type(2)") : body.querySelector("p");
    if (intro) intro.after(figure);
    else body.prepend(figure);
  }

  function render(host, {list, index, heading, content, bar, status, actions, studyHref, end}) {
    const [slug, label] = list[index];
    const next = list[index + 1], prev = list[index - 1];
    host.innerHTML = `<div class="ft-study">
      ${bar}
      <header><h1>FlashAttention</h1><span class="muted">${status}</span></header>
      <nav class="ft-chapters" aria-label="Study chapters">${list.map(([key, name], i) =>
        `<a href="${studyHref(key)}" ${i === index ? 'aria-current="page"' : ""}>${name}</a>`).join("")}</nav>
      <article>
        <div class="ft-chapter-number">Chapter ${index + 1} / ${list.length} · ${label}</div>
        <h2></h2>
        <div class="markdown">${content}</div>
        ${notes[slug] ? `<p><strong>Think it through.</strong> ${notes[slug]}</p>` : ""}
        ${actions ? `<div class="ft-study-actions">${actions}</div><div role="status" class="error"></div>` : ""}
      </article>
      <nav class="ft-pager" aria-label="Chapter navigation">
        ${prev ? `<a rel="prev" href="${studyHref(prev[0])}">← ${prev[1]}</a>` : ""}
        ${next ? `<a rel="next" href="${studyHref(next[0])}">Next · ${next[1]} →</a>` : end}
      </nav>
    </div>`;
    host.querySelector("h2").textContent = heading;
    for (const a of host.querySelectorAll(".markdown a[href]")) {
      const key = a.getAttribute("href").match(/^#\/gym\/(?:flash-attention|flash-kernels)\/(\w+)$/)?.[1];
      if (list.some(([chapter]) => chapter === key)) a.href = studyHref(key);
    }
    illustrate(host, slug);
    window.scrollTo(0, 0);
  }

  return {chapters, papers, render};
})();
